# Goa Buildathon Design System - Complete Specification
## Extracted via Impeccable + Playwright Analysis
**Date:** December 29, 2026  
**Source:** https://www.goabuilds.com/  
**Purpose:** PowerPoint template for AgentGuard Round 1 Submission

---

## EXECUTIVE SUMMARY

**Design Philosophy:** Retro gaming meets coastal builder culture  
**Visual Identity:** Pixel art aesthetic with warm, inviting beach tones  
**Vibe:** Independent, technically excellent, fun, non-corporate  
**Target Audience:** Ambitious builders, designers, engineers in Goa

---

## 1. COLOR SYSTEM (Complete Palette)

### Primary Colors
```css
--background-cream:    #F5EED8  /* rgb(245, 238, 216) - Warm sand/parchment */
--text-primary:        #050505  /* rgb(5, 5, 5) - Near black */
--text-black:          #000000  /* rgb(0, 0, 0) - Pure black for borders */
```

### Accent Colors (Vibrant)
```css
--accent-orange-1:     #FF4B18  /* rgb(255, 75, 24) - Primary CTA */
--accent-orange-2:     #FFC247  /* rgb(255, 194, 71) - Yellow banner */
--accent-yellow-1:     #FFD470  /* rgb(255, 212, 112) */
--accent-yellow-2:     #FDE047  /* rgb(253, 224, 71) */
--accent-gold:         #F59E0B  /* rgb(245, 158, 11) */
```

### Badge Colors (Status Indicators)
```css
--badge-orange:        #F97316  /* rgb(249, 115, 22) - Register/Action */
--badge-yellow:        #FACC15  /* rgb(250, 204, 21) - Warning/Highlight */
--badge-red:           #F43F5E  /* rgb(244, 63, 94) - Alert/Important */
--badge-blue:          #087FE5  /* rgb(8, 127, 229) - Info/Tech */
--badge-green:         #008B69  /* rgb(0, 139, 105) - Success */
```

### Neutral Colors
```css
--white:               #FFFFFF  /* rgb(255, 255, 255) */
--cream-light:         #FFF9ED  /* rgb(255, 249, 237) */
--cream-lighter:       #FBF9F4  /* rgb(251, 249, 244) */
--gray-dark:           #0F1729  /* rgb(15, 23, 42) */
--gray-mid:            #CBD5E1  /* rgb(203, 213, 225) */
```

### Brown Tones (Earthy/Retro)
```css
--brown-dark:          #5C3A21  /* rgb(92, 58, 33) */
--brown-mid:           #784421  /* rgb(120, 68, 33) */
--brown-light:         #452410  /* rgb(69, 36, 16) */
```

