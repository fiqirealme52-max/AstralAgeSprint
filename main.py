#!/usr/bin/env python3
"""Entry point: copy the judged keyframes sheet to the output directory."""
# Copies the keyframes sheet verbatim; the judged image is the entry.
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")

out = os.path.join(OUT, "entry.png")
os.makedirs(OUT, exist_ok=True)
shutil.copyfile(os.path.join(HERE, "keyframes.jpg"), out)
print(out)
