import configparser
from dataclasses import dataclass
from pathlib import Path

SETTINGS_PATH = Path("settings.ini")

class settings():
    def __init__(self, simbrief_id: str = "TEST1234", ncomms: int = 2):
        self.simbrief_id = simbrief_id
        self.ncomms = ncomms

    def save_settings(self, simbrief_id: str, ncomms: int) -> None:
        self.simbrief_id = simbrief_id
        self.ncomms = ncomms

        cfg = configparser.ConfigParser()
        cfg["general"] = {
            "simbrief_id": simbrief_id,
            "ncomms": str(ncomms),
        }
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            cfg.write(f)

def load_settings(filepath: Path = SETTINGS_PATH) -> settings:
    cfg = configparser.ConfigParser()
    cfg.read(filepath, encoding="utf-8")

    simbrief_id = cfg.get("general", "simbrief_id", fallback="")
    ncomms = cfg.getint("general", "ncomms", fallback=2)

    return settings(simbrief_id=simbrief_id, ncomms=ncomms)