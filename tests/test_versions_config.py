import pytest

from standards_rag.config import load_spec_list
from standards_rag.versions import (
    available_versions, decode_version, doc_type, encode_version, release_of, spec_dir_url, spec_filename,
)


def test_version_codes_round_trip():
    assert encode_version("18.14.0") == "ie0"
    assert encode_version("18.5.0") == "i50"
    assert decode_version("ic0") == "18.12.0"
    assert release_of("18.12.0") == "Rel-18"


def test_version_field_above_35_rejected():
    with pytest.raises(ValueError):
        encode_version("18.36.0")


def test_file_and_folder_names():
    assert spec_filename("23.502", "18.14.0") == "23502-ie0.zip"
    assert spec_filename("38.523-1", "18.0.0") == "38523-1-i00.zip"
    assert spec_dir_url("https://x/archive/", "29.502") == "https://x/archive/29_series/29.502/"


def test_doc_type():
    assert doc_type("23.502") == "TS"
    assert doc_type("21.905") == "TR"
    assert doc_type("38.801") == "TR"


def test_available_versions_from_listing():
    html = '<a href=".../29502-ib0.zip">x</a><a href="29502-ic0.zip">y</a><a href="29502-h90.zip">z</a>'
    assert available_versions(html, "29.502") == ["17.9.0", "18.11.0", "18.12.0"]


def test_spec_list_validation(tmp_path):
    good = tmp_path / "ok.yaml"
    good.write_text(
        "base_url: https://example/archive\n"
        "series:\n  - number: '23'\n    specs:\n      - {spec: '23.502', version: '18.14.0'}\n"
    )
    cfg = load_spec_list(good)
    assert cfg.specs[0].spec == "23.502" and cfg.rfc.enabled

    wrong_series = tmp_path / "bad.yaml"
    wrong_series.write_text(
        "base_url: https://example/archive\n"
        "series:\n  - number: '29'\n    specs:\n      - {spec: '23.502', version: '18.14.0'}\n"
    )
    with pytest.raises(ValueError, match="listed under series"):
        load_spec_list(wrong_series)

    bad_version = tmp_path / "badv.yaml"
    bad_version.write_text(
        "base_url: https://example/archive\n"
        "series:\n  - number: '23'\n    specs:\n      - {spec: '23.502', version: '18.99.0'}\n"
    )
    with pytest.raises(ValueError, match="above 35"):
        load_spec_list(bad_version)
