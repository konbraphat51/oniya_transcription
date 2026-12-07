"""Tests of the message catalog."""

from OniyaTranscription.Localization import MESSAGES, Localizer


def test_every_language_has_the_same_keys() -> None:
    assert set(MESSAGES["ja"]) == set(MESSAGES["en"])


def test_unknown_language_falls_back_to_english() -> None:
    localizer = Localizer("fr")

    assert localizer.language == "en"
    assert localizer.translate("run.targets", count=3) == "3 streams to transcribe."


def test_japanese_messages_are_used() -> None:
    assert Localizer("ja").translate("run.targets", count=3) == "書き起こし対象: 3 件"
