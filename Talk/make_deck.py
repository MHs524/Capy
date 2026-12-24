from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

NAVY = RGBColor(0x10, 0x26, 0x3F)
TEAL = RGBColor(0x1F, 0x6F, 0x8B)
GOLD = RGBColor(0xC8, 0x8A, 0x2E)
INK = RGBColor(0x1A, 0x22, 0x30)
MUTED = RGBColor(0x5A, 0x67, 0x78)
BG = RGBColor(0xF7, 0xF9, 0xFB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def add_slide(bg=BG):
    s = prs.slides.add_slide(BLANK)
    fill = s.background.fill
    fill.solid()
    fill.fore_color.rgb = bg
    return s


def textbox(slide, left, top, width, height, text="", size=18, color=INK,
            bold=False, align=PP_ALIGN.LEFT, font="Calibri", anchor=MSO_ANCHOR.TOP,
            spacing=1.15):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.color.rgb = color
    r.font.bold = bold
    r.font.name = font
    return tb


def bullets(slide, left, top, width, height, items, size=20, color=INK, gap=10, spacing=1.1):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    first = True
    for it in items:
        if isinstance(it, tuple):
            text, lvl = it
        else:
            text, lvl = it, 0
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.text = text
        p.level = 0
        p.space_after = Pt(gap if lvl == 0 else 6)
        p.line_spacing = spacing
        for r in p.runs:
            r.font.size = Pt(size if lvl == 0 else size - 3)
            r.font.color.rgb = color if lvl == 0 else MUTED
            r.font.name = "Calibri"
        pPr = p._pPr if p._pPr is not None else p._p.get_or_add_pPr()
        pPr.set("marL", str(Inches(0.30 if lvl == 0 else 0.62)))
        pPr.set("indent", str(-Inches(0.22 if lvl == 0 else 0.18)))
        if lvl == 0:
            p.text = "\u25AA  " + text
        else:
            p.text = "\u2013  " + text
        for r in p.runs:
            r.font.size = Pt(size if lvl == 0 else size - 3)
            r.font.color.rgb = color if lvl == 0 else MUTED
            r.font.name = "Calibri"
    return tb


def title_slide(slide, title, sub=None, kicker=None, size=34):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.22), Inches(7.5))
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()
    y = 1.5
    if kicker:
        textbox(slide, 0.9, y - 0.5, 11.5, 0.4, kicker, size=14, color=TEAL, bold=True)
    textbox(slide, 0.9, y, 11.6, 1.8, title, size=size, color=NAVY, bold=True, spacing=1.05)
    if sub:
        textbox(slide, 0.9, y + 1.75, 11.4, 1.4, sub, size=18, color=MUTED, spacing=1.2)


def footer(slide, n, label):
    textbox(slide, 0.9, 7.02, 9.0, 0.3, label, size=10, color=MUTED)
    textbox(slide, 11.9, 7.02, 0.8, 0.3, str(n), size=10, color=MUTED, align=PP_ALIGN.RIGHT)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def table(slide, rows, left, top, width, col_widths=None, size=13, header=True):
    nrows, ncols = len(rows), len(rows[0])
    height = Inches(0.42 * nrows)
    shp = slide.shapes.add_table(nrows, ncols, Inches(left), Inches(top), Inches(width), height)
    tbl = shp.table
    if col_widths:
        total = sum(col_widths)
        for i, w in enumerate(col_widths):
            tbl.columns[i].width = Emu(int(Inches(width) * w / total))
    for r in range(nrows):
        tbl.rows[r].height = Inches(0.42)
        for c in range(ncols):
            cell = tbl.cell(r, c)
            cell.text = str(rows[r][c])
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if header and r == 0:
                cell.fill.fore_color.rgb = NAVY
            else:
                cell.fill.fore_color.rgb = WHITE if r % 2 else RGBColor(0xEC, 0xF1, 0xF5)
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.LEFT
                for run in p.runs:
                    run.font.size = Pt(size)
                    run.font.name = "Calibri"
                    run.font.bold = header and r == 0
                    run.font.color.rgb = WHITE if (header and r == 0) else INK
    return tbl


