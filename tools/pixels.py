#!/usr/bin/env python3
"""Compare unedited, lossless game captures against the six original sprites."""
import argparse
from pathlib import Path

from PIL import Image


ASSETS = Path(__file__).resolve().parents[1] / "mod/assets/polymorph/textures/gui/sprites"


def verify(directory, scale, viewer=None, dismissal=False):
    with Image.open(directory / "open.png") as shot:
        width, height = shot.size
    gui_w = (width + scale - 1) // scale
    gui_h = (height + scale - 1) // scale
    cx = (gui_w - 176) // 2 + 132
    cy = (gui_h - 166) // 2 + 43
    compared = 0
    seen = set()

    def check(name, key, left, top, tooltip=False):
        nonlocal compared
        with Image.open(directory / (name + ".png")) as capture, Image.open(ASSETS / (key + ".png")) as original:
            if capture.size != (width, height):
                raise ValueError(f"Viewport changed at {name}")
            sprite = original.convert("RGBA")
            side = 16 if key.startswith("selector_") else 25
            if sprite.size != (side, side):
                raise ValueError(f"Unexpected sprite size for {key}")
            for y in range(side):
                # The offline multiplayer join warning can cover GUI rows
                # 0..55. The lower edge of both frames is always visible.
                if dismissal and side == 25 and top + y < 56:
                    continue
                for x in range(side):
                    expected = sprite.getpixel((x, y))
                    # Ignore transparency, item art and stack counts. Tooltip
                    # placement can conceal either side of a hovered tile.
                    # EMI adds a second line. JEI can place the tip on the left.
                    if expected[3] != 255 or (side == 25 and 3 <= x <= 21 and 3 <= y <= 21):
                        continue
                    if tooltip and x >= 17 and (y <= 16 or viewer == "emi"):
                        continue
                    if tooltip and viewer == "jei" and x < 4 and y <= 16:
                        continue
                    for a in range(scale):
                        for b in range(scale):
                            pos = ((left + x) * scale + a, (top + y) * scale + b)
                            if capture.getpixel(pos)[:3] != expected[:3]:
                                raise ValueError(f"{name} does not match {key} at {pos}")
                            compared += 1
            seen.add(key)

    def strip(name, count, selected, hovered=None, shift=0):
        x0 = cx + shift + 1 - (25 * count + 1) // 2
        for i in range(count):
            if hovered is not None and i != hovered:
                continue
            key = "current_output" if i == selected else "output_button"
            if hovered == i:
                key += "_highlighted"
            check(name, key, x0 + 25 * i, cy - 56, hovered == i)

    if dismissal:
        if (width, height, scale) != (960, 540, 2):
            raise ValueError("The standalone replay uses 960×540 at GUI scale 2")
        # The visible current frame must disappear when slot zero is
        # clicked, while the selector button stays on the unchanged menu.
        for name in ("selector_ready", "dismissed"):
            check(name, "selector_button", cx - 8, cy - 30)
            with Image.open(directory / (name + ".png")) as capture:
                for x in range((cx - 24) * scale, (cx + 1) * scale):
                    for y in range(max(56, cy - 56) * scale, (cy - 31) * scale):
                        if capture.getpixel((x, y))[:3] == (14, 97, 48):
                            raise ValueError(f"Unexpected current output frame in {name}")
        strip("dismiss_open", 2, 0)
        strip("open", 2, 0)
        print(f"{width}×{height} at {scale}×, closed, open, dismissed, reopened. "
              f"{compared} exact opaque pixels")
        return

    check("closed", "selector_button", cx - 8, cy - 30)
    check("button", "selector_button_highlighted", cx - 8, cy - 30)
    strip("open", 2, 0)
    strip("current", 2, 0, 0)
    strip("hover", 2, 0, 1)
    if (directory / "book.png").exists():
        strip("book", 2, 1, shift=77)
    if (directory / "timber.png").exists():
        strip("timber", 6, 0)
        strip("warped", 6, 5)
        strip("three", 3, 0)
        strip("magenta", 3, 1, 1)
        strip("overflow", min(16, 2 * (gui_w - cx - 1) // 25), 0)
    if seen != {file.stem for file in ASSETS.glob("*.png")}:
        raise ValueError("Missing sprite coverage")
    print(f"{width}×{height} at {scale}×, {len(seen)} sprites, {compared} exact opaque pixels")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Fleet case directory containing open.png")
    parser.add_argument("--scale", type=int, required=True, choices=[2, 3, 4])
    parser.add_argument("--viewer", choices=["emi", "jei"], help="Mask the tested viewer's tooltip area")
    parser.add_argument("--dismissal", action="store_true", help="Check the standalone result-click sequence")
    args = parser.parse_args()
    verify(args.directory, args.scale, args.viewer, args.dismissal)
