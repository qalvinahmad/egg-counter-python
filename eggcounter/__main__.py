import argparse
import sys

from .pipeline import EggCounter
from .source import open_source


def main(argv=None):
    parser = argparse.ArgumentParser(prog="eggcounter", description="Count eggs on a moving conveyor belt.")
    parser.add_argument("source", nargs="?", default="demo",
                        help="video file, camera number, stream URL, or 'demo' (default)")
    parser.add_argument("--direction", choices=["auto", "down", "up", "left", "right"], default="auto",
                        help="where the belt moves in the picture (default: find out)")
    parser.add_argument("--line", type=float, default=0.5, metavar="0-1",
                        help="how far along the belt eggs are counted (default: 0.5)")
    parser.add_argument("--no-window", action="store_true", help="only print the final count")
    args = parser.parse_args(argv)

    try:
        counter = EggCounter(args.direction, args.line)
        source = open_source(args.source)
    except (OSError, ValueError) as error:
        parser.exit(2, "{}\n".format(error))

    if args.no_window:
        while True:
            ok, frame = source.read()
            if not ok:
                break
            counter.feed(frame)
        source.release()
    else:
        from .window import show
        show(counter, source, args.source)
    print("Eggs: {}".format(counter.count))
    return 0


if __name__ == "__main__":
    sys.exit(main())
