#include "live_studio.hpp"
using namespace live_studio;
int main() { return (named_scene("main") && !named_scene("")) ? 0 : 1; }
