"""Make a dark-mode copy of an Epitech subject/bootstrap PDF.

Colours are rewritten in the page content streams, so text stays vector and
selectable. Cover pages (first and last) are left untouched.

Usage: pdf-dark FILE.pdf [FILE.pdf ...] [-o OUTPUT.pdf] [--force]
"""
import argparse
import colorsys
import sys
import zlib
from pathlib import Path

import numpy as np
import pikepdf
from pikepdf import Name, Operator, PdfImage

BG = (0.086, 0.094, 0.118)            # page background, #16181e
FG = (0.88, 0.89, 0.91)               # body text
TERMINAL_BG = (0.02745, 0.21176, 0.25882)
FOOTER_BLUE = np.array([122, 158, 255], float)


# ---------------------------------------------------------------- colours

def gray_to_rgb(v):
    """Black -> light text, white -> page background, linear in between."""
    return tuple(FG[i] + (BG[i] - FG[i]) * v for i in range(3))


def is_terminal_bg(r, g, b):
    return max(abs(x - y) for x, y in zip((r, g, b), TERMINAL_BG)) < 0.01


def map_rgb(r, g, b):
    if is_terminal_bg(r, g, b):
        return (r, g, b)                               # already dark
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s < 0.08 or (l < 0.3 and s < 0.6):
        return gray_to_rgb(l)                          # greys, near-black text
    if l > 0.85:                                       # pastel box backgrounds
        return colorsys.hls_to_rgb(h, 0.13 + (1 - l) * 0.6, min(s, 0.45))
    return colorsys.hls_to_rgb(h, max(l, 0.68), s)     # accents, code colours


def num(x):
    return float(round(x, 4))


def recolor_page(pdf, page):
    out = []
    in_term, term_font, term_text = False, None, False
    for operands, op in pikepdf.parse_content_stream(page):
        o = str(op)

        # Track whether we are drawing inside a dark "Terminal" box, where
        # white text (g 1) must stay white instead of becoming the background.
        if o in ("rg", "RG"):
            in_term = is_terminal_bg(*(float(c) for c in operands))
            term_font, term_text = None, False
        elif in_term and o == "Tf":
            if term_font is None:
                term_font = str(operands[0])
            elif str(operands[0]) != term_font:
                in_term = False
        elif in_term and o in ("TJ", "Tj"):
            term_text = True
        elif in_term and term_text and o in ("re", "Do"):
            in_term = False

        if o in ("g", "G"):
            v = float(operands[0])
            if in_term and v == 1.0:
                out.append(([1.0], op))
            else:
                rgb = gray_to_rgb(v)
                out.append(([num(c) for c in rgb], Operator("rg" if o == "g" else "RG")))
        elif o in ("rg", "RG"):
            out.append(([num(c) for c in map_rgb(*(float(c) for c in operands))], op))
        else:
            out.append((operands, op))

    x0, y0, x1, y1 = (float(v) for v in page.MediaBox)
    background = [
        ([], Operator("q")),
        ([num(c) for c in BG], Operator("rg")),
        ([x0, y0, x1 - x0, y1 - y0], Operator("re")),
        ([], Operator("f")),
        ([], Operator("Q")),
    ]
    page.Contents = pikepdf.Stream(pdf, pikepdf.unparse_content_stream(background + out))


# ----------------------------------------------------------------- images

def write_image(obj, arr, colorspace):
    obj.write(zlib.compress(np.clip(arr, 0, 255).astype(np.uint8).tobytes()),
              filter=Name.FlateDecode)
    obj.ColorSpace = Name(colorspace)
    obj.BitsPerComponent = 8
    for key in ("/DecodeParms", "/Decode"):
        if key in obj:
            del obj[key]


def rgb_pixels(obj):
    return np.asarray(PdfImage(obj).as_pil_image().convert("RGB")).astype(float)


