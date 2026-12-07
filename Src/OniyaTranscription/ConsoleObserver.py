"""PipelineObserver that prints localized progress to the console with a progress bar."""

from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn

from tqdm import tqdm

from OniyaTranscription.Localization import Localizer
from OniyaTranscription.Models import Stream, TranscriptSource
from OniyaTranscription.TranscriptWriter import format_date


class ConsoleObserver:
    """Prints one line per stream and a tqdm bar while speech recognition runs."""

    def __init__(self, localizer: Localizer) -> None:
        """Creates a ConsoleObserver.

        Args:
            localizer: Source of console messages.
        """
        self._localizer = localizer
        self._bar: tqdm[NoReturn] | None = None

    def on_stream_started(self, index: int, total: int, stream: Stream) -> None:
        """Prints which stream is being processed."""
        self._close_bar()
        tqdm.write(self._localizer.translate("run.stream_started", index=index, total=total, date=format_date(stream.upload_date), title=stream.title, video_id=stream.video_id))

    def on_transcription_progress(self, processed_seconds: float, total_seconds: float) -> None:
        """Advances the recognition progress bar, in seconds of audio."""
        if self._bar is None:
            self._bar = tqdm(total=round(total_seconds), unit="s", desc=self._localizer.translate("run.progress"), leave=False)
        self._bar.update(round(processed_seconds) - self._bar.n)

    def on_stream_finished(self, stream: Stream, source: TranscriptSource, paths: Sequence[Path]) -> None:
        """Prints where the transcript was saved."""
        self._close_bar()
        tqdm.write(self._localizer.translate("run.stream_done", source=source.value, paths=", ".join(path.name for path in paths)))

    def on_stream_failed(self, stream: Stream, error: Exception) -> None:
        """Prints the error of a failed stream."""
        self._close_bar()
        tqdm.write(self._localizer.translate("run.stream_failed", error=f"{type(error).__name__}: {error}"))

    def _close_bar(self) -> None:
        if self._bar is not None:
            self._bar.close()
            self._bar = None