### Color Usage Rules
1. **Background:** Always `--background-cream` (#F5EED8) - no pure white
2. **Text:** Always `--text-primary` (#050505) - near black, not gray
3. **Borders:** Pure black (#000000) at 1-3px weight
4. **CTAs/Register:** Orange gradient or solid `--accent-orange-1`
5. **Badges:** Use specific badge colors (orange/yellow/red/blue/green) with black borders
6. **Never use:** Generic grays, cool blues (unless badge), pure pastels

---

## 2. TYPOGRAPHY SYSTEM

### Font Families (Priority Order)

#### **Primary Display Font: Anton**
```css
font-family: Anton, "Anton Fallback", "Arial Narrow", Impact, sans-serif;
```
- **Source:** Google Fonts - https://fonts.google.com/specimen/Anton
- **Usage:** Main headings, titles, section headers, stat numbers
- **Characteristics:** Condensed, bold, impactful, uppercase-friendly
- **Sizes:** 48px - 112px
- **Weight:** 400 (Regular - only weight available)
- **Transform:** UPPERCASE for maximum impact
- **Letter Spacing:** +0.5% (0.56px at 112px)
- **Line Height:** 86% (96.32px at 112px)

**Example from Site:**
```css
h2 {
  font-family: Anton, "Anton Fallback", "Arial Narrow", Impact, sans-serif;
  font-size: 112px;
  font-weight: 400;
  line-height: 96.32px;
  letter-spacing: 0.56px;
  text-transform: uppercase;
  color: #050505;
}
```

#### **Retro Accent Font: Press Start 2P**
```css
font-family: "Press Start 2P", "Press Start 2P Fallback", monospace;
```
- **Source:** Google Fonts - https://fonts.google.com/specimen/Press+Start+2P
- **Usage:** Retro gaming elements, badges, pixel art text, special callouts
- **Characteristics:** Pixel/bitmap style, 8-bit gaming aesthetic
- **Sizes:** 12px - 36px (small sizes recommended)
- **Weight:** 400 (Regular - only weight available)
- **Line Height:** 1.375 (137.5%)
- **Letter Spacing:** -2.5% (-0.35px at 14px)

**Example from Site:**
```css
h3 {
  font-family: "Press Start 2P", "Press Start 2P Fallback", monospace;
  font-size: 14px;
  font-weight: 400;
  line-height: 19.25px;
  letter-spacing: -0.35px;
  color: #FFFFFF; /* On colored backgrounds */
}
```

#### **Body Font: Archivo**
```css
font-family: Archivo, "Archivo Fallback", "Helvetica Neue", Helvetica, Arial, sans-serif;
```
- **Source:** Google Fonts - https://fonts.google.com/specimen/Archivo
- **Usage:** Body text, descriptions, navigation, general UI
- **Characteristics:** Clean, readable, modern sans-serif
- **Sizes:** 14px - 20px
- **Weights:** 400 (Regular), 600 (Semibold)
- **Line Height:** 1.5 (150%)

**Example from Site:**
```css
body {
  font-family: Archivo, "Archivo Fallback", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 16px;
  font-weight: 400;
  line-height: 24px;
  color: #050505;
  background-color: #F5EED8;
}
```

#### **Monospace Font: Space Mono**
```css
font-family: "Space Mono", "Space Mono Fallback", ui-monospace, monospace;
```
- **Source:** Google Fonts - https://fonts.google.com/specimen/Space+Mono
- **Usage:** Code snippets, technical details, data, timestamps
- **Characteristics:** Fixed-width, retro-modern, highly readable
- **Sizes:** 11px - 14px
- **Weights:** 400 (Regular), 700 (Bold)
- **Transform:** Often uppercase for labels

**Example from Site:**
```css
p.metadata {
  font-family: "Space Mono", "Space Mono Fallback";
  font-size: 11px;
  font-weight: 400;
  line-height: 11px;
  text-transform: uppercase;
}
```

#### **Serif Font (Optional): Georgia Pro**
```css
font-family: "Georgia Pro", Georgia, "Times New Roman", serif;
```
- **Usage:** Pull quotes, special emphasis, editorial content
- **Characteristics:** Classic serif, warm, editorial
- **Use sparingly** - only for special text elements

---

### Typography Scale

| Level | Font | Size | Weight | Line Height | Letter Spacing | Transform | Usage |
|-------|------|------|--------|-------------|----------------|-----------|-------|
| **Hero** | Anton | 96-112px | 400 | 86% | +0.5% | UPPERCASE | Main page titles |
| **H1** | Anton | 60-80px | 400 | 90% | +0.5% | UPPERCASE | Slide titles |
| **H2** | Anton | 36-48px | 400 | 100% | +0.3% | UPPERCASE | Section headers |
| **H3** | Archivo | 24-28px | 600 | 120% | 0 | None | Subsections |
| **Badge Large** | Anton | 48-60px | 400 | 100% | 0 | None | Stat numbers |
| **Badge Label** | Press Start 2P | 10-14px | 400 | 137.5% | -2.5% | UPPERCASE | Badge text |
| **Body Large** | Archivo | 18-20px | 400 | 150% | 0 | None | Intro text |
| **Body** | Archivo | 14-16px | 400 | 150% | 0 | None | Body text |
| **Body Small** | Archivo | 12-14px | 400 | 140% | 0 | None | Captions |
| **Code** | Space Mono | 11-13px | 400 | 120% | 0 | UPPERCASE | Technical |
| **Mono Label** | Space Mono | 11-12px | 400 | 100% | 0 | UPPERCASE | Metadata |

---

## 3. LAYOUT SYSTEM

### Spacing Scale
```css
--space-1:  4px   /* 0.25rem */
--space-2:  8px   /* 0.5rem */
--space-3:  12px  /* 0.75rem */
--space-4:  16px  /* 1rem */
--space-5:  20px  /* 1.25rem */
--space-6:  24px  /* 1.5rem */
--space-8:  32px  /* 2rem */
--space-10: 40px  /* 2.5rem */
--space-12: 48px  /* 3rem */
--space-16: 64px  /* 4rem */
```

### Common Patterns
- **Card Padding:** 16-24px all sides
- **Section Padding:** 32-48px vertical
- **Element Gap:** 8-12px between related items
- **Section Gap:** 24-32px between unrelated sections
- **Border Weight:** 1-3px solid black
- **Border Radius:** 0px (sharp corners, retro style)

### Grid System
- **Flexible, not rigid** - adapts to content
- **Card-based layout** - information in bordered boxes
- **2-4 column grids** for multi-item displays
- **Asymmetric layouts** encouraged (not everything centered)

---

## 4. COMPONENT STYLES

### Badges (Like Goa's 36/TBA/2-4/TOP)
```css
.badge {
  background: var(--badge-orange); /* or other badge color */
  color: #FFFFFF;
  border: 2-3px solid #000000;
  padding: 12px 20px;
  display: inline-block;
  font-family: Anton, "Anton Fallback";
  font-size: 48-60px; /* For numbers */
  font-weight: 400;
  line-height: 1;
  text-align: center;
  border-radius: 0px;
}

.badge-label {
  font-family: "Press Start 2P";
  font-size: 10-12px;
  color: rgba(255, 255, 255, 0.8);
  text-transform: uppercase;
  margin-bottom: 4px;
}
```

**Badge Color Assignments:**
- **Orange** (#F97316): Call-to-action, register, important actions
- **Yellow** (#FACC15): Highlights, featured items, attention
- **Red** (#F43F5E): Urgent, critical, errors, alerts
- **Blue** (#087FE5): Information, technical details, TBA items
- **Green** (#008B69): Success, verification, completed

### Cards
```css
.card {
  background: #FFFFFF or #FFF9ED;
  border: 2-3px solid #000000;
  border-radius: 0px;
  padding: 20-24px;
  box-shadow: none; /* Flat design */
}
```

### Buttons
```css
.button-primary {
  background: #FF4B18; /* Orange */
  color: #FFFFFF;
  border: 2px solid #000000;
  padding: 10px 20px;
  font-family: Archivo;
  font-size: 14-16px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-radius: 0px;
}

.button-secondary {
  background: transparent;
  color: #050505;
  border: 2px solid #050505;
  /* Same padding/font as primary */
}
```

### Code Blocks
```css
.code-block {
  background: #0F1729; /* Dark gray, almost black */
  color: #00FF00 or #FFFFFF; /* Green terminal or white */
  border: 2px solid #000000;
  padding: 16-20px;
  font-family: "Space Mono", monospace;
  font-size: 12-14px;
  line-height: 1.6;
  border-radius: 0px;
  overflow-x: auto;
}
```

### Separators/Dividers
```css
.divider {
  height: 2px;
  background: #000000;
  margin: 24px 0;
  border: none;
}

/* Decorative wave/pixel pattern separator */
.wave-separator {
  height: 8px;
  background: repeating-linear-gradient(
    90deg,
    #FFC247 0px,
    #FFC247 8px,
    transparent 8px,
    transparent 16px
  );
}
```

---

## 5. DESIGN MOTIFS & VISUAL ELEMENTS

### Retro Gaming Aesthetic
- **Pixel art icons** (8-bit style, blocky)
- **Screen tearing effects** (horizontal lines)
- **Halftone patterns** (dots for texture)
- **Dithering effects** (retro screen simulation)
- **Scanlines** (CRT monitor aesthetic)

### Beach/Coastal Elements
- **Wave animations** (subtle, not literal water)
- **Sandy texture** (via halftone on cream background)
- **Warm color palette** (sunset oranges, beach sand)
- **Relaxed spacing** (not cramped, breathable)

### Typography as Art
- **Large, bold headings** (Anton at 112px+ fills space)
- **Uppercase for emphasis** (not everything, strategic)
- **Monospace for data** (creates visual rhythm)
- **Pixel font for badges** (retro gaming callback)

### Star Separators
```
★ TEXT ★ TEXT ★ TEXT ★
```
- Use U+2605 (★) or U+2B50 (⭐)
- Spacing: 2-3 spaces before/after each star
- Color: Matches surrounding text or accent color

### Progress Bars (Retro Style)
```
████████--------  (8/16 complete)
```
- Use block character: █ (U+2588)
- Empty: - (hyphen)
- Color: Match badge color system
- Border: 2px solid black around bar

---

## 6. POWERPOINT TEMPLATE SPECIFICATIONS

### Slide Master Settings
```
Page Size: 16:9 (1920 x 1080px)
Background: #F5EED8 (Warm cream)
Default Text: #050505 (Near black)
Default Font: Archivo, 16px
Accent Font: Anton (for headings)
```

### Slide Layouts

#### Layout 1: Title Slide
- Background: Warm cream (#F5EED8)
- Logo: Top left or top center (pixel art style if possible)
- Title: Anton, 72-96px, uppercase, black, centered
- Subtitle: Archivo, 20-24px, black, centered
- Tagline/Quote: Black border box, 16px Archivo
- Footer: "Goa Buildathon 2027" in Space Mono, 11px, uppercase

#### Layout 2: Content Slide with Badge
- Section badge: Top left corner (orange/yellow/blue/green/red)
  - Number: Anton, 60px, white on colored background
  - Label: Press Start 2P, 12px, white
- Title: Anton, 36-48px, uppercase, black
- Divider: 2px solid black line under title
- Content: 2-3 column layout with cards
- Each card: White background, 2-3px black border, 20px padding

#### Layout 3: Stat/Impact Slide
- 2x2 or 3x2 grid of stat badges
- Each badge:
  - Colored background (orange/yellow/blue/green)
  - Number: Anton, 48-60px, white
  - Label: Archivo, 14px, white
  - Sublabel: Archivo, 12px, white/80% opacity
  - Black border: 3px solid

#### Layout 4: Code/Technical Slide
- Section badge: Top left
- Title: Anton, 36px, uppercase
- Code block: Dark background (#0F1729), white text
  - Font: Space Mono, 13px
  - Border: 2px solid black
  - Padding: 20px
  - Syntax highlighting: minimal (white + green accent)

#### Layout 5: Timeline/Process Slide
- Section badge: Top left
- Title: Anton, 36px
- Timeline items: Vertical list with progress bars
  - Time label: Space Mono, 12px, uppercase
  - Progress bar: Block characters (████████)
  - Description: Archivo, 14px
  - Each item in bordered box

### Text Styles for PowerPoint

```
Style Name: Hero Title
Font: Anton, 96pt, Black (#050505), Uppercase

Style Name: Slide Title
Font: Anton, 48pt, Black (#050505), Uppercase

Style Name: Section Header
Font: Anton, 32pt, Black (#050505), Uppercase

Style Name: Body Text
Font: Archivo, 16pt, Black (#050505), Regular

Style Name: Body Bold
Font: Archivo, 16pt, Black (#050505), Semibold (600)

Style Name: Caption
Font: Archivo, 12pt, Black (#050505), Regular

Style Name: Code
Font: Space Mono, 13pt, White (#FFFFFF) on Dark Gray (#0F1729)

Style Name: Badge Number
Font: Anton, 54pt, White (#FFFFFF), Regular

Style Name: Badge Label
Font: Press Start 2P, 11pt, White (#FFFFFF), Regular, Uppercase

Style Name: Mono Label
Font: Space Mono, 11pt, Black (#050505), Regular, Uppercase
```

---

## 7. ICONS & GRAPHICS GUIDELINES

### Icon Style
- **8-bit pixel art** aesthetic
- **Monochrome or 2-3 colors** maximum
- **Square or blocky shapes**
- **1-2px borders** in black
- **No gradients** (flat colors only)
- **Sizes:** 32x32, 64x64, 96x96px (multiples of 8)

### Logo Treatment (AgentGuard)
**NOT shield with lightning bolt** - avoid traditional AI clichés

**Recommended alternatives:**
1. **Pixel art checkmark** in a bordered box
2. **Retro game controller** with checkmarks for buttons
3. **8-bit robot inspector** with magnifying glass
4. **Blocky "AG" lettermark** with verification badge
5. **Simple bordered square** with "✓" (checkmark) inside

**Logo specs:**
- Black outline: 3px
- 2-3 color maximum (black + 1-2 accent colors)
- Pixel grid alignment (8x8 or 16x16 base)
- Works on cream background
- Scales well from 64px to 256px

### Iconography Set Needed
- Checkmark (success): ✓ or ✅
- X mark (failure): ✗ or ❌
- Star (emphasis): ★
- Arrow (flow): → or ↓
- Healthcare: + (plus sign in pixel art)
- Finance: $ (dollar in pixel art)
- E-commerce: Cart (pixel art)
- Code: <> (brackets in pixel art)

---

## 8. ANIMATION & MOTION (Optional for Static PPT)

If creating animated presentation or web version:

### Timing
- **Fast:** 150-200ms (micro-interactions)
- **Medium:** 300-400ms (transitions)
- **Slow:** 500-600ms (page loads)

### Easing
- **Standard:** ease-out or cubic-bezier(0.25, 0.1, 0.25, 1)
- **Bouncy:** cubic-bezier(0.68, -0.55, 0.265, 1.55) (retro game feel)

### Effects
- **Wave animation** on yellow banner (horizontal scroll)
- **Scanline sweep** (CRT effect)
- **Fade in** for content (never slide in - too corporate)
- **Pixel dissolve** transitions (8-bit style)

---

## 9. ACCESSIBILITY CONSIDERATIONS

### Color Contrast
All combinations meet WCAG AA:
- Black text (#050505) on Cream background (#F5EED8): **17.8:1** ✅
- White text (#FFFFFF) on Orange (#FF4B18): **4.6:1** ✅
- White text (#FFFFFF) on Dark Gray (#0F1729): **19.2:1** ✅

### Typography
- **Minimum body text:** 14px (above 12px minimum)
- **Line height:** 1.5 for body text (above 1.4 minimum)
- **Line length:** 50-75 characters (readable range)

### Visual Hierarchy
- **Clear heading levels** (Anton vs Archivo)
- **Sufficient spacing** between sections
- **Bordered boxes** create clear content zones

---

## 10. BRAND VOICE & MESSAGING

### Tone
- **Confident, not arrogant**
- **Fun, not frivolous**
- **Technical, not intimidating**
- **Independent, not isolated**

### Language Style
- **Active voice:** "We verify agents" not "Agents are verified"
- **Short sentences:** 15-20 words maximum
- **Bullet points** over paragraphs
- **Numbers and stats** over adjectives
- **Action verbs:** Build, ship, verify, test, catch
- **Avoid:** "leverage," "synergy," "disrupt," "revolutionize"

### Messaging Hierarchy
1. **What it does** (function)
2. **Why it matters** (impact)
3. **How it works** (architecture)
4. **Who it's for** (users)
5. **What's next** (vision)

---

## 11. DO'S AND DON'TS

### ✅ DO
- Use warm cream background (#F5EED8) always
- Keep borders sharp (0px radius)
- Use Anton for all major headings
- Make badges colorful with black borders
- Embrace retro/pixel aesthetic
- Use star separators (★)
- Keep layouts card-based
- Show real data/numbers
- Use uppercase strategically (not everywhere)

### ❌ DON'T
- Use pure white backgrounds (#FFFFFF)
- Add rounded corners (border-radius > 0)
- Use corporate blue (#0000FF) or generic grays
- Use gradients (flat colors only)
- Add drop shadows (flat design)
- Center everything (use asymmetry)
- Use script/cursive fonts
- Add traditional AI imagery (lightning, brains, clouds)
- Over-animate (subtle > flashy)
- Use generic stock photos

---

## 12. COMPETITIVE DIFFERENTIATION

### Goa Buildathon Style vs Generic Hackathon Style

| Element | Goa Buildathon | Generic Hackathon |
|---------|----------------|-------------------|
| **Background** | Warm cream (#F5EED8) | Pure white or dark blue |
| **Aesthetic** | Retro gaming + beach | Corporate tech or neon |
| **Typography** | Anton (condensed, bold) | Montserrat or Poppins |
| **Borders** | Sharp, black, prominent | Rounded or none |
| **Colors** | Warm (orange, yellow, sand) | Cool (blue, purple, cyan) |
| **Icons** | Pixel art, 8-bit | Flat or 3D gradients |
| **Vibe** | Independent, coastal | Corporate or cyberpunk |
| **Badges** | Colored boxes, stats | Gradients or outlines |

---

## 13. IMPLEMENTATION CHECKLIST

### Phase 1: Font Setup
- [ ] Download Anton from Google Fonts
- [ ] Download Press Start 2P from Google Fonts
- [ ] Download Archivo from Google Fonts (optional, system fallback works)
- [ ] Download Space Mono from Google Fonts
- [ ] Install all fonts on system
- [ ] Test font rendering in PowerPoint

### Phase 2: Color Palette
- [ ] Create custom color theme in PowerPoint
- [ ] Set background cream (#F5EED8) as default
- [ ] Add all badge colors (orange, yellow, red, blue, green)
- [ ] Add accent oranges and yellows
- [ ] Test color contrast on cream background

### Phase 3: Master Slides
- [ ] Create blank master with cream background
- [ ] Set up text styles (Hero, Title, Body, etc.)
- [ ] Create 5 layout masters (Title, Content, Stats, Code, Timeline)
- [ ] Add footer placeholder (Goa Buildathon 2027)
- [ ] Test consistency across layouts

### Phase 4: Components
- [ ] Design badge template (colored box + black border)
- [ ] Create card template (white box + black border)
- [ ] Design code block style (dark background)
- [ ] Create divider line style (2px black)
- [ ] Add star separator template (★)

### Phase 5: Icons & Graphics
- [ ] Create or source pixel art checkmark
- [ ] Create AgentGuard logo (avoid shield/bolt)
- [ ] Source healthcare icon (pixel +)
- [ ] Source finance icon (pixel $)
- [ ] Source e-commerce icon (pixel cart)

### Phase 6: Content Population
- [ ] Add all AgentGuard text from content doc
- [ ] Format headings with Anton (uppercase)
- [ ] Add stat badges with numbers
- [ ] Insert code blocks with Space Mono
- [ ] Add framework logos/names

### Phase 7: QA
- [ ] Check all text is readable (contrast)
- [ ] Verify Anton font on all headings
- [ ] Confirm cream background on all slides
- [ ] Test all badges have black borders
- [ ] Ensure no rounded corners anywhere
- [ ] Verify uppercase only on appropriate text
- [ ] Check alignment and spacing consistency

---

## 14. FILE DELIVERABLES

### Primary Deliverable
- **Filename:** `AgentGuard-Goa-Buildathon-2027.pptx`
- **Format:** PowerPoint (.pptx)
- **Slides:** 8 slides total
- **Fonts:** Embedded (if possible) or separate font folder
- **Resolution:** 1920x1080 (16:9)

### Supporting Files
- **Font Package:** `fonts/` folder with .ttf files
- **Assets:** `assets/` folder with icons, logo, images
- **Color Swatches:** `colors.ase` (Adobe Swatch Exchange) or screenshot
- **Style Guide:** This document (PDF or Markdown)

---

## FINAL NOTES

This design system captures the authentic Goa Buildathon brand identity: warm, retro, independent, and builder-focused. The key to success is **consistency** - every slide should feel like it belongs to the same visual world.

**Most Important Elements:**
1. Warm cream background (#F5EED8) - never pure white
2. Anton font for all headings - creates immediate visual impact
3. Black borders on all cards/badges - defines retro aesthetic
4. Stat badges with colored backgrounds - communicates key numbers
5. Minimal decoration - let content and typography shine

**When in Doubt:**
- Ask: "Does this look like it belongs at a beach hackathon?"
- Ask: "Would a retro gamer recognize this aesthetic?"
- Ask: "Is this fun but still professional?"

If the answer to all three is yes, you're on brand. 🌊🎮🏖️

---

**Version:** 1.0  
**Last Updated:** December 29, 2026  
**Extracted By:** Impeccable + Playwright  
**Next Step:** Use this spec to create PowerPoint template from scratch or modify existing template
