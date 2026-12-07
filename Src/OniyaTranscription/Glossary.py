"""Channel-specific vocabulary: biases recognition toward known terms and fixes known misrecognitions."""

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from OniyaTranscription.Models import Segment
from OniyaTranscription.TextNormalizer import normalize_text

CONTEXT_FILE_NAME = "Context.txt"
TERMS_FILE_NAME = "Terms.txt"
CORRECTIONS_FILE_NAME = "Corrections.tsv"
REGEX_PREFIX = "re:"


@dataclass(frozen=True)
class Correction:
    """One rewrite rule from a misrecognized form to the correct term.

    Attributes:
        pattern: Compiled pattern matching the misrecognized form.
        replacement: Correct text (may use regex group references for regex rules).
    """

    pattern: re.Pattern[str]
    replacement: str


@dataclass(frozen=True)
class Glossary:
    """Vocabulary of the channel, loaded from a glossary directory.

    Attributes:
        context: Free-form description of the channel given to the recognizer.
        terms: Proper nouns and channel-specific jargon the recognizer should prefer.
        corrections: Rewrite rules applied to every transcript, in file order.
    """

    context: str = ""
    terms: tuple[str, ...] = ()
    corrections: tuple[Correction, ...] = field(default=())

    def build_prompt(self) -> str:
        """Returns the text used to bias recognition: the context followed by the term list."""
        parts = [self.context.strip()] if self.context.strip() else []
        if self.terms:
            parts.append("用語: " + "、".join(self.terms))
        return "\n".join(parts)

    def correct_text(self, text: str) -> str:
        """Returns text normalized by normalize_text, then with every correction rule applied in order.

        Args:
            text: Text as recognized.
        """
        text = normalize_text(text)
        for correction in self.corrections:
            text = correction.pattern.sub(correction.replacement, text)
        return text

    def correct_segments(self, segments: Iterable[Segment]) -> list[Segment]:
        """Returns segments whose text is re-derived from raw_text with the current corrections.

        Args:
            segments: Segments holding the recognized raw_text.
        """
        return [Segment(segment.start_seconds, segment.end_seconds, self.correct_text(segment.raw_text), segment.raw_text) for segment in segments]


def load_glossary(directory: Path) -> Glossary:
    """Loads a Glossary from directory; missing files are treated as empty.

    Args:
        directory: Directory holding Context.txt, Terms.txt and Corrections.tsv.
    """
    context_path = directory / CONTEXT_FILE_NAME
    context = "\n".join(_read_content_lines(context_path)) if context_path.exists() else ""

    terms_path = directory / TERMS_FILE_NAME
    terms = tuple(dict.fromkeys(_read_content_lines(terms_path))) if terms_path.exists() else ()

    corrections_path = directory / CORRECTIONS_FILE_NAME
    corrections = tuple(parse_corrections(_read_content_lines(corrections_path))) if corrections_path.exists() else ()

    return Glossary(context=context, terms=terms, corrections=corrections)


def parse_corrections(lines: Iterable[str]) -> list[Correction]:
    """Parses "wrong<TAB>right" lines; a wrong part starting with "re:" is a regular expression.

    Args:
        lines: Non-comment lines of Corrections.tsv.
    """
    corrections: list[Correction] = []
    for line in lines:
        wrong, separator, right = line.partition("\t")
        if not separator or not wrong:
            raise ValueError(f"Corrections line must be 'wrong<TAB>right': {line!r}")
        if wrong.startswith(REGEX_PREFIX):
            corrections.append(Correction(re.compile(wrong[len(REGEX_PREFIX) :]), right))
        else:
            # Literal rules must not interpret backslashes in the replacement.
            corrections.append(Correction(re.compile(re.escape(wrong)), right.replace("\\", "\\\\")))
    return corrections


def _read_content_lines(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line.rstrip("\r\n") for line in lines if line.strip() and not line.lstrip().startswith("#")]