def picture(slide, path, left, top, width=None, height=None):
    kw = {}
    if width:
        kw["width"] = Inches(width)
    if height:
        kw["height"] = Inches(height)
    return slide.shapes.add_picture(path, Inches(left), Inches(top), **kw)


def callout(slide, text, left, top, width, height, color=TEAL, size=17, fillc=RGBColor(0xE8, 0xF1, 0xF4)):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = fillc
    box.line.color.rgb = color
    box.line.width = Pt(1.1)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.18)
    tf.margin_right = Inches(0.18)
    tf.margin_top = Inches(0.10)
    tf.margin_bottom = Inches(0.10)
    p = tf.paragraphs[0]
    p.text = text
    p.alignment = PP_ALIGN.LEFT
    for r in p.runs:
        r.font.size = Pt(size)
        r.font.color.rgb = NAVY
        r.font.name = "Calibri"
    return box


FOOT = "Multimodal underwater inspection of reinforced concrete \u2014 PhD thesis defence"

# ---------------------------------------------------------------- 1 title
s = add_slide(NAVY)
textbox(s, 0.9, 1.9, 11.5, 0.4, "PhD THESIS DEFENCE", size=14, color=RGBColor(0x7F, 0xC6, 0xD8), bold=True)
textbox(s, 0.9, 2.45, 11.6, 1.9,
        "Underwater Inspection with Multimodal Imagery:\nDetect, Locate, Defer",
        size=40, color=WHITE, bold=True, spacing=1.05)
textbox(s, 0.9, 4.55, 11.0, 0.5,
        "Risk-controlled three-way decisions from optical and acoustic views",
        size=21, color=RGBColor(0xC9, 0xD6, 0xE2))
textbox(s, 0.9, 5.7, 11.0, 1.0,
        "D. Phil. candidate  \u2022  Department of Civil Engineering\n30-minute presentation",
        size=15, color=RGBColor(0x8F, 0xA6, 0xBC))

# ---------------------------------------------------------------- 2 problem
s = add_slide()
title_slide(s, "The report that says \u201cno damage\u201d", kicker="1. THE PROBLEM")
bullets(s, 0.9, 3.55, 11.4, 3.0, [
    "An inspector writes what a detector gave them: damage present, or damage absent.",
    "Under water the second statement has two sources \u2014 the surface is intact, or the sensor could not see.",
    "From the detector's output these are indistinguishable. The owner of the asset pays for that difference later.",
], size=20)
footer(s, 2, FOOT)

# ---------------------------------------------------------------- 3 the ambiguity
s = add_slide()
title_slide(s, "Three outcomes, two of them look identical", kicker="2. THE GAP")
card_data = [
    ("Observed damage", "Act on it.", RGBColor(0x8C, 0x2F, 0x2F), RGBColor(0xFB, 0xEC, 0xEC)),
    ("Observed no damage", "Accept \u2014 or had the water the last word?", TEAL, RGBColor(0xE8, 0xF1, 0xF4)),
    ("Not observed", "Photograph unreadable, sonar silent, view blocked.", MUTED, RGBColor(0xEF, 0xF1, 0xF4)),
]
x = 0.9
for head, body, edge, fillc in card_data:
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(3.5), Inches(3.5), Inches(2.5))
    box.fill.solid(); box.fill.fore_color.rgb = fillc
    box.line.color.rgb = edge; box.line.width = Pt(1.2)
    tf = box.text_frame; tf.word_wrap = True
    tf.margin_left = Inches(0.22); tf.margin_right = Inches(0.22); tf.margin_top = Inches(0.25)
    p = tf.paragraphs[0]; p.text = head
    for r in p.runs:
        r.font.size = Pt(19); r.font.bold = True; r.font.color.rgb = edge; r.font.name = "Calibri"
    p2 = tf.add_paragraph(); p2.text = body
    p2.space_before = Pt(8)
    for r in p2.runs:
        r.font.size = Pt(15); r.font.color.rgb = INK; r.font.name = "Calibri"
    x += 3.75
textbox(s, 0.9, 6.3, 11.5, 0.6,
        "A detector has one output channel. The decision that follows needs three.",
        size=18, color=NAVY, bold=True)
footer(s, 3, FOOT)

