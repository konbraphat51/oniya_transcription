"""Mines glossary candidates from the chat replays of many streams, ranking terms used across streams."""

from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from OniyaTranscription.ChatReplay import ChatReplaySource
from OniyaTranscription.ChatTermExtractor import extract_chat_terms
from OniyaTranscription.Models import Stream

# Per stream, a term must appear in this many messages to count; filters one-off typos.
MIN_MESSAGES_PER_STREAM = 2
CANDIDATES_HEADER = "# term\tstreams\tmessages"


@dataclass(frozen=True)
class MinedTerm:
    """A glossary candidate found in chat replays.

    Attributes:
        term: Most frequent spelling of the term.
        stream_count: Number of streams whose chat used the term.
        message_count: Total number of messages containing the term.
    """

    term: str
    stream_count: int
    message_count: int


def mine_terms(
    streams: Sequence[Stream],
    chat_source: ChatReplaySource,
    excluded_terms: Iterable[str],
    min_streams: int,
    on_stream: Callable[[int, int, Stream], None] | None = None,
) -> list[MinedTerm]:
    """Returns terms written in the chat of at least min_streams streams, most widespread first.

    Args:
        streams: Streams whose chat replays are scanned.
        chat_source: Provider of chat replays.
        excluded_terms: Terms to leave out (e.g. ones already in the glossary).
        min_streams: Minimum number of streams a term must appear in.
        on_stream: Optional callback receiving (index, total, stream) before each stream is fetched.
    """
    excluded = list(excluded_terms)
    stream_counts: Counter[str] = Counter()
    message_counts: Counter[str] = Counter()
    spelling_counts: dict[str, Counter[str]] = {}
    for index, stream in enumerate(streams, start=1):
        if on_stream is not None:
            on_stream(index, len(streams), stream)
        for term_count in extract_chat_terms(chat_source.fetch(stream), MIN_MESSAGES_PER_STREAM, max_terms=10**6, excluded_terms=excluded):
            key = term_count.term.casefold()
            stream_counts[key] += 1
            message_counts[key] += term_count.message_count
            spelling_counts.setdefault(key, Counter())[term_count.term] += term_count.message_count

    mined = [MinedTerm(spelling_counts[key].most_common(1)[0][0], count, message_counts[key]) for key, count in stream_counts.items() if count >= min_streams]
    return sorted(mined, key=lambda term: (-term.stream_count, -term.message_count, term.term))


def write_term_candidates(path: Path, terms: Iterable[MinedTerm]) -> None:
    """Writes terms as a TSV file (term, streams, messages) for manual review.

    Args:
        path: Destination file.
        terms: Terms in the order to list them.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [CANDIDATES_HEADER, *(f"{term.term}\t{term.stream_count}\t{term.message_count}" for term in terms)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
