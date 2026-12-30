#include <vpx/vpx_decoder.h>
#include <vpx/vp8dx.h>

int main(void) {
    vpx_codec_ctx_t decoder = {0};
    vpx_codec_dec_cfg_t config = { .threads = 1 };
    if (vpx_codec_dec_init(&decoder, vpx_codec_vp9_dx(), &config, 0) != VPX_CODEC_OK)
        return 1;
    return vpx_codec_destroy(&decoder) != VPX_CODEC_OK;
}
