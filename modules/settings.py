import configparser
from pathlib import Path

SETTINGS_PATH = Path("settings.ini")


class settings:
    def __init__(
        self,
        simbrief_id: str = "TEST1234",
        ncomms: int = 2,
        pilot_lang: str = "ES",
        pilot_nationality: str = "ES",
        pilot_voice: str = "",
    ):
        self.pilot_voice = pilot_voice
        self.pilot_nationality = pilot_nationality.upper()
        self.simbrief_id = simbrief_id
        self.ncomms = ncomms
        self.pilot_lang = pilot_lang if pilot_lang in ("ES", "EN") else "ES"

    def save_settings(
        self,
        simbrief_id: str,
        ncomms: int,
        pilot_lang: str | None = None,
        pilot_nationality: str | None = None,
        pilot_voice: str | None = None,
    ) -> None:
        self.simbrief_id = simbrief_id
        self.ncomms = ncomms
        if pilot_lang is not None:
            self.pilot_lang = pilot_lang if pilot_lang in ("ES", "EN") else "ES"

        if pilot_nationality is not None:
            self.pilot_nationality = pilot_nationality.upper()

        if pilot_voice is not None:
            self.pilot_voice = pilot_voice

        cfg = configparser.ConfigParser()
        cfg["general"] = {
            "simbrief_id": simbrief_id,
            "ncomms": str(ncomms),
            "pilot_lang": self.pilot_lang,
            "pilot_nationality": self.pilot_nationality,
            "pilot_voice": self.pilot_voice,
        }
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            cfg.write(f)


def load_settings(filepath: Path = SETTINGS_PATH) -> settings:
    cfg = configparser.ConfigParser()
    cfg.read(filepath, encoding="utf-8")

    simbrief_id = cfg.get("general", "simbrief_id", fallback="")
    ncomms = cfg.getint("general", "ncomms", fallback=2)
    pilot_lang = cfg.get("general", "pilot_lang", fallback="ES").strip().upper()
    if pilot_lang not in ("ES", "EN"):
        pilot_lang = "ES"

    nationality = cfg.get("general", "pilot_nationality", fallback="ES").upper()
    return settings(simbrief_id=simbrief_id, ncomms=ncomms, pilot_lang=pilot_lang, pilot_nationality=nationality,
                    pilot_voice=cfg.get("general", "pilot_voice", fallback=""))