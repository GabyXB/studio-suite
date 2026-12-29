import argparse
import sys
from pathlib import Path

from .build import build, problems


def main() -> None:
    parser = argparse.ArgumentParser(prog="studio")
    commands = parser.add_subparsers(dest="command", required=True)
    b = commands.add_parser("build", help="story.json -> final.mp4")
    b.add_argument("folder", type=Path)
    b.add_argument("--check", action="store_true", help="fail if the video is not as expected")
    args = parser.parse_args()

    video, seconds = build(args.folder)
    print(f"{video} ({seconds:.1f} s)")
    if args.check:
        found = problems(video, seconds)
        if found:
            sys.exit("check failed: " + "; ".join(found))
        print("check ok")
