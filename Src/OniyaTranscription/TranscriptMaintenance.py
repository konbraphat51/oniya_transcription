"""Operations over already-written transcripts: re-applying glossary corrections and searching text."""

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from OniyaTranscription.Glossary import Glossary
from OniyaTranscription.Models import Segment, Stream
from OniyaTranscription.TranscriptWriter import TranscriptWriter, load_transcript


@dataclass(frozen=True)
class SearchHit:
    """One segment matching a search.

    Attributes:
        stream: Stream containing the segment.
        segment: The matching segment.
    """

    stream: Stream
    segment: Segment

    @property
    def timed_url(self) -> str:
        """Watch URL that starts playback at the segment."""
        return f"https://www.youtube.com/watch?v={self.stream.video_id}&t={int(self.segment.start_seconds)}s"


def recorrect_transcripts(transcript_directory: Path, glossary: Glossary, writers: Sequence[TranscriptWriter]) -> int:
    """Re-derives every transcript's text from raw_text with the current glossary and rewrites all formats.

    Args:
        transcript_directory: Directory of JSON transcripts.
        glossary: Glossary holding the current corrections.
        writers: Writers of each output format.

    Returns:
        Number of transcripts rewritten.
    """
    count = 0
    for json_path in sorted(transcript_directory.glob("*.json")):
        transcript = load_transcript(json_path)
        corrected = replace(transcript, segments=glossary.correct_segments(transcript.segments))
        for writer in writers:
            writer.write(corrected, json_path.with_suffix(f".{writer.extension}"))
        count += 1
    return count


def search_transcripts(transcript_directory: Path, pattern: str, search_raw: bool = False) -> Iterator[SearchHit]:
    """Yields segments whose text matches the regular expression pattern, oldest transcript first.

    Args:
        transcript_directory: Directory of JSON transcripts.
        pattern: Regular expression to search for.
        search_raw: Search the uncorrected raw_text instead of the corrected text.
    """
    compiled = re.compile(pattern)
    for json_path in sorted(transcript_directory.glob("*.json")):
        transcript = load_transcript(json_path)
        for segment in transcript.segments:
            if compiled.search(segment.raw_text if search_raw else segment.text):
                yield SearchHit(transcript.stream, segment)
