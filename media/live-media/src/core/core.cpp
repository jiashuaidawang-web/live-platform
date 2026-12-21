#include "live_media.hpp"
namespace live_media {
bool even_frame(int width, int height) {
    return width > 0 && height > 0 && width % 2 == 0 && height % 2 == 0;
}
}
