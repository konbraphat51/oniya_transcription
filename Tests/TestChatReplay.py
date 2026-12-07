"""Tests of chat replay parsing, caching and term extraction."""

import json
from pathlib import Path

from OniyaTranscription.ChatReplay import ChatMessage, load_chat_messages, parse_live_chat, save_chat_messages
from OniyaTranscription.ChatTermExtractor import extract_chat_terms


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
