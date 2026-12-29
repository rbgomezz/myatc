"""Descarga modelos oficiales de Piper y conserva sus fichas de licencia."""
import hashlib
import json
from pathlib import Path
from urllib.request import urlretrieve
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parent
VOICE_DIR = ROOT / "voices"
BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/"


def main():
    index = json.loads((ROOT / "piper_voices_index.json").read_text(encoding="utf-8-sig"))
    # Una voz por locale y una segunda para español e inglés.
    selected = {}
    for key, entry in sorted(index.items(), key=lambda item: (item[1]["quality"] != "medium", item[0])):
        selected.setdefault(entry["language"]["code"], key)
    keys = list(selected.values())
    for key in ("es_ES-davefx-medium", "en_US-ryan-medium"):
        if key in index and key not in keys:
            keys.append(key)

    def download(key):
        entry = index[key]
        for remote, info in entry["files"].items():
            target = VOICE_DIR / key / Path(remote).name
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and hashlib.md5(target.read_bytes()).hexdigest() == info["md5_digest"]:
                continue
            temp = target.with_suffix(target.suffix + ".part")
            urlretrieve(BASE + quote(remote, safe="/") + "?download=true", temp)
            if hashlib.md5(temp.read_bytes()).hexdigest() != info["md5_digest"]:
                temp.unlink(missing_ok=True)
                raise ValueError(f"Checksum incorrecto: {key}")
            temp.replace(target)
        print("Descargada", key, flush=True)
        return {"id": key, "locale": entry["language"]["code"],
                "language": entry["language"]["family"],
                "country": entry["language"]["region"]}

    catalog = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for key, future in zip(keys, pool.map(download, keys)):
            catalog.append(future)
    (ROOT / "voice_catalog.json").write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()

