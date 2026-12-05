def wrap(f):
    return f
@wrap
def work():
    return 7
def caller():
    return work()
