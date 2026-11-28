import httpx

from standards_rag.embed import OllamaEmbedder
from standards_rag.usage import Usage, duration


def test_usage_totals_and_markdown():
    usage = Usage()
    usage.add("LLM: section writer", 1200, 300, 4.0)
    usage.add("LLM: section writer", 800, 200, 3.0)
    usage.add("Embedding", 17, 0, 0.1)
    t = usage.totals()
    assert (t.calls, t.input_tokens, t.output_tokens) == (3, 2017, 500)
    md = usage.to_markdown()
    assert md.startswith("## Run statistics")
    assert "**Total tokens:** 2,517 (2,017 input, 500 output)" in md
    assert "| LLM: section writer | 2 | 2,000 | 500 | 7.0 |" in md
    assert "| **Total** | **3** | **2,017** | **500** | **7.1** |" in md
    assert "tokens: 2,017 input + 500 output = 2,517" in usage.summary()


def test_duration():
    assert (duration(12.34), duration(456.2)) == ("12.3 s", "7 min 36 s")


def test_embedder_reports_ollama_token_counts():
    usage = Usage()
    emb = OllamaEmbedder("http://ollama", "embeddinggemma", dimensions=None, usage=usage)
    emb._client = httpx.Client(base_url="http://ollama", transport=httpx.MockTransport(
        lambda request: httpx.Response(200, json={"embeddings": [[1.0, 0.0]], "prompt_eval_count": 17})))
    emb.embed_query("paging in NR")
    stage = usage.stages["Embedding"]
    assert (stage.calls, stage.input_tokens, stage.output_tokens) == (1, 17, 0)
