"""Replay real asciicast v2 output without an external player."""

import argparse
import json
from pathlib import Path
import sys
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    args = parser.parse_args()
    with args.recording.open() as handle:
        header = json.loads(next(handle))
        if header.get("version") != 2:
            raise ValueError("Expected asciicast v2")
        started = time.monotonic()
        for line in handle:
            seconds, kind, text = json.loads(line)
            if kind != "o":
                continue
            time.sleep(max(0, seconds - (time.monotonic() - started)))
            sys.stdout.write(text)
            sys.stdout.flush()


if __name__ == "__main__":
    main()
