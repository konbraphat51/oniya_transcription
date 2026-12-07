"""Tests of settings defaults and validation."""

from pathlib import Path

import pytest

from OniyaTranscription.Settings import SettingsError, load_settings


def test_defaults_transcribe_everything_with_own_asr(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    for name in ("CHANNEL_URLS", "CAPTION_POLICY", "ASR_ENGINE"):
        monkeypatch.delenv(name, raising=False)

    settings = load_settings()

    assert settings.channel_urls == ("https://www.youtube.com/@tensaioniya",)
    assert settings.caption_policy == "none"
    assert settings.asr_engine == "qwen3-asr"


def test_invalid_choice_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CAPTION_POLICY", "sometimes")

    with pytest.raises(SettingsError) as raised:
        load_settings()

    assert raised.value.variable_name == "CAPTION_POLICY"
