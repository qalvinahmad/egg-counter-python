import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eggcounter.__main__ import main
from eggcounter.demo import DemoBelt
from eggcounter.pipeline import EggCounter
from eggcounter.tracker import PassCounter


def run(source, **options):
    counter = EggCounter(**options)
    while True:
        ok, frame = source.read()
        if not ok:
            return counter
        counter.feed(frame)


@pytest.mark.parametrize("direction", ["down", "up", "left", "right"])
def test_demo_count_and_direction(direction):
    belt = DemoBelt(eggs=40, direction=direction)
    counter = run(belt)
    assert counter.direction == direction
    assert counter.count == belt.total


@pytest.mark.parametrize("seed", range(3))
def test_other_layouts(seed):
    assert run(DemoBelt(eggs=50, seed=seed)).count == 50


@pytest.mark.parametrize("line", [0.25, 0.75])
def test_line_position_does_not_change_the_count(line):
    assert run(DemoBelt(eggs=30), line=line).count == 30


def past_100(x, y):
    return y >= 100


def test_egg_resting_on_the_line_counts_once():
    passes = PassCounter()
    for y in (90, 99, 101, 99, 101, 110):
        passes.update([(50, y)], (0, 0), 15, past_100)
    assert passes.count == 1


def test_egg_hidden_while_crossing_is_counted():
    passes = PassCounter()
    passes.update([(50, 90)], (0, 0), 5, past_100)
    passes.update([], (0, 10), 5, past_100)
    passes.update([(50, 110)], (0, 10), 5, past_100)
    assert passes.count == 1


def test_egg_first_seen_after_the_line_is_not_counted():
    passes = PassCounter()
    passes.update([(50, 120)], (0, 0), 15, past_100)
    passes.update([(50, 130)], (0, 10), 15, past_100)
    assert passes.count == 0


def test_command_line(capsys):
    assert main(["demo", "--no-window"]) == 0
    assert capsys.readouterr().out == "Eggs: 60\n"


def test_missing_file():
    with pytest.raises(SystemExit) as stopped:
        main(["no-such-file.mp4", "--no-window"])
    assert stopped.value.code == 2


def test_line_must_be_inside_the_picture():
    with pytest.raises(ValueError):
        EggCounter(line=1.5)
