"""Serializes transcripts to JSON (lossless, re-loadable), plain text with timestamps, and SRT."""

import json
from collections.abc import Iterable
from dataclasses import asdict
from pathlib import Path
from typing import Any, Protocol

from OniyaTranscription.Models import Segment, Stream, Transcript, TranscriptSource

UNKNOWN_DATE = "00000000"


class TranscriptWriter(Protocol):
    """Writer of one transcript file format."""

    @property
    def extension(self) -> str:
        """File extension without the dot."""
        ...

    def write(self, transcript: Transcript, path: Path) -> None:
        """Writes transcript to path."""
        ...


class TranscriptWriterJson:
    """Writes every field of a transcript, including raw_text, so it can be re-loaded and re-corrected."""

    extension = "json"

    def write(self, transcript: Transcript, path: Path) -> None:
        """Writes transcript to path as UTF-8 JSON."""
        _write_atomically(path, json.dumps(asdict(transcript), ensure_ascii=False, indent=2))


class TranscriptWriterText:
    """Writes a human-readable text file with a header and one "[HH:MM:SS] text" line per segment."""

    extension = "txt"

    def write(self, transcript: Transcript, path: Path) -> None:
        """Writes transcript to path as UTF-8 text."""
        stream = transcript.stream
        header = [
            f"# {stream.title}",
            f"# {stream.url}",
            f"# date: {format_date(stream.upload_date)} / source: {transcript.source} / model: {transcript.model_name}",
            "",
        ]
        lines = [f"[{format_clock(segment.start_seconds)}] {segment.text}" for segment in transcript.segments]
        _write_atomically(path, "\n".join(header + lines) + "\n")


class TranscriptWriterSrt:
    """Writes a SubRip subtitle file."""

    extension = "srt"

    def write(self, transcript: Transcript, path: Path) -> None:
        """Writes transcript to path as UTF-8 SRT."""
        blocks = [f"{index}\n{format_srt_time(segment.start_seconds)} --> {format_srt_time(max(segment.end_seconds, segment.start_seconds))}\n{segment.text}\n" for index, segment in enumerate(transcript.segments, start=1)]
        _write_atomically(path, "\n".join(blocks))


WRITER_TYPES: dict[str, type[TranscriptWriterJson] | type[TranscriptWriterText] | type[TranscriptWriterSrt]] = {
    "json": TranscriptWriterJson,
    "txt": TranscriptWriterText,
    "srt": TranscriptWriterSrt,
}


def create_writers(formats: Iterable[str]) -> list[TranscriptWriter]:
    """Returns one writer per format name; JSON is always included because re-correction relies on it.

    Args:
        formats: Format names among "json", "txt" and "srt".

    Raises:
        KeyError: If a format name is unknown.
    """
    names = list(dict.fromkeys(["json", *formats]))
    return [WRITER_TYPES[name]() for name in names]


def build_file_stem(stream: Stream) -> str:
    """Returns the file name (without extension) of a stream's transcripts: "YYYYMMDD_videoid".

    Args:
        stream: The transcribed stream.
    """
    return f"{stream.upload_date or UNKNOWN_DATE}_{stream.video_id}"


def load_transcript(path: Path) -> Transcript:
    """Reads a transcript written by TranscriptWriterJson.

    Args:
        path: JSON transcript file.
    """
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return Transcript(
        stream=Stream(**data["stream"]),
        source=TranscriptSource(data["source"]),
        model_name=data["model_name"],
        language=data["language"],
        created_at=data["created_at"],
        segments=[Segment(**segment) for segment in data["segments"]],
    )


def format_clock(seconds: float) -> str:
    """Formats seconds as HH:MM:SS.

    Args:
        seconds: Non-negative time in seconds.
    """
    whole = int(seconds)
    return f"{whole // 3600:02d}:{whole % 3600 // 60:02d}:{whole % 60:02d}"


def format_srt_time(seconds: float) -> str:
    """Formats seconds as the SRT timestamp HH:MM:SS,mmm.

    Args:
        seconds: Non-negative time in seconds.
    """
    milliseconds = round(seconds * 1000)
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    whole_seconds, milliseconds = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d},{milliseconds:03d}"


def format_date(upload_date: str | None) -> str:
    """Formats YYYYMMDD as YYYY-MM-DD, or "unknown".

    Args:
        upload_date: Date in YYYYMMDD format, if known.
    """
    if upload_date is None or len(upload_date) != 8:
        return "unknown"
    return f"{upload_date[:4]}-{upload_date[4:6]}-{upload_date[6:]}"


def _write_atomically(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(content, encoding="utf-8")
    temporary.replace(path)
