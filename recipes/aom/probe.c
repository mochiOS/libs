#include <aom/aom_decoder.h>
#include <aom/aomdx.h>

int main(void) {
    aom_codec_ctx_t decoder = {0};
    aom_codec_dec_cfg_t config = {0};
    config.threads = 1;
    if (aom_codec_dec_init(&decoder, aom_codec_av1_dx(), &config, 0) != AOM_CODEC_OK)
        return 1;
    return aom_codec_destroy(&decoder) != AOM_CODEC_OK;
}
