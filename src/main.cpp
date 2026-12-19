// Classifies images sent from the PC over USB (no camera involved).
// Protocol: the PC sends the marker "IMG!" followed by 96*96*3 RGB bytes (row by row)
// in chunks of 192 bytes (written in pieces of <=32 bytes), waiting for a 'k' from
// the board after each chunk. The board replies with a "RESULT ..." or "ERROR ..." line.
//
// The image is NOT stored in full: the model uses almost all of the RAM, so pixels
// are read from USB as the image processing block requests them.
#include <Arduino.h>
#include <MarLon-project-1_inferencing.h>

#define MAGIC_LEN 4
static const char MAGIC[MAGIC_LEN + 1] = "IMG!";
#define IMG_W EI_CLASSIFIER_INPUT_WIDTH
#define IMG_H EI_CLASSIFIER_INPUT_HEIGHT
#define IMG_BYTES (IMG_W * IMG_H * 3)
#define CHUNK 192  // must match tools/send_images.py

static size_t stream_pos;    // next expected pixel
static size_t chunk_bytes;   // bytes received in the current chunk
static bool stream_ok;

static void wait_magic() {
    size_t matched = 0;
    while (matched < MAGIC_LEN) {
        if (!Serial.available()) { delay(1); continue; }
        char c = Serial.read();
        if (c == MAGIC[matched]) matched++;
        else matched = (c == MAGIC[0]) ? 1 : 0;
    }
}

// Reads one byte from USB (with timeout) and acknowledges each full chunk with 'k'.
static bool next_byte(uint8_t *out) {
    uint32_t last = millis();
    while (!Serial.available()) {
        if (millis() - last > 3000) return false;
        delay(1);
    }
    *out = Serial.read();
    if (++chunk_bytes == CHUNK) {
        chunk_bytes = 0;
        Serial.write('k');
        Serial.flush();
    }
    return true;
}

static int get_data(size_t offset, size_t length, float *out_ptr) {
    if (!stream_ok || offset != stream_pos) {
        stream_ok = false;
        memset(out_ptr, 0, length * sizeof(float));
        return -1;
    }
    for (size_t i = 0; i < length; i++) {
        uint8_t r, g, b;
        if (!next_byte(&r) || !next_byte(&g) || !next_byte(&b)) {
            stream_ok = false;
            memset(out_ptr + i, 0, (length - i) * sizeof(float));
            return -1;
        }
        // each value = packed RGB pixel (0xRRGGBB)
        out_ptr[i] = (float)(((uint32_t)r << 16) | ((uint32_t)g << 8) | b);
    }
    stream_pos += length;
    return 0;
}

void setup() {
    Serial.begin(115200);
    while (!Serial) delay(10);
    Serial.println("READY");
}

void loop() {
    wait_magic();
    stream_pos = 0;
    chunk_bytes = 0;
    stream_ok = true;

    signal_t signal;
    signal.total_length = IMG_W * IMG_H;
    signal.get_data = &get_data;

    ei_impulse_result_t result = {0};
    EI_IMPULSE_ERROR err = run_classifier(&signal, &result, false);
    if (!stream_ok) {
        Serial.println("ERROR timeout");
        return;
    }
    if (err != EI_IMPULSE_OK) {
        Serial.print("ERROR classifier ");
        Serial.println((int)err);
        return;
    }

    // dsp_ms includes the time spent waiting for the pixels to arrive over USB
    Serial.print("TIMING dsp_ms=");
    Serial.print(result.timing.dsp);
    Serial.print(" nn_ms=");
    Serial.println(result.timing.classification);

    Serial.print("RESULT");
    for (size_t i = 0; i < EI_CLASSIFIER_LABEL_COUNT; i++) {
        Serial.print(' ');
        Serial.print(result.classification[i].label);
        Serial.print('=');
        Serial.print(result.classification[i].value, 5);
    }
    Serial.print(" time_ms=");
    Serial.println(result.timing.dsp + result.timing.classification);
}
