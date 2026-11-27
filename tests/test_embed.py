import json
import math

import httpx
import pytest

from standards_rag.embed import DEFAULT_DIMENSIONS, DEFAULT_MODEL, OllamaEmbedder, prompts
from standards_rag.store_lance import ChunkStore


def _embedder(vector, dimensions, model="qwen3-embedding:0.6b", sent=None):
    emb = OllamaEmbedder("http://ollama", model, dimensions=dimensions)

    def handler(request):
        if sent is not None:
            sent.extend(json.loads(request.content)["input"])
        return httpx.Response(200, json={"embeddings": [vector] * len(json.loads(request.content)["input"])})

    transport = httpx.MockTransport(handler)
    emb._client = httpx.Client(base_url="http://ollama", transport=transport)
    return emb


def test_defaults_are_embeddinggemma_768():
    assert (DEFAULT_MODEL, DEFAULT_DIMENSIONS) == ("embeddinggemma", 768)
    emb = OllamaEmbedder("http://ollama")
    assert (emb.model, emb.dimensions) == ("embeddinggemma", 768)


def test_query_and_document_prompts():
    sent = []
    emb = _embedder([0.1] * 768, 768, "embeddinggemma:latest", sent)
    emb.embed_query("What is N4?")
    emb.embed_documents(["TS 23.501 §5.8"])
    assert sent == ["task: search result | query: What is N4?", "title: none | text: TS 23.501 §5.8"]
    assert prompts("qwen3-embedding:0.6b")[0].endswith("\nQuery: {text}") and prompts("bge-m3") == ("{text}", "{text}")


def test_matching_size_is_unchanged():
    vector = [0.1] * 1024
    emb = _embedder(vector, 1024)
    assert emb.embed(["x"])[0] == vector
    assert emb.dimension() == 1024


def test_larger_vectors_are_truncated_and_normalised():
    emb = _embedder([3.0, 4.0, 12.0, 5.0], 2)
    assert emb.embed(["x"])[0] == [0.6, 0.8]
    assert math.isclose(sum(x * x for x in emb.embed(["x"])[0]), 1.0)


def test_smaller_vectors_are_an_error():
    with pytest.raises(RuntimeError, match="returns 768-dimension vectors but 1024 are configured"):
        _embedder([0.1] * 768, 1024).embed(["x"])


def test_none_keeps_the_native_size():
    assert len(_embedder([0.1] * 768, None).embed(["x"])[0]) == 768


def test_index_records_and_checks_the_model(tmp_path):
    ChunkStore(tmp_path / "lancedb", 4, "embeddinggemma")
    ChunkStore(tmp_path / "lancedb", 4, "embeddinggemma:latest")  # same model, other tag
    with pytest.raises(RuntimeError, match="was indexed with embeddinggemma, not bge-m3"):
        ChunkStore(tmp_path / "lancedb", 4, "bge-m3")


def _rows(doc_id, n):
    return [{"chunk_id": f"{doc_id}-{i}", "vector": [0.1] * 4, "text": "t", "doc_id": doc_id, "version": "",
             "refs": []} for i in range(n)]


def test_periodic_optimize_drops_old_versions(tmp_path):
    store = ChunkStore(tmp_path / "lancedb", 4, optimize_every=3)
    for i in range(6):
        store.replace_document(f"TDoc {i}", "", _rows(f"TDoc {i}", 2))
    store.replace_document("TDoc 0", "", _rows("TDoc 0", 1))  # a re-ingested document is replaced, not duplicated
    assert store.count() == 11 and store.count("TDoc 0") == 1
    assert len(store.table.list_versions()) <= 3  # 14 writes; versions before the last optimize are gone
    reopened = ChunkStore(tmp_path / "lancedb", None)
    assert reopened.count() == 11 and reopened.fragments() <= 2
