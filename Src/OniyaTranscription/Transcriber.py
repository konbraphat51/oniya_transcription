"""Common interface of speech recognizers that turn an audio file into time-aligned segments."""

from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from OniyaTranscription.Models import Segment

ProgressCallback = Callable[[float, float], None]
"""Receives (processed_seconds, total_seconds) while a transcription is running."""


class Transcriber(Protocol):
    """Speech recognizer."""

    @property
    def model_name(self) -> str:
        """Identifier of the recognition model, recorded in each transcript."""
        ...

    def transcribe(self, audio_path: Path, prompt: str, on_progress: ProgressCallback | None = None) -> list[Segment]:
        """Recognizes the speech in audio_path.

        Args:
            audio_path: Audio file in any format FFmpeg can decode.
            prompt: Text describing the stream and its vocabulary, biasing recognition toward it.
            on_progress: Optional callback receiving progress in seconds of audio.
        """
        ...