# ---------------------------------------------------------------- 4 claims
s = add_slide()
title_slide(s, "What this thesis claims \u2014 and what it refuses to claim", kicker="3. CONTRIBUTIONS")
bullets(s, 0.9, 3.45, 11.4, 3.4, [
    "A benchmark whose label neither view can see: agreement between views buys accuracy (paper 1).",
    "A three-way decision rule whose missed-damage rate over the cleared set is bounded at a chosen level (paper 2).",
    "Three negative results reported as results: masked pretraining, disagreement as an abstention score, fusion without registration.",
    "One boundary: when the water changes the score\u2013label mechanism, no reweighting restores the bound \u2014 the guarantee is withdrawn, not weakened.",
], size=18)
footer(s, 4, FOOT)

# ---------------------------------------------------------------- 5 physics
s = add_slide()
title_slide(s, "Why one view cannot settle it", kicker="4. THE PHYSICS")
bullets(s, 0.9, 3.5, 5.7, 3.2, [
    "Optical: exponential attenuation and forward scatter; contrast falls with range and turbidity.",
    "Acoustic: back-projected intensity, speckle, specular loss at grazing incidence.",
    "Both are modelled with published physics (Jaffe\u2013McGlamey water column, point-scatterer sonar).",
], size=17)
bullets(s, 6.9, 3.5, 5.5, 3.2, [
    "The failure modes are uncorrelated: turbidity blinds the camera, a smooth patch or grazing angle blinds the sonar.",
    "That is the whole premise. If the failures were shared, agreement would carry no information.",
], size=17)
footer(s, 5, FOOT)

# ---------------------------------------------------------------- 6 design principle
s = add_slide()
title_slide(s, "A label neither view can see", kicker="5. BENCHMARK DESIGN")
bullets(s, 0.9, 3.45, 11.4, 3.4, [
    "GPUs render 512\u00b7512 pairs through the water-column and sonar models, from a shared surface geometry and a hidden damage mask.",
    "The label is the mask \u2014 not a segmentation of the optical image, not a threshold on the acoustic image.",
    "Nothing in either view determines the label, so agreement is information rather than a leak (sec. what the data contain).",
    "Hard scenes: 128 labelled pairs per run, ten seeds; defect-free scenes as negative controls.",
], size=18)
footer(s, 6, FOOT)

# ---------------------------------------------------------------- 7 what data contain
s = add_slide()
title_slide(s, "What the rendered pairs actually contain", kicker="6. THE BENCHMARK'S PHYSICAL CONTENT")
table(s, [
    ["Property", "Measured", "Meaning"],
    ["Object area, optical", "0.57 %", "damage is small \u2014 matching the real corpus"],
    ["Object area, acoustic", "0.21 %", "speckle dominates the echo"],
    ["Speckle, local CV", "0.559 (0.47\u20130.72)", "\u2248 3.2 independent looks per cell"],
    ["Real audited pairs", "60 (RGBS2K)", "mask IoU median 0.00 \u2014 no registration"],
], 0.9, 3.35, 11.5, [3.4, 3.1, 5.0], size=14)
textbox(s, 0.9, 6.0, 11.4, 0.6,
        "The acoustic channel is not a clean second opinion; it arrives degraded and unregistered.",
        size=17, color=NAVY, bold=True)
footer(s, 7, FOOT)

# ---------------------------------------------------------------- 8 method
s = add_slide()
title_slide(s, "Two branches, one latent, two decoders", kicker="7. REPRESENTATION")
bullets(s, 0.9, 3.5, 5.6, 3.0, [
    "Optical and acoustic branches are separate \u2014 no shared input statistics assumed.",
    "Each decodes the damage mask from a shared latent; the shared latent is trained only against the mask.",
    "No cross-modal attention, no depth alignment: the two views disagree about geometry by construction.",
], size=16)
bullets(s, 6.9, 3.5, 5.5, 3.0, [
    "Training is fully supervised on the label \u2014 so what is learned is which view is informative where.",
    "The same encoder provides the score the decision rule later needs.",
], size=16)
footer(s, 8, FOOT)

