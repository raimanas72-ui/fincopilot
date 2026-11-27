"""Local English speech recognition using faster-whisper."""
from io import BytesIO
from functools import lru_cache
from faster_whisper import WhisperModel
from utils.upload_safety import checked_audio


@lru_cache(maxsize=1)
def get_model():
    return WhisperModel(
        "base",
        device="cpu",
        compute_type="int8",
        cpu_threads=4,
        local_files_only=True
    )


def transcribe(audio):
    if audio is None:
        raise ValueError("Record audio first.")

    data = checked_audio(audio)

    with BytesIO(data) as stream:
        segments, _ = get_model().transcribe(
            stream, language=None, beam_size=3, vad_filter=True,
            condition_on_previous_text=False
        )
        text = " ".join(segment.text.strip() for segment in segments).strip()

    if not text:
        raise ValueError("No speech detected; try again or use text.")
    return text
