"""Tests of chat replay parsing, caching and term extraction."""

import json
from pathlib import Path

from OniyaTranscription.ChatReplay import ChatMessage, load_chat_messages, parse_live_chat, save_chat_messages
from OniyaTranscription.ChatTermExtractor import extract_chat_terms
from OniyaTranscription.Models import Stream
from OniyaTranscription.TermMining import MinedTerm, mine_terms, write_term_candidates


def _build_line(offset_ms: int, renderer_key: str, runs: list[dict[str, object]]) -> str:
    item = {renderer_key: {"message": {"runs": runs}}}
    return json.dumps({"replayChatItemAction": {"videoOffsetTimeMsec": str(offset_ms), "actions": [{"addChatItemAction": {"item": item}}]}})


def test_parse_live_chat_keeps_text_and_paid_messages_without_emoji() -> None:
    lines = [
        _build_line(1500, "liveChatTextMessageRenderer", [{"text": "ウォーシュ"}, {"emoji": {"emojiId": "x"}}, {"text": "来た"}]),
        _build_line(2000, "liveChatPaidMessageRenderer", [{"text": "スパチャ"}]),
        _build_line(2500, "liveChatMembershipItemRenderer", [{"text": "joined"}]),
        _build_line(3000, "liveChatTextMessageRenderer", [{"emoji": {"emojiId": "y"}}]),
        "",
    ]

    assert parse_live_chat(lines) == [ChatMessage(1.5, "ウォーシュ来た"), ChatMessage(2.0, "スパチャ")]


def test_chat_messages_round_trip(tmp_path: Path) -> None:
    messages = [ChatMessage(1.5, "ウォーシュ"), ChatMessage(2.0, "SOX")]
    path = tmp_path / "chat.json"

    save_chat_messages(path, messages)

    assert load_chat_messages(path) == messages


def test_extract_chat_terms_merges_spellings_and_filters() -> None:
    texts = ["ウォーシュ議長", "ウォーシュ", "SOX爆上げ", "sox", "Ｓ Ｏ Ｘ", "アカーーン", "アカーン", "www", "www", "インフレ", "インフレ"]
    messages = [ChatMessage(0.0, text) for text in texts]

    terms = extract_chat_terms(messages, min_messages=2, max_terms=10, excluded_terms=["インフレ"])

    assert [(term.term, term.message_count) for term in terms] == [("SOX", 3), ("ウォーシュ", 2), ("アカーン", 2)]


class FakeChatReplaySource:
    """ChatReplaySource returning fixed messages per video ID."""

    def __init__(self, texts_by_video: dict[str, list[str]]) -> None:
        self._texts_by_video = texts_by_video

    def fetch(self, stream: Stream) -> list[ChatMessage]:
        return [ChatMessage(0.0, text) for text in self._texts_by_video[stream.video_id]]


def test_mine_terms_ranks_by_stream_count_and_writes_tsv(tmp_path: Path) -> None:
    source = FakeChatReplaySource(
        {
            "a": ["オジキ", "オジキ", "SOX", "SOX", "ウォーシュ", "ウォーシュ"],
            "b": ["オジキ", "オジキ", "sox", "sox", "sox"],
            "c": ["モメチン", "モメチン"],
        }
    )
    streams = [Stream(video_id, "", "") for video_id in ("a", "b", "c")]

    terms = mine_terms(streams, source, excluded_terms=["ウォーシュ"], min_streams=2)
    path = tmp_path / "Candidates.tsv"
    write_term_candidates(path, terms)

    assert terms == [MinedTerm("sox", 2, 5), MinedTerm("オジキ", 2, 4)]
    assert path.read_text(encoding="utf-8").splitlines()[1:] == ["sox\t2\t5", "オジキ\t2\t4"]
