"""Tests of glossary loading, prompting and corrections."""

from pathlib import Path

import pytest

from OniyaTranscription.Glossary import load_glossary, parse_corrections
from OniyaTranscription.Models import Segment


def test_load_glossary_reads_all_files_and_skips_comments(tmp_path: Path) -> None:
    (tmp_path / "Context.txt").write_text("# comment\n天才おにやの配信です。\n", encoding="utf-8")
    (tmp_path / "Terms.txt").write_text("おにや\n# comment\n\nスパチャ\nおにや\n", encoding="utf-8")
    (tmp_path / "Corrections.tsv").write_text("# wrong\tright\nNVIA\tNVIDIA\n", encoding="utf-8")

    glossary = load_glossary(tmp_path)

    assert glossary.terms == ("おにや", "スパチャ")
    assert glossary.build_prompt() == "天才おにやの配信です。\n用語: おにや、スパチャ"
    assert glossary.correct_text("NVIAが") == "NVIDIAが"


def test_load_glossary_tolerates_missing_directory(tmp_path: Path) -> None:
    glossary = load_glossary(tmp_path / "missing")

    assert glossary.build_prompt() == ""
    assert glossary.correct_text("そのまま") == "そのまま"


def test_parse_corrections_supports_regex_and_literal_backslash() -> None:
    corrections = parse_corrections(["re:お(に|り)や\tおにや", "a.b\tc\\d"])

    assert corrections[0].pattern.sub(corrections[0].replacement, "おりやです") == "おにやです"
    assert corrections[1].pattern.sub(corrections[1].replacement, "a.b axb") == "c\\d axb"


def test_parse_corrections_rejects_line_without_tab() -> None:
    with pytest.raises(ValueError):
        parse_corrections(["no tab here"])


def test_correct_segments_starts_from_raw_text(tmp_path: Path) -> None:
    (tmp_path / "Corrections.tsv").write_text("おりや\tおにや\n", encoding="utf-8")
    glossary = load_glossary(tmp_path)
    segment = Segment(0.0, 1.0, "古い補正結果", raw_text="おりやです")

    corrected = glossary.correct_segments([segment])

    assert corrected == [Segment(0.0, 1.0, "おにやです", "おりやです")]
