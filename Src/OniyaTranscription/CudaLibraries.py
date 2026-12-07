"""Makes the CUDA DLLs shipped in `nvidia-*` pip packages loadable by CTranslate2 on Windows."""

import importlib.util
import os
import sys
from pathlib import Path
from typing import Any

# Handles returned by os.add_dll_directory must stay alive for the directories to remain registered.
_registered_handles: list[Any] = []


def register_cuda_libraries() -> None:
    """Adds every `site-packages/nvidia/*/bin` directory to the DLL search path (no-op outside Windows)."""
    if sys.platform != "win32" or _registered_handles:
        return
    spec = importlib.util.find_spec("nvidia")
    if spec is None or spec.submodule_search_locations is None:
        return
    for root in spec.submodule_search_locations:
        for bin_directory in sorted(Path(root).glob("*/bin")):
            _registered_handles.append(os.add_dll_directory(str(bin_directory)))
            # CTranslate2 loads cuDNN lazily via LoadLibrary, which consults PATH rather than add_dll_directory.
            os.environ["PATH"] = str(bin_directory) + os.pathsep + os.environ.get("PATH", "")
