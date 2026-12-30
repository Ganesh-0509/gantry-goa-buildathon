#!/usr/bin/env python3
"""Create an 8-slide blank PPTX using the Goa Buildathon '27 template background."""

import os
import shutil
from PIL import Image
from pptx import Presentation
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Inches

SRC_IMAGE = r"C:\Users\Ganesh\.gemini\antigravity\brain\449a4354-1ae9-4f82-97c6-78a84842ca31\.user_uploaded\media_1798638352727_7bab81d3.jpg"
ASSETS_DIR = r"c:\goa buildathon\assets"
DST_IMAGE = os.path.join(ASSETS_DIR, "goa-buildathon-27-template.jpg")
OUT_PATH = r"c:\goa buildathon\AgentGuard-Goa-Buildathon-2027-Template.pptx"
NUM_SLIDES = 8


def set_slide_background_image(slide, image_path: str, slide_width, slide_height) -> None:
    """Place template image full-bleed on the slide and lock it from accidental edits."""
    pic = slide.shapes.add_picture(image_path, 0, 0, width=slide_width, height=slide_height)
    pic.name = "Template Background"
    sp_tree = slide.shapes._spTree
    # Ensure it sits at the very bottom of the z-order
    sp_tree.remove(pic._element)
    sp_tree.insert(2, pic._element)
    # Add picLocks so users don't accidentally drag or resize it in PowerPoint
    c_nv_pic_pr = pic._element.find(".//" + qn("p:cNvPicPr"))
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


def main() -> None:
    os.makedirs(ASSETS_DIR, exist_ok=True)
    shutil.copy2(SRC_IMAGE, DST_IMAGE)

    with Image.open(DST_IMAGE) as img:
        width_px, height_px = img.size

    prs = Presentation()
    # Match the 20.0 x 11.25 in canvas scale used in your reference decks
    # while strictly preserving the template image aspect ratio.
    prs.slide_width = Inches(20.0)
    prs.slide_height = Inches(20.0 * (height_px / width_px))

    blank_layout = prs.slide_layouts[6]
    for _ in range(NUM_SLIDES):
        slide = prs.slides.add_slide(blank_layout)
        set_slide_background_image(slide, DST_IMAGE, prs.slide_width, prs.slide_height)

    prs.save(OUT_PATH)

    print(f"Template image: {DST_IMAGE} ({width_px}x{height_px}, ratio={width_px/height_px:.4f})")
    print(f"Slide size: {prs.slide_width.inches:.3f} x {prs.slide_height.inches:.3f} in")
    print(f"Saved: {OUT_PATH} ({os.path.getsize(OUT_PATH):,} bytes), {len(prs.slides)} blank slides")


if __name__ == "__main__":
    main()
