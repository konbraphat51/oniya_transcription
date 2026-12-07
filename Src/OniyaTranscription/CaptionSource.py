"""Looks up existing YouTube captions (manual first, then auto-generated) and refreshes stream metadata."""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from yt_dlp import YoutubeDL

from OniyaTranscription.Models import Segment, Stream, TranscriptSource

CAPTION_FORMAT = "json3"


@dataclass(frozen=True)
class CaptionLookup:
    """Result of checking a stream for reusable captions.

    Attributes:
        stream: Stream metadata refreshed from the video page.
        source: Kind of caption found, or None when nothing reusable exists.
        track_name: Caption track identifier (e.g. "ja-orig"), or empty when nothing was found.
        segments: Caption segments; empty when nothing was found.
    """

    stream: Stream
    source: TranscriptSource | None = None
    track_name: str = ""
    segments: tuple[Segment, ...] = ()


class CaptionSource(Protocol):
    """Provider of existing captions for a stream."""

    def look_up(self, stream: Stream) -> CaptionLookup:
        """Returns the best reusable caption of stream, if any."""
        ...


class CaptionSourceYtDlp:
    """CaptionSource that reads YouTube caption tracks through yt-dlp."""

    def __init__(self, base_options: Mapping[str, Any], language: str, policy: str) -> None:
        """Creates a CaptionSourceYtDlp.

        Args:
            base_options: yt-dlp options shared by every request.
            language: Caption language code to look for (e.g. "ja").
            policy: "any" reuses manual then auto captions, "manual" only manual ones, "none" never reuses.
        """
        self._base_options = dict(base_options)
        self._language = language
        self._policy = policy

    def look_up(self, stream: Stream) -> CaptionLookup:
        """Returns the best reusable caption of stream, with refreshed metadata."""
        with YoutubeDL({**self._base_options, "skip_download": True}) as downloader:
            info: dict[str, Any] = downloader.extract_info(stream.url, download=False)
            refreshed = refresh_stream(stream, info)

            for source, track_name, track in list_candidate_tracks(info, self._language, self._policy):
                url = select_caption_url(track)
                if url is None:
                    continue
                payload = json.loads(downloader.urlopen(url).read().decode("utf-8"))
                segments = parse_json3(payload)
                if segments:
                    return CaptionLookup(refreshed, source, track_name, tuple(segments))

        return CaptionLookup(refreshed)


def list_candidate_tracks(info: Mapping[str, Any], language: str, policy: str) -> list[tuple[TranscriptSource, str, Sequence[Mapping[str, Any]]]]:
    """Returns caption tracks allowed by policy, best first: manual tracks, then the auto-generated one.

    Args:
        info: Full video info from yt-dlp.
        language: Caption language code (e.g. "ja").
        policy: "any", "manual" or "none".
    """
    candidates: list[tuple[TranscriptSource, str, Sequence[Mapping[str, Any]]]] = []
    if policy in ("any", "manual"):
        manual: Mapping[str, Any] = info.get("subtitles") or {}
        for name, track in manual.items():
            # Matching on the language prefix also excludes "live_chat", the chat replay.
            if name.split("-")[0] == language:
                candidates.append((TranscriptSource.YOUTUBE_MANUAL, name, track))
    if policy == "any":
        automatic: Mapping[str, Any] = info.get("automatic_captions") or {}
        # "<lang>-orig" is recognition in the original language; plain "<lang>" may be a machine translation.
        for name in (f"{language}-orig", language):
            if name in automatic:
                candidates.append((TranscriptSource.YOUTUBE_AUTO, name, automatic[name]))
                break
    return candidates


def refresh_stream(stream: Stream, info: Mapping[str, Any]) -> Stream:
    """Returns stream with title, duration and upload date taken from full video info when available.

    Args:
        stream: Stream from the flat listing.
        info: Full video info from yt-dlp.
    """
    duration = info.get("duration")
    upload_date = info.get("upload_date")
    return Stream(
        video_id=stream.video_id,
        title=str(info.get("title") or stream.title),
        url=stream.url,
        duration_seconds=float(duration) if isinstance(duration, int | float) else stream.duration_seconds,
        upload_date=upload_date if isinstance(upload_date, str) else stream.upload_date,
    )


def select_caption_url(track: Sequence[Mapping[str, Any]]) -> str | None:
    """Returns the URL of the json3 variant of a caption track, if offered.

    Args:
        track: Format list of one caption track from yt-dlp.
    """
    for variant in track:
        if variant.get("ext") == CAPTION_FORMAT and isinstance(variant.get("url"), str):
            return str(variant["url"])
    return None


def parse_json3(payload: Mapping[str, Any]) -> list[Segment]:
    """Converts a YouTube json3 caption document into non-overlapping Segments.

    Args:
        payload: Parsed json3 document.
    """
    timed_texts: list[tuple[float, float | None, str]] = []
    for event in payload.get("events") or []:
        pieces = event.get("segs")
        if not pieces:
            continue
        text = "".join(str(piece.get("utf8", "")) for piece in pieces).replace("\n", " ").strip()
        if not text:
            continue
        start = float(event.get("tStartMs", 0)) / 1000
        duration_ms = event.get("dDurationMs")
        end = start + float(duration_ms) / 1000 if duration_ms is not None else None
        timed_texts.append((start, end, text))

    segments: list[Segment] = []
    for index, (start, end, text) in enumerate(timed_texts):
        next_start = timed_texts[index + 1][0] if index + 1 < len(timed_texts) else None
        # Auto captions overlap while scrolling, so clip each one at the next start.
        candidates = [value for value in (end, next_start) if value is not None]
        segments.append(Segment(start, min(candidates) if candidates else start, text))
    return segments
