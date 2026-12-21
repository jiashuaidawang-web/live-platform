#include "live_edge.hpp"
using namespace live_edge;
int main() { return (max_viewers(100,2)==50 && max_viewers(1,0)==0) ? 0 : 1; }
