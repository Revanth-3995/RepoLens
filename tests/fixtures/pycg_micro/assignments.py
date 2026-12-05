def impl():
    return 42
def caller():
    alias = impl
    return alias()
