<p align="center"><img src="docs/images/logo.png" width="96" alt="Egg Counter icon" /></p>

# Egg Counter

A computer vision program in Python that counts and grades eggs on a moving conveyor belt, from a video file, camera or stream. Every egg gets a grade (AAA, AA, A or B) and a condition: clean, dirty or cracked. It learns the egg size and the belt direction by itself, so there is nothing to tune before the first run.

![The window with the built-in demo: every egg has its grade, and the panel shows the totals and the last marked egg](docs/images/window-1.png)

The picture shows the built-in demo, which is drawn by the program. A dashed ring is an egg on its way, a solid ring an egg that was counted. Green is clean, orange is dirty, red is cracked.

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
python -m eggcounter data/video.mp4 --no-window   # only print the result
python -m eggcounter 0                            # first camera
```

The third command prints:

```
Eggs: 417
Grades: AAA 415, AA 1, A 1, B 0
Condition: clean 416, dirty 1, cracked 0
```

| Option | Meaning |
| --- | --- |
| `--direction` | `down`, `up`, `left` or `right`. By default the program finds out. |
| `--line` | Where eggs are counted, from 0 (where they enter) to 1. Default 0.5. |
| `--no-window` | Run without a window. |
| `--no-grading` | Only count, which is faster. |

In the window you can move the counting line, set the smallest egg to accept, and pause. Stream URLs such as `rtsp://...` are accepted too. Cameras and streams were not tested.

## Tech stack

| Part | Used for |
| --- | --- |
| Python | The whole program |
| Computer vision with OpenCV | Reading video, separating eggs from the belt, measuring belt movement, finding stains and cracks |
| NumPy | Egg positions and sizes |
| PySide6 (Qt) | The desktop window |
| pytest | Tests |

It uses classic image processing. There is no trained model and no dataset.

## Grades

| Grade | Condition | Marked part of the visible shell |
| --- | --- | --- |
| AAA | clean | up to 0.2% |
| AA | clean, a speck at most | up to 0.8% |
| A | dirty | up to 1/32, about 3% |
| B | dirty | more than that |
| B | cracked | any |

These are the program's own grades for how the shell looks. They are **not official grades**. Official grading, such as the [USDA standard](https://www.ams.usda.gov/sites/default/files/media/Shell_Egg_Standard%5B1%5D.pdf), also looks at the air cell, white and yolk by shining light through the egg, which a camera above a belt cannot do. The USDA has no AAA grade, and it does not allow dirty or cracked eggs in its consumer grades. Only the 1/32 limit is borrowed from its rule for stains. The limits are at the top of `eggcounter/grading.py`.

## How it works

1. **Separate.** Lightness is split into bright eggs and dark belt. If the contrast is too low, the belt is treated as empty.
2. **Find.** Each bright pixel gets its distance to the nearest dark pixel. The peaks of that map are egg centres, also when eggs touch. Dirt and cracks that would split an egg in two are filled in first.
3. **Learn the size.** The median peak height is the typical egg size. Peaks far from it are ignored.
4. **Measure the belt.** Phase correlation gives the movement between two frames, and with it the direction.
5. **Count.** Eggs are followed using that movement. Each one counts once, when it passes the line, even if it was hidden for a few frames.
6. **Look at the shell.** Each egg is cut out and its edge is traced. A clean shell shades smoothly, so that shading is fitted and whatever is darker or differently coloured counts as a mark. A mark that is long and thin is a crack.
7. **Grade.** Eggs roll, so each one is looked at several times before the line. The second worst look decides, so that a single bad frame does not.

## Measured counts

| Video | Counted by hand | Program |
| --- | --- | --- |
| Built-in demo | 60 (known) | 60 |
| `data/video.mp4`, 61 s | about 415 | 417 |
| A second belt recording, not in this repository, 19 s | 132 | 132 |

The hand counts use an image of the counting line over time, in which every passing egg shows up once. The count for `data/video.mp4` is approximate because the recording freezes and skips in places. Two recordings are a small test: check the count on your own belt before you rely on it.

## Measured grading

| Test | Result |
| --- | --- |
| Built-in demo, 10 layouts of 60 eggs, each in 2 directions | All grade and condition totals right in 19 of 20 runs |
| `data/video.mp4`, 417 eggs | 2 marked (AA and A), both with a visible stain |
| The second recording, 132 eggs | 2 marked as dirty: one stained, one with a fly on it. About 5 eggs with tiny specks or a faint smear were missed |
| Cracks drawn on 206 real eggs | found on 205 when 35% darker than the shell, 200 at 20%, 160 at 16%, 42 at 12% |
| Stains drawn on the same eggs | 1232 of 1236 were graded dirty (6 kinds per egg, from 15% to 50% of the shell brightness) |

**Cracks were only tested with drawn lines**, because neither recording has a cracked egg. The demo was made together with the grader, so it shows that the parts work together, not how well real eggs are graded.

Grading takes about 35 ms per 1080p frame on a 4-core cloud machine, so roughly 28 frames per second.

![An egg with a stain in data/video.mp4, graded A](docs/images/window-2.png)

## Limits

- Only the side of the shell facing the camera is seen. Hairline cracks need light from behind or a sharper camera.
- A mark near the edge of an egg is ignored until the egg has rolled, because shadows of other eggs look the same.
- Eggs should be at least 28 pixels wide in the picture. Smaller ones are counted but not graded.
- It needs light eggs on a clearly darker belt. Brown eggs were not tested.
- Eggs must lie in one layer.
- The belt must move in one direction.

## Tests

```bash
pip install pytest
python -m pytest
```

## Documentation

- [Documentation](docs/README.md): features, platforms and how to try it
- [Changelog](CHANGELOG.md): what changed and when

## License

[MIT](LICENSE) for the source code and documentation. The sample files in `data/` are not covered.

## Previews

| | |
|---|---|
| ![](assets/previews/preview-1.png) | ![](assets/previews/preview-2.png) |
| ![](assets/previews/preview-3.png) | ![](assets/previews/preview-4.png) |
| ![](assets/previews/preview-5.png) | ![](assets/previews/preview-6.png) |

[Watch the demo video](assets/demo.mp4)
