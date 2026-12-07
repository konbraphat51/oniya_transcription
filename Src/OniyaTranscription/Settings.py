"""Loads application settings from environment variables (and `.env`)."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

DEFAULT_CHANNEL_URL = "https://www.youtube.com/@tensaioniya"
CAPTION_POLICIES = ("any", "manual", "none")
ASR_ENGINES = ("qwen3-asr", "faster-whisper")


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
        channel_urls: URLs of the YouTube channels whose past live streams are transcribed.
        data_directory: Root directory for audio, transcripts and progress state.
        glossary_directory: Directory holding Context.txt, Terms.txt and Corrections.tsv.
        caption_policy: Which YouTube captions to reuse: "none" (always run ASR), "manual", or "any" (manual, then auto).
        transcription_language: Spoken language code (e.g. "ja").
        asr_engine: Speech recognizer used when no caption is reused ("qwen3-asr" or "faster-whisper").
        qwen_model: Qwen3-ASR model repo ID.
        qwen_aligner: Qwen3 forced aligner repo ID used for timestamps.
        qwen_batch_size: Number of audio chunks Qwen3-ASR decodes at once.
        prompt_include_title: Whether the stream title is added to the recognition prompt.
        prompt_chat_terms: Maximum number of terms from the stream's chat replay added to the recognition prompt; 0 disables.
        whisper_model: faster-whisper model name or repo ID.
        whisper_compute_type: CTranslate2 compute type (e.g. "float16", "int8").
        whisper_batch_size: Batch size of faster-whisper batched inference; 1 disables batching.
        whisper_beam_size: Beam size of faster-whisper decoding.
        device: Inference device ("cuda" or "cpu").
        output_formats: Transcript file formats to write ("json", "txt", "srt").
        keep_audio: Whether to keep downloaded audio after transcription.
        cookies_file: Netscape cookies file for members-only streams, if any.
        cookies_from_browser: Browser name to read cookies from, if any.
        download_sleep_seconds: Seconds to wait before each download to avoid rate limiting.
        js_runtime: JavaScript runtime yt-dlp uses for YouTube ("node", "deno", "bun" or "quickjs").
        ui_language: Language of console messages ("en" or "ja").
    """

    channel_urls: tuple[str, ...]
    data_directory: Path
    glossary_directory: Path
    caption_policy: str
    transcription_language: str
    asr_engine: str
    qwen_model: str
    qwen_aligner: str
    qwen_batch_size: int
    prompt_include_title: bool
    prompt_chat_terms: int
    whisper_model: str
    whisper_compute_type: str
    whisper_batch_size: int
    whisper_beam_size: int
    device: str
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
    def chat_directory(self) -> Path:
        """Directory caching the chat replay messages of each stream."""
        return self.data_directory / "Chats"

    @property
    def term_candidates_path(self) -> Path:
        """TSV file listing glossary candidates mined from chat replays."""
        return self.data_directory / "TermCandidates.tsv"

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
        channel_urls=_read_list("CHANNEL_URLS", DEFAULT_CHANNEL_URL),
        data_directory=Path(_read_text("DATA_DIR", "Data")),
        glossary_directory=Path(_read_text("GLOSSARY_DIR", "Glossary")),
        caption_policy=_read_choice("CAPTION_POLICY", "none", CAPTION_POLICIES),
        transcription_language=_read_text("TRANSCRIPTION_LANGUAGE", "ja"),
        asr_engine=_read_choice("ASR_ENGINE", "qwen3-asr", ASR_ENGINES),
        qwen_model=_read_text("QWEN_MODEL", "Qwen/Qwen3-ASR-1.7B"),
        qwen_aligner=_read_text("QWEN_ALIGNER", "Qwen/Qwen3-ForcedAligner-0.6B"),
        qwen_batch_size=_read_int("QWEN_BATCH_SIZE", 4),
        prompt_include_title=_read_bool("PROMPT_INCLUDE_TITLE", True),
        prompt_chat_terms=_read_int("PROMPT_CHAT_TERMS", 40),
        whisper_model=_read_text("WHISPER_MODEL", "large-v3"),
        whisper_compute_type=_read_text("WHISPER_COMPUTE_TYPE", "float16"),
        whisper_batch_size=_read_int("WHISPER_BATCH_SIZE", 16),
        whisper_beam_size=_read_int("WHISPER_BEAM_SIZE", 5),
        device=_read_text("DEVICE", "cuda"),
        output_formats=tuple(part.lower() for part in _read_list("OUTPUT_FORMATS", "json,txt,srt")),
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


def _read_list(name: str, default: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in _read_text(name, default).split(",") if part.strip())


def _read_choice(name: str, default: str, choices: tuple[str, ...]) -> str:
    value = _read_text(name, default).lower()
    if value not in choices:
        raise SettingsError(name, value)
    return value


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
