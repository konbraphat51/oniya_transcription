"""Tests of grouping aligned words into punctuated segments."""

from OniyaTranscription.SegmentBuilder import TimedWord, build_segments


def test_build_segments_restores_punctuation_and_splits_on_sentence_end() -> None:
    text = "今日は、配信します。よろしく！"
    words = [TimedWord("今日", 0.0, 0.3), TimedWord("は", 0.3, 0.4), TimedWord("配信", 0.5, 0.9), TimedWord("します", 0.9, 1.2), TimedWord("よろしく", 1.4, 1.8)]

    segments = build_segments(text, words)

    assert [(segment.start_seconds, segment.end_seconds, segment.text) for segment in segments] == [(0.0, 1.2, "今日は、配信します。"), (1.4, 1.8, "よろしく！")]


def test_build_segments_splits_on_long_pause() -> None:
    words = [TimedWord("あー", 0.0, 0.5), TimedWord("うん", 3.0, 3.4)]

    segments = build_segments("あーうん", words, max_gap_seconds=1.0)

    assert [segment.text for segment in segments] == ["あー", "うん"]


def test_build_segments_keeps_words_missing_from_text() -> None:
    words = [TimedWord("草", 0.0, 0.2), TimedWord("不明", 0.2, 0.4)]

    segments = build_segments("草", words)

    assert [segment.text for segment in segments] == ["草不明"]
