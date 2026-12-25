import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'code'))

import egg_counter_sensor as sensor


def test_egg_is_counted_once_even_if_it_lingers_on_the_line():
    counter = sensor.LineCounter()
    for y in (80, 90, 100, 100, 101, 99, 101, 110):
        counter.update([(50, y)], lineY=100)
    assert counter.count == 1


def test_eggs_side_by_side_are_counted_separately():
    counter = sensor.LineCounter()
    for y in (90, 97, 104):
        counter.update([(50, y), (100, y), (150, y)], lineY=100)
    assert counter.count == 3


def test_egg_missed_for_a_frame_keeps_its_track():
    counter = sensor.LineCounter()
    counter.update([(50, 95)], lineY=100)
    counter.update([], lineY=100)
    counter.update([(50, 105)], lineY=100)
    assert counter.count == 1


def test_egg_that_starts_below_the_line_is_not_counted():
    counter = sensor.LineCounter()
    for y in (120, 130):
        counter.update([(50, y)], lineY=100)
    assert counter.count == 0


@pytest.mark.parametrize('text, value', [('12', 12), ('', 0), ('-', 0)])
def test_unfinished_settings_input(text, value):
    assert sensor.toInt(text) == value


def test_sample_video():
    # 132 eggs counted by hand on a slit-scan of the counting line
    assert abs(sensor.run(ROOT / 'data' / 'video2.mp4', gui=False) - 132) <= 3


def test_missing_source():
    with pytest.raises(SystemExit):
        sensor.run('does-not-exist.mp4', gui=False)
