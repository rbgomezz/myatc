"""Selección de voces y síntesis local con Piper."""
import io
import json
import logging
import subprocess
import sys
import threading
import wave
import winsound
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOICES = json.loads((ROOT / "voice_catalog.json").read_text(encoding="utf-8"))
WEATHER_LABELS = json.loads((ROOT / "weather_labels.json").read_text(encoding="utf-8"))


def voice_language(voice_id):
    return next((v["language"] for v in VOICES if v["id"] == voice_id), "en")


def localized_weather(language, direction, wind, visibility, temperature):
    # Etiquetas locales para los idiomas sin plantilla ATIS completa.
    labels = WEATHER_LABELS.get(language, WEATHER_LABELS["en"])
    return (f"ATIS. {labels[0]}: {direction}, {wind}. "
            f"{labels[1]}: {visibility}. {labels[2]}: {temperature}.")
# Países que comparten idioma con un modelo disponible. Los códigos son ISO 3166-1.
COUNTRIES_BY_LANGUAGE = {
    "es": "ES MX AR BO CL CO CR CU DO EC SV GQ GT HN NI PA PY PE UY VE",
    "en": "GB US CA AU NZ IE ZA IN SG PH NG KE GH JM",
    "fr": "FR BE CH LU MC CA SN CI CM",
    "de": "DE AT CH LU LI",
    "pt": "PT BR AO MZ",
    "it": "IT SM VA CH",
    "nl": "NL BE SR",
    "ar": "JO SA AE EG IQ KW QA BH OM LB SY MA DZ TN LY YE",
    "ru": "RU BY KZ KG",
    "zh": "CN TW SG",
    "hi": "IN", "ja": "JP", "ko": "KR", "tr": "TR", "uk": "UA",
    "pl": "PL", "sv": "SE", "no": "NO", "da": "DK", "fi": "FI",
    "el": "GR CY", "he": "IL", "fa": "IR AF", "id": "ID",
    "th": "TH", "vi": "VN", "ro": "RO MD", "hu": "HU", "cs": "CZ",
    "sk": "SK", "sl": "SI", "hr": "HR", "sr": "RS", "bg": "BG",
    "et": "EE", "lv": "LV", "lt": "LT", "is": "IS", "hy": "AM",
    "ka": "GE", "kk": "KZ", "ne": "NP", "ur": "PK", "sw": "TZ KE CD",
    "sq": "AL XK", "ca": "AD", "cy": "GB", "lb": "LU",
}
# Cuando hay varios idiomas se prefiere el modelo del país y luego el idioma habitual.
PREFERRED = {"ES": "es", "GB": "en", "US": "en", "IN": "hi", "ZA": "af",
             "BE": "nl", "CH": "de", "CA": "en", "LU": "lb", "SG": "en",
             "KZ": "kk", "KE": "sw"}


def voices_for_country(country):
    country = country.upper()
    exact = [v for v in VOICES if v["country"] == country]
    preferred = PREFERRED.get(country)
    if preferred:
        exact.sort(key=lambda v: v["language"] != preferred)
    languages = [lang for lang, countries in COUNTRIES_BY_LANGUAGE.items()
                 if country in countries.split()]
    return exact + [v for v in VOICES if v not in exact and v["language"] in languages]


def country_at(latitude, longitude):
    # La búsqueda usa la ciudad más cercana del catálogo local de GeoNames.
    if not isinstance(latitude, (int, float)) or not isinstance(longitude, (int, float)):
        return None
    return _country_at(round(latitude, 1), round(longitude, 1))


@lru_cache(maxsize=256)
def _country_at(latitude, longitude):
    import reverse_geocoder
    result = reverse_geocoder.search((latitude, longitude), mode=1)
    return result[0]["cc"] if result else None


@lru_cache(maxsize=3)
def _load_voice(voice_id):
    from piper_tts import PiperVoice
    from piper_tts.config import PiperConfig
    import onnxruntime as ort

    model = ROOT / "voices" / voice_id / (voice_id + ".onnx")
    config = json.loads(Path(str(model) + ".json").read_text(encoding="utf-8"))
    # Evita que cada modelo cree un hilo de inferencia por núcleo.
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(model), sess_options=options, providers=["CPUExecutionProvider"])
    return PiperVoice(session=session, config=PiperConfig.from_dict(config))


_audio_lock = threading.Lock()



def radio_effect(wav_data: bytes) -> bytes:
    # Limita la banda a 300-3000 Hz y añade un ruido suave de radio.
    import numpy as np
    from scipy.signal import butter, sosfilt

    source = io.BytesIO(wav_data)
    with wave.open(source, "rb") as wav:
        params = wav.getparams()
        if params.sampwidth != 2 or params.comptype != "NONE":
            return wav_data
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(float)
    if not samples.size:
        return wav_data
    rate = params.framerate
    band = butter(2, [300, min(3000, rate * 0.45)], btype="bandpass", fs=rate, output="sos")
    filtered = np.asarray(sosfilt(band, samples), dtype=float)
    noise = np.random.default_rng().normal(0, 100, samples.size)
    pcm = np.clip(filtered + noise, -32768, 32767).astype("<i2").tobytes()
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setparams(params)
        wav.writeframes(pcm)
    return output.getvalue()


_process_lock = threading.Lock()
_playback_process = None


def speak(text, voice_id, stop_event, radio=False):
    """Ejecutar desde un hilo de trabajo. Piper vive en otro proceso."""
    global _playback_process
    if not voice_id or stop_event.is_set():
        return
    try:
        with _audio_lock:
            if stop_event.is_set():
                return
            with _process_lock:
                if stop_event.is_set():
                    return
                process = subprocess.Popen(
                    [sys.executable, "-m", "modules.tts_worker"],
                    cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                _playback_process = process
            try:
                payload = json.dumps({"text": text, "voice": voice_id, "radio": radio}).encode("utf-8")
                process.communicate(payload)
            finally:
                with _process_lock:
                    if _playback_process is process:
                        _playback_process = None
    except Exception:
        logging.exception("No se pudo reproducir la voz %s", voice_id)


def stop_audio():
    # Nunca espera al proceso de audio desde la interfaz.
    with _process_lock:
        process = _playback_process
        if process is not None and process.poll() is None:
            try:
                process.terminate()
            except OSError:
                pass
