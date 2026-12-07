"""Downloads the audio track of a stream for speech recognition."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any, Protocol

from yt_dlp import YoutubeDL

from OniyaTranscription.Models import AudioFile, Stream


class AudioDownloader(Protocol):
    """Fetcher of a stream's audio."""

    def download(self, stream: Stream) -> AudioFile:
        """Downloads the audio of stream and returns where it was saved."""
        ...


class AudioDownloaderYtDlp:
    """AudioDownloader that saves the best audio-only format with yt-dlp, without re-encoding."""

    def __init__(self, audio_directory: Path, base_options: Mapping[str, Any], sleep_seconds: float) -> None:
        """Creates an AudioDownloaderYtDlp.

        Args:
            audio_directory: Directory to save audio files into.
            base_options: yt-dlp options shared by every request.
            sleep_seconds: Seconds to wait before each download.
        """
        self._audio_directory = audio_directory
        self._base_options = dict(base_options)
        self._sleep_seconds = sleep_seconds

    def download(self, stream: Stream) -> AudioFile:
        """Downloads the audio of stream into the audio directory (resuming partial downloads)."""
        self._audio_directory.mkdir(parents=True, exist_ok=True)
        options = {
            **self._base_options,
            "format": "bestaudio/best",
            "outtmpl": str(self._audio_directory / "%(id)s.%(ext)s"),
            "noplaylist": True,
            "continuedl": True,
            "sleep_interval": self._sleep_seconds,
        }
        with YoutubeDL(options) as downloader:
            info: dict[str, Any] = downloader.extract_info(stream.url, download=True)
        return AudioFile(path=Path(info["requested_downloads"][0]["filepath"]), stream=stream)
