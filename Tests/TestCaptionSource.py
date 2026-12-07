"""Tests of caption track selection and json3 parsing."""

from OniyaTranscription.CaptionSource import list_candidate_tracks, parse_json3, refresh_stream, select_caption_url
from OniyaTranscription.Models import Stream, TranscriptSource

INFO = {
    "subtitles": {"live_chat": [{"ext": "json"}], "ja": [{"ext": "json3", "url": "manual-url"}]},
    "automatic_captions": {"en": [{"ext": "json3", "url": "en"}], "ja": [{"ext": "json3", "url": "ja"}], "ja-orig": [{"ext": "vtt", "url": "x"}, {"ext": "json3", "url": "orig-url"}]},
}


def test_list_candidate_tracks_prefers_manual_then_original_auto() -> None:
    candidates = list_candidate_tracks(INFO, "ja", "any")

    assert [(source, name) for source, name, _ in candidates] == [(TranscriptSource.YOUTUBE_MANUAL, "ja"), (TranscriptSource.YOUTUBE_AUTO, "ja-orig")]


def test_list_candidate_tracks_respects_policy() -> None:
    assert [name for _, name, _ in list_candidate_tracks(INFO, "ja", "manual")] == ["ja"]
    assert list_candidate_tracks(INFO, "ja", "none") == []


def test_select_caption_url_picks_json3() -> None:
    assert select_caption_url(INFO["automatic_captions"]["ja-orig"]) == "orig-url"
    assert select_caption_url([{"ext": "vtt", "url": "x"}]) is None


def test_parse_json3_skips_line_breaks_and_clips_overlaps() -> None:
    payload = {
        "events": [
            {"tStartMs": 0, "dDurationMs": 1000},
            {"tStartMs": 1000, "dDurationMs": 5000, "segs": [{"utf8": "こんにちは"}, {"utf8": "、皆さん"}]},
            {"tStartMs": 3000, "dDurationMs": 2000, "aAppend": 1, "segs": [{"utf8": "\n"}]},
            {"tStartMs": 3000, "dDurationMs": 4000, "segs": [{"utf8": "始めます。"}]},
            {"tStartMs": 9000, "segs": [{"utf8": "最後"}]},
        ]
    }

    segments = parse_json3(payload)

    assert [(segment.start_seconds, segment.end_seconds, segment.text) for segment in segments] == [(1.0, 3.0, "こんにちは、皆さん"), (3.0, 7.0, "始めます。"), (9.0, 9.0, "最後")]


def test_refresh_stream_takes_full_info_fields() -> None:
    stream = Stream("a", "flat title", "https://www.youtube.com/watch?v=a")

    refreshed = refresh_stream(stream, {"title": "full title", "duration": 60, "upload_date": "20261206"})

    assert refreshed == Stream("a", "full title", "https://www.youtube.com/watch?v=a", 60.0, "20261206")