def recolor_page_bg(obj):
    """White page with the light-blue Epitech footer -> dark page, footer kept."""
    a = rgb_pixels(obj)
    cov = np.clip((255 - a.min(axis=2)) / (255 - FOOTER_BLUE.min()), 0, 1)[..., None]
    write_image(obj, np.array(BG) * 255 * (1 - cov) + FOOTER_BLUE * cov, "/DeviceRGB")


def dark_mask(a):
    """Dark, low-saturation pixels (text in a logo), on 0..1 RGB."""
    mx, mn = a.max(axis=2), a.min(axis=2)
    l = (mx + mn) / 2
    sat = (mx - mn) / np.maximum(1e-6, 1 - np.abs(2 * l - 1))
    return (l < 0.45) & (sat < 0.6)


def is_dark_logo(obj):
    """Transparent image whose visible pixels are mostly dark grey/navy."""
    if "/SMask" not in obj:
        return False                                   # photos etc.
    alpha = np.asarray(PdfImage(obj.SMask).as_pil_image().convert("L"))
    visible = alpha > 128
    if visible.sum() == 0:
        return False
    a = rgb_pixels(obj) / 255
    return dark_mask(a)[visible].mean() > 0.25


def recolor_logo(obj):
    a = rgb_pixels(obj) / 255
    m = dark_mask(a)
    a[m] = 1 - a[m] * 0.85
    write_image(obj, a * 255, "/DeviceRGB")


def invert_gray(obj):
    a = np.asarray(PdfImage(obj).as_pil_image().convert("L")).astype(float)
    write_image(obj, 30 + (255 - a) * (225 / 255), "/DeviceGray")


def recolor_images(pdf):
    page_ratio = None
    images = {}
    for idx, page in enumerate(pdf.pages):
        x0, y0, x1, y1 = (float(v) for v in page.MediaBox)
        page_ratio = page_ratio or (x1 - x0) / (y1 - y0)
        for name, obj in page.Resources.get("/XObject", {}).items():
            if obj.get("/Subtype") == "/Image":
                images.setdefault(obj.objgen, (str(name), obj, set()))[2].add(idx)

    changed = []
    for name, obj, pages in images.values():
        w, h = int(obj.Width), int(obj.Height)
        full_page = w >= 1000 and abs(w / h - page_ratio) < 0.01
        if 0 in pages or w == h:
            continue                                   # cover art, icons
        if full_page:
            recolor_page_bg(obj)
        elif str(obj.get("/ColorSpace")) == "/DeviceGray" and "/SMask" in obj:
            invert_gray(obj)                           # black line art / text
        elif is_dark_logo(obj):
            recolor_logo(obj)
        else:
            continue
        changed.append(name)
    return changed


# ------------------------------------------------------------------- main

def convert(src, dst):
    with pikepdf.open(src) as pdf:
        n = len(pdf.pages)
        for i, page in enumerate(pdf.pages):
            if 0 < i < n - 1:                          # keep the blue covers
                recolor_page(pdf, page)
        changed = recolor_images(pdf)
        pdf.save(dst)
    return n, changed


def main():
    ap = argparse.ArgumentParser(description="Dark-mode copy of Epitech PDFs.")
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("-o", "--output", type=Path,
                    help="output file (only with a single input)")
    ap.add_argument("-f", "--force", action="store_true",
                    help="overwrite an existing *_dark.pdf")
    args = ap.parse_args()
    if args.output and len(args.files) > 1:
        ap.error("-o only works with a single input file")

    status = 0
    for src in args.files:
        if src.stem.endswith("_dark"):
            print(f"skip  {src} (already dark)")
            continue
        dst = args.output or src.with_name(f"{src.stem}_dark.pdf")
        if dst.exists() and not args.force:
            print(f"skip  {src} ({dst.name} exists, use --force)")
            continue
        try:
            n, changed = convert(src, dst)
            print(f"ok    {dst}  ({n} pages, images: {', '.join(changed) or 'none'})")
        except Exception as e:                         # keep going on batches
            print(f"FAIL  {src}: {e}", file=sys.stderr)
            status = 1
    sys.exit(status)


if __name__ == "__main__":
    main()
