#pragma once

namespace engine {
class BaseTask {
public:
    virtual int run(int x) { return x; }
    virtual int run(int x, int y) { return x + y; }
};
}
