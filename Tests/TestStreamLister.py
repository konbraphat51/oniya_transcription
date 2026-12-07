"""Tests of stream URL building and flat entry conversion."""

from typing import Any

from OniyaTranscription.StreamLister import build_streams_tab_url, convert_entries


def test_build_streams_tab_url_appends_tab_to_handle() -> None:
    assert build_streams_tab_url("https://www.youtube.com/@tensaioniya/") == "https://www.youtube.com/@tensaioniya/streams"


def test_build_streams_tab_url_replaces_other_tab() -> None:
    assert build_streams_tab_url("https://www.youtube.com/@tensaioniya/videos") == "https://www.youtube.com/@tensaioniya/streams"


def test_build_streams_tab_url_keeps_streams_and_playlists() -> None:
    assert build_streams_tab_url("https://www.youtube.com/channel/UCxyz/streams") == "https://www.youtube.com/channel/UCxyz/streams"
    assert build_streams_tab_url("https://www.youtube.com/playlist?list=PL1") == "https://www.youtube.com/playlist?list=PL1"


def test_convert_entries_drops_unfinished_and_duplicates() -> None:
    entries: list[dict[str, Any]] = [
        {"id": "live", "title": "now", "live_status": "is_live"},
        {"id": "soon", "title": "later", "live_status": "is_upcoming"},
        {"id": "proc", "title": "processing", "live_status": "post_live"},
        {"id": "a", "title": "A", "live_status": "was_live", "duration": 8091, "url": "https://www.youtube.com/watch?v=a"},
        {"id": "a", "title": "A again", "live_status": "was_live"},
        {"id": "b", "title": "B"},
    ]

    streams = convert_entries(entries)

    assert [stream.video_id for stream in streams] == ["a", "b"]
    assert streams[0].duration_seconds == 8091.0
    assert streams[1].url == "https://www.youtube.com/watch?v=b"
