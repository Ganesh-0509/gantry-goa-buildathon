#!/usr/bin/env python3
"""Build Slide 1 (Hero Title + Team Placeholders) on Gantry-Goa-Buildathon-2027-Template.pptx."""

import os
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

PPTX_IN = r"c:\goa buildathon\Gantry-Goa-Buildathon-2027-Template.pptx"
PPTX_OUT = r"c:\goa buildathon\Gantry-Goa-Buildathon-2027.pptx"

# Goa Buildathon '27 Sunset + Gantry Palette
WHITE = RGBColor(255, 255, 255)
CREAM = RGBColor(248, 245, 232)
SLATE_LIGHT = RGBColor(203, 213, 225)
SLATE_MID = RGBColor(148, 163, 184)
INDIGO_CARD = RGBColor(12, 19, 52)
INDIGO_DEEP = RGBColor(8, 14, 40)
GOLD = RGBColor(255, 194, 71)
CORAL = RGBColor(255, 107, 74)
EMERALD = RGBColor(16, 185, 129)
CYAN = RGBColor(56, 189, 248)

FONT_DISPLAY = "Anton"
FONT_PIXEL = "Press Start 2P"
FONT_BODY = "Archivo"
FONT_MONO = "Space Mono"


def disable_shadow(shape) -> None:
    sp_pr = shape._element.find(qn("p:spPr"))
    if sp_pr is not None:
        old = sp_pr.find(qn("a:effectLst"))
        if old is not None:
            sp_pr.remove(old)
        sp_pr.append(
            parse_xml('<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>')
        )


def set_fill_alpha(shape, alpha_pct: int) -> None:
    """Set solid fill opacity (0..100)."""
    solid_fill = shape.fill._xPr.find(qn("a:solidFill"))
    if solid_fill is None:
        return
    srgb = solid_fill.find(qn("a:srgbClr"))
    if srgb is None:
        return
    old = srgb.find(qn("a:alpha"))
    if old is not None:
        srgb.remove(old)
    srgb.append(
        parse_xml(
            f'<a:alpha xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" val="{alpha_pct * 1000}"/>'
        )
    )


def clear_previous_content(slide) -> None:
    """Remove only non-template shapes so re-running is idempotent."""
    keep_names = {"Template Background", "Gantry Logo Backdrop", "Gantry Logo"}
    sp_tree = slide.shapes._spTree
    to_remove = [sh._element for sh in slide.shapes if sh.name not in keep_names]
    for el in to_remove:
        sp_tree.remove(el)


def add_rounded_card(slide, x, y, w, h, fill_color, alpha_pct=82, border_color=None, border_pt=1.25, radius=0.08, name="card"):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.name = name
    sh.adjustments[0] = radius
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_color
    set_fill_alpha(sh, alpha_pct)
    if border_color is not None:
        sh.line.color.rgb = border_color
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    disable_shadow(sh)
    return sh


