"""Reranking of retrieved chunks with a local cross-encoder (Hugging Face model, run with PyTorch).

Two model families:
- Qwen3-Reranker (a causal LM): each (query, chunk) pair is put to the model as a yes/no question and the
  score is P("yes") for the next token, as in the model card.
- Classic cross-encoders (bge-reranker-v2-m3 and similar, *ForSequenceClassification): the score is the
  sigmoid of the relevance logit.

Ollama does not serve rerankers, so this runs with PyTorch and transformers (project dependencies).
The model is downloaded from Hugging Face on first use and cached in ~/.cache/huggingface.
"""

from __future__ import annotations

import time

# Frozen on 2026-11-25 (bench: gold clause at rank 1 68% -> 74%, answers fully correct 95% -> 97%, ~1.8 s per query;
# Qwen3-Reranker-0.6B ranked worse on the bench and was ~5x slower in explain). Used by explain unless --no-rerank.
DEFAULT_RERANKER = "BAAI/bge-reranker-v2-m3"
DEFAULT_CANDIDATES = 30  # chunks retrieved per query before reranking down to k
INSTRUCTION = "Given a question about 3GPP or IETF telecom standards, judge whether the passage answers it"

_QWEN_PREFIX = ("<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the "
                "Instruct provided. Note that the answer can only be \"yes\" or \"no\".<|im_end|>\n<|im_start|>user\n")
_QWEN_SUFFIX = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"


class Reranker:
    def __init__(self, model: str = DEFAULT_RERANKER, instruction: str = INSTRUCTION, max_length: int = 1024,
                 batch_size: int = 8, device: str | None = None, usage=None):
        """usage: a usage.Usage; the tokens of the scored query-passage pairs and the scoring time are added."""
        try:
            import torch
            from transformers import AutoConfig, AutoModelForCausalLM, AutoModelForSequenceClassification, AutoTokenizer
        except ImportError as exc:
            raise RuntimeError("reranking needs PyTorch and transformers: .venv/bin/pip install -e . "
                               "(or run explain with --no-rerank)") from exc
        self.torch = torch
        self.model_name = model
        self.instruction = instruction
        self.max_length = max_length
        self.batch_size = batch_size
        self.device = device or ("mps" if torch.backends.mps.is_available()
                                 else "cuda" if torch.cuda.is_available() else "cpu")
        dtype = torch.float32 if self.device == "cpu" else torch.float16
        archs = AutoConfig.from_pretrained(model).architectures or []
        self.causal = not any(a.endswith("ForSequenceClassification") for a in archs)
        self.tokenizer = AutoTokenizer.from_pretrained(model, padding_side="left" if self.causal else "right")
        if self.causal:
            self.model = AutoModelForCausalLM.from_pretrained(model, dtype=dtype)
            self.yes_id = self.tokenizer.convert_tokens_to_ids("yes")
            self.no_id = self.tokenizer.convert_tokens_to_ids("no")
            self.prefix_ids = self.tokenizer.encode(_QWEN_PREFIX, add_special_tokens=False)
            self.suffix_ids = self.tokenizer.encode(_QWEN_SUFFIX, add_special_tokens=False)
        else:
            self.model = AutoModelForSequenceClassification.from_pretrained(model, dtype=dtype)
        self.model.to(self.device).eval()
        self.seconds = 0.0  # time spent scoring, for reports
        self.tokens = 0  # tokens of the scored query-passage pairs
        self.usage = usage

    def score(self, query: str, texts: list[str]) -> list[float]:
        """Relevance of each text to the query, 0..1."""
        start = time.perf_counter()
        tokens_before = self.tokens
        scores: list[float] = []
        with self.torch.no_grad():
            i = 0
            while i < len(texts):
                batch = texts[i:i + self.batch_size]
                try:
                    scores.extend(self._score_causal(query, batch) if self.causal else self._score_pairs(query, batch))
                except self.torch.OutOfMemoryError:  # GPU memory is shared with Ollama: retry with smaller batches
                    if self.batch_size == 1:
                        raise
                    self.batch_size //= 2
                    if self.device == "mps":
                        self.torch.mps.empty_cache()
                    continue
                i += len(batch)
        seconds = time.perf_counter() - start
        self.seconds += seconds
        if self.usage is not None:
            self.usage.add("Reranking", self.tokens - tokens_before, 0, seconds)
        return scores

    def _score_causal(self, query: str, texts: list[str]) -> list[float]:
        pairs = [f"<Instruct>: {self.instruction}\n<Query>: {query}\n<Document>: {t}" for t in texts]
        room = self.max_length - len(self.prefix_ids) - len(self.suffix_ids)
        enc = self.tokenizer(pairs, padding=False, truncation="longest_first", return_attention_mask=False,
                             max_length=room)
        enc["input_ids"] = [self.prefix_ids + ids + self.suffix_ids for ids in enc["input_ids"]]
        batch = self.tokenizer.pad(enc, padding=True, return_tensors="pt").to(self.device)
        logits = self.model(**batch).logits[:, -1, :]
        pair = self.torch.stack([logits[:, self.no_id], logits[:, self.yes_id]], dim=1).float()
        scores = self.torch.nn.functional.log_softmax(pair, dim=1)[:, 1].exp().tolist()
        self.tokens += int(batch["attention_mask"].sum())  # counted after the model ran: a batch retried after OOM counts once
        return scores

    def _score_pairs(self, query: str, texts: list[str]) -> list[float]:
        batch = self.tokenizer([query] * len(texts), texts, padding=True, truncation=True,
                               max_length=self.max_length, return_tensors="pt").to(self.device)
        scores = self.torch.sigmoid(self.model(**batch).logits.view(-1).float()).tolist()
        self.tokens += int(batch["attention_mask"].sum())  # counted after the model ran: a batch retried after OOM counts once
        return scores

    def rerank(self, query: str, hits: list[dict], k: int, text_key: str = "text") -> list[dict]:
        """The k best hits by reranker score, each with "_rerank_score" added."""
        if not hits:
            return []
        for hit, s in zip(hits, self.score(query, [h[text_key] for h in hits])):
            hit["_rerank_score"] = s
        return sorted(hits, key=lambda h: h["_rerank_score"], reverse=True)[:k]
