def outer():
    def inner():
        return 3
    return inner()
