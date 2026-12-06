#pragma once

#include "base_task.hpp"

namespace util {
int format(int v);
}

namespace engine {
int format(int v);

class RegistryTask : public BaseTask {
public:
    int run(int x) override;
    int run(int x, int y) override;
};

int run_all_tasks(BaseTask* t);
}

#define AUDIT_WRAP(v) engine::audit_val((v))
