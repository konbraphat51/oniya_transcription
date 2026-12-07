"""Enumerates the past live streams (archives) of a YouTube channel."""

from collections.abc import Iterable, Mapping
from typing import Any, Protocol

from yt_dlp import YoutubeDL

from OniyaTranscription.Models import Stream

# Entries in these states have no finished archive to transcribe yet.
EXCLUDED_LIVE_STATUSES = frozenset({"is_live", "is_upcoming", "post_live"})


class StreamLister(Protocol):
    """Source of past live streams."""

    def list_streams(self) -> list[Stream]:
        """Returns every past live stream, newest first."""
        ...


class StreamListerYtDlp:
    """StreamLister that reads a channel's "Live" tab with yt-dlp's flat playlist extraction."""

    def __init__(self, channel_url: str, base_options: Mapping[str, Any]) -> None:
        """Creates a StreamListerYtDlp.

        Args:
            channel_url: Channel URL such as https://www.youtube.com/@handle.
            base_options: yt-dlp options shared by every request.
        """
        self._streams_url = build_streams_tab_url(channel_url)
        self._base_options = dict(base_options)

    def list_streams(self) -> list[Stream]:
        """Returns every past live stream of the channel, newest first."""
        options = {**self._base_options, "extract_flat": "in_playlist", "skip_download": True}
        with YoutubeDL(options) as downloader:
            info: dict[str, Any] = downloader.extract_info(self._streams_url, download=False)
        return convert_entries(info.get("entries") or [])


def build_streams_tab_url(channel_url: str) -> str:
    """Returns the URL of the channel's "Live" tab, accepting a channel root or a tab URL.

    Args:
        channel_url: Channel root URL, or any URL already pointing at a tab or playlist.
    """
    url = channel_url.strip().rstrip("/")
    if url.endswith("/streams"):
        return url
    for tab in ("/videos", "/shorts", "/featured", "/playlists", "/community"):
        if url.endswith(tab):
            return url[: -len(tab)] + "/streams"
    if "/@" in url or "/channel/" in url or "/c/" in url or "/user/" in url:
        return url + "/streams"
    return url


def convert_entries(entries: Iterable[Mapping[str, Any]]) -> list[Stream]:
    """Converts yt-dlp flat entries to Streams, dropping ones without a finished archive.

    Args:
        entries: Entries of a flat-extracted playlist.
    """
    streams: list[Stream] = []
    seen_ids: set[str] = set()
    for entry in entries:
        video_id = entry.get("id")
        if not isinstance(video_id, str) or video_id in seen_ids:
            continue
        if entry.get("live_status") in EXCLUDED_LIVE_STATUSES:
            continue
        seen_ids.add(video_id)

        duration = entry.get("duration")
        streams.append(
            Stream(
                video_id=video_id,
                title=str(entry.get("title") or ""),
                url=str(entry.get("url") or f"https://www.youtube.com/watch?v={video_id}"),
                duration_seconds=float(duration) if isinstance(duration, int | float) else None,
                upload_date=entry.get("upload_date") if isinstance(entry.get("upload_date"), str) else None,
            )
        )
    return streams
