#include <dav1d/dav1d.h>

int main(void) {
    Dav1dSettings settings;
    Dav1dContext *decoder = NULL;
    dav1d_default_settings(&settings);
    settings.n_threads = 1;
    if (dav1d_open(&decoder, &settings) < 0) return 1;
    dav1d_flush(decoder);
    dav1d_close(&decoder);
    return decoder != NULL;
}
