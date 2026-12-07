"""Orchestrates per-stream processing: reuse YouTube captions or recognize audio, correct terms, write, record progress."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol

from OniyaTranscription.AudioDownloader import AudioDownloader
from OniyaTranscription.CaptionSource import CaptionSource
from OniyaTranscription.Glossary import Glossary
from OniyaTranscription.Models import Segment, Stream, Transcript, TranscriptSource
from OniyaTranscription.ProgressStore import ProgressStatus, ProgressStore
from OniyaTranscription.PromptBuilder import PromptBuilder
from OniyaTranscription.Transcriber import Transcriber
from OniyaTranscription.TranscriptWriter import TranscriptWriter, build_file_stem


class PipelineObserver(Protocol):
    """Receiver of pipeline events, e.g. for console output."""

    def on_stream_started(self, index: int, total: int, stream: Stream) -> None:
        """Called before a stream is processed (index is 1-based)."""
        ...

    def on_transcription_progress(self, processed_seconds: float, total_seconds: float) -> None:
        """Called while speech recognition advances."""
        ...

    def on_stream_finished(self, stream: Stream, source: TranscriptSource, paths: Sequence[Path]) -> None:
        """Called after a stream's transcript files are written."""
        ...

    def on_stream_failed(self, stream: Stream, error: Exception) -> None:
        """Called when processing a stream raised an error."""
        ...


@dataclass(frozen=True)
class PipelineSummary:
    """Counts of one pipeline run.

    Attributes:
        succeeded: Streams transcribed.
        failed: Streams that raised an error.
    """

    succeeded: int
    failed: int


class TranscriptionPipeline:
    """Transcribes streams one by one, skipping ones already done, and continuing past failures."""

    def __init__(
        self,
        caption_source: CaptionSource,
        audio_downloader: AudioDownloader,
        transcriber: Transcriber,
        prompt_builder: PromptBuilder,
        glossary: Glossary,
        writers: Sequence[TranscriptWriter],
        progress_store: ProgressStore,
        transcript_directory: Path,
        language: str,
        keep_audio: bool,
        observer: PipelineObserver,
    ) -> None:
        """Creates a TranscriptionPipeline.

        Args:
            caption_source: Provider of existing YouTube captions.
            audio_downloader: Fetcher of audio when no caption is reused.
            transcriber: Speech recognizer used when no caption is reused.
            prompt_builder: Builder of the per-stream recognition prompt.
            glossary: Corrections applied to every transcript.
            writers: Writers of each output format.
            progress_store: Store of done/failed state.
            transcript_directory: Directory to write transcripts into.
            language: Language code recorded in transcripts.
            keep_audio: Whether to keep audio files after recognition.
            observer: Receiver of progress events.
        """
        self._caption_source = caption_source
        self._audio_downloader = audio_downloader
        self._transcriber = transcriber
        self._prompt_builder = prompt_builder
        self._glossary = glossary
        self._writers = list(writers)
        self._progress_store = progress_store
        self._transcript_directory = transcript_directory
        self._language = language
        self._keep_audio = keep_audio
        self._observer = observer

    def select_targets(self, streams: Sequence[Stream], retry_failed: bool) -> list[Stream]:
        """Returns the streams that still need processing.

        Args:
            streams: Candidate streams.
            retry_failed: Whether streams that failed before are included.
        """
        allowed: set[ProgressStatus | None] = {None, ProgressStatus.FAILED} if retry_failed else {None}
        return [stream for stream in streams if self._progress_store.get_status(stream.video_id) in allowed]

    def run(self, streams: Sequence[Stream]) -> PipelineSummary:
        """Processes every stream in order and returns the counts.

        Args:
            streams: Streams to process (usually from select_targets).
        """
        succeeded = 0
        failed = 0
        for index, stream in enumerate(streams, start=1):
            self._observer.on_stream_started(index, len(streams), stream)
            try:
                transcript = self._create_transcript(stream)
                paths = self._write(transcript)
            # One broken stream (deleted, members-only, network error...) must not stop the whole archive run.
            except Exception as error:
                self._progress_store.mark_failed(stream.video_id, f"{type(error).__name__}: {error}")
                self._observer.on_stream_failed(stream, error)
                failed += 1
                continue
            self._progress_store.mark_done(stream.video_id, f"{transcript.source}:{transcript.model_name}")
            self._observer.on_stream_finished(transcript.stream, transcript.source, paths)
            succeeded += 1
        return PipelineSummary(succeeded, failed)

    def _create_transcript(self, stream: Stream) -> Transcript:
        lookup = self._caption_source.look_up(stream)
        if lookup.source is not None:
            return self._build_transcript(lookup.stream, lookup.source, f"youtube:{lookup.track_name}", lookup.segments)

        prompt = self._prompt_builder.build(lookup.stream)
        audio = self._audio_downloader.download(lookup.stream)
        try:
            segments = self._transcriber.transcribe(audio.path, prompt, self._observer.on_transcription_progress)
        finally:
            if not self._keep_audio:
                audio.path.unlink(missing_ok=True)
        return self._build_transcript(lookup.stream, TranscriptSource.ASR, self._transcriber.model_name, segments)

    def _build_transcript(self, stream: Stream, source: TranscriptSource, model_name: str, segments: Sequence[Segment]) -> Transcript:
        return Transcript(
            stream=stream,
            source=source,
            model_name=model_name,
            language=self._language,
            created_at=datetime.now().astimezone().isoformat(timespec="seconds"),
            segments=self._glossary.correct_segments(segments),
        )

    def _write(self, transcript: Transcript) -> list[Path]:
        stem = build_file_stem(transcript.stream)
        paths: list[Path] = []
        for writer in self._writers:
            path = self._transcript_directory / f"{stem}.{writer.extension}"
            writer.write(transcript, path)
            paths.append(path)
        return paths
