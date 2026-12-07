"""Transcriber backed by Qwen3-ASR with Qwen3-ForcedAligner timestamps, biased by the channel glossary."""

from pathlib import Path
from typing import Any

from OniyaTranscription.AudioDecoder import SAMPLE_RATE, decode_audio
from OniyaTranscription.Models import Segment
from OniyaTranscription.SegmentBuilder import TimedWord, build_segments
from OniyaTranscription.Transcriber import ProgressCallback

# The forced aligner accepts at most 180 s per input; the margin absorbs boundary search in chunk splitting.
CHUNK_SECONDS = 170.0
# Fast speech can exceed 1,000 tokens per chunk, so the limit is generous to avoid truncation.
MAX_NEW_TOKENS = 2048
LANGUAGE_NAMES = {"ja": "Japanese", "en": "English", "zh": "Chinese", "ko": "Korean"}


class TranscriberQwen3Asr:
    """Transcriber using the `qwen-asr` package (transformers backend)."""

    def __init__(self, model_id: str, aligner_id: str, device: str, language: str, context: str, batch_size: int) -> None:
        """Creates a TranscriberQwen3Asr; the model is loaded on first use.

        Args:
            model_id: Qwen3-ASR repo ID (e.g. "Qwen/Qwen3-ASR-1.7B").
            aligner_id: Forced aligner repo ID (e.g. "Qwen/Qwen3-ForcedAligner-0.6B").
            device: "cuda" or "cpu".
            language: Language code such as "ja".
            context: Text describing the channel and its vocabulary, given to the model as context.
            batch_size: Number of chunks decoded at once.
        """
        self._model_id = model_id
        self._aligner_id = aligner_id
        self._device = device
        self._language = LANGUAGE_NAMES.get(language, language)
        self._context = context
        self._batch_size = batch_size
        self._model: Any = None

    @property
    def model_name(self) -> str:
        """Identifier of the recognition model."""
        return f"qwen3-asr:{self._model_id}"

    def transcribe(self, audio_path: Path, on_progress: ProgressCallback | None = None) -> list[Segment]:
        """Recognizes the speech in audio_path in chunks, reporting progress after each batch."""
        from qwen_asr.inference.utils import split_audio_into_chunks

        model = self._load_model()
        waveform = decode_audio(audio_path)
        total_seconds = len(waveform) / SAMPLE_RATE
        chunks: list[tuple[Any, float]] = split_audio_into_chunks(waveform, SAMPLE_RATE, max_chunk_sec=CHUNK_SECONDS)

        segments: list[Segment] = []
        for batch_start in range(0, len(chunks), self._batch_size):
            batch = chunks[batch_start : batch_start + self._batch_size]
            results = model.transcribe(
                audio=[(chunk, SAMPLE_RATE) for chunk, _ in batch],
                context=self._context,
                language=self._language,
                return_time_stamps=True,
            )
            for (chunk, offset_seconds), result in zip(batch, results, strict=True):
                segments.extend(self._convert_result(result, offset_seconds))
                if on_progress is not None:
                    on_progress(min(offset_seconds + len(chunk) / SAMPLE_RATE, total_seconds), total_seconds)
        return segments

    def _convert_result(self, result: Any, offset_seconds: float) -> list[Segment]:
        text = str(result.text or "")
        if not text.strip():
            return []
        items = result.time_stamps.items if result.time_stamps is not None else []
        words = [TimedWord(str(item.text), offset_seconds + float(item.start_time), offset_seconds + float(item.end_time)) for item in items]
        if not words:
            return [Segment(offset_seconds, offset_seconds, text.strip())]
        return build_segments(text, words)

    def _load_model(self) -> Any:
        if self._model is None:
            import torch
            import transformers
            from qwen_asr import Qwen3ASRModel

            # Silences the per-batch "Setting pad_token_id" notice that floods the console.
            transformers.logging.set_verbosity_error()  # type: ignore[no-untyped-call]
            device_map = "cuda:0" if self._device == "cuda" else self._device
            dtype = torch.bfloat16 if self._device == "cuda" else torch.float32
            self._model = Qwen3ASRModel.from_pretrained(
                self._model_id,
                dtype=dtype,
                device_map=device_map,
                max_inference_batch_size=self._batch_size,
                max_new_tokens=MAX_NEW_TOKENS,
                forced_aligner=self._aligner_id,
                forced_aligner_kwargs={"dtype": dtype, "device_map": device_map},
            )
        return self._model
