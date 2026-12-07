"""Groups word-level timestamps into readable, punctuated segments."""

from collections.abc import Sequence
from dataclasses import dataclass

from OniyaTranscription.Models import Segment

SENTENCE_ENDINGS = ("。", "？", "！", "?", "!")
# How far ahead of the cursor a word is searched for in the full text.
SEARCH_SLACK = 16


@dataclass(frozen=True)
class TimedWord:
    """A word with its time span, as produced by a forced aligner.

    Attributes:
        text: Word text (punctuation is usually stripped by the aligner).
        start_seconds: Start time.
        end_seconds: End time.
    """

    text: str
    start_seconds: float
    end_seconds: float


def build_segments(text: str, words: Sequence[TimedWord], max_gap_seconds: float = 1.0, max_characters: int = 80) -> list[Segment]:
    """Splits text into segments timed by words, restoring the punctuation the aligner dropped.

    A segment ends at sentence punctuation, at a pause longer than max_gap_seconds, or at max_characters.

    Args:
        text: Full punctuated transcription.
        words: Aligned words in order; their texts appear in text in the same order.
        max_gap_seconds: Pause length that always starts a new segment.
        max_characters: Length after which a segment is closed at the next word.
    """
    segments: list[Segment] = []
    current = ""
    current_start = 0.0
    previous_end = 0.0
    cursor = 0

    for word in words:
        if not word.text:
            continue
        found_at = text.find(word.text, cursor, cursor + len(word.text) + SEARCH_SLACK)
        between = text[cursor:found_at] if found_at >= 0 else ""
        if found_at >= 0:
            cursor = found_at + len(word.text)

        if current:
            current += between
            is_pause = word.start_seconds - previous_end > max_gap_seconds
            is_sentence_end = current.rstrip().endswith(SENTENCE_ENDINGS)
            if is_pause or is_sentence_end or len(current) >= max_characters:
                segments.append(Segment(current_start, previous_end, current.strip()))
                current = ""

        if not current:
            current_start = word.start_seconds
        current += word.text
        previous_end = word.end_seconds

    if current:
        current += text[cursor:]
        segments.append(Segment(current_start, previous_end, current.strip()))
    return segments
