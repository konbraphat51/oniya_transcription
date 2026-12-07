"""Caches the list of past live streams on disk so later runs need not re-scan the channel."""

import json
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from OniyaTranscription.Models import Stream


class StreamCatalog:
    """JSON file holding the stream list, newest first."""

    def __init__(self, path: Path) -> None:
        """Creates a StreamCatalog.

        Args:
            path: JSON file of the cache.
        """
        self._path = path

    @property
    def path(self) -> Path:
        """Location of the cache file."""
        return self._path

    def exists(self) -> bool:
        """Returns whether the cache file exists."""
        return self._path.exists()

    def load(self) -> list[Stream]:
        """Returns the cached streams."""
        return [Stream(**item) for item in json.loads(self._path.read_text(encoding="utf-8"))]

    def save(self, streams: Sequence[Stream]) -> None:
        """Replaces the cache with streams.

        Args:
            streams: Streams to cache.
        """
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._path.with_suffix(".tmp")
        temporary.write_text(json.dumps([asdict(stream) for stream in streams], ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self._path)
