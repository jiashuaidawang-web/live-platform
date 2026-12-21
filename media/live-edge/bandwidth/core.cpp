#include "live_edge.hpp"
namespace live_edge {
int max_viewers(int limit_mbps, int stream_mbps) {
    if (stream_mbps <= 0 || limit_mbps <= 0) return 0;
    return limit_mbps / stream_mbps;
}
}
