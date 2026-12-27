from modules.settings import load_settings


class Comm:
    def __init__(self, commid: int = 1):
        self.commid = commid
        self.curr = "000.000"
        self.stby = "123.321"
        self.listening = False
        self.talking = False

    def swap(self):
        self.curr, self.stby = self.stby, self.curr
        return self.curr, self.stby, f"From state {self.commid}"

class Log:
    def __init__(self, entity: str, message: str):
        self.entity = entity
        self.message = message

class State:
    def __init__(self):
        self.comms = {1: Comm(1), 2: Comm(2)}
        self.freqs = []
        self.logs = []
        self.settings = load_settings()

    def add_log(self, entity: str, message: str):
        log_entry = Log(entity, message)
        self.logs.append(log_entry)

    def curr_freq(self) -> str:
        return self.comms[1].curr if self.comms[1].talking else self.comms[2].curr