#include "registry.hpp"

namespace util {
int format(int v) {
    return v + 100;
}
}

namespace engine {
int format(int v) {
    return v * 10;
}

int RegistryTask::run(int x) {
    return format(x);
}

int RegistryTask::run(int x, int y) {
    return format(x) + util::format(y);
}

int run_all_tasks(BaseTask* t) {
    return t->run(7) + t->run(7, 8);
}
}
