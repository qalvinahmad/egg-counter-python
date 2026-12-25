# Egg Counter

A computer vision program in Python that counts eggs on a moving conveyor belt, from a video file, camera or stream. It learns the egg size and the belt direction by itself, so there is nothing to tune before the first run.

![The window with the built-in demo: yellow dots are eggs on their way, green dots are counted](docs/images/window-1.png)

The picture shows the built-in demo, which is drawn by the program.

## Install

Tested on Linux with Python 3.13.

```bash
git clone https://github.com/qalvinahmad/egg-counter-python
cd egg-counter-python
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Use

```bash
python -m eggcounter                              # built-in demo with 60 eggs
python -m eggcounter data/video.mp4               # a video file
python -m eggcounter data/video.mp4 --no-window   # only print the count
python -m eggcounter 0                            # first camera
```

The third command prints:

```
Eggs: 417
```

| Option | Meaning |
| --- | --- |
| `--direction` | `down`, `up`, `left` or `right`. By default the program finds out. |
| `--line` | Where eggs are counted, from 0 (where they enter) to 1. Default 0.5. |
| `--no-window` | Run without a window. |

In the window you can move the counting line, set the smallest egg to accept, and pause. Stream URLs such as `rtsp://...` are accepted too. Cameras and streams were not tested.

## Tech stack

| Part | Used for |
| --- | --- |
| Python | The whole program |
| Computer vision with OpenCV | Reading video, separating eggs from the belt, measuring belt movement |
| NumPy | Egg positions and sizes |
| PySide6 (Qt) | The desktop window |
| pytest | Tests |

It uses classic image processing. There is no trained model and no dataset.

## How it works

1. **Separate.** Lightness is split into bright eggs and dark belt. If the contrast is too low, the belt is treated as empty.
2. **Find.** Each bright pixel gets its distance to the nearest dark pixel. The peaks of that map are egg centres, also when eggs touch.
3. **Learn the size.** The median peak height is the typical egg size. Peaks far from it are ignored.
4. **Measure the belt.** Phase correlation gives the movement between two frames, and with it the direction.
5. **Count.** Eggs are followed using that movement. Each one counts once, when it passes the line, even if it was hidden for a few frames.

## Measured counts

| Video | Counted by hand | Program |
| --- | --- | --- |
| Built-in demo | 60 (known) | 60 |
| `data/video.mp4`, 61 s | about 415 | 417 |
| A second belt recording, not in this repository, 19 s | 132 | 132 |

The hand counts use an image of the counting line over time, in which every passing egg shows up once. The count for `data/video.mp4` is approximate because the recording freezes and skips in places. Two recordings are a small test: check the count on your own belt before you rely on it.

## Limits

- It needs light eggs on a clearly darker belt. Brown eggs were not tested.
- Eggs must lie in one layer.
- The belt must move in one direction.

## Tests

```bash
pip install pytest
python -m pytest
```
