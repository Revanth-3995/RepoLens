class Box:
    def get(self):
        return 1
def caller():
    b = Box()
    return b.get()