# ---------------------------------------------------------------- 9 result 1 figure
s = add_slide()
title_slide(s, "Agreement between views buys accuracy", kicker="8. RESULT 1")
picture(s, os.path.join(ROOT, "Papers", "paper1_crossmodal", "label_efficiency.png"), 1.75, 3.0, width=9.8)
footer(s, 9, FOOT)

# ---------------------------------------------------------------- 10 result 1 numbers
s = add_slide()
title_slide(s, "Ten seeds on hard scenes, 128 labelled pairs", kicker="8. RESULT 1")
table(s, [
    ["IoU, hard scenes", "mean \u00b1 sd", "vs optical"],
    ["Optical + acoustic (fusion)", "0.432 \u00b1 0.012", "+0.067 \u00b1 0.021"],
    ["Optical only", "0.366 \u00b1 0.021", "\u2014"],
    ["Acoustic only (context)", "0.27", "\u2014"],
    ["Pretrained, clutter", "0.430 \u00b1 0.007", "\u22120.003 \u00b1 0.012"],
    ["Pretrained, clean", "0.437 \u00b1 0.011", "+0.005 \u00b1 0.014"],
], 0.9, 3.3, 11.5, [4.6, 3.3, 3.3], size=14)
textbox(s, 0.9, 6.05, 11.4, 0.7,
        "The gain is positive in 8 of 10 seeds and larger than the 0.006 reproduction floor.",
        size=17, color=NAVY, bold=True)
footer(s, 10, FOOT)

# ---------------------------------------------------------------- 11 missed damage
s = add_slide()
title_slide(s, "The gain that matters is the missed-damage rate", kicker="8. RESULT 1")
big = s.shapes.add_textbox(Inches(0.9), Inches(3.2), Inches(11.5), Inches(1.5))
tf = big.text_frame; tf.word_wrap = True
p = tf.paragraphs[0]
r = p.add_run(); r.text = "0.224"
r.font.size = Pt(64); r.font.bold = True; r.font.color.rgb = RGBColor(0x8C, 0x2F, 0x2F); r.font.name = "Calibri"
r2 = p.add_run(); r2.text = "   optical only        "
r2.font.size = Pt(20); r2.font.color.rgb = INK; r2.font.name = "Calibri"
r3 = p.add_run(); r3.text = "0.070"
r3.font.size = Pt(64); r3.font.bold = True; r3.font.color.rgb = TEAL; r3.font.name = "Calibri"
r4 = p.add_run(); r4.text = "   fusion"
r4.font.size = Pt(20); r4.font.color.rgb = INK; r4.font.name = "Calibri"
textbox(s, 0.9, 5.1, 11.5, 1.2,
        "Fraction of damage that a cleared scene still contains. A factor of 3.2, ranges [0.055, 0.086] against [0.156, 0.258].",
        size=17, color=MUTED)
footer(s, 11, FOOT)

# ---------------------------------------------------------------- 12 negative: pretraining
s = add_slide()
title_slide(s, "A claim I had to withdraw: masked pretraining", kicker="9. RESULT 2 \u2014 NEGATIVE")
bullets(s, 0.9, 3.45, 11.4, 3.4, [
    "Three seeds suggested masked cross-modal pretraining cost 0.040 IoU; the ten-seed rerun gives \u22120.003 \u00b1 0.012 and +0.005 \u00b1 0.014.",
    "Raising the learning rate to 5e-4 does not rescue it: +0.004 \u00b1 0.036.",
    "Shifting the target distribution gives +0.053 \u00b1 0.038 \u2014 a large effect this sample size cannot confirm.",
    "Paper 1 therefore claims fusion, not self-supervision. The title changed for the same reason.",
], size=18)
footer(s, 12, FOOT)

# ---------------------------------------------------------------- 13 the decision rule
s = add_slide()
title_slide(s, "From a score to a decision", kicker="10. THE DECISION RULE")
callout(s, "Cleared set  C\u03bb = { scenes with score s < \u03bb }\nRisk  R(\u03bb) = P( y = 1 | s < \u03bb )  \u2264  \u03b1",
        0.9, 3.35, 11.5, 1.5, size=20)
