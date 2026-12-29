"""Descarga todas las voces Piper que falten y crea un índice local."""
import argparse
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
VOICES = ROOT / "voices"
REMOTE_INDEX = ROOT / "piper_voices_index.json"
LOCAL_INDEX = ROOT / "downloaded_voices.json"
BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/"


def checksum(path):
    digest = hashlib.md5()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(url, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    with urlopen(url, timeout=90) as response, partial.open("wb") as file:
        for chunk in iter(lambda: response.read(1024 * 1024), b""):
            file.write(chunk)
    return partial


def download_voice(key, entry):
    # Cada voz conserva su modelo, configuración y licencia.
    for remote, info in entry["files"].items():
        target = VOICES / key / Path(remote).name
        expected = info["md5_digest"]
        if target.exists() and checksum(target) == expected:
            continue
        for attempt in range(3):
            partial = target.with_name(target.name + ".part")
            try:
                fetch(BASE + quote(remote, safe="/") + "?download=true", target)
                if checksum(partial) != expected:
                    raise ValueError("Checksum incorrecto")
                partial.replace(target)
                break
            except Exception:
                partial.unlink(missing_ok=True)
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
    return {
        "id": key,
        "locale": entry["language"]["code"],
        "language": entry["language"]["family"],
        "country": entry["language"]["region"],
        "quality": entry["quality"],
        "directory": str((VOICES / key).relative_to(ROOT)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Actualizar el catálogo oficial")
    parser.add_argument("--workers", type=int, default=4, help="Descargas simultáneas")
    args = parser.parse_args()
    if args.refresh or not REMOTE_INDEX.exists():
        partial = fetch(BASE + "voices.json", REMOTE_INDEX)
        json.loads(partial.read_text(encoding="utf-8"))
        partial.replace(REMOTE_INDEX)

    index = json.loads(REMOTE_INDEX.read_text(encoding="utf-8-sig"))
    downloaded, failed = [], []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = {pool.submit(download_voice, key, entry): key for key, entry in index.items()}
        for future in as_completed(futures):
            key = futures[future]
            try:
                downloaded.append(future.result())
                print("OK", key, flush=True)
            except Exception as exc:
                failed.append(key)
                print("ERROR", key, exc, flush=True)

    downloaded.sort(key=lambda voice: voice["id"])
    LOCAL_INDEX.write_text(json.dumps(downloaded, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Indexadas: {len(downloaded)}. Fallidas: {len(failed)}. Índice: {LOCAL_INDEX}")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
