# Face Matching Mini Tool ( Classical & AI )

![Demo: two photos of the same person give MATCH, a different person gives NO MATCH](assets/demo.gif)

**[⬇ Download for Windows (FaceMatch.zip)](#dists)** — unzip it and run `FaceMatch.exe`. No Python needed, works offline.

- **Two methods you can switch between:** deep learning (YuNet + SFace) and plain image processing (Haar + LBP), to see why one beats the other.
- **It shows its work:** _Details_ shows the exact aligned faces that were compared and where the score lands against the threshold (Strong match / Borderline / No match).
- **Live camera:** take Face 2 with your webcam and check "is this you?".

---

A small desktop app that compares two face photos and tells you if they are the same person.
Everything runs offline on your computer.

Pick Face 1, pick Face 2 (or take it with the camera), choose method ( AI || Classic Image-Processing ), press **Compare**.
If a photo has several faces, click the one you want (the biggest is selected at first).
After comparing, the small **Details ›** link on the right opens the details window.

## Setup

Needs Python 3.12.

```
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

You can click a panel or drag a photo onto it. `Ctrl+1` / `Ctrl+2` open the file picker and `Enter` compares.

## How it works

The face models are in the `models` folder:

- **YuNet** finds the faces in each photo (if there are several, you click the one to compare).
- **SFace** turns the face into a 128-number feature vector.

The two vectors are compared with cosine similarity. A score of **0.363** or more counts as a match
(this is the threshold OpenCV recommends for SFace). To make it stricter or looser, change
`MATCH_THRESHOLD` in `config.py`.

Scores within ±0.1 of the threshold (`MATCH_MARGIN`) are called **Borderline** in the details window:
the answer is still Match or No Match, but a different photo of the same people could flip it.

### Optional: classic image processing method

The **Method** dropdown at the top switches to a version with no deep learning at all:

1. A **Haar cascade** (Viola-Jones) finds the face, and a second one finds the eyes.
2. If both eyes are found, the face is rotated so they are level.
3. The face is cut out, shrunk to 96x96, and its lighting is evened out with CLAHE.
4. **LBP** (Local Binary Patterns): every pixel gets an 8-bit code saying which of its
   8 neighbours are brighter. The face is split into an 8x8 grid and each cell becomes a
   histogram of those codes.
5. The histograms are compared with the **chi-square distance**, turned into a 0..1 similarity.
   The mirrored face is also tried, because selfie cameras often flip the photo.

A similarity of **0.62** or more counts as a match (`CLASSIC_MATCH_THRESHOLD` in `config.py`).
Unlike SFace, LBP has no standard threshold, so this one was picked from the photos in `tests/data`.

It's there to show the difference. Use the deep learning method for real results:

|                                                              | Deep learning (YuNet + SFace)            | Classic (Haar + LBP)                      |
| ------------------------------------------------------------ | ---------------------------------------- | ----------------------------------------- |
| Gap between "same" and "different" scores on the test photos | ~0.6 (same ≥ 0.75, different ≤ 0.16)     | ~0.03 (same ≥ 0.64, different ≤ 0.61)     |
| Threshold                                                    | 0.363, published by OpenCV               | 0.62, picked by hand from 6 photos        |
| Different lighting, head angle, glasses, age                 | Mostly fine                              | Often wrong                               |
| What it actually compares                                    | Identity, learned from millions of faces | Skin and edge texture                     |
| Extra files                                                  | ~37 MB of models                         | Two small XML files that ship with OpenCV |

<!-- ## Project structure

```
main.py               starts the app and connects the parts together
config.py             all settings (model paths, threshold, image size)
core/                 the logic, no GUI code
  image_loader.py     reads a photo from disk and checks it
  face_matcher.py     finds the face and compares two faces (deep learning)
  classic_matcher.py  the same two jobs with Haar + LBP (no deep learning)
  errors.py           FaceError, the one error type shown to the user
ui/                   the GUI, no face-matching logic
  main_window.py      the window, the Compare button and the result
  image_panel.py      one photo panel (pick, drop, camera, preview, face outline)
  camera_dialog.py    live webcam preview and "Take photo"
  details_dialog.py   the compared faces, score bar and Strong match / Borderline / No match
  qt_image.py         turns an OpenCV image into something Qt can show
  style.py            colors and stylesheet
```

The dependencies go one way only: `ui` uses `core`, and `core` never imports `ui` or Qt.
This means the logic can be tested without opening a window.

```
 ui/main_window ──► ui/image_panel ──► core/image_loader
        │                 │
        └────────┬────────┘
                 ▼
  core/face_matcher or core/classic_matcher  ◄── both created once in main.py from config.py
```

Both matchers have the same two methods, `find_faces(image)` and `compare(face1, face2)`, so the
window can use either one without knowing which it has. -->

<!-- ## Tests

```
pip install pytest
python -m pytest
```

The photos in `tests/data` are named `<person>_<n>`. Every pair is compared with both methods: the same person must match and different people must not.
To test more faces, add more photos there. -->

## Building an .exe

```
pip install pyinstaller
pyinstaller --windowed --name FaceMatch --add-data "models;models" main.py
```

The app ends up in `dist\FaceMatch\`. Copy the whole folder, not just the .exe.

## Models

- YuNet `face_detection_yunet_2023mar.onnx` (MIT license), from OpenCV Zoo
- SFace `face_recognition_sface_2021dec.onnx` (Apache-2.0 license), from OpenCV Zoo
- Haar cascades `haarcascade_frontalface_default.xml` and `haarcascade_eye.xml`, copied from the OpenCV package (`cv2.data.haarcascades`)

## Dists

You can get the `.exe` from the GitHub releases (download `FaceMatch.zip`) : [**Download link ⬇**](../../releases)

Some test photos to try it with (from the scikit-image and matplotlib sample data) are in [`tests/data`](tests/data).

download, extract and enjoy :))))
