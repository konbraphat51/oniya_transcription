"""Fetches the live chat replay of a stream, whose messages spell the channel's jargon as viewers write it."""

import json
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Protocol

from yt_dlp import YoutubeDL

from OniyaTranscription.Models import Stream

LIVE_CHAT_LANGUAGE = "live_chat"
MESSAGE_RENDERER_KEYS = ("liveChatTextMessageRenderer", "liveChatPaidMessageRenderer")


@dataclass(frozen=True)
class ChatMessage:
    """One viewer message of a chat replay.

    Attributes:
        offset_seconds: Position in the stream at which the message was posted.
        text: Message text without emoji.
    """

    offset_seconds: float
    text: str


class ChatReplaySource(Protocol):
    """Provider of a stream's chat replay."""

    def fetch(self, stream: Stream) -> list[ChatMessage]:
        """Returns the chat messages of stream; empty when it has no chat replay."""
        ...


class ChatReplaySourceYtDlp:
    """ChatReplaySource that downloads the replay with yt-dlp and caches the messages as compact JSON."""

    def __init__(self, chat_directory: Path, base_options: Mapping[str, Any], sleep_seconds: float) -> None:
        """Creates a ChatReplaySourceYtDlp.

        Args:
            chat_directory: Directory caching one `<video_id>.json` per stream.
            base_options: yt-dlp options shared by every request.
            sleep_seconds: Seconds to wait before each download.
        """
        self._chat_directory = chat_directory
        self._base_options = dict(base_options)
        self._sleep_seconds = sleep_seconds

    def fetch(self, stream: Stream) -> list[ChatMessage]:
        """Returns the cached messages of stream, downloading the replay on first use."""
        cache_path = self._chat_directory / f"{stream.video_id}.json"
        if cache_path.exists():
            return load_chat_messages(cache_path)

        self._chat_directory.mkdir(parents=True, exist_ok=True)
        raw_path = self._chat_directory / f"{stream.video_id}.{LIVE_CHAT_LANGUAGE}.json"
        options = {
            **self._base_options,
            "skip_download": True,
            "writesubtitles": True,
            "subtitleslangs": [LIVE_CHAT_LANGUAGE],
            "outtmpl": str(self._chat_directory / "%(id)s.%(ext)s"),
            "noplaylist": True,
            "sleep_interval_subtitles": self._sleep_seconds,
        }
        with YoutubeDL(options) as downloader:
            downloader.download([stream.url])

        # A stream without chat replay is cached as empty so it is not requested again.
        messages = parse_live_chat(raw_path.read_text(encoding="utf-8").splitlines()) if raw_path.exists() else []
        save_chat_messages(cache_path, messages)
        raw_path.unlink(missing_ok=True)
        return messages


def parse_live_chat(lines: Iterable[str]) -> list[ChatMessage]:
    """Parses the JSON lines of a yt-dlp `live_chat.json` file into viewer messages.

    Args:
        lines: One replay action JSON object per line.
    """
    messages: list[ChatMessage] = []
    for line in lines:
        if not line.strip():
            continue
        replay = json.loads(line).get("replayChatItemAction", {})
        offset_seconds = int(replay.get("videoOffsetTimeMsec", 0)) / 1000
        for action in replay.get("actions", []):
            item = action.get("addChatItemAction", {}).get("item", {})
            renderer = next((item[key] for key in MESSAGE_RENDERER_KEYS if key in item), None)
            if renderer is None:
                continue
            text = "".join(run.get("text", "") for run in renderer.get("message", {}).get("runs", []))
            if text.strip():
                messages.append(ChatMessage(offset_seconds, text))
    return messages


def save_chat_messages(path: Path, messages: Iterable[ChatMessage]) -> None:
    """Writes messages to path as a JSON array, atomically."""
    temporary_path = path.with_suffix(".tmp")
    temporary_path.write_text(json.dumps([asdict(message) for message in messages], ensure_ascii=False), encoding="utf-8")
    temporary_path.replace(path)


def load_chat_messages(path: Path) -> list[ChatMessage]:
    """Reads messages written by save_chat_messages."""
    return [ChatMessage(float(entry["offset_seconds"]), str(entry["text"])) for entry in json.loads(path.read_text(encoding="utf-8"))]
