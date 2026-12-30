#!/usr/bin/env python3
"""Generate crisp, flat, Goa Buildathon '27 themed Gantry logos (SVG + transparent PNG)."""

import os
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = r"c:\goa buildathon\assets"
os.makedirs(OUT_DIR, exist_ok=True)

# Exact Goa Buildathon '27 template palette
INDIGO_BG = (20, 29, 66, 255)      # #141D42
WHITE = (255, 255, 255, 255)       # #FFFFFF
SLATE = (148, 163, 184, 255)       # #94A3B8
SLATE_DARK = (71, 85, 105, 255)    # #475569
GOLD = (255, 194, 71, 255)         # #FFC247 (matches '27 & sunset)
CORAL = (255, 107, 74, 255)        # #FF6B4A (matches sunset horizon)
EMERALD = (16, 185, 129, 255)      # #10B981 (verified output)
EMERALD_DARK = (5, 150, 105, 255)  # #059669
TRANSPARENT = (0, 0, 0, 0)


def draw_beveled_rect(draw, box, cut, fill=None, outline=None, width=1):
    x1, y1, x2, y2 = box
    pts = [
        (x1 + cut, y1),
        (x2 - cut, y1),
        (x2, y1 + cut),
        (x2, y2 - cut),
        (x2 - cut, y2),
        (x1 + cut, y2),
        (x1, y2 - cut),
        (x1, y1 + cut),
    ]
    draw.polygon(pts, fill=fill)
    if outline and width > 0:
        draw.line(pts + [pts[0]], fill=outline, width=width, joint="curve")


def draw_gantry_icon(draw, ox, oy, size):
    """Draw the minimalist Goa-sunset-themed Gantry inspection beam icon.
    All coordinates scaled relative to `size` from origin (ox, oy).
    """
    s = size / 100.0

    def pt(x, y):
        return (ox + x * s, oy + y * s)

    def box(x1, y1, x2, y2):
        return (ox + x1 * s, oy + y1 * s, ox + x2 * s, oy + y2 * s)

    # Outer beveled Gantry frame legs (left & right pillars)
    # Left pillar
    draw.polygon(
        [pt(10, 18), pt(22, 18), pt(22, 84), pt(10, 84)],
        fill=WHITE,
    )
    # Left foot base
    draw.polygon(
        [pt(6, 80), pt(28, 80), pt(28, 88), pt(6, 88)],
        fill=WHITE,
    )
    # Right pillar
    draw.polygon(
        [pt(78, 18), pt(90, 18), pt(90, 84), pt(78, 84)],
        fill=WHITE,
    )
    # Right foot base
    draw.polygon(
        [pt(72, 80), pt(94, 80), pt(94, 88), pt(72, 88)],
        fill=WHITE,
    )

    # Top overhead gantry truss beam (beveled white bar)
    draw_beveled_rect(draw, box(6, 12, 94, 24), cut=4 * s, fill=WHITE)

    # Pixel-cut caution/Goa racing stripes on top beam (sunset gold + coral)
    for i, col in enumerate([GOLD, CORAL, GOLD]):
        bx = 16 + i * 11
        draw.polygon(
            [pt(bx + 3, 14.5), pt(bx + 9, 14.5), pt(bx + 6, 21.5), pt(bx, 21.5)],
            fill=col,
        )

    # Small hanging status LED dot on right side of truss
    draw.rectangle(box(76, 15.5, 84, 20.5), fill=EMERALD)

    # Central data packet (3 stacked blocks — top unverified, bottom verified!)
    # Upper unverified block (broken/dashed look — two offset slate chunks)
    draw.rectangle(box(31, 32, 51, 44), fill=SLATE)
    draw.rectangle(box(55, 32, 69, 44), fill=SLATE_DARK)
    # Tiny amber "drift" pixel floating off-axis (subtle silent failure!)
    draw.rectangle(box(65, 28, 70, 32), fill=CORAL)

    # Mid-level gantry scanning beam (sharp glowing sunset-gold rail spanning pillars)
    draw.rectangle(box(12, 49, 88, 55), fill=GOLD)
    # Coral end-caps on scanner carriage
    draw.rectangle(box(8, 46, 15, 58), fill=CORAL)
    draw.rectangle(box(85, 46, 92, 58), fill=CORAL)
    # Bright white center highlight line inside scan beam
    draw.rectangle(box(24, 51, 76, 53), fill=WHITE)

    # Lower verified block (solid, crisp emerald — aligned & clean!)
    draw_beveled_rect(draw, box(31, 61, 69, 75), cut=2.5 * s, fill=EMERALD)
    # Two subtle horizontal "verified data" pixel bars inside the emerald block
    draw.rectangle(box(37, 65.5, 53, 68.2), fill=WHITE)
    draw.rectangle(box(37, 70.0, 53, 72.2), fill=EMERALD_DARK)
    # Crisp check notch pixel accent on top-right of verified block
    draw.polygon(
        [pt(57, 67.2), pt(59.2, 69.5), pt(63.8, 64.5), pt(65.4, 66.1), pt(59.2, 72.6), pt(55.4, 68.8)],
        fill=WHITE,
    )

    # Ground rail line connecting feet
    draw.rectangle(box(6, 86, 94, 90), fill=GOLD)


