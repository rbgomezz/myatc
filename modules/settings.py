import configparser
from pathlib import Path

SETTINGS_PATH = Path("settings.ini")


class settings:
    def __init__(
        self,
        simbrief_id: str = "TEST1234",
        ncomms: int = 2,
        pilot_lang: str = "ES",
        pilot_voice: str = "",
        manual_readback: bool = False,
    ):
        self.manual_readback = manual_readback
        self.pilot_voice = pilot_voice
        self.simbrief_id = simbrief_id
        self.ncomms = ncomms
        self.pilot_lang = pilot_lang.upper()

    def save_settings(
        self,
        simbrief_id: str,
        ncomms: int,
        pilot_lang: str | None = None,
        pilot_voice: str | None = None,
        manual_readback: bool | None = None,
    ) -> None:
        self.simbrief_id = simbrief_id
        self.ncomms = ncomms
        if pilot_lang is not None:
            self.pilot_lang = pilot_lang.upper()

        if pilot_voice is not None:
            self.pilot_voice = pilot_voice

        if manual_readback is not None:
            self.manual_readback = manual_readback

        cfg = configparser.ConfigParser()
        cfg["general"] = {
            "simbrief_id": simbrief_id,
            "ncomms": str(ncomms),
            "pilot_lang": self.pilot_lang,
            "pilot_voice": self.pilot_voice,
            "manual_readback": str(self.manual_readback),
        }
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            cfg.write(f)


def load_settings(filepath: Path = SETTINGS_PATH) -> settings:
    cfg = configparser.ConfigParser()
    cfg.read(filepath, encoding="utf-8")

    simbrief_id = cfg.get("general", "simbrief_id", fallback="")
    ncomms = cfg.getint("general", "ncomms", fallback=2)
    pilot_lang = cfg.get("general", "pilot_lang", fallback="ES").strip().upper()

    return settings(simbrief_id=simbrief_id, ncomms=ncomms, pilot_lang=pilot_lang,
                    pilot_voice=cfg.get("general", "pilot_voice", fallback=""),
                    manual_readback=cfg.getboolean("general", "manual_readback", fallback=False))