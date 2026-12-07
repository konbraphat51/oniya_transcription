"""Tests of transcript serialization."""

from pathlib import Path

import pytest

from OniyaTranscription.Models import Segment, Stream, Transcript, TranscriptSource
from OniyaTranscription.TranscriptWriter import TranscriptWriterSrt, TranscriptWriterText, build_file_stem, create_writers, format_srt_time, load_transcript

TRANSCRIPT = Transcript(
    stream=Stream("vid", "タイトル", "https://www.youtube.com/watch?v=vid", 3700.0, "20261206"),
    source=TranscriptSource.YOUTUBE_AUTO,
    model_name="youtube:ja-orig",
    language="ja",
    created_at="2026-12-07T12:00:00+09:00",
    segments=[Segment(1.5, 3.25, "おにやです", "おりやです"), Segment(3661.0, 3662.0, "草")],
)


def test_create_writers_always_includes_json() -> None:
    assert [writer.extension for writer in create_writers(["txt", "srt"])] == ["json", "txt", "srt"]
    with pytest.raises(KeyError):
        create_writers(["docx"])


def test_json_round_trip_keeps_raw_text(tmp_path: Path) -> None:
    path = tmp_path / "t.json"
    create_writers([])[0].write(TRANSCRIPT, path)

    assert load_transcript(path) == TRANSCRIPT


def test_text_writer_prints_header_and_clock(tmp_path: Path) -> None:
    path = tmp_path / "t.txt"
    TranscriptWriterText().write(TRANSCRIPT, path)

    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[2] == "# date: 2026-12-06 / source: youtube_auto / model: youtube:ja-orig"
    assert lines[4:] == ["[00:00:01] おにやです", "[01:01:01] 草"]


def test_srt_writer_formats_blocks(tmp_path: Path) -> None:
    path = tmp_path / "t.srt"
    TranscriptWriterSrt().write(TRANSCRIPT, path)

    assert path.read_text(encoding="utf-8").startswith("1\n00:00:01,500 --> 00:00:03,250\nおにやです\n\n2\n")


def test_format_srt_time_and_file_stem() -> None:
    assert format_srt_time(3723.0456) == "01:02:03,046"
    assert build_file_stem(TRANSCRIPT.stream) == "20261206_vid"
    assert build_file_stem(Stream("x", "", "")) == "00000000_x"
