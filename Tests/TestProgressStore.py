"""Tests of progress persistence."""

from pathlib import Path

from OniyaTranscription.ProgressStore import ProgressStatus, ProgressStore


def test_progress_store_persists_across_instances(tmp_path: Path) -> None:
    path = tmp_path / "Progress.json"
    store = ProgressStore(path)
    store.mark_done("a", "asr:model")
    store.mark_failed("b", "boom")

    reloaded = ProgressStore(path)

    assert reloaded.get_status("a") == ProgressStatus.DONE
    assert reloaded.get_status("b") == ProgressStatus.FAILED
    assert reloaded.get_status("c") is None
    assert reloaded.count_by_status({"a", "b", "c"}) == {ProgressStatus.DONE: 1, ProgressStatus.FAILED: 1}
