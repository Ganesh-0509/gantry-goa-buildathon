#!/usr/bin/env python3
"""Clean the uploaded Gantry logo PNG and place it cleanly in the top header of all 8 template slides."""

import os
import numpy as np
from PIL import Image
from pptx import Presentation
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Inches

SRC_LOGO = r"C:\Users\Ganesh\.gemini\antigravity\brain\449a4354-1ae9-4f82-97c6-78a84842ca31\.user_uploaded\media_1798642139530_5a0ede56.png"
ASSETS_DIR = r"c:\goa buildathon\assets"
CLEAN_LOGO = os.path.join(ASSETS_DIR, "gantry-logo-official.png")
TEMPLATE_BG = os.path.join(ASSETS_DIR, "goa-buildathon-27-template.jpg")
PREVIEW_ON_DARK = os.path.join(ASSETS_DIR, "gantry-logo-official-preview.png")
OUT_PPTX = r"c:\goa buildathon\Gantry-Goa-Buildathon-2027-Template.pptx"
NUM_SLIDES = 8


def clean_logo_png(src_path: str, dst_path: str) -> tuple[int, int]:
    """Remove dark border smudge artifacts and tightly crop the transparent Gantry logo."""
    im = Image.open(src_path).convert("RGBA")
    arr = np.array(im).copy()
    h, w, _ = arr.shape

    # The smudged border artifacts sit strictly in the outer band and are very dark/low-sat.
    # Zero out alpha for dark smudged pixels inside a safe outer frame margin,
    # preserving all actual logo elements (which sit well inside the image).
    margin_x = int(w * 0.045)
    margin_y = int(h * 0.14)

    # First check bounding region outside inner logo core and clear border smudges
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # Create edge mask (outer 10% left/right, outer 18% top/bottom)
    edge_mask = np.zeros((h, w), dtype=bool)
    edge_mask[:margin_y, :] = True
    edge_mask[h - margin_y :, :] = True
    edge_mask[:, :margin_x] = True
    edge_mask[:, w - margin_x :] = True

    # Also clear any very dark smoky corners that creep slightly past margin
    corner_dark = (lum < 85) & (
        (np.arange(h)[:, None] < int(h * 0.22))
        | (np.arange(h)[:, None] > int(h * 0.78))
    )
    arr[edge_mask | corner_dark, 3] = 0

    # Also remove tiny near-zero alpha haze (< 12) for cleaner edges
    arr[arr[:, :, 3] < 12, 3] = 0

    # Compute tight bounding box of real logo pixels
    ys, xs = np.where(arr[:, :, 3] > 20)
    pad = 12
    y1 = max(0, int(ys.min()) - pad)
    y2 = min(h, int(ys.max()) + pad)
    x1 = max(0, int(xs.min()) - pad)
    x2 = min(w, int(xs.max()) + pad)

    cropped = Image.fromarray(arr[y1:y2, x1:x2], mode="RGBA")
    cropped.save(dst_path)

    # Save dark preview to visually inspect
    preview = Image.new("RGBA", (cropped.width + 80, cropped.height + 80), (15, 23, 60, 255))
    preview.alpha_composite(cropped, (40, 40))
    preview.convert("RGB").save(PREVIEW_ON_DARK)

    return cropped.size


def lock_shape(shape) -> None:
    """Add picLocks so background/template elements aren't accidentally dragged."""
    c_nv_pic_pr = shape._element.find(".//" + qn("p:cNvPicPr"))
    if c_nv_pic_pr is not None:
        old_locks = c_nv_pic_pr.find(qn("a:picLocks"))
        if old_locks is not None:
            c_nv_pic_pr.remove(old_locks)
        c_nv_pic_pr.append(
            parse_xml(
                '<a:picLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                'noChangeAspect="1" noMove="1" noResize="1" noRot="1" noEditPoints="1"/>'
            )
        )


def build_template_with_logo(logo_size: tuple[int, int]) -> None:
    with Image.open(TEMPLATE_BG) as bg_img:
        bw, bh = bg_img.size

    prs = Presentation()
    prs.slide_width = Inches(20.0)
    prs.slide_height = Inches(20.0 * (bh / bw))

    lw, lh = logo_size
    logo_ratio = lw / lh

    # Top header sky bar runs roughly y = 0.20 in -> 1.95 in above the white beveled frame.
    # Right-align Gantry logo inside the safe right margin (x_end = 19.40 in), matching
    # the beveled white frame below, with balanced breathing room after "IMPACT".
    logo_h_in = 1.32
    logo_w_in = logo_h_in * logo_ratio
    right_margin_in = 19.40
    logo_x_in = right_margin_in - logo_w_in
    logo_y_in = 0.40

    blank_layout = prs.slide_layouts[6]
    for _ in range(NUM_SLIDES):
        slide = prs.slides.add_slide(blank_layout)

        # Full-bleed locked background
        bg_pic = slide.shapes.add_picture(
            TEMPLATE_BG, 0, 0, width=prs.slide_width, height=prs.slide_height
        )
        bg_pic.name = "Template Background"
        sp_tree = slide.shapes._spTree
        sp_tree.remove(bg_pic._element)
        sp_tree.insert(2, bg_pic._element)
        lock_shape(bg_pic)

        # Subtle semi-transparent dark backdrop behind logo so background birds/clouds
        # don't clash with the small tagline text.
        backdrop = slide.shapes.add_shape(
            5,  # MSO_SHAPE.ROUNDED_RECTANGLE
            Inches(logo_x_in - 0.18),
            Inches(logo_y_in - 0.08),
            Inches(logo_w_in + 0.36),
            Inches(logo_h_in + 0.16),
        )
        backdrop.name = "Gantry Logo Backdrop"
        backdrop.adjustments[0] = 0.14
        backdrop.fill.solid()
        backdrop.fill.fore_color.rgb = __import__("pptx.dml.color", fromlist=["RGBColor"]).RGBColor(10, 16, 48)
        # Set 72% opacity via OOXML srgbClr/alpha
        solid_fill = backdrop.fill._xPr.find(qn("a:solidFill"))
        srgb = solid_fill.find(qn("a:srgbClr"))
        srgb.append(
            parse_xml(
                '<a:alpha xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" val="72000"/>'
            )
        )
        backdrop.line.fill.background()
        # Disable default PowerPoint drop shadow
        sp_pr = backdrop._element.find(qn("p:spPr"))
        old_eff = sp_pr.find(qn("a:effectLst"))
        if old_eff is not None:
            sp_pr.remove(old_eff)
        sp_pr.append(
            parse_xml('<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>')
        )

        # Gantry official logo in top header bar
        logo_pic = slide.shapes.add_picture(
            CLEAN_LOGO,
            Inches(logo_x_in),
            Inches(logo_y_in),
            width=Inches(logo_w_in),
            height=Inches(logo_h_in),
        )
        logo_pic.name = "Gantry Logo"
        lock_shape(logo_pic)

    prs.save(OUT_PPTX)
    print(f"Logo cropped: {lw}x{lh} (ratio={logo_ratio:.3f})")
    print(f"Placed at: x={logo_x_in:.2f}in, y={logo_y_in:.2f}in, w={logo_w_in:.2f}in, h={logo_h_in:.2f}in")
    print(f"Saved: {OUT_PPTX} ({os.path.getsize(OUT_PPTX):,} bytes), {len(prs.slides)} slides")


if __name__ == "__main__":
    os.makedirs(ASSETS_DIR, exist_ok=True)
    size = clean_logo_png(SRC_LOGO, CLEAN_LOGO)
    build_template_with_logo(size)
