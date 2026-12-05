#include <iostream>
#include "base.hpp"

namespace core {

class Worker : public BaseNode {
public:
    void run(int count) {
        tick();
        run(count, 1);
    }

    void run(int count, int step) {
        std::cout << count + step;
    }
};

}
