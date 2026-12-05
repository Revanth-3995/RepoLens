class A:
    def ping(self):
        return 1
class B(A):
    pass
class C(B):
    def use(self):
        return self.ping()
