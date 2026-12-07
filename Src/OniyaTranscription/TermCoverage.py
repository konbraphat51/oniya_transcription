"""Finds terms viewers often wrote in chat but the transcript lacks, which are likely misrecognized."""

import bisect
from collections.abc import Sequence
from dataclasses import dataclass

from OniyaTranscription.ChatReplay import ChatMessage
from OniyaTranscription.ChatTermExtractor import extract_chat_terms
from OniyaTranscription.Models import Segment
from OniyaTranscription.TextNormalizer import normalize_text

# Viewers mostly post 0-15 s after hearing a word, so the spoken form is looked for in that window.
REACTION_SECONDS = 15.0
# Examples come from bursts at least this far apart, so one burst of messages yields one example.
EXAMPLE_SPACING_SECONDS = 60.0


@dataclass(frozen=True)
class TermGap:
    """A chat term that is rare in the transcript.

    Attributes:
        term: Term as viewers wrote it.
        chat_message_count: Number of chat messages containing the term.
        transcript_count: Occurrences of the term in the transcript.
        examples: Transcript excerpts (merged segments) spoken just before chat messages containing the term.
    """

    term: str
    chat_message_count: int
    transcript_count: int
    examples: tuple[Segment, ...]


def find_term_gaps(segments: Sequence[Segment], messages: Sequence[ChatMessage], min_messages: int, max_ratio: float, example_count: int) -> list[TermGap]:
    """Returns chat terms whose transcript occurrences are at most max_ratio of their chat message count.

    Args:
        segments: Transcript segments in time order.
        messages: Chat messages of the same stream.
        min_messages: Minimum number of chat messages a term must appear in.
        max_ratio: Largest transcript-to-chat count ratio still reported.
        example_count: Maximum number of examples per term.
    """
    transcript_text = normalize_text("\n".join(segment.text for segment in segments)).casefold()
    gaps: list[TermGap] = []
    for term_count in extract_chat_terms(messages, min_messages, max_terms=10**6):
        key = term_count.term.casefold()
        transcript_count = transcript_text.count(key)
        if transcript_count > term_count.message_count * max_ratio:
            continue
        mention_seconds = [message.offset_seconds for message in messages if key in normalize_text(message.text).casefold()]
        gaps.append(TermGap(term_count.term, term_count.message_count, transcript_count, tuple(_find_examples(segments, mention_seconds, example_count))))
    return gaps


def _find_examples(segments: Sequence[Segment], mention_seconds: Sequence[float], example_count: int) -> list[Segment]:
    starts = [segment.start_seconds for segment in segments]
    ordered = sorted(mention_seconds)
    # Viewers echo a word right after it is spoken, so the densest bursts of mentions mark where it was said.
    burst_sizes = {seconds: bisect.bisect_right(ordered, seconds + REACTION_SECONDS) - bisect.bisect_left(ordered, seconds) for seconds in ordered}
    examples: list[Segment] = []
    used_seconds: list[float] = []
    for seconds in sorted(burst_sizes, key=lambda key: (-burst_sizes[key], key)):
        if any(abs(seconds - used) < EXAMPLE_SPACING_SECONDS for used in used_seconds):
            continue
        window = segments[bisect.bisect_left(starts, seconds - REACTION_SECONDS) : bisect.bisect_right(starts, seconds)]
        if not window:
            continue
        examples.append(Segment(window[0].start_seconds, window[-1].end_seconds, "".join(segment.text for segment in window)))
        used_seconds.append(seconds)
        if len(examples) >= example_count:
            break
    return sorted(examples, key=lambda example: example.start_seconds)
