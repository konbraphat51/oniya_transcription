"""Builds the per-stream text that biases speech recognition toward the vocabulary of that stream."""

from OniyaTranscription.ChatReplay import ChatReplaySource
from OniyaTranscription.ChatTermExtractor import extract_chat_terms
from OniyaTranscription.Glossary import Glossary
from OniyaTranscription.Models import Stream

# A chat term must appear in this many messages to be used as a hint; filters one-off typos.
MIN_CHAT_TERM_MESSAGES = 3


class PromptBuilder:
    """Combines the glossary with the stream title and the terms viewers wrote in the stream's chat."""

    def __init__(self, glossary: Glossary, chat_source: ChatReplaySource | None, include_title: bool, chat_term_count: int) -> None:
        """Creates a PromptBuilder.

        Args:
            glossary: Channel-wide context and terms.
            chat_source: Provider of chat replays; None disables chat terms.
            include_title: Whether the stream title is added.
            chat_term_count: Maximum number of chat terms added; 0 disables chat terms.
        """
        self._glossary = glossary
        self._chat_source = chat_source
        self._include_title = include_title
        self._chat_term_count = chat_term_count

    def build(self, stream: Stream) -> str:
        """Returns the recognition prompt for stream."""
        parts = [self._glossary.build_prompt()]
        if self._include_title and stream.title:
            parts.append(f"配信タイトル: {stream.title}")
        chat_terms = self._find_chat_terms(stream)
        if chat_terms:
            parts.append("この配信のチャットで多い語: " + "、".join(chat_terms))
        return "\n".join(part for part in parts if part)

    def _find_chat_terms(self, stream: Stream) -> list[str]:
        if self._chat_source is None or self._chat_term_count <= 0:
            return []
        messages = self._chat_source.fetch(stream)
        return [term.term for term in extract_chat_terms(messages, MIN_CHAT_TERM_MESSAGES, self._chat_term_count, self._glossary.terms)]
