#include "live_player.hpp"
namespace live_player {
bool valid_sample(int elapsed_ms, int stalled_ms) {
    return elapsed_ms > 0 && stalled_ms >= 0 && stalled_ms <= elapsed_ms;
}
}
