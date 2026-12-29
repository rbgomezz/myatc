"""Proceso aislado para sintetizar y reproducir una frase."""
import io
import json
import sys
import wave
import winsound

from modules.tts import _load_voice, radio_effect


def main():
    request = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    voice = _load_voice(request["voice"])
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as output:
        voice.synthesize_wav(request["text"], output)
    audio = buffer.getvalue()
    if request.get("radio"):
        audio = radio_effect(audio)
    winsound.PlaySound(audio, winsound.SND_MEMORY)


if __name__ == "__main__":
    main()
