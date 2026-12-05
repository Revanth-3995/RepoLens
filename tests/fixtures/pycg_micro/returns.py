class Maker:
    def build(self):
        return 9
def make_maker() -> Maker:
    return Maker()
def caller():
    m = make_maker()
    return m.build()
