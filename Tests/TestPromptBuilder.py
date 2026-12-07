"""Tests of the per-stream recognition prompt."""

from OniyaTranscription.ChatReplay import ChatMessage
from OniyaTranscription.Glossary import Glossary
from OniyaTranscription.Models import Stream
from OniyaTranscription.PromptBuilder import PromptBuilder

STREAM = Stream("v", "FOMCライブ", "https://www.youtube.com/watch?v=v")


class ChatReplaySourceFake:
    def fetch(self, stream: Stream) -> list[ChatMessage]:
        return [ChatMessage(0.0, text) for text in ["ウォーシュ"] * 3 + ["オジキ"] * 4 + ["SOX"] * 3 + ["レア"] * 2]


def test_build_combines_glossary_title_and_chat_terms_not_in_glossary() -> None:
    glossary = Glossary(context="株の配信です。", terms=("SOX",))
    builder = PromptBuilder(glossary, ChatReplaySourceFake(), include_title=True, chat_term_count=5)

    assert builder.build(STREAM) == "株の配信です。\n用語: SOX\n配信タイトル: FOMCライブ\nこの配信のチャットで多い語: オジキ、ウォーシュ"


def test_build_can_disable_title_and_chat() -> None:
    glossary = Glossary(context="株の配信です。")
    builder = PromptBuilder(glossary, ChatReplaySourceFake(), include_title=False, chat_term_count=0)

    assert builder.build(STREAM) == "株の配信です。"
