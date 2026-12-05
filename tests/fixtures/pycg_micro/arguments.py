def target(x):
    return x + 1
def apply(fn, v):
    return fn(v)
def caller():
    return apply(target, 5)