bullets(s, 0.9, 5.05, 11.4, 2.0, [
    "\u03bb sets how much the owner sees and how much is deferred to a second look.",
    "Conformal risk control picks the largest \u03bb whose upper confidence bound on R(\u03bb) stays under \u03b1.",
    "Deferred is not failed: it is an assignment of effort to the scenes that can carry it.",
], size=17)
footer(s, 13, FOOT)

# ---------------------------------------------------------------- 14 certificate
s = add_slide()
title_slide(s, "The certificate on a trained detector", kicker="11. RESULT 3")
table(s, [
    ["\u03b1", "\u03bb chosen", "Coverage", "Realised missed rate", "Status"],
    ["0.10", "certified", "0.447", "0.084", "bound holds"],
    ["0.05", "\u2014", "\u2014", "\u2014", "sample insufficient"],
    ["0.02", "\u2014", "\u2014", "\u2014", "sample insufficient"],
], 0.9, 3.3, 11.5, [1.2, 2.4, 2.0, 3.2, 2.7], size=14)
textbox(s, 0.9, 5.7, 11.4, 1.2,
        "20 000 rendered scenes, 10 000 to calibrate and 10 000 to test, detector trained and frozen beforehand. The guarantee is held out, and it holds.",
        size=16, color=MUTED)
footer(s, 14, FOOT)

# ---------------------------------------------------------------- 15 calibration cost
s = add_slide()
title_slide(s, "The price of the certificate is calibration data", kicker="11. RESULT 3")
picture(s, os.path.join(ROOT, "Papers", "paper2_riskcontrol", "calibration_cost.png"), 1.75, 3.05, width=9.8)
footer(s, 15, FOOT)

# ---------------------------------------------------------------- 16 the boundary
s = add_slide()
title_slide(s, "Where the guarantee stops", kicker="12. THE BOUNDARY")
bullets(s, 0.9, 3.5, 5.7, 3.2, [
    "If the water changes the distribution of scenes, reweighting the calibration sample can restore the bound.",
    "If the water changes the relation between score and label \u2014 a different mechanism, not a different mix \u2014 reweighting does not.",
    "Shift detector flags the change; the response is to withhold the guarantee.",
], size=16)
bullets(s, 6.9, 3.5, 5.5, 3.2, [
    "Measured: plain calibration 0.372 at 0.75 coverage; covariate-weighted 0.403 at 0.66 coverage, against a 5 % target.",
    "An honest abstention at the level of the guarantee, not a number the reader cannot trust.",
], size=16)
footer(s, 16, FOOT)

# ---------------------------------------------------------------- 17 disagreement negative
s = add_slide()
title_slide(s, "Disagreement is a bad abstention score", kicker="13. RESULT 4 \u2014 NEGATIVE")
bullets(s, 0.9, 3.35, 11.4, 2.6, [
    "Intuition: defer where the two views disagree. Measured at 50 % coverage \u2014",
])
table(s, [
    ["Ranking used to abstain", "Missed damage at 50 % coverage"],
    ["Detector confidence", "0.113"],
    ["Optical\u2013acoustic disagreement", "0.316"],
], 0.9, 4.55, 9.0, [5.2, 4.0], size=15)
textbox(s, 0.9, 6.15, 11.4, 0.6,
        "Disagreement measures difficulty, not error. Paper 1's positive result does not transfer to abstention.",
        size=16, color=NAVY, bold=True)
footer(s, 17, FOOT)

# ---------------------------------------------------------------- 18 real data
s = add_slide()
title_slide(s, "On real pairs, fusion hurts until the views are registered", kicker="14. RESULT 5 \u2014 NEGATIVE")
bullets(s, 0.9, 3.4, 11.4, 2.8, [
    "256 real RGBS2K pairs (179 train / 77 test), three seeds: optical 0.486, fusion 0.438.",
    "Paired difference \u22120.048 \u00b1 0.012 \u2014 twice the reproduction floor, in the wrong direction.",
    "In the rendered benchmark the label is shared by construction; in the corpus the two views see different geometry (mask IoU median 0.00).",
], size=17)
textbox(s, 0.9, 5.9, 11.4, 0.8,
        "Registration is not a detail of the method. It is the assumption the method buys.",
        size=18, color=NAVY, bold=True)
footer(s, 18, FOOT)

