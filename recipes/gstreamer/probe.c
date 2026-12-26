#include <gst/gst.h>

int main(void) {
    const char *elements[] = {"autoaudiosink", "audiomixer", "appsrc", "appsink", "matroskademux", "vp9dec", "av1dec", "opusdec",
                              "audioconvert", "videoconvert", "playbin3"};
    if (!gst_init_check(NULL, NULL, NULL)) return 1;
    for (unsigned i = 0; i < G_N_ELEMENTS(elements); ++i) {
        GstElementFactory *factory = gst_element_factory_find(elements[i]);
        if (!factory) return 2;
        gst_object_unref(factory);
    }
    gst_deinit();
    return 0;
}
