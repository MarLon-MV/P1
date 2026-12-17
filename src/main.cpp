// Inferencia de imágenes enviadas desde el PC por USB (sin cámara).
// Protocolo: el PC envía la marca "IMG!" + 96*96*3 bytes RGB (fila a fila).
// La placa responde con una línea "RESULT ..." con las probabilidades.
#include <Arduino.h>
#include <MarLon-project-1_inferencing.h>

#define MAGIC_LEN 4
static const char MAGIC[MAGIC_LEN + 1] = "IMG!";
#define IMG_W EI_CLASSIFIER_INPUT_WIDTH
#define IMG_H EI_CLASSIFIER_INPUT_HEIGHT
#define IMG_BYTES (IMG_W * IMG_H * 3)

static float features[IMG_W * IMG_H];  // cada valor = píxel RGB empaquetado (0xRRGGBB)
static uint8_t rgb[IMG_BYTES];

static int get_data(size_t offset, size_t length, float *out_ptr) {
    memcpy(out_ptr, features + offset, length * sizeof(float));
    return 0;
}

static bool wait_magic() {
    size_t matched = 0;
    while (matched < MAGIC_LEN) {
        if (!Serial.available()) continue;
        char c = Serial.read();
        if (c == MAGIC[matched]) matched++;
        else matched = (c == MAGIC[0]) ? 1 : 0;
    }
    return true;
}

static bool read_image() {
    size_t got = 0;
    uint32_t last = millis();
    while (got < IMG_BYTES) {
        int n = Serial.available();
        if (n > 0) {
            n = Serial.readBytes((char *)rgb + got, min((size_t)n, IMG_BYTES - got));
            got += n;
            last = millis();
        } else if (millis() - last > 3000) {
            return false;
        }
    }
    return true;
}

void setup() {
    Serial.begin(115200);
    while (!Serial) delay(10);
    Serial.println("READY");
}

void loop() {
    wait_magic();
    if (!read_image()) {
        Serial.println("ERROR timeout");
        return;
    }
    for (size_t i = 0; i < IMG_W * IMG_H; i++) {
        features[i] = (float)((rgb[i * 3] << 16) | (rgb[i * 3 + 1] << 8) | rgb[i * 3 + 2]);
    }

    signal_t signal;
    signal.total_length = IMG_W * IMG_H;
    signal.get_data = &get_data;

    ei_impulse_result_t result = {0};
    EI_IMPULSE_ERROR err = run_classifier(&signal, &result, false);
    if (err != EI_IMPULSE_OK) {
        Serial.print("ERROR classifier ");
        Serial.println((int)err);
        return;
    }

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
