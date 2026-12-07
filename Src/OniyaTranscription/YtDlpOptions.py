"""Builds the yt-dlp options shared by stream listing and audio downloading."""

from pathlib import Path
from typing import Any


def build_base_options(
    js_runtime: str,
    cookies_file: Path | None = None,
    cookies_from_browser: str | None = None,
    metadata_language: str = "ja",
) -> dict[str, Any]:
    """Returns yt-dlp options common to every request.

    Args:
        js_runtime: JavaScript runtime yt-dlp uses to solve YouTube challenges.
        cookies_file: Netscape cookies file, needed for members-only streams.
        cookies_from_browser: Browser to read cookies from, as an alternative to cookies_file.
        metadata_language: Language of titles; without it YouTube returns machine-translated English titles.
    """
    options: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "js_runtimes": {js_runtime: {}},
        "extractor_args": {"youtube": {"lang": [metadata_language]}},
        "retries": 10,
        "fragment_retries": 10,
    }
    if cookies_file is not None:
        options["cookiefile"] = str(cookies_file)
    if cookies_from_browser is not None:
        options["cookiesfrombrowser"] = (cookies_from_browser,)
    return options
