"""Normalizes notation variants in recognized text so that glossary corrections can match them."""

import re

# Two or more single capital letters separated by spaces or dots, e.g. "F M C" or "F.M.C".
SPACED_LETTERS_PATTERN = re.compile(r"(?<![A-Za-z])[A-Z](?:[ .・][A-Z])+(?![A-Za-z])")
SEPARATOR_PATTERN = re.compile(r"[ .・]")
FULL_WIDTH_ALPHANUMERIC_TABLE = str.maketrans(
    "０１２３４５６７８９ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ",
    "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
)


def normalize_text(text: str) -> str:
    """Returns text with full-width letters and digits made half-width and spelled-out acronyms joined ("F M C" -> "FMC").

    Args:
        text: Text as recognized.
    """
    text = text.translate(FULL_WIDTH_ALPHANUMERIC_TABLE)
    return SPACED_LETTERS_PATTERN.sub(lambda match: SEPARATOR_PATTERN.sub("", match.group(0)), text)
