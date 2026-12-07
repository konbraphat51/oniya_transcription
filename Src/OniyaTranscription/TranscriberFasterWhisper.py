"""Transcriber backed by faster-whisper (CTranslate2), biased by the channel glossary through the initial prompt."""

from pathlib import Path
from typing import Any

from OniyaTranscription.CudaLibraries import register_cuda_libraries
from OniyaTranscription.Models import Segment
from OniyaTranscription.Transcriber import ProgressCallback


class TranscriberFasterWhisper:
    """Transcriber using faster-whisper, with batched inference when batch_size > 1."""

    def __init__(self, model_id: str, device: str, compute_type: str, language: str, initial_prompt: str, batch_size: int, beam_size: int) -> None:
        """Creates a TranscriberFasterWhisper; the model is loaded on first use.

        Args:
            model_id: Model size name (e.g. "large-v3") or CTranslate2 model repo ID.
            device: "cuda" or "cpu".
            compute_type: CTranslate2 compute type (e.g. "float16").
            language: Language code such as "ja".
            initial_prompt: Text biasing vocabulary toward the channel's terms.
            batch_size: Batch size; 1 uses sequential decoding.
            beam_size: Beam size of decoding.
        """
        self._model_id = model_id
        self._device = device
        self._compute_type = compute_type
        self._language = language
        self._initial_prompt = initial_prompt or None
        self._batch_size = batch_size
        self._beam_size = beam_size
        self._pipeline: Any = None

    @property
    def model_name(self) -> str:
        """Identifier of the recognition model."""
        return f"faster-whisper:{self._model_id}"

    def transcribe(self, audio_path: Path, on_progress: ProgressCallback | None = None) -> list[Segment]:
        """Recognizes the speech in audio_path, reporting progress as segments are produced."""
        pipeline = self._load_pipeline()
        options: dict[str, Any] = {
            "language": self._language,
            "beam_size": self._beam_size,
            "initial_prompt": self._initial_prompt,
            "vad_filter": True,
            # Feeding previous text back causes repetition loops on long, noisy streams.
            "condition_on_previous_text": False,
        }
        if self._batch_size > 1:
            options["batch_size"] = self._batch_size
        raw_segments, info = pipeline.transcribe(str(audio_path), **options)

        segments: list[Segment] = []
        for raw in raw_segments:
            text = str(raw.text).strip()
            if text:
                segments.append(Segment(float(raw.start), float(raw.end), text))
            if on_progress is not None:
                on_progress(min(float(raw.end), float(info.duration)), float(info.duration))
        return segments

    def _load_pipeline(self) -> Any:
        if self._pipeline is None:
            register_cuda_libraries()
            from faster_whisper import BatchedInferencePipeline, WhisperModel

            model = WhisperModel(self._model_id, device=self._device, compute_type=self._compute_type)
            self._pipeline = BatchedInferencePipeline(model) if self._batch_size > 1 else model
        return self._pipeline
