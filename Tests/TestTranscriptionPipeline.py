"""Tests of the pipeline orchestration with fake components."""

from collections.abc import Sequence
from pathlib import Path

from OniyaTranscription.CaptionSource import CaptionLookup
from OniyaTranscription.Glossary import Glossary, parse_corrections
from OniyaTranscription.Models import AudioFile, Segment, Stream, TranscriptSource
from OniyaTranscription.ProgressStore import ProgressStatus, ProgressStore
from OniyaTranscription.PromptBuilder import PromptBuilder
from OniyaTranscription.Transcriber import ProgressCallback
from OniyaTranscription.TranscriptionPipeline import TranscriptionPipeline
from OniyaTranscription.TranscriptMaintenance import recorrect_transcripts, search_transcripts
from OniyaTranscription.TranscriptWriter import create_writers, load_transcript

CAPTIONED = Stream("cap", "captioned", "https://www.youtube.com/watch?v=cap", upload_date="20260101")
UNCAPTIONED = Stream("asr", "uncaptioned", "https://www.youtube.com/watch?v=asr", upload_date="20260102")
BROKEN = Stream("bad", "broken", "https://www.youtube.com/watch?v=bad")


class CaptionSourceFake:
    def look_up(self, stream: Stream) -> CaptionLookup:
        if stream.video_id == "cap":
            return CaptionLookup(stream, TranscriptSource.YOUTUBE_AUTO, "ja-orig", (Segment(0.0, 1.0, "おりやです"),))
        if stream.video_id == "bad":
            raise RuntimeError("members only")
        return CaptionLookup(stream)


class AudioDownloaderFake:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.downloaded: list[str] = []

    def download(self, stream: Stream) -> AudioFile:
        path = self.directory / f"{stream.video_id}.webm"
        path.write_bytes(b"audio")
        self.downloaded.append(stream.video_id)
        return AudioFile(path, stream)


class TranscriberFake:
    model_name = "fake-asr"

    def __init__(self) -> None:
        self.prompts: list[str] = []

    def transcribe(self, audio_path: Path, prompt: str, on_progress: ProgressCallback | None = None) -> list[Segment]:
        self.prompts.append(prompt)
        if on_progress is not None:
            on_progress(10.0, 10.0)
        return [Segment(2.0, 3.0, "草")]


class ObserverFake:
    def __init__(self) -> None:
        self.events: list[str] = []

    def on_stream_started(self, index: int, total: int, stream: Stream) -> None:
        self.events.append(f"start:{stream.video_id}")

    def on_transcription_progress(self, processed_seconds: float, total_seconds: float) -> None:
        self.events.append("progress")

    def on_stream_finished(self, stream: Stream, source: TranscriptSource, paths: Sequence[Path]) -> None:
        self.events.append(f"done:{stream.video_id}:{source}")

    def on_stream_failed(self, stream: Stream, error: Exception) -> None:
        self.events.append(f"failed:{stream.video_id}")


def _create_pipeline(tmp_path: Path, downloader: AudioDownloaderFake, observer: ObserverFake, store: ProgressStore, transcriber: TranscriberFake | None = None) -> TranscriptionPipeline:
    glossary = Glossary(corrections=tuple(parse_corrections(["おりや\tおにや"])))
    return TranscriptionPipeline(
        caption_source=CaptionSourceFake(),
        audio_downloader=downloader,
        transcriber=transcriber or TranscriberFake(),
        prompt_builder=PromptBuilder(glossary, chat_source=None, include_title=True, chat_term_count=0),
        glossary=glossary,
        writers=create_writers(["txt"]),
        progress_store=store,
        transcript_directory=tmp_path / "Transcripts",
        language="ja",
        keep_audio=False,
        observer=observer,
    )


def test_pipeline_reuses_captions_recognizes_the_rest_and_survives_failures(tmp_path: Path) -> None:
    downloader = AudioDownloaderFake(tmp_path)
    observer = ObserverFake()
    store = ProgressStore(tmp_path / "Progress.json")
    transcriber = TranscriberFake()
    pipeline = _create_pipeline(tmp_path, downloader, observer, store, transcriber)

    summary = pipeline.run([CAPTIONED, BROKEN, UNCAPTIONED])

    assert (summary.succeeded, summary.failed) == (2, 1)
    assert downloader.downloaded == ["asr"]
    assert not (tmp_path / "asr.webm").exists()
    assert observer.events == ["start:cap", "done:cap:youtube_auto", "start:bad", "failed:bad", "start:asr", "progress", "done:asr:asr"]
    assert store.get_status("bad") == ProgressStatus.FAILED

    captioned = load_transcript(tmp_path / "Transcripts" / "20260101_cap.json")
    assert captioned.segments == [Segment(0.0, 1.0, "おにやです", "おりやです")]
    assert captioned.model_name == "youtube:ja-orig"
    assert (tmp_path / "Transcripts" / "20260102_asr.txt").exists()
    assert transcriber.prompts == ["配信タイトル: uncaptioned"]


def test_select_targets_skips_done_and_optionally_failed(tmp_path: Path) -> None:
    store = ProgressStore(tmp_path / "Progress.json")
    store.mark_done("cap", "x")
    store.mark_failed("bad", "x")
    pipeline = _create_pipeline(tmp_path, AudioDownloaderFake(tmp_path), ObserverFake(), store)

    assert pipeline.select_targets([CAPTIONED, BROKEN, UNCAPTIONED], retry_failed=False) == [UNCAPTIONED]
    assert pipeline.select_targets([CAPTIONED, BROKEN, UNCAPTIONED], retry_failed=True) == [BROKEN, UNCAPTIONED]


def test_recorrect_and_search_use_updated_glossary(tmp_path: Path) -> None:
    pipeline = _create_pipeline(tmp_path, AudioDownloaderFake(tmp_path), ObserverFake(), ProgressStore(tmp_path / "Progress.json"))
    pipeline.run([CAPTIONED])
    directory = tmp_path / "Transcripts"

    count = recorrect_transcripts(directory, Glossary(corrections=tuple(parse_corrections(["おりや\t天才おにや"]))), create_writers(["txt"]))

    assert count == 1
    hits = list(search_transcripts(directory, "天才"))
    assert [hit.segment.text for hit in hits] == ["天才おにやです"]
    assert hits[0].timed_url == "https://www.youtube.com/watch?v=cap&t=0s"
    assert [hit.segment.raw_text for hit in search_transcripts(directory, "おりや", search_raw=True)] == ["おりやです"]
