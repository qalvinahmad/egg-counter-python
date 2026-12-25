import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eggcounter.__main__ import main
from eggcounter.demo import DemoBelt
from eggcounter.grading import Shell, judge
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
    belt = DemoBelt(eggs=30, direction=direction)
    counter = run(belt)
    assert counter.direction == direction
    assert counter.count == belt.total
    assert counter.grades == belt.grades
    assert counter.conditions == belt.conditions


@pytest.mark.parametrize("seed", range(3))
def test_other_layouts(seed):
    assert run(DemoBelt(eggs=50, seed=seed), grading=False).count == 50


@pytest.mark.parametrize("line", [0.25, 0.75])
def test_line_position_does_not_change_the_count(line):
    assert run(DemoBelt(eggs=30), line=line, grading=False).count == 30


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
    assert capsys.readouterr().out == ("Eggs: 60\nGrades: AAA 40, AA 6, A 8, B 6\n"
                                       "Condition: clean 46, dirty 12, cracked 2\n")


def test_command_line_without_grading(capsys):
    assert main(["demo", "--no-window", "--no-grading"]) == 0
    assert capsys.readouterr().out == "Eggs: 60\n"


@pytest.mark.parametrize("marked, grade, condition", [
    (0, "AAA", "clean"), (0.005, "AA", "clean"), (0.02, "A", "dirty"), (0.1, "B", "dirty")])
def test_grade_follows_the_marked_share(marked, grade, condition):
    verdict = judge([Shell(marked, 0)] * 3)
    assert (verdict.grade, verdict.condition) == (grade, condition)


def test_crack_always_gives_b():
    verdict = judge([Shell(0, 1.2), Shell(0, 0), Shell(0, 1.1)])
    assert (verdict.grade, verdict.condition) == ("B", "cracked")


def test_one_bad_frame_does_not_change_the_grade():
    looks = [Shell(0, 0)] * 7
    assert judge(looks + [Shell(0.3, 0)]).grade == "AAA"
    assert judge(looks + [Shell(0, 1.5)]).condition == "clean"


def test_egg_that_was_never_fully_visible_has_no_grade():
    assert judge([]) is None


def test_missing_file():
    with pytest.raises(SystemExit) as stopped:
        main(["no-such-file.mp4", "--no-window"])
    assert stopped.value.code == 2


def test_line_must_be_inside_the_picture():
    with pytest.raises(ValueError):
        EggCounter(line=1.5)
