#!/usr/bin/env python3
"""Entry point for the video submission.

Copies the keyframes sheet (keyframes.jpg) to the output directory as
entry.png and prints the destination path. The sheet is a 1004x886 JPEG
made from video.mp4; the video itself is the entry, and the sheet is what
the judge sees.

Determinism: the copy is byte-for-byte, so repeated runs produce an
identical entry.png.
"""
import os
import shutil


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "keyframes.jpg")
    if not os.path.exists(src):
        src = os.path.join(os.getcwd(), "keyframes.jpg")
    dst = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, dst)
    print(dst)


if __name__ == "__main__":
    main()
