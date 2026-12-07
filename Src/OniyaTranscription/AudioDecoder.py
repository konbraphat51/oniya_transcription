"""Decodes any audio file into a 16 kHz mono float32 waveform with FFmpeg."""

import subprocess
from pathlib import Path

import numpy as np
import numpy.typing as npt

SAMPLE_RATE = 16000


def decode_audio(audio_path: Path, sample_rate: int = SAMPLE_RATE) -> npt.NDArray[np.float32]:
    """Returns the whole audio of audio_path as a mono float32 array.

    Args:
        audio_path: Audio file in any format FFmpeg can decode.
        sample_rate: Output sampling rate.
    """
    command = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(audio_path), "-f", "f32le", "-ac", "1", "-ar", str(sample_rate), "-"]
    completed = subprocess.run(command, capture_output=True, check=True)
    return np.frombuffer(completed.stdout, dtype=np.float32)
