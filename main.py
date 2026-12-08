"""Astral Age Sprint: One Minute of Star Magic — make.fun entry.

The video (video.mp4) was made on the entrant's own machine by the
programs in this repository: generate_video.py drew the eight scenes,
generate_audio.py composed the ambient soundtrack, and build.sh cut them
into a 45-second vertical video and its stills sheet (keyframes.jpg).

This program is what make.fun runs: it copies keyframes.jpg to
/output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png) and prints that
path. The sheet is 1004 by 886 pixels and well under the 1 MiB gate.
"""

import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "keyframes.jpg"


def main() -> None:
    if not SOURCE.is_file():
        raise SystemExit(f"missing stills sheet: {SOURCE}")
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "entry.png"
    shutil.copyfile(SOURCE, target)
    if target.stat().st_size != SOURCE.stat().st_size:
        raise SystemExit("copied sheet is incomplete")
    print(f"wrote {target} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
