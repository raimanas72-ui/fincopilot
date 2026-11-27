"""Offline speech using Piper's Ryan voice."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import Lock
import os
import wave



_lock = Lock()

def ryan_paths():
    """Resolve a model and its own matching configuration as a pair."""
    root = Path(__file__).resolve().parent.parent
    configured = os.getenv('FINCOPILOT_PIPER_MODEL')
    candidates = ([Path(configured).expanduser()] if configured else [
        root / 'en_US-ryan-high.onnx',
        root.parent / 'finance_copilot_40_percent' / 'finance_copilot' / 'en_US-ryan-high.onnx',
    ])
    for model in candidates:
        model = model.resolve()
        config = Path(str(model) + '.json')
        if model.is_file() and config.is_file():
            return model, config
    model = candidates[0].resolve()
    raise FileNotFoundError(f'Piper Ryan model and matching configuration not found. Expected: {model} and {model}.json. Set FINCOPILOT_PIPER_MODEL to the ONNX file path.')

@lru_cache(maxsize=1)
def get_voice():
    from piper import PiperVoice
    model, config = ryan_paths()
    return PiperVoice.load(str(model), config_path=str(config))


def _indian_words(number):
    small = (
        "zero one two three four five six seven eight nine ten eleven "
        "twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen"
    ).split()
    tens = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()
    if number < 20:
        return small[number]
    if number < 100:
        return tens[number // 10] + (
            " " + small[number % 10] if number % 10 else ""
        )
    for value, name in (
        (10000000, "crore"), (100000, "lakh"),
        (1000, "thousand"), (100, "hundred")
    ):
        if number >= value:
            result = _indian_words(number // value) + " " + name
            if number % value:
                result += " " + _indian_words(number % value)
            return result


def _spoken_rupees(raw):
    from decimal import Decimal, ROUND_HALF_UP

    amount = Decimal(raw.replace(",", ""))
    negative = amount < 0
    total_paise = int(
        (abs(amount) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    )
    rupees, paise = divmod(total_paise, 100)
    result = _indian_words(rupees) + (" rupee" if rupees == 1 else " rupees")
    if paise:
        result += " and " + _indian_words(paise)
        result += " paisa" if paise == 1 else " paise"
    return ("minus " if negative else "") + result


def indian_speech_text(text):
    import re

    number = r"(-?\d[\d,]*(?:\.\d+)?)"
    text = re.sub(
        r"(?:\u20b9|\bINR\b|\bRs\.?)\s*" + number,
        lambda match: _spoken_rupees(match.group(1)),
        text, flags=re.IGNORECASE
    )
    text = re.sub(
        r"(?<![\w.])" + number + r"\s+rupees?\b",
        lambda match: _spoken_rupees(match.group(1)),
        text, flags=re.IGNORECASE
    )
    return text



def natural_date_speech(text):
    import re
    from datetime import datetime

    def full_date(match):
        try:
            parsed = datetime.strptime(match.group(0), "%Y-%m-%d")
            return (
                f"{parsed.day} {parsed.strftime('%B')} of {parsed.year}"
            )
        except ValueError:
            return match.group(0)

    def month_date(match):
        try:
            parsed = datetime.strptime(match.group(0), "%Y-%m")
            return f"{parsed.strftime('%B')} of {parsed.year}"
        except ValueError:
            return match.group(0)

    text = re.sub(
        r"(?<![\w-])\d{4}-\d{2}-\d{2}(?![\w-])",
        full_date, text
    )
    text = re.sub(
        r"(?<![\w-])\d{4}-\d{2}(?![\w-])",
        month_date, text
    )
    months = (
        "January|February|March|April|May|June|July|August|"
        "September|October|November|December"
    )
    return re.sub(
        rf"\b({months})\s+(\d{{4}})\b",
        r"\1 of \2", text
    )


def _english_speak(text):
    if not text or not text.strip():
        return None
    text = indian_speech_text(natural_date_speech(text))
    import re
    text = re.sub(r"\bpaise\b", "pie-say", text, flags=re.IGNORECASE)
    text = re.sub(r"\bpaisa\b", "pie-suh", text, flags=re.IGNORECASE)

    with _lock:
        voice = get_voice()
        with BytesIO() as buffer:
            with wave.open(buffer, "wb") as wav_file:
                voice.synthesize_wav(text, wav_file)
            return buffer.getvalue()


def voice_identity(language):
    if language=='en': return 'piper-ryan-high'
    if language not in ('hi','kn'): raise ValueError('Unsupported speech language')
    from importlib.metadata import version
    return 'espeak-ng-'+language+'-'+version('espeakng-loader')

def speak(text, language='en'):
    if language=='en': return _english_speak(text)
    voice_identity(language)
    import subprocess,sys,json
    from services.speech_normalization import normalize
    result=subprocess.run([sys.executable,str(Path(__file__).with_name('espeak_worker.py'))],
        input=json.dumps({'text':normalize(text,language),'language':language},ensure_ascii=False).encode('utf-8'),
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60,check=True)
    if not result.stdout.startswith(b'RIFF'):raise RuntimeError('Invalid local speech output')
    return result.stdout
