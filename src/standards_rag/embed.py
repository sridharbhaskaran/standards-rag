"""Embeddings through a local Ollama server (/api/embed)."""

from __future__ import annotations

import math
import time

import httpx

# Frozen for the ingestion runs (bench comparison of 2026-11-21: best MRR 0.78, hybrid recall@8 95%, ~2.3x faster
# to embed than qwen3-embedding:0.6b). EmbeddingGemma's native size is 768. Changing either means re-indexing.
DEFAULT_MODEL = "embeddinggemma"
DEFAULT_DIMENSIONS = 768

# How each model family expects queries and documents to be phrased (as in bench/config.yaml).
PROMPTS = {
    "embeddinggemma": ("task: search result | query: {text}", "title: none | text: {text}"),
    "qwen3-embedding": ("Instruct: Given a question about telecom standards, retrieve specification passages "
                        "that answer it\nQuery: {text}", "{text}"),
}


def prompts(model: str) -> tuple[str, str]:
    """(query template, document template) for an Ollama model name such as "embeddinggemma:latest"."""
    return PROMPTS.get(model.split("/")[-1].split(":")[0], ("{text}", "{text}"))


class OllamaEmbedder:
    def __init__(self, base_url: str, model: str = DEFAULT_MODEL, batch_size: int = 32, timeout_s: float = 600.0,
                 dimensions: int | None = DEFAULT_DIMENSIONS, usage=None):
        """dimensions: vector size to produce. A model that returns fewer is an error; one that returns more is
        truncated and re-normalised (valid for Matryoshka-trained models such as Qwen3-Embedding).
        None keeps whatever the model returns.
        usage: a usage.Usage; each request's input tokens (as Ollama reports them) and time are added."""
        self.model = model
        self.batch_size = batch_size
        self.dimensions = dimensions
        self.query_template, self.doc_template = prompts(model)
        self._client = httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout_s)
        self.usage = usage

    def close(self) -> None:
        self._client.close()

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        started = time.monotonic()
        resp = self._client.post("/api/embed", json={"model": self.model, "input": texts, "truncate": True})
        if resp.status_code == 404:
            raise RuntimeError(f"Ollama has no model {self.model!r}; run: ollama pull {self.model}")
        resp.raise_for_status()
        body = resp.json()
        vectors = body["embeddings"]
        if self.usage is not None:
            self.usage.add("Embedding", body.get("prompt_eval_count", 0), 0, time.monotonic() - started)
        if self.dimensions is None:
            return vectors
        return [self._fit(v) for v in vectors]

    def _fit(self, vector: list[float]) -> list[float]:
        if len(vector) == self.dimensions:
            return vector
        if len(vector) < self.dimensions:
            raise RuntimeError(f"{self.model} returns {len(vector)}-dimension vectors but {self.dimensions} are "
                               f"configured (--embed-dim); use a model with at least {self.dimensions} dimensions")
        head = vector[: self.dimensions]
        norm = math.sqrt(sum(x * x for x in head)) or 1.0
        return [x / norm for x in head]

    def dimension(self) -> int:
        return len(self._embed_batch(["dimension probe"])[0])

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for i in range(0, len(texts), self.batch_size):
            vectors.extend(self._embed_batch(texts[i:i + self.batch_size]))
        return vectors

    def embed_query(self, query: str) -> list[float]:
        return self.embed([self.query_template.format(text=query)])[0]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.embed([self.doc_template.format(text=t) for t in texts])
