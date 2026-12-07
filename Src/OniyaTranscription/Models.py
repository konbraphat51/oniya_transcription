"""Plain data objects shared across the listing, downloading, transcription and writing stages."""

from dataclasses import dataclass, field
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
        text: Recognized text.
    """

    start_seconds: float
    end_seconds: float
    text: str


@dataclass(frozen=True)
class AudioFile:
    """A downloaded audio file together with the stream metadata refreshed at download time.

    Attributes:
        path: Local path of the audio file.
        stream: Stream metadata, enriched with fields only available from the full video page.
    """

    path: Path
    stream: Stream


@dataclass(frozen=True)
class Transcript:
    """The full transcription result of one stream.

    Attributes:
        stream: The transcribed stream.
        language: Language code used for recognition.
        model_name: Name of the speech recognition model.
        created_at: ISO 8601 timestamp of when the transcript was created.
        segments: Recognized segments in chronological order.
    """

    stream: Stream
    language: str
    model_name: str
    created_at: str
    segments: list[Segment] = field(default_factory=list)
