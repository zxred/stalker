"""Check PNGs written by GameProject.exe -prometheus-light-test at native resolution."""
import argparse
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image


def measure(directory):
    shape = None
    results = {}
    failures = []

    def frame(name):
        nonlocal shape
        with Image.open(directory / (name + ".png")) as image:
            if image.format != "PNG":
                raise ValueError(f"{name} must be a lossless game capture")
            pixels = np.asarray(image.convert("RGB"), dtype=np.float32)
        if shape is None:
            shape = pixels.shape
        if pixels.shape != shape:
            raise ValueError("Viewport changed during capture")
        # Display-referred Rec. 709 luma on encoded 0..255 values, not lux or HDR radiance.
        return pixels @ np.array((.2126, .7152, .0722), dtype=np.float32)

    def crop(y, left=.46, top=.42, right=.54, bottom=.59):
        h, w = y.shape
        return y[int(top*h):int(bottom*h), int(left*w):int(right*w)]

    for location in ("wall", "seats", "booth"):
        off = frame(location + "_off")
        on = frame(location + "_on")
        a, b = float(crop(off).mean()), float(crop(on).mean())
        # A global exposure change or menu overlay must not pass as a local beam.
        def surround(y):
            return float((crop(y, .12, .33, .25, .67).mean() +
                          crop(y, .75, .33, .88, .67).mean()) * .5)
        contrast = (b-a) - (surround(on)-surround(off))
        results[location] = {"off": round(a, 2), "on": round(b, 2),
                             "gain_relative_to_sides": round(contrast, 2)}
        if b-a < 20 or contrast < 16:
            failures.append("weak or missing local illumination at " + location)

    floor = crop(frame("foyer"), .18, .75, .76, .92)
    bright = float((floor > 220).mean())
    results["foyer_floor"] = {"mean": round(float(floor.mean()), 2), "fraction_above_220": round(bright, 5)}
    if bright > .12 or not 25 < floor.mean() < 166:
        failures.append("foyer floor exposure")
    poster = crop(frame("poster"), .44, .41, .56, .60)
    clipped = float((poster > 246).mean())
    results["close_poster"] = {"mean": round(float(poster.mean()), 2), "fraction_above_246": round(clipped, 5)}
    if clipped > .12 or poster.mean() < 50:
        failures.append("close range flashlight exposure")

    return {"size": [shape[1], shape[0]], "measurements": results, "failures": failures}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", help="folder with all eight PNGs")
    args = parser.parse_args()
    directory = args.directory
    if not directory:
        root = Path(os.environ.get("LOCALAPPDATA", ".")) / "zxred/Prometheus/Screenshots"
        directory = max((x.parent for x in root.glob("*/wall_off.png")), default=None)
        if directory is None:
            parser.error("Pass a capture directory or run GameProject.exe -prometheus-light-test first.")
    report = measure(directory)
    print(json.dumps(report, indent=2))
    if report["failures"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
