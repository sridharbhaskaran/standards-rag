import math

import pytest

from harness.common import Question, first_gold_rank, fact_present, load_questions, normalise
from harness.llm_bench import cited_numbers, score_answer, summarise
from harness.report import embed_table, llm_table


def test_first_gold_rank_counts_sub_clauses():
    gold = [("TS 23.502", "4.3.2.2.1")]
    hits = [{"doc_id": "TS 23.501", "clause_path": "4.3.2.2.1"},
            {"doc_id": "TS 23.502", "clause_path": "4.3.2.2"},
            {"doc_id": "TS 23.502", "clause_path": "4.3.2.2.1.1"}]
    assert first_gold_rank(hits, gold) == 3
    assert first_gold_rank(hits[:2], gold) is None


def test_fact_alternatives_are_case_insensitive_regexes():
    assert fact_present(["Nsmf_PDUSession_CreateSMContext", "Create SM Context"], "uses create sm context [1]")
    assert fact_present(["15 ?s"], "T3510 is 15s")
    assert not fact_present(["T3520"], "T3510")


def test_normalise_truncates_and_scales():
    v = normalise([3.0, 4.0, 12.0], dims=2)
    assert v == [0.6, 0.8]
    assert math.isclose(sum(x * x for x in normalise([1.0, 2.0, 2.0])), 1.0)


def test_load_questions_validation(tmp_path):
    good = tmp_path / "q.yaml"
    good.write_text("- {id: Q1, type: answerable, question: x, gold: ['TS 23.502 §4.3.2'], facts: [[a, b], c]}\n"
                    "- {id: U1, type: unanswerable, question: y}\n")
    qs = load_questions(good)
    assert qs[0].gold == [("TS 23.502", "4.3.2")] and qs[0].facts == [["a", "b"], ["c"]]
    assert not qs[1].answerable
    for bad, msg in [("- {id: Q1, type: maybe, question: x}\n", "type must be"),
                     ("- {id: Q1, type: answerable, question: x}\n", "needs gold"),
                     ("- {id: Q1, type: answerable, question: x, gold: ['23.502 4.3']}\n", "must look like"),
                     ("- {id: Q1, type: unanswerable, question: x}\n- {id: Q1, type: unanswerable, question: y}\n",
                      "duplicate")]:
        (tmp_path / "bad.yaml").write_text(bad)
        with pytest.raises(ValueError, match=msg):
            load_questions(tmp_path / "bad.yaml")


def test_cited_numbers():
    assert cited_numbers("a [1] b [2, 4] c [5-6] d [PCF ID] e") == [1, 2, 4, 5, 6]


SOURCES = [{"text": "TS 23.502 §4.3.2.2.1 3. From AMF to SMF: Nsmf_PDUSession_CreateSMContext Request (SUPI)",
            "stage": 2}]


def test_score_answerable():
    q = Question("Q1", "?", "answerable", [("TS 23.502", "4.3.2.2.1")], [["CreateSMContext"], ["SUPI"], ["GEO"]])
    row = score_answer(q, "The AMF sends Nsmf_PDUSession_CreateSMContext Request (SUPI) [1], see TS 29.999 [3].",
                       SOURCES)
    assert (row["facts_present"], row["facts_total"], row["missing_facts"]) == (2, 3, ["GEO"])
    assert (row["citations"], row["valid_citations"]) == (2, 1)
    assert row["invented_names"] == ["29.999"] and not row["refused"]


def test_score_refusal():
    q = Question("U1", "?", "unanswerable")
    row = score_answer(q, "Not found in the indexed documents.", SOURCES)
    assert row["refused"] and not row["appended_not_found"] and row["invented_names"] == []
    partial = score_answer(q, "The AMF sends Nsmf_PDUSession_CreateSMContext Request with the SUPI to the SMF "
                              "during establishment [1]. Not found in the indexed documents.", SOURCES)
    assert not partial["refused"] and partial["appended_not_found"]


def test_summarise_and_tables():
    rows = [
        {"type": "answerable", "refused": False, "facts_present": 2, "facts_total": 2, "citations": 2,
         "valid_citations": 2, "invented_names": [], "seconds": 4.0, "gen_tok_s": 30.0, "prompt_tok_s": 500.0},
        {"type": "answerable", "refused": True, "facts_present": 0, "facts_total": 2, "citations": 0,
         "valid_citations": 0, "invented_names": [], "seconds": 2.0, "gen_tok_s": 32.0, "prompt_tok_s": 480.0},
        {"type": "unanswerable", "refused": True, "citations": 0, "valid_citations": 0, "invented_names": [],
         "seconds": 1.0, "gen_tok_s": None, "prompt_tok_s": None},
    ]
    s = summarise(rows)
    assert (s["fact_recall"], s["fully_correct"], s["false_refusal"], s["correct_refusal"]) == (0.5, 0.5, 0.5, 1.0)
    assert s["citation_validity"] == 1.0 and s["latency_s"] == 2.0 and s["gen_tok_s"] == 31.0
    assert "| m | 50% | 50% | 50% | 100% | 0% | 0% |" in llm_table([{"name": "m", **s}], [])
    table = embed_table([{"name": "e", "dims": 512, "hybrid_recall@8": 0.9, "chunks_per_s": 20.0}], [8], 100, ["x"])
    assert "| e | 512 | 90% |" in table and "Skipped (model not available in Ollama): x" in table
