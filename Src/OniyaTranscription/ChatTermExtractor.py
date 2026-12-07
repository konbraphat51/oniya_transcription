"""Extracts candidate vocabulary (katakana words and Latin acronyms) that viewers repeatedly write in chat."""

import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from OniyaTranscription.ChatReplay import ChatMessage
from OniyaTranscription.TextNormalizer import normalize_text

# Katakana words of three or more characters, and Latin words of two or more letters (digits allowed after the first letter).
TERM_PATTERN = re.compile(r"[ァ-ヴ][ァ-ヴー]{2,}|[A-Za-z][A-Za-z0-9]+")
LONG_VOWEL_RUN_PATTERN = re.compile(r"ー{2,}")
LAUGHTER_PATTERN = re.compile(r"^[wWｗ]+$")


@dataclass(frozen=True)
class TermCount:
    """A candidate term and how widely it was used.

    Attributes:
        term: Most frequent spelling of the term.
        message_count: Number of messages containing the term.
    """

    term: str
    message_count: int


def extract_chat_terms(messages: Iterable[ChatMessage], min_messages: int, max_terms: int, excluded_terms: Iterable[str] = ()) -> list[TermCount]:
    """Returns terms written in at least min_messages messages, most frequent first.

    Spellings differing only in letter case or long-vowel runs ("アカーーン") are counted as one term.

    Args:
        messages: Chat messages to scan.
        min_messages: Minimum number of messages a term must appear in.
        max_terms: Maximum number of terms returned.
        excluded_terms: Terms to leave out, compared case-insensitively (e.g. ones already in the glossary).
    """
    excluded_keys = {_build_key(term) for term in excluded_terms}
    message_counts: Counter[str] = Counter()
    spelling_counts: dict[str, Counter[str]] = {}
    for message in messages:
        spellings = {_build_key(match): LONG_VOWEL_RUN_PATTERN.sub("ー", match) for match in TERM_PATTERN.findall(normalize_text(message.text))}
        for key, spelling in spellings.items():
            if LAUGHTER_PATTERN.match(spelling) or key in excluded_keys:
                continue
            message_counts[key] += 1
            spelling_counts.setdefault(key, Counter())[spelling] += 1

    return [TermCount(spelling_counts[key].most_common(1)[0][0], count) for key, count in message_counts.most_common() if count >= min_messages][:max_terms]


def _build_key(term: str) -> str:
    return LONG_VOWEL_RUN_PATTERN.sub("ー", term).casefold()