def add_text_box(slide, x, y, w, h, text, font_name, font_size, color, bold=False, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing=1.15, name="tb"):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def build_slide_1(slide) -> None:
    clear_previous_content(slide)

    # All primary hero content sits cleanly in the wide open upper-center-right indigo sky
    # inside the beveled white frame, leaving left pixel art (palm/lighthouse/laptop)
    # and bottom-right sunset sailboat completely unobstructed.
    hero_x = 4.95
    hero_w = 13.75

    # 1. Top Track / Submission Pill
    pill = add_rounded_card(
        slide,
        x=hero_x + 2.45,
        y=2.84,
        w=8.85,
        h=0.56,
        fill_color=INDIGO_DEEP,
        alpha_pct=84,
        border_color=GOLD,
        border_pt=1.5,
        radius=0.45,
        name="s1_track_pill",
    )
    tf = pill.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r1 = p.add_run()
    r1.text = "ROUND 1 • IDEA SUBMISSION"
    r1.font.name = FONT_PIXEL
    r1.font.size = Pt(10.5)
    r1.font.color.rgb = GOLD

    r2 = p.add_run()
    r2.text = "   |   "
    r2.font.name = FONT_MONO
    r2.font.size = Pt(12)
    r2.font.color.rgb = SLATE_MID

    r3 = p.add_run()
    r3.text = "TRACK: [AI & AGENT ARCHITECTURE]"
    r3.font.name = FONT_MONO
    r3.font.size = Pt(13)
    r3.font.bold = True
    r3.font.color.rgb = WHITE

    # 2. Big Hero Headline (Anton — authentic Goa Buildathon display font!)
    tb_title = slide.shapes.add_textbox(Inches(hero_x - 0.55), Inches(3.52), Inches(hero_w + 1.10), Inches(1.85))
    tb_title.name = "s1_hero_title"
    tf = tb_title.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE

    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.line_spacing = 1.00
    r = p1.add_run()
    r.text = "STOP TRUSTING AI AGENTS."
    r.font.name = FONT_DISPLAY
    r.font.size = Pt(58)
    r.font.color.rgb = CREAM

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.space_before = Pt(4)
    p2.line_spacing = 1.00
    r_v = p2.add_run()
    r_v.text = "VERIFY THEM "
    r_v.font.name = FONT_DISPLAY
    r_v.font.size = Pt(64)
    r_v.font.color.rgb = EMERALD

    r_b = p2.add_run()
    r_b.text = "BEFORE THEY SHIP."
    r_b.font.name = FONT_DISPLAY
    r_b.font.size = Pt(64)
    r_b.font.color.rgb = GOLD

    # 3. Subtitle (Archivo — clean single line)
    add_text_box(
        slide,
        x=hero_x - 0.55,
        y=5.48,
        w=hero_w + 1.10,
        h=0.50,
        text="Real-time 2-layer verification & self-repair middleware that catches silent AI failures before production.",
        font_name=FONT_BODY,
        font_size=18,
        color=SLATE_LIGHT,
        bold=False,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
        name="s1_subtitle",
    )

    # 4. 3 Feature Chips (instant clarity in 2 seconds)
    chips = [
        ("L1  •  DETERMINISTIC ($0)", GOLD),
        ("L2  •  ADVERSARIAL LLM", CYAN),
        ("AUTO SELF-REPAIR (1 RETRY)", EMERALD),
    ]
    chip_w = 3.65
    chip_gap = 0.35
    total_chips_w = len(chips) * chip_w + (len(chips) - 1) * chip_gap
    chip_x = hero_x + (hero_w - total_chips_w) / 2
    for i, (label, accent) in enumerate(chips):
        cx = chip_x + i * (chip_w + chip_gap)
        c = add_rounded_card(
            slide,
            x=cx,
            y=6.38,
            w=chip_w,
            h=0.52,
            fill_color=INDIGO_CARD,
            alpha_pct=86,
            border_color=accent,
            border_pt=1.5,
            radius=0.30,
            name=f"s1_chip_{i+1}",
        )
        ctf = c.text_frame
        ctf.vertical_anchor = MSO_ANCHOR.MIDDLE
        cp = ctf.paragraphs[0]
        cp.alignment = PP_ALIGN.CENTER
        cr = cp.add_run()
        cr.text = label
        cr.font.name = FONT_MONO
        cr.font.size = Pt(13)
        cr.font.bold = True
        cr.font.color.rgb = accent

    # 5. Subtle divider line above Team Strip
    team_area_x = 5.65
    team_area_w = 12.15
    div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(team_area_x), Inches(7.22), Inches(team_area_w), Inches(0.025))
    div.name = "s1_team_divider"
    div.fill.solid()
    div.fill.fore_color.rgb = GOLD
    set_fill_alpha(div, 55)
    div.line.fill.background()
    disable_shadow(div)

    # 6. Team Header Label (placeholder)
    add_text_box(
        slide,
        x=team_area_x,
        y=7.34,
        w=team_area_w,
        h=0.38,
        text="TEAM:  [TEAM NAME]    •    [COLLEGE / ORGANIZATION]",
        font_name=FONT_MONO,
        font_size=14,
        color=GOLD,
        bold=True,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
        name="s1_team_header",
    )

    # 7. 4 Team Member Placeholder Cards (clear of laptop shack left & sunset sailboat right)
    members = [
        ("M1", "[Member 1 Name]", "[Backend & API]", GOLD),
        ("M2", "[Member 2 Name]", "[AI & Verification]", EMERALD),
        ("M3", "[Member 3 Name]", "[Frontend & UX]", CYAN),
        ("M4", "[Member 4 Name]", "[Testing & Pitch]", CORAL),
    ]
    card_w = 2.86
    card_gap = 0.24
    cards_y = 7.86
    card_h = 1.62
    for idx, (initials, name_ph, role_ph, accent) in enumerate(members):
        mx = team_area_x + idx * (card_w + card_gap)
        add_rounded_card(
            slide,
            x=mx,
            y=cards_y,
            w=card_w,
            h=card_h,
            fill_color=INDIGO_DEEP,
            alpha_pct=84,
            border_color=SLATE_MID,
            border_pt=1.0,
            radius=0.10,
            name=f"s1_member_card_{idx+1}",
        )

        # Colored top accent strip
        strip = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(mx + 0.14), Inches(cards_y + 0.02), Inches(card_w - 0.28), Inches(0.06)
        )
        strip.name = f"s1_member_strip_{idx+1}"
        strip.fill.solid()
        strip.fill.fore_color.rgb = accent
        strip.line.fill.background()
        disable_shadow(strip)

        # Circular initials/photo placeholder
        av = slide.shapes.add_shape(
            MSO_SHAPE.OVAL, Inches(mx + (card_w - 0.66) / 2), Inches(cards_y + 0.20), Inches(0.66), Inches(0.66)
        )
        av.name = f"s1_member_avatar_{idx+1}"
        av.fill.solid()
        av.fill.fore_color.rgb = INDIGO_CARD
        av.line.color.rgb = accent
        av.line.width = Pt(2.0)
        disable_shadow(av)
        atf = av.text_frame
        atf.vertical_anchor = MSO_ANCHOR.MIDDLE
        ap = atf.paragraphs[0]
        ap.alignment = PP_ALIGN.CENTER
        ar = ap.add_run()
        ar.text = initials
        ar.font.name = FONT_PIXEL
        ar.font.size = Pt(11.5)
        ar.font.color.rgb = accent

        # Name placeholder
        add_text_box(
            slide,
            x=mx + 0.10,
            y=cards_y + 0.92,
            w=card_w - 0.20,
            h=0.32,
            text=name_ph,
            font_name=FONT_BODY,
            font_size=14,
            color=WHITE,
            bold=True,
            align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE,
            name=f"s1_member_name_{idx+1}",
        )

        # Role placeholder
        add_text_box(
            slide,
            x=mx + 0.10,
            y=cards_y + 1.24,
            w=card_w - 0.20,
            h=0.28,
            text=role_ph,
            font_name=FONT_MONO,
            font_size=11.5,
            color=SLATE_LIGHT,
            bold=False,
            align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE,
            name=f"s1_member_role_{idx+1}",
        )

    # Small clean page indicator pill in bottom-right corner inside frame
    pg = add_rounded_card(
        slide,
        x=18.28,
        y=9.60,
        w=1.02,
        h=0.38,
        fill_color=INDIGO_DEEP,
        alpha_pct=82,
        border_color=SLATE_MID,
        border_pt=0.75,
        radius=0.35,
        name="s1_page_pill",
    )
    ptf = pg.text_frame
    ptf.vertical_anchor = MSO_ANCHOR.MIDDLE
    pp = ptf.paragraphs[0]
    pp.alignment = PP_ALIGN.CENTER
    pr = pp.add_run()
    pr.text = "01/08"
    pr.font.name = FONT_PIXEL
    pr.font.size = Pt(9.5)
    pr.font.color.rgb = CREAM


def main() -> None:
    prs = Presentation(PPTX_IN)
    build_slide_1(prs.slides[0])
    prs.save(PPTX_OUT)
    print(f"Saved Slide 1 (Goa fonts) to: {PPTX_OUT} ({os.path.getsize(PPTX_OUT):,} bytes)")


if __name__ == "__main__":
    main()
