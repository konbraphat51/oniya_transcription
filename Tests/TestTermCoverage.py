"""Tests of finding chat terms missing from a transcript."""

from OniyaTranscription.ChatReplay import ChatMessage
from OniyaTranscription.Models import Segment
from OniyaTranscription.TermCoverage import find_term_gaps

SEGMENTS = [
    Segment(0.0, 5.0, "おはようございます"),
    Segment(100.0, 105.0, "王守議長が来るぞ"),
    Segment(200.0, 205.0, "SOXが上がってる"),
    Segment(300.0, 305.0, "王守やばい"),
]


def test_find_term_gaps_reports_missing_terms_with_excerpts_from_chat_bursts() -> None:
    messages = [ChatMessage(1.0, "ウォーシュ")] + [ChatMessage(110.0, "ウォーシュ!")] * 3 + [ChatMessage(310.0, "ウォーシュ")] * 2 + [ChatMessage(210.0, "SOX")] * 3

    gaps = find_term_gaps(SEGMENTS, messages, min_messages=3, max_ratio=0.1, example_count=2)

    assert [(gap.term, gap.chat_message_count, gap.transcript_count) for gap in gaps] == [("ウォーシュ", 6, 0)]
    assert [example.text for example in gaps[0].examples] == ["王守議長が来るぞ", "王守やばい"]