# ---------------------------------------------------------------- 19 what is not claimed
s = add_slide()
title_slide(s, "What the thesis does not claim", kicker="15. SCOPE")
bullets(s, 0.9, 3.45, 11.4, 3.6, [
    "No field deployment: every number comes from a rendered benchmark, an audited corpus, or an existing detector's scores.",
    "No asset-level geometry or remaining-capacity estimate \u2014 the geometry chapter states the measurement plan, not a result.",
    "No inspector study: the threshold is chosen by the owner, not by a human-factors experiment.",
    "Chapters 7 and 8 are written as protocol and are labelled unmeasured in the text.",
], size=18)
footer(s, 19, FOOT)

# ---------------------------------------------------------------- 20 what lands
s = add_slide()
title_slide(s, "What lands, and what comes next", kicker="16. CONCLUSIONS")
bullets(s, 0.9, 3.4, 11.4, 3.6, [
    "Two views with unshared failure modes buy a 3.2\u00d7 drop in missed damage \u2014 if the label is not a function of either view.",
    "A certified three-way rule gives an owner a stated bound instead of a stated score, at a measurable calibration cost.",
    "The guarantee is fragile to mechanism change, and that fragility is characterised rather than hidden.",
    "Next: geometry from the same two views, registration on real pairs, and a field protocol a crew can execute.",
], size=18)
footer(s, 20, FOOT)

# ---------------------------------------------------------------- 21 end
s = add_slide(NAVY)
textbox(s, 0.9, 2.6, 11.5, 1.2, "Thank you", size=54, color=WHITE, bold=True)
textbox(s, 0.9, 4.1, 11.5, 1.4,
        "Papers: \u201cAgreement Between Optical and Acoustic Views\u2026\u201d and \u201cRisk-Controlled Three-Way Decisions\u2026\u201d\nCode and benchmark: repository, ten-seed commands documented.",
        size=18, color=RGBColor(0xC9, 0xD6, 0xE2), spacing=1.25)

# ---------------------------------------------------------------- notes
NOTE = [
 "30 s. State the question in one sentence: can an underwater inspection say 'no damage' and mean it?",
 "2 min. Set up the ambiguity. Do not yet name the method.",
 "2 min. Three outcomes: the middle card is the thesis.",
 "2 min. Four claims. Say plainly that three are negative results.",
 "2 min. The physics: attenuation, scatter, speckle, specularity. The point is the failure modes are uncorrelated.",
 "2 min. The design principle: the label is the hidden mask. Explain what a leak would look like.",
 "2 min. Read the table; the 3.2 looks figure is the one to remember.",
 "1.5 min. Two branches, one latent. No depth alignment.",
 "2 min. Walk the left panel of the figure, then the right panel: ten seeds, +0.067, 8 of 10 positive.",
 "2 min. The missed-damage table. Say 0.070 against 0.224, ranges, and the reproduction floor.",
 "1.5 min. The withdrawn claim. Explain the three-seed result and the ten-seed rerun without apologising for it.",
 "1.5 min. The rule: cleared set, risk, and the choice of lambda.",
 "2 min. The certificate: 20 000 scenes, 10 000/10 000, coverage 0.447, realised 0.084, and why 0.05 is not certifiable.",
 "2 min. Calibration cost: no certificate under ~4 000 regions, coverage 0.30 at 2e4 for a 5 per cent target.",
 "2 min. The boundary: covariate shift is repairable, mechanism change is not. Shift detector triggers withdrawal.",
 "1.5 min. The disagreement negative result, and what it means for paper 1's claim.",
 "2 min. The real-data result: -0.048, and the mask IoU 0.00 audit that explains it.",
 "1.5 min. Honest scope. Say 'unmeasured' plainly.",
 "1.5 min. Conclusions and next work.",
 "0.5 min. Thanks; invite questions on the boundary and on registration.",
]
for i, slide in enumerate(prs.slides):
    if i - 1 < len(NOTE) and i >= 1:
        notes(slide, NOTE[i - 1] if i - 1 < len(NOTE) else "")

out = os.path.join(HERE, "thesis_talk_30min.pptx")
prs.save(out)
print("saved", out, "slides", len(prs.slides))
