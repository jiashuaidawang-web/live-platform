#include "live_player.hpp"
using namespace live_player;
int main() { return (valid_sample(500,0) && !valid_sample(100,101)) ? 0 : 1; }
