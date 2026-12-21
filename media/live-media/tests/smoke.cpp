#include "live_media.hpp"
using namespace live_media;
int main() { return (even_frame(1280,720) && !even_frame(853,480)) ? 0 : 1; }
