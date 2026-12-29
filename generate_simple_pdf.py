#!/usr/bin/env python3
"""
AgentGuard Simple Explanation PDF Generator
For anyone to understand - no tech background needed
"""

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

def create_simple_pdf():
    """Generate the simple explanation PDF"""
    filename = "AgentGuard-Simple-Explanation.pdf"
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        rightMargin=0.75*inch,
        leftMargin=0.75*inch,
        topMargin=0.75*inch,
        bottomMargin=0.75*inch
    )

    # Container for content
    story = []

    # Styles
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#050505'),
        spaceAfter=12,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )

    heading1_style = ParagraphStyle(
        'CustomHeading1',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#050505'),
        spaceAfter=10,
        spaceBefore=15,
        fontName='Helvetica-Bold'
    )

    heading2_style = ParagraphStyle(
        'CustomHeading2',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#050505'),
        spaceAfter=8,
        spaceBefore=10,
        fontName='Helvetica-Bold'
    )

    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['BodyText'],
        fontSize=11,
        textColor=colors.HexColor('#050505'),
        spaceAfter=10,
        leading=14,
        alignment=TA_JUSTIFY
    )

    bullet_style = ParagraphStyle(
        'CustomBullet',
        parent=styles['BodyText'],
        fontSize=10,
        textColor=colors.HexColor('#050505'),
        leftIndent=20,
        spaceAfter=5,
        leading=13
    )

    # Title Page
    story.append(Spacer(1, 0.5*inch))
    story.append(Paragraph("AgentGuard", title_style))
    story.append(Paragraph("<i>Simple Explanation for Everyone</i>", ParagraphStyle(
        'subtitle',
        parent=styles['Normal'],
        fontSize=14,
        textColor=colors.HexColor('#050505'),
        alignment=TA_CENTER,
        spaceAfter=20
    )))
    story.append(Spacer(1, 0.3*inch))

    # Create colored box
    story.append(Paragraph(
        '<para backColor="#FFC247" borderColor="#000000" borderWidth="2" borderPadding="10">'
        '<b>"No Tech Background? No Problem!"</b><br/>'
        'This document explains AgentGuard using<br/>'
        'everyday examples anyone can understand.'
        '</para>',
        ParagraphStyle(
            'tagline',
            parent=styles['Normal'],
            fontSize=12,
            textColor=colors.HexColor('#050505'),
            alignment=TA_CENTER,
            spaceAfter=20
        )
    ))

    story.append(Spacer(1, 0.3*inch))
    story.append(Paragraph("Goa Buildathon 2027 | Best AI & Agent Architecture", ParagraphStyle(
        'footer',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#050505'),
        alignment=TA_CENTER
    )))

    story.append(PageBreak())

    # THE PROBLEM
    story.append(Paragraph("1. THE PROBLEM (In Simple Words)", heading1_style))
    story.append(Spacer(1, 0.2*inch))

    story.append(Paragraph("<b>Imagine This Scenario:</b>", heading2_style))
    story.append(Paragraph(
        "You order a pizza online. The delivery app says: "
        "<b>\"Order complete! Pizza delivered!\"</b> "
        "But when you check... <b>your pizza never arrived</b>. "
        "The app THINKS it did its job correctly, but it actually FAILED.",
        body_style
    ))

    story.append(Paragraph("<b>This Happens With AI Agents Every Day</b>", heading2_style))
    story.append(Paragraph(
        "<b>What are AI Agents?</b> Think of them as <b>robot assistants</b> that do tasks for companies:",
        body_style
    ))
    story.append(Paragraph("• Extract patient emails from hospital records", bullet_style))
    story.append(Paragraph("• Match payments across bank accounts", bullet_style))
    story.append(Paragraph("• Check product prices on e-commerce sites", bullet_style))

    story.append(Spacer(1, 0.1*inch))
    story.append(Paragraph(
        "<b>The Problem:</b> These robot assistants often say \"Task complete!\" "
        "when they actually <b>made mistakes</b>.",
        body_style
    ))

    story.append(PageBreak())

    # REAL EXAMPLES
    story.append(Paragraph("2. REAL EXAMPLES FROM COMPANIES", heading1_style))
    story.append(Spacer(1, 0.2*inch))

    # Example 1: Hospital
    story.append(Paragraph("<b>Example 1: Hospital (Healthcare)</b>", heading2_style))
    story.append(Paragraph(
        "<b>Task:</b> Extract all patient emails from a PDF",
        body_style
    ))
    story.append(Paragraph(
        "• <b>Robot says:</b> \"Found 47 emails, all done!\"<br/>"
        "• <b>Reality:</b> There were actually 51 emails in the document<br/>"
        "• <b>Result:</b> 4 patients never got their appointment reminders",
        body_style
    ))
    story.append(Paragraph(
        "<b>Why This Matters:</b> Missed appointments → Delayed treatments → Bad patient care",
        body_style
    ))
    story.append(Spacer(1, 0.2*inch))

    # Example 2: Bank
    story.append(Paragraph("<b>Example 2: Bank (Fintech)</b>", heading2_style))
    story.append(Paragraph(
        "<b>Task:</b> Match all transactions across 3 payment systems",
        body_style
    ))
    story.append(Paragraph(
        "• <b>Robot says:</b> \"All transactions matched!\"<br/>"
        "• <b>Reality:</b> $1,200 was counted twice (duplicate charge)<br/>"
        "• <b>Result:</b> Company loses $1,200 or customer gets overcharged",
        body_style
    ))
    story.append(Paragraph(
        "<b>Why This Matters:</b> Financial errors → Lost money → Angry customers → Legal issues",
        body_style
    ))
    story.append(Spacer(1, 0.2*inch))

    # Example 3: E-commerce
    story.append(Paragraph("<b>Example 3: Online Store (E-commerce)</b>", heading2_style))
    story.append(Paragraph(
        "<b>Task:</b> Validate 1,000 product prices are correct",
        body_style
    ))
    story.append(Paragraph(
        "• <b>Robot says:</b> \"1,000 products validated!\"<br/>"
        "• <b>Reality:</b> 50 products had wrong prices<br/>"
        "• <b>Result:</b> Customers buy products at wrong prices",
        body_style
    ))
    story.append(Paragraph(
        "<b>Why This Matters:</b> Wrong prices → Lost revenue → Customer complaints → Reputation damage",
        body_style
    ))

    story.append(PageBreak())

    # THE SOLUTION
    story.append(Paragraph("3. THE SOLUTION: AgentGuard", heading1_style))
    story.append(Spacer(1, 0.2*inch))

    # Analogy 1
    story.append(Paragraph("<b>Real-Life Analogy #1: Quality Inspector at a Factory</b>", heading2_style))

    # Create a simple table to show before/after
    before_after_data = [
        ['WITHOUT AgentGuard', 'WITH AgentGuard'],
        [
            'Worker makes chairs → Says "All good!" → Chairs shipped\n(Some chairs have loose legs)',
            'Worker makes chairs → Inspector checks EVERY chair → Only perfect chairs shipped\n(Loose legs caught BEFORE leaving)'
        ]
    ]

    table = Table(before_after_data, colWidths=[3*inch, 3*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#FFC247')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#050505')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (0, 1), colors.HexColor('#F43F5E')),
        ('BACKGROUND', (1, 1), (1, 1), colors.HexColor('#008B69')),
        ('GRID', (0, 0), (-1, -1), 2, colors.black),
        ('BOX', (0, 0), (-1, -1), 2, colors.black),
    ]))
    story.append(table)
    story.append(Spacer(1, 0.3*inch))

    # Analogy 2
    story.append(Paragraph("<b>Real-Life Analogy #2: Teacher Grading Papers</b>", heading2_style))
    story.append(Paragraph(
        "<b>WITHOUT AgentGuard:</b> Student submits homework → Student says \"I got 100%!\" "
        "→ Teacher believes them (Student actually made mistakes, never corrected)",
        body_style
    ))
    story.append(Paragraph(
        "<b>WITH AgentGuard:</b> Student submits homework → Teacher GRADES the homework → "
        "Real score revealed (Mistakes caught and corrected)",
        body_style
    ))
    story.append(Spacer(1, 0.2*inch))

    # Analogy 3
    story.append(Paragraph("<b>Real-Life Analogy #3: Airport Security</b>", heading2_style))
    story.append(Paragraph(
        "<b>WITHOUT AgentGuard:</b> Traveler packs bag → Says \"Nothing dangerous!\" → "
        "Goes straight to plane (What if they're wrong? No verification)",
        body_style
    ))
    story.append(Paragraph(
        "<b>WITH AgentGuard:</b> Traveler packs bag → Security SCANS the bag → "
        "Safe items allowed (Dangerous items caught before boarding)",
        body_style
    ))

    story.append(PageBreak())

    # HOW IT WORKS
    story.append(Paragraph("4. HOW AGENTGUARD WORKS", heading1_style))
    story.append(Paragraph("(Step by Step)", ParagraphStyle(
        'subtitle2',
        parent=styles['Normal'],
        fontSize=12,
        textColor=colors.HexColor('#050505'),
        spaceAfter=15
    )))

    story.append(Paragraph("<b>The 2-Layer Verification System</b>", heading2_style))

    # Layer 1
    story.append(Paragraph(
        '<para backColor="#FFF9ED" borderColor="#000000" borderWidth="2" borderPadding="10">'
        '<b>LAYER 1: The Quick Checks (100-500ms)</b><br/><br/>'
        '<b>Like a checklist at a restaurant:</b><br/>'
        '✓ Did the order include a burger? (Yes/No)<br/>'
        '✓ Are there fries? (Yes/No)<br/>'
        '✓ Is there a drink? (Yes/No)<br/>'
        '✓ Is the receipt correct? (Yes/No)<br/><br/>'
        '<b>What AgentGuard checks:</b><br/>'
        '✓ Is the data format correct?<br/>'
        '✓ Does the number of records match?<br/>'
        '✓ Did the API call succeed?<br/>'
        '✓ Are there obvious errors?<br/><br/>'
        '<b>Speed:</b> Super fast (0.1 - 0.5 seconds)<br/>'
        '<b>Cost:</b> FREE (no extra charges)'
        '</para>',
        body_style
    ))
    story.append(Spacer(1, 0.2*inch))

    # Layer 2
    story.append(Paragraph(
        '<para backColor="#FFF9ED" borderColor="#000000" borderWidth="2" borderPadding="10">'
        '<b>LAYER 2: The Deep Inspector (5-10 seconds)</b><br/><br/>'
        '<b>Like a food critic tasting the meal:</b><br/>'
        '• Does the burger taste fresh?<br/>'
        '• Are the fries crispy or soggy?<br/>'
        '• Is the drink the right temperature?<br/>'
        '• Overall quality acceptable?<br/><br/>'
        '<b>What AgentGuard checks:</b><br/>'
        '• Is the extracted data actually correct?<br/>'
        '• Did the robot miss anything?<br/>'
        '• Does the answer make logical sense?<br/>'
        '• Are there hidden mistakes?<br/><br/>'
        '<b>Speed:</b> Takes a bit longer (5-10 seconds)<br/>'
        '<b>Cost:</b> Small fee (like paying a quality inspector)'
        '</para>',
        body_style
    ))

    story.append(PageBreak())

    # Self-Repair
    story.append(Paragraph("<b>Self-Repair Loop: Learning From Mistakes</b>", heading2_style))
    story.append(Paragraph(
        "<b>If AgentGuard finds a problem:</b>",
        body_style
    ))

    # Flow diagram as text
    flow_data = [
        ['Step 1', 'Robot: "I found 47 emails"'],
        ['↓', ''],
        ['Step 2', 'Inspector: "Wait, I see 51 email patterns. You missed 4."'],
        ['↓', ''],
        ['Step 3', 'Robot: "Oh! Let me try again with this feedback."'],
        ['↓', ''],
        ['Step 4', 'Robot (2nd try): "Found 51 emails now!"'],
        ['↓', ''],
        ['Step 5', 'Inspector: "Perfect! ✓"']
    ]

    flow_table = Table(flow_data, colWidths=[0.8*inch, 5*inch])
    flow_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#087FE5')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.white),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('BACKGROUND', (0, 8), (0, 8), colors.HexColor('#008B69')),
    ]))
    story.append(flow_table)
    story.append(Spacer(1, 0.2*inch))
    story.append(Paragraph(
        "<i>Like going back to fix homework after teacher marks errors</i>",
        body_style
    ))

    story.append(PageBreak())

    # WHO NEEDS THIS
    story.append(Paragraph("5. WHO NEEDS THIS?", heading1_style))
    story.append(Spacer(1, 0.2*inch))

    industries_data = [
        ['Industry', 'Problem', 'AgentGuard Helps'],
        [
            'Healthcare',
            'Patient data extraction errors → Delayed treatments',
            'Catch all data errors before they affect patient care'
        ],
        [
            'Finance',
            'Payment reconciliation mistakes → Lost money',
            'Verify every transaction matches across all systems'
        ],
        [
            'E-commerce',
            'Wrong product prices → Revenue loss',
            'Validate all product data is accurate before going live'
        ]
    ]

    industries_table = Table(industries_data, colWidths=[1.2*inch, 2.2*inch, 2.6*inch])
    industries_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#087FE5')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 2, colors.black),
        ('BOX', (0, 0), (-1, -1), 2, colors.black),
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#E0F2FF')),
        ('BACKGROUND', (0, 2), (-1, 2), colors.HexColor('#FFF9ED')),
        ('BACKGROUND', (0, 3), (-1, 3), colors.HexColor('#E0F2FF')),
    ]))
    story.append(industries_table)
    story.append(Spacer(1, 0.3*inch))

    story.append(Paragraph(
        '<para backColor="#FFC247" borderColor="#000000" borderWidth="2" borderPadding="10" alignment="center">'
        '<b>Total Market: $2.4 Billion</b><br/>'
        '(Companies spending on AI quality tools)'
        '</para>',
        body_style
    ))

    story.append(PageBreak())

    # WHY INNOVATIVE
    story.append(Paragraph("6. WHY THIS IS INNOVATIVE", heading1_style))
    story.append(Spacer(1, 0.2*inch))

    story.append(Paragraph("1. <b>First-Ever Real-Time Verification</b>", heading2_style))
    story.append(Paragraph(
        "• Other tools: Check AFTER mistakes already happened<br/>"
        "• AgentGuard: Catches mistakes BEFORE they cause problems",
        body_style
    ))
    story.append(Spacer(1, 0.1*inch))

    story.append(Paragraph("2. <b>Two-Layer System</b>", heading2_style))
    story.append(Paragraph(
        "• Fast checks (Layer 1) + Deep inspection (Layer 2)<br/>"
        "• Like TSA PreCheck + full security scan",
        body_style
    ))
    story.append(Spacer(1, 0.1*inch))

    story.append(Paragraph("3. <b>Self-Repair</b>", heading2_style))
    story.append(Paragraph(
        "• Robot learns from Inspector's feedback<br/>"
        "• Fixes mistakes automatically (1 retry)<br/>"
        "• Like autocorrect for AI agents",
        body_style
    ))
    story.append(Spacer(1, 0.1*inch))

    story.append(Paragraph("4. <b>Works With Any AI System</b>", heading2_style))
    story.append(Paragraph(
        "• Drop-in integration (3 lines of code)<br/>"
        "• No vendor lock-in<br/>"
        "• Universal compatibility",
        body_style
    ))

    story.append(PageBreak())

    # BUSINESS CASE
    story.append(Paragraph("7. THE BUSINESS CASE", heading1_style))
    story.append(Paragraph("(How Much Do Companies Lose Without This?)", ParagraphStyle(
        'subtitle3',
        parent=styles['Normal'],
        fontSize=12,
        textColor=colors.HexColor('#050505'),
        spaceAfter=15
    )))

    cost_data = [
        ['Company Size', 'AI Tasks/Day', 'Error Rate', 'Daily Loss', 'Annual Loss'],
        ['Small', '100', '10%', '$500', '$182,500'],
        ['Medium', '1,000', '10%', '$5,000', '$1,825,000'],
        ['Large', '10,000', '10%', '$50,000', '$18,250,000']
    ]

    cost_table = Table(cost_data, colWidths=[1.3*inch, 1.1*inch, 0.9*inch, 1.0*inch, 1.3*inch])
    cost_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F43F5E')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 2, colors.black),
        ('BOX', (0, 0), (-1, -1), 2, colors.black),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#FFF9ED')),
    ]))
    story.append(cost_table)
    story.append(Spacer(1, 0.3*inch))

    story.append(Paragraph(
        '<para backColor="#008B69" borderColor="#000000" borderWidth="2" borderPadding="10">'
        '<b><font color="white">AgentGuard ROI: 900%</font></b><br/><br/>'
        '<font color="white">'
        'Example: Company spends $500K/year fixing AI mistakes<br/>'
        'AgentGuard costs $50K/year to run<br/>'
        '<b>Net savings: $450K/year</b>'
        '</font>'
        '</para>',
        body_style
    ))

    story.append(PageBreak())

    # KEY TAKEAWAYS
    story.append(Paragraph("8. KEY TAKEAWAYS", heading1_style))
    story.append(Paragraph("(If You Remember Nothing Else)", ParagraphStyle(
        'subtitle4',
        parent=styles['Normal'],
        fontSize=12,
        textColor=colors.HexColor('#050505'),
        spaceAfter=15
    )))

    takeaways = [
        ("The Problem", "AI robots say \"Task complete!\" when they actually made mistakes."),
        ("The Cost", "Companies lose $50K-500K per year fixing these mistakes."),
        ("The Solution", "AgentGuard = Quality inspector for AI robots (2-layer verification + self-repair)"),
        ("Why It's Different", "Only tool that catches mistakes BEFORE they cause problems."),
        ("Can We Build It?", "YES - 36 hours, 3 people, proven technology."),
        ("The Impact", "Saves companies hundreds of thousands of dollars + Prevents healthcare/financial errors")
    ]

    for i, (title, desc) in enumerate(takeaways, 1):
        story.append(Paragraph(
            f'<para backColor="#FFF9ED" borderColor="#000000" borderWidth="2" borderPadding="10">'
            f'<b>{i}. {title}</b><br/>'
            f'{desc}'
            '</para>',
            body_style
        ))
        story.append(Spacer(1, 0.15*inch))

    story.append(Spacer(1, 0.3*inch))
    story.append(Paragraph(
        '<para backColor="#FFC247" borderColor="#000000" borderWidth="3" borderPadding="15" alignment="center">'
        '<b>★ GOOD VIBES BUILD BETTER THINGS ★</b><br/><br/>'
        'Goa Buildathon 2027<br/>'
        'Best AI & Agent Architecture Prize'
        '</para>',
        body_style
    ))

    # Build PDF
    doc.build(story)
    return filename

if __name__ == "__main__":
    print("Generating Simple Explanation PDF...")
    filename = create_simple_pdf()
    print(f"PDF generated successfully: {filename}")
    print("This PDF explains AgentGuard in simple terms for anyone to understand!")
