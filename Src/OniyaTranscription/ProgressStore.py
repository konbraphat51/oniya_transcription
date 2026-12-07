"""Persists which streams are done or failed, so interrupted runs resume where they stopped."""

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any


class ProgressStatus(StrEnum):
    """Processing state of one stream."""

    DONE = "done"
    FAILED = "failed"


@dataclass(frozen=True)
class ProgressRecord:
    """Latest processing result of one stream.

    Attributes:
        status: Done or failed.
        updated_at: ISO 8601 timestamp of the update.
        detail: Transcript source when done, error message when failed.
    """

    status: ProgressStatus
    updated_at: str
    detail: str = ""


class ProgressStore:
    """JSON-file-backed map from video ID to ProgressRecord; every update is saved immediately."""

    def __init__(self, path: Path) -> None:
        """Creates a ProgressStore, loading path if it exists.

        Args:
            path: JSON file to persist records in.
        """
        self._path = path
        self._records: dict[str, ProgressRecord] = {}
        if path.exists():
            raw: dict[str, dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
            self._records = {video_id: ProgressRecord(ProgressStatus(record["status"]), record["updated_at"], record.get("detail", "")) for video_id, record in raw.items()}

    def get_status(self, video_id: str) -> ProgressStatus | None:
        """Returns the status of video_id, or None if it was never processed."""
        record = self._records.get(video_id)
        return record.status if record else None

    def mark_done(self, video_id: str, detail: str) -> None:
        """Records video_id as done.

        Args:
            video_id: YouTube video ID.
            detail: Where the transcript came from.
        """
        self._update(video_id, ProgressStatus.DONE, detail)

    def mark_failed(self, video_id: str, error: str) -> None:
        """Records video_id as failed.

        Args:
            video_id: YouTube video ID.
            error: Error message.
        """
        self._update(video_id, ProgressStatus.FAILED, error)

    def count_by_status(self, video_ids: set[str]) -> dict[ProgressStatus, int]:
        """Counts records per status among video_ids.

        Args:
            video_ids: Video IDs to count.
        """
        counts = dict.fromkeys(ProgressStatus, 0)
        for video_id in video_ids:
            status = self.get_status(video_id)
            if status is not None:
                counts[status] += 1
        return counts

    def _update(self, video_id: str, status: ProgressStatus, detail: str) -> None:
        self._records[video_id] = ProgressRecord(status, datetime.now().astimezone().isoformat(timespec="seconds"), detail)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._path.with_suffix(".tmp")
        temporary.write_text(json.dumps({key: asdict(value) for key, value in self._records.items()}, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self._path)
