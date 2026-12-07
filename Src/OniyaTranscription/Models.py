"""Plain data objects shared across the listing, caption, recognition and writing stages."""

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path


@dataclass(frozen=True)
class Stream:
    """A past live stream (archive) on YouTube.

    Attributes:
        video_id: YouTube video ID.
        title: Video title.
        url: Watch URL of the video.
        duration_seconds: Length of the archive, if known.
        upload_date: Date in YYYYMMDD format, if known.
    """

    video_id: str
    title: str
    url: str
    duration_seconds: float | None = None
    upload_date: str | None = None


@dataclass(frozen=True)
class Segment:
    """One time-aligned piece of transcribed speech.

    Attributes:
        start_seconds: Start time from the beginning of the stream.
        end_seconds: End time from the beginning of the stream.
        text: Text after glossary corrections.
        raw_text: Text exactly as recognized, kept so corrections can be re-applied later.
    """

    start_seconds: float
    end_seconds: float
    text: str
    raw_text: str = ""

    def __post_init__(self) -> None:
        if not self.raw_text:
            object.__setattr__(self, "raw_text", self.text)


class TranscriptSource(StrEnum):
    """Where the transcript text came from."""

    YOUTUBE_MANUAL = "youtube_manual"
    YOUTUBE_AUTO = "youtube_auto"
    ASR = "asr"


@dataclass(frozen=True)
class AudioFile:
    """A downloaded audio file.

    Attributes:
        path: Local path of the audio file.
        stream: The stream the audio belongs to.
    """

    path: Path
    stream: Stream


@dataclass(frozen=True)
class Transcript:
    """The full transcription result of one stream.

    Attributes:
        stream: The transcribed stream.
        source: Where the text came from.
        model_name: Name of the recognizer (YouTube caption track name or ASR model).
        language: Language code of the transcript.
        created_at: ISO 8601 timestamp of when the transcript was created.
        segments: Segments in chronological order.
    """

    stream: Stream
    source: TranscriptSource
    model_name: str
    language: str
    created_at: str
    segments: list[Segment] = field(default_factory=list)
