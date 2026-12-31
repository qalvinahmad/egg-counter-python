# Egg Counter documentation

Computer vision program in Python that counts and grades eggs on a moving conveyor belt from a video file, camera or stream. Every egg is counted once and gets a grade (AAA, AA, A or B) and a condition: clean, dirty or cracked. It learns the egg size and belt direction by itself and uses classic OpenCV image processing, without a trained model. In two belt recordings it counted 132 of 132 eggs and 417 against about 415 counted by hand. The grades describe how the shell looks and are not official grades; crack detection was tested with drawn cracks only.

## Contents

- [Try it](#try-it)
- [Features](#features)
- [Platforms and technology](#platforms-and-technology)
- [Source code](#source-code)

## Try it

- To install it yourself, follow the steps in the [README](../README.md).
- Watch the [promo video](../assets/demo.mp4).
- See the screenshots in the [README](../README.md).

## Features

- Grades every egg AAA, AA, A or B by how much of the visible shell is marked
- Shows the condition: clean, dirty or cracked
- Looks at each egg several times as it rolls, so one bad frame does not decide
- Learns the egg size from the video, with nothing to tune before the first run
- Finds the belt direction: down, up, left or right
- Separates touching eggs and follows each one, so it counts once even if hidden for a few frames
- Window with a grade on every egg, totals, and a picture of the last marked egg
- Command line mode that only prints the result
- Built-in demo belt with known eggs and conditions, also used by the tests

## Platforms and technology

| | |
|---|---|
| Version | 0.1.0 |
| Category | IoT & Hardware |
| Platforms | Linux |
| Built with | Python, Computer Vision, OpenCV, NumPy, PySide6 (Qt) |

## Source code

The source code is in this repository. [How it works](../README.md#how-it-works) explains the main steps.

Changes are listed in the [changelog](../CHANGELOG.md).
