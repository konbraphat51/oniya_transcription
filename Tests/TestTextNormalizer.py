"""Tests of notation normalization applied before glossary corrections."""

import pytest

from OniyaTranscription.Glossary import Correction, Glossary
from OniyaTranscription.TextNormalizer import normalize_text


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("どこで見んの F M C 速度", "どこで見んの FMC 速度"),
        ("F.M.C来るぞ", "FMC来るぞ"),
        ("経済I Tは", "経済ITは"),
        ("ＦＯＭＣは１８日", "FOMCは18日"),
        ("A to Z", "A to Z"),
        ("NVIDIA と AMD", "NVIDIA と AMD"),
    ],
)
def test_normalize_text(raw: str, expected: str) -> None:
    assert normalize_text(raw) == expected


def test_correct_text_matches_normalized_form() -> None:
    import re

    glossary = Glossary(corrections=(Correction(re.compile("FMC"), "FOMC"),))

    assert glossary.correct_text("F M C 来るぞ F.M.C") == "FOMC 来るぞ FOMC"