def load_bold_font(size):
    candidates = [
        r"C:\Windows\Fonts\impact.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def generate_icon(transparent=False, filename="gantry-logo-icon.png"):
    scale = 2
    size = 1024 * scale
    bg = TRANSPARENT if transparent else INDIGO_BG
    img = Image.new("RGBA", (size, size), bg)
    draw = ImageDraw.Draw(img)

    if not transparent:
        # Subtle beveled Goa-template frame border around dark card preview
        draw_beveled_rect(
            draw,
            (48 * scale, 48 * scale, size - 48 * scale, size - 48 * scale),
            cut=48 * scale,
            fill=INDIGO_BG,
            outline=(148, 163, 184, 90),
            width=4 * scale,
        )

    pad = 150 * scale
    draw_gantry_icon(draw, pad, pad, size - 2 * pad)

    img = img.resize((1024, 1024), Image.Resampling.LANCZOS)
    path = os.path.join(OUT_DIR, filename)
    img.save(path)
    return path


def generate_lockup(transparent=False, filename="gantry-logo-lockup.png"):
    scale = 2
    w, h = 1800 * scale, 520 * scale
    bg = TRANSPARENT if transparent else INDIGO_BG
    img = Image.new("RGBA", (w, h), bg)
    draw = ImageDraw.Draw(img)

    if not transparent:
        draw_beveled_rect(
            draw,
            (24 * scale, 24 * scale, w - 24 * scale, h - 24 * scale),
            cut=36 * scale,
            fill=INDIGO_BG,
            outline=(255, 255, 255, 110),
            width=4 * scale,
        )
        # Signature Goa template diagonal slashes top-left
        for i in range(4):
            sx = (110 + i * 26) * scale
            draw.polygon(
                [
                    (sx + 10 * scale, 16 * scale),
                    (sx + 24 * scale, 16 * scale),
                    (sx + 12 * scale, 34 * scale),
                    (sx - 2 * scale, 34 * scale),
                ],
                fill=WHITE,
            )

    # Icon on left
    icon_size = 340 * scale
    icon_x = 120 * scale
    icon_y = (h - icon_size) // 2
    draw_gantry_icon(draw, icon_x, icon_y, icon_size)

    # Crisp divider bar
    div_x = icon_x + icon_size + 70 * scale
    draw.rectangle((div_x, 110 * scale, div_x + 6 * scale, h - 110 * scale), fill=(255, 194, 71, 220))

    # Wordmark: GANTRY (bold condensed) + sunset-gold pixel bar aligned to wordmark width
    text_x = div_x + 70 * scale
    word_font = load_bold_font(235 * scale)
    bbox = draw.textbbox((text_x, 82 * scale), "GANTRY", font=word_font)
    word_w = bbox[2] - bbox[0]
    draw.text((text_x, 82 * scale), "GANTRY", font=word_font, fill=WHITE)

    # Catchy sunset accent bar (Goa sunset strip: gold -> coral -> emerald)
    bar_y = 342 * scale
    seg1 = int(word_w * 0.64)
    seg2 = int(word_w * 0.82)
    draw.rectangle((bbox[0], bar_y, bbox[0] + seg1, bar_y + 12 * scale), fill=GOLD)
    draw.rectangle((bbox[0] + seg1, bar_y, bbox[0] + seg2, bar_y + 12 * scale), fill=CORAL)
    draw.rectangle((bbox[0] + seg2, bar_y, bbox[2], bar_y + 12 * scale), fill=EMERALD)

    # Crisp sub-tagline
    tag_font = load_bold_font(40 * scale)
    draw.text((bbox[0] + 2 * scale, 372 * scale), "VERIFY  •  REPAIR  •  SHIP", font=tag_font, fill=SLATE)

    img = img.resize((1800, 520), Image.Resampling.LANCZOS)
    path = os.path.join(OUT_DIR, filename)
    img.save(path)
    return path


def generate_svg_icon(filename="gantry-logo-icon.svg"):
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="512" height="512">
  <!-- Pillars & feet -->
  <rect x="10" y="18" width="12" height="66" fill="#FFFFFF"/>
  <rect x="6" y="80" width="22" height="8" fill="#FFFFFF"/>
  <rect x="78" y="18" width="12" height="66" fill="#FFFFFF"/>
  <rect x="72" y="80" width="22" height="8" fill="#FFFFFF"/>
  <!-- Overhead beveled gantry beam -->
  <polygon points="10,12 90,12 94,16 94,20 90,24 10,24 6,20 6,16" fill="#FFFFFF"/>
  <!-- Goa sunset stripes -->
  <polygon points="19,14.5 25,14.5 22,21.5 16,21.5" fill="#FFC247"/>
  <polygon points="30,14.5 36,14.5 33,21.5 27,21.5" fill="#FF6B4A"/>
  <polygon points="41,14.5 47,14.5 44,21.5 38,21.5" fill="#FFC247"/>
  <!-- Status LED -->
  <rect x="76" y="15.5" width="8" height="5" fill="#10B981"/>
  <!-- Unverified upper packet (split/drifted) -->
  <rect x="31" y="32" width="20" height="12" fill="#94A3B8"/>
  <rect x="55" y="32" width="14" height="12" fill="#475569"/>
  <rect x="65" y="28" width="5" height="4" fill="#FF6B4A"/>
  <!-- Scanning beam -->
  <rect x="12" y="49" width="76" height="6" fill="#FFC247"/>
  <rect x="8" y="46" width="7" height="12" fill="#FF6B4A"/>
  <rect x="85" y="46" width="7" height="12" fill="#FF6B4A"/>
  <rect x="24" y="51" width="52" height="2" fill="#FFFFFF"/>
  <!-- Verified lower packet -->
  <polygon points="33.5,61 66.5,61 69,63.5 69,72.5 66.5,75 33.5,75 31,72.5 31,63.5" fill="#10B981"/>
  <rect x="37" y="65.5" width="16" height="2.7" fill="#FFFFFF"/>
  <rect x="37" y="70" width="16" height="2.2" fill="#059669"/>
  <polygon points="57,67.2 59.2,69.5 63.8,64.5 65.4,66.1 59.2,72.6 55.4,68.8" fill="#FFFFFF"/>
  <!-- Base rail -->
  <rect x="6" y="86" width="88" height="4" fill="#FFC247"/>
</svg>
'''
    path = os.path.join(OUT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    return path


def main():
    outputs = [
        generate_icon(transparent=False, filename="gantry-logo-icon-dark.png"),
        generate_icon(transparent=True, filename="gantry-logo-icon-transparent.png"),
        generate_lockup(transparent=False, filename="gantry-logo-lockup-dark.png"),
        generate_lockup(transparent=True, filename="gantry-logo-lockup-transparent.png"),
        generate_svg_icon(filename="gantry-logo-icon.svg"),
    ]
    for p in outputs:
        print(f"Created: {p} ({os.path.getsize(p):,} bytes)")


if __name__ == "__main__":
    main()
