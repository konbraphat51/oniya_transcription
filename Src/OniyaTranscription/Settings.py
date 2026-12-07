"""Loads application settings from environment variables (and `.env`)."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

DEFAULT_CHANNEL_URL = "https://www.youtube.com/@tensaioniya"


class SettingsError(Exception):
    """Raised when an environment variable holds an invalid value.

    Attributes:
        variable_name: Name of the offending environment variable.
    """

    def __init__(self, variable_name: str, value: str) -> None:
        super().__init__(f"{variable_name}={value!r} is invalid")
        self.variable_name = variable_name


@dataclass(frozen=True)
class Settings:
    """Every configurable value of the application.

    Attributes:
        channel_url: URL of the YouTube channel whose past live streams are transcribed.
        data_directory: Root directory for audio, transcripts and progress state.
        whisper_model: faster-whisper model name or Hugging Face repo ID.
        whisper_device: Inference device ("cuda" or "cpu").
        whisper_compute_type: CTranslate2 compute type (e.g. "float16", "int8").
        whisper_batch_size: Batch size of batched inference; 1 disables batching.
        whisper_beam_size: Beam size of decoding.
        whisper_initial_prompt: Prompt that biases vocabulary (e.g. proper nouns), if any.
        transcription_language: Spoken language code passed to Whisper.
        output_formats: Transcript file formats to write ("json", "txt", "srt").
        keep_audio: Whether to keep downloaded audio after transcription.
        cookies_file: Netscape cookies file for members-only streams, if any.
        cookies_from_browser: Browser name to read cookies from, if any.
        download_sleep_seconds: Seconds to wait before each download to avoid rate limiting.
        js_runtime: JavaScript runtime yt-dlp uses for YouTube ("node", "deno", "bun" or "quickjs").
        ui_language: Language of console messages ("en" or "ja").
    """

    channel_url: str
    data_directory: Path
    whisper_model: str
    whisper_device: str
    whisper_compute_type: str
    whisper_batch_size: int
    whisper_beam_size: int
    whisper_initial_prompt: str | None
    transcription_language: str
    output_formats: tuple[str, ...]
    keep_audio: bool
    cookies_file: Path | None
    cookies_from_browser: str | None
    download_sleep_seconds: float
    js_runtime: str
    ui_language: str

    @property
    def audio_directory(self) -> Path:
        """Directory that temporarily holds downloaded audio."""
        return self.data_directory / "Audio"

    @property
    def transcript_directory(self) -> Path:
        """Directory that holds the transcript files."""
        return self.data_directory / "Transcripts"

    @property
    def catalog_path(self) -> Path:
        """JSON file caching the list of past live streams."""
        return self.data_directory / "Streams.json"

    @property
    def progress_path(self) -> Path:
        """JSON file recording which streams are done or failed."""
        return self.data_directory / "Progress.json"


def load_settings() -> Settings:
    """Builds Settings from environment variables, reading `.env` in the current directory first."""
    load_dotenv()

    cookies_file = _read_optional("COOKIES_FILE")

    return Settings(
        channel_url=_read_text("CHANNEL_URL", DEFAULT_CHANNEL_URL),
        data_directory=Path(_read_text("DATA_DIR", "Data")),
        whisper_model=_read_text("WHISPER_MODEL", "large-v3"),
        whisper_device=_read_text("WHISPER_DEVICE", "cuda"),
        whisper_compute_type=_read_text("WHISPER_COMPUTE_TYPE", "float16"),
        whisper_batch_size=_read_int("WHISPER_BATCH_SIZE", 16),
        whisper_beam_size=_read_int("WHISPER_BEAM_SIZE", 5),
        whisper_initial_prompt=_read_optional("WHISPER_INITIAL_PROMPT"),
        transcription_language=_read_text("TRANSCRIPTION_LANGUAGE", "ja"),
        output_formats=tuple(part.strip().lower() for part in _read_text("OUTPUT_FORMATS", "json,txt,srt").split(",") if part.strip()),
        keep_audio=_read_bool("KEEP_AUDIO", False),
        cookies_file=Path(cookies_file) if cookies_file else None,
        cookies_from_browser=_read_optional("COOKIES_FROM_BROWSER"),
        download_sleep_seconds=_read_float("DOWNLOAD_SLEEP_SECONDS", 5.0),
        js_runtime=_read_text("YTDLP_JS_RUNTIME", "node"),
        ui_language=_read_text("UI_LANGUAGE", "en"),
    )


def _read_optional(name: str) -> str | None:
    value = os.environ.get(name, "").strip()
    return value or None


def _read_text(name: str, default: str) -> str:
    return _read_optional(name) or default


def _read_int(name: str, default: int) -> int:
    raw = _read_optional(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError as error:
        raise SettingsError(name, raw) from error


def _read_float(name: str, default: float) -> float:
    raw = _read_optional(name)
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError as error:
        raise SettingsError(name, raw) from error


def _read_bool(name: str, default: bool) -> bool:
    raw = _read_optional(name)
    if raw is None:
        return default
    lowered = raw.lower()
    if lowered in ("1", "true", "yes", "on"):
        return True
    if lowered in ("0", "false", "no", "off"):
        return False
    raise SettingsError(name, raw)
