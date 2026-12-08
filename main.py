#!/usr/bin/env python3
"""Hand in the stills sheet of "Astral Age", a 45-second vertical pilot
for an 80s New Age space magic fantasy series.

The film itself lives in this repository as video.mp4: eight original
scenes drawn pixel by pixel in generate_video.py, an ambient score
synthesised note by note in generate_audio.py, cut together by build.sh.
Its eight stills were sampled into keyframes.jpg with the kit's own
ffmpeg commands, and this script's whole job is to deliver that sheet
to the judges: copy it to ``entry.png`` inside the output folder and
say where it landed.
"""

import os
import sys

SHEET_NAME = "keyframes.jpg"


def sheet_path() -> str:
    """Absolute path of the stills sheet shipped beside this script."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, SHEET_NAME)


def hand_in(folder: str) -> str:
    """Copy the sheet to ``entry.png`` under *folder*; return its path."""
    source = sheet_path()
    if not os.path.isfile(source):
        sys.exit(f"stills sheet not found: {source}")
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, "entry.png")
    with open(source, "rb") as src, open(target, "wb") as dst:
        while True:
            chunk = src.read(65536)
            if not chunk:
                break
            dst.write(chunk)
    if os.path.getsize(target) != os.path.getsize(source):
        sys.exit("the sheet did not copy completely")
    if os.path.getsize(target) > 1048576:
        sys.exit("the sheet is over the 1 MiB gate")
    return target


def run() -> None:
    destination = hand_in(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    print(destination)


if __name__ == "__main__":
    run()
