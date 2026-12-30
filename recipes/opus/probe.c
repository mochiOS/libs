#include <opus/opus.h>

int main(void) {
    int error;
    OpusDecoder *decoder = opus_decoder_create(48000, 2, &error);
    if (!decoder || error != OPUS_OK) return 1;
    const unsigned char silence[] = {0xf8, 0xff, 0xfe};
    opus_int16 pcm[960 * 2];
    int frames = opus_decode(decoder, silence, sizeof(silence), pcm, 960, 0);
    opus_decoder_destroy(decoder);
    return frames != 960;
}
