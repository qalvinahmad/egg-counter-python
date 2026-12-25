# Egg Counter

Counts eggs on a conveyor belt from a video file, webcam or IP camera, using classic OpenCV image processing. There is no trained model.

This is a maintained adaptation of **[EggDetection](https://github.com/harunozdemir/EggDetection) by Harun Özdemir**, which its README marks as MIT. The detection method, the settings window and `data/video2.mp4` come from that project. See [Credits](#credits) for what changed here.

![Eggs detected between the two blue lines, with the running count](docs/images/counting.png)

## How it works

1. The frame is scaled to 40% and thresholded, so bright eggs stand out from the darker belt.
2. A distance transform matched against an ellipse template splits eggs that touch.
3. Blobs outside the radius and area limits are dropped.
4. Each egg is followed from frame to frame and counted once, when its centre crosses the green line moving down.

## Install

Tested on Linux with Python 3.12.

```bash
git clone https://github.com/qalvinahmad/egg-counter-python
cd egg-counter-python
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

`PyQt5` is pinned to 5.15.11 because 5.15.12 crashed on start in testing.

## Use

```bash
python code/egg_counter_sensor.py                          # sample video, with windows
python code/egg_counter_sensor.py --no-gui                 # only print the count
python code/egg_counter_sensor.py --source data/video.mp4  # another file
python code/egg_counter_sensor.py --source 0               # webcam
```

`--source` also accepts a stream URL such as `rtsp://...`. Webcam and stream input were not tested. Press Esc in a video window to stop.

The sample prints:

```
End of the video
Egg count: 131
```

### Settings

<img src="docs/images/settings.png" width="240" alt="Settings window with border size, radius and area">

The limits are in pixels of the scaled frame, so they depend on the resolution and the camera distance. The defaults fit `data/video2.mp4`. Change them while the video runs.

## Measured counts

The reference comes from a slit-scan: the pixels on the counting line, stacked over time, so that each passing egg shows up once.

| Video | Settings | Reference | Original code | This version |
| --- | --- | --- | --- | --- |
| `video2.mp4` | defaults | 132 | 149 | 131 |
| `video.mp4` | defaults | about 415 | 117 | 54 |
| `video.mp4` | radius 4 to 30, area 50 to 1100, border 20 | about 415 | not measured | 410 |

Measured with OpenCV 4.14.0; OpenCV 4.10.0 gives 132 on `video2.mp4`. The original code was run with OpenCV 4.10.0 and frame rotation turned off. The `video.mp4` reference is approximate because the recording freezes and skips in places. The settings for each video were chosen on that same video, so expect to tune them again for a new camera.

## Limits

- The belt must move from the top of the frame to the bottom.
- It needs light eggs on a darker belt. Brown eggs were not tested.
- Wrong radius, area or border values give badly wrong counts, as the table shows.

## Tests

```bash
pip install pytest
python -m pytest
```

## Credits

Original project: [EggDetection](https://github.com/harunozdemir/EggDetection), © Harun Özdemir, 2018.

Changed in this repository:

- Eggs are tracked between frames, so one egg is no longer counted several times or missed.
- Phone videos are no longer rotated by newer OpenCV versions, which crashed the original code.
- The video source is an option instead of a fixed path, and `--no-gui` was added.
- Frames are shown through PyQt5, because `cv2.imshow` clashes with it on Linux.
- Tests and a requirements file were added; unused dependencies were removed.
