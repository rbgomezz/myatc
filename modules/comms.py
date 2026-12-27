class commMod():
    def __init__(self):
        # Frecuencias
        self.curr = 000.000
        self.stby = 123.321
        # Si está activo o no
        self.active = False

    def switchfreq(self):
        _active = self.active
        _stby = self.stby
        self.active = _stby
        self.stby = _active