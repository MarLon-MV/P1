# Object recognition on an Arduino Nano 33 BLE Sense with Edge Impulse

## 1. Goal

Build an object recognizer with Edge Impulse and run it on a real microcontroller. The system classifies a 96×96 colour image into one of four classes:

| Class | Description |
| --- | --- |
| `background` | empty scene, no object |
| `coin` | a coin |
| `hard_case` | a hard case |
| `pen` | a pen |

Hardware: **Arduino Nano 33 BLE Sense** (Cortex-M4F, 64 MHz, 256 KB RAM) with an **OV7675** camera module. The firmware is built with **PlatformIO**.

- Edge Impulse project: *MarLon-project-1* (project ID 1139458, impulse #1)
- Code: this repository

## 2. Dataset

All images were captured with the board's own camera (OV7675, 160×120) using the Edge Impulse firmware and [tools/capture_photos.py](tools/capture_photos.py), then uploaded to Edge Impulse.

| | |
| --- | --- |
| Total | 200 images (50 per class) |
| Training set | 160 images |
| Test set | 40 images |
| Split | 80 % / 20 % |

The dataset is available in the Edge Impulse project (shared with the teacher as a collaborator).

![Dataset in Edge Impulse](docs/edge-impulse-dataset.png)

## 3. Model

**Impulse:** image input resized to 96×96 → image processing block → classification block (4 outputs).

**Network** (Keras, trained in Edge Impulse):

| Layer | Setting |
| --- | --- |
| Input | 27,648 features (96 × 96 × 3) |
| 2D conv / pool | 16 filters, kernel size 3 |
| 2D conv / pool | 32 filters, kernel size 3 |
| Flatten | |
| Dropout | rate 0.25 |
| Output | 4 classes |

**Training settings:** 100 training cycles, learning rate 0.0005, CPU, learned optimizer off. The deployed model is the **quantized (int8)** version.

**Result on the validation set:** accuracy 100 %, loss 0.01; the confusion matrix is 100 % on the diagonal for all four classes (F1 = 1.00 for each class).

![Training settings, architecture and validation results](docs/edge-impulse-training.png)

The validation set is small (a share of the 160 training images), so a perfect score here says the classes are easy to separate on this data, not that the model will be perfect in general. The test on the real board (section 5) was added for that reason.

## 4. Deployment on the board

The model was exported as an Arduino library and compiled with the **EON™ Compiler**. Edge Impulse's estimate for this board:

| | |
| --- | --- |
| Inference time | 650 ms |
| Peak RAM | 182.9 KB |
| Flash | 106.2 KB |

![Edge Impulse deployment estimate](docs/edge-impulse-deployment.png)

### Firmware

[src/main.cpp](src/main.cpp) is a custom firmware that receives an image from the PC over USB and classifies it. This makes it possible to test the exact same photos repeatedly and compare results.

- **Protocol:** the PC sends the marker `IMG!` followed by 96×96×3 RGB bytes in chunks of 192 bytes (written in pieces of 32 bytes). The board acknowledges each chunk with `k` and answers with a `RESULT` line containing the probability of every class.
- **Memory:** the model needs about 220 KB of the 256 KB of RAM, so the firmware never stores the whole image. It reads the pixels from USB at the moment the image-processing block asks for them.
- **USB:** the board loses data on USB packets of 64 bytes or more, hence the 32-byte pieces and the acknowledgements.

### PC tools

- [tools/capture_photos.py](tools/capture_photos.py): live preview and photo capture with the board's camera (needs the Edge Impulse firmware).
- [tools/send_images.py](tools/send_images.py): sends the photos in `images/` to the board and prints, for each photo, the probability of every class and the inference time, plus a per-class summary. Option `--mode fit|crop|squash` selects how photos are resized to 96×96.

## 5. Results on the real board

Test set: 30 photos in [images/](images/) (10 per class), sent to the board with
`python tools/send_images.py images --mode squash`.

| Class | Correct |
| --- | --- |
| `coin` | 10 / 10 |
| `hard_case` | 10 / 10 |
| `pen` | 8 / 10 |
| **Total** | **28 / 30 (93 %)** |

The two `pen` misses (`pen_002`, `pen_006`) were classified as `coin` (59 % and 66 %).

### Inference time

| | Time |
| --- | --- |
| Edge Impulse estimate | 650 ms |
| Measured on the board (`-O3`) | about 1157 ms |
| Measured on the board (default `-Os`) | about 1715 ms |

The measured time is higher than the estimate, which is expected since Edge Impulse only provides an estimate. Compiling with `-O3` instead of PlatformIO's default size optimization reduced it by about 33 % (see [platformio.ini](platformio.ini)). In addition, receiving the 27,648 pixel bytes over USB takes about 2.3 s, so each photo takes about 3.4 s end to end. That USB time is a property of the test setup, not of the model.

## 6. Reproducing the project

Setup, firmware upload, photo capture and testing are described step by step in [README.md](README.md), together with the structure of the repository. The Edge Impulse screenshots used in this report are in [docs/](docs/).

## 7. Limitations and possible improvements

- Small dataset (50 images per class, one camera, a few backgrounds): the model is likely to be sensitive to lighting, distance and background.

- The inference time measured on the board (about 1157 ms) is higher than Edge Impulse's estimate (650 ms). The Edge Impulse value is only an estimate, not a measurement on this specific board and build.

## 8. Conclusion

The project reached its goal: an object recognizer trained in Edge Impulse that runs on an Arduino Nano 33 BLE Sense and correctly classifies `coin`, `hard_case` and `pen` photos.

**Edge Impulse vs. the real board**

| | Accuracy |
|---|---|
| Edge Impulse, validation set (confusion matrix) | 100 % (every class 100 %, F1 = 1.00) |
| Real board, 30 photos | 93 % (28 / 30) |

The two results are close but not identical. `coin` and `hard_case` kept 100 % on the board; the whole difference comes from `pen`, where 2 of 10 photos were classified as `coin` (with `pen` as a close second choice, 38 % and 34 %).

Likely reasons for the gap (not verified one by one):

- **The validation set is small and very similar to the training data.** All photos come from the same camera, with similar lighting and backgrounds, so a perfect score on it mostly shows that the classes are easy to separate on this data. It does not guarantee the same result on every new photo.
- **The two evaluations are not the same pipeline.** On the board the photos are resized to 96×96 and sent over USB, and the model runs in its quantized (int8) version. Small differences in the input can move a borderline prediction.
- **The sample is small.** With 30 photos, each mistake is worth 3.3 percentage points, so 100 % and 93 % are not far apart statistically.

In short, the 100 % in Edge Impulse is a good sign that the model learned the task, and the board test is the more realistic number. To improve it, the most useful step would be to add more varied photos of `pen` (different orientations, distances and positions) and retrain.
