def on_a():
    return 1
def caller(k):
    table = {'a': on_a}
    return table[k]()
