#include <iostream>
#include <string>
#include "base_task.hpp"

namespace engine {

class WorkerTask : public BaseTask {
public:
    int run(int x) override {
        return helper(x);
    }
    int run(int x, int y) override {
        return helper(x) + helper(y);
    }
    int helper(int v) {
        return v * 2;
    }
};

class PriorityWorker : public WorkerTask {
public:
    int run(int x) override {
        return WorkerTask::run(x) + 1;
    }
};

void audit_val(int v) {
    std::cout << v;
}

void dispatch(BaseTask* t) {
    WorkerTask w;
    PriorityWorker pw;
    int a = w.run(3);
    int b = w.run(3, 4);
    int c = w.helper(5);
    int d = pw.run(6);
    t->run(1, 2);
    audit_val(a + b + c + d);
}

}

TEST_CASE("worker runs") {
    engine::WorkerTask wt;
    wt.run(1);
    wt.run(1, 2);
    engine::audit_val(10);
}
