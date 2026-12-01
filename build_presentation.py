"""Build editable 16:9 presentation (.pptx) with native editable diagram shapes & speaker notes."""

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls
from pptx.util import Inches, Pt

# Editorial Design Tokens (Cool Editorial Palette matching diagram-design skill)
PAPER = RGBColor(0xF5, 0xF5, 0xF5)
PAPER_2 = RGBColor(0xEC, 0xEC, 0xEC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x2D, 0x31, 0x42)
MUTED = RGBColor(0x4F, 0x5D, 0x75)
ACCENT = RGBColor(0xBF, 0x45, 0x20)
ACCENT_TINT = RGBColor(0xFA, 0xEE, 0xEA)
LINK = RGBColor(0x2E, 0x5A, 0xA8)
RULE = RGBColor(0xD4, 0xD6, 0xDC)

FONT_SERIF = "Georgia"
FONT_SANS = "Helvetica Neue"
FONT_MONO = "Courier New"


def set_slide_bg(slide, color=PAPER):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, eyebrow_text, title_text, page_num, total_pages=11):
    # Top Eyebrow
    tb_eye = slide.shapes.add_textbox(Inches(0.65), Inches(0.35), Inches(10.0), Inches(0.3))
    tf_eye = tb_eye.text_frame
    tf_eye.word_wrap = True
    tf_eye.margin_left = tf_eye.margin_top = tf_eye.margin_right = tf_eye.margin_bottom = 0
    p_eye = tf_eye.paragraphs[0]
    p_eye.text = eyebrow_text.upper()
    p_eye.font.name = FONT_MONO
    p_eye.font.size = Pt(10)
    p_eye.font.bold = True
    p_eye.font.color.rgb = MUTED

    # Slide Number
    tb_num = slide.shapes.add_textbox(Inches(11.4), Inches(0.35), Inches(1.3), Inches(0.3))
    tf_num = tb_num.text_frame
    tf_num.margin_left = tf_num.margin_top = tf_num.margin_right = tf_num.margin_bottom = 0
    p_num = tf_num.paragraphs[0]
    p_num.alignment = PP_ALIGN.RIGHT
    p_num.text = f"{page_num:02d} / {total_pages:02d}"
    p_num.font.name = FONT_MONO
    p_num.font.size = Pt(10)
    p_num.font.bold = True
    p_num.font.color.rgb = MUTED

    # Title (Serif Editorial)
    tb_title = slide.shapes.add_textbox(Inches(0.65), Inches(0.65), Inches(12.0), Inches(0.75))
    tf_title = tb_title.text_frame
    tf_title.word_wrap = True
    tf_title.margin_left = tf_title.margin_top = tf_title.margin_right = tf_title.margin_bottom = 0
    p_title = tf_title.paragraphs[0]
    p_title.text = title_text
    p_title.font.name = FONT_SERIF
    p_title.font.size = Pt(28)
    p_title.font.color.rgb = INK

    # Hairline Rule below header
    line = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(0.65), Inches(1.42), Inches(12.68), Inches(1.42)
    )
    line.line.color.rgb = RULE
    line.line.width = Pt(1.0)


def add_bullets(slide, left, top, width, height, bullets, font_size=15):
    """Add 3-4 crisp native editable bullets with bold lead-ins."""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    for idx, (lead, body) in enumerate(bullets):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(14)
        p.line_spacing = 1.22

        r_bullet = p.add_run()
        r_bullet.text = "▪  "
        r_bullet.font.name = FONT_SANS
        r_bullet.font.size = Pt(font_size)
        r_bullet.font.bold = True
        r_bullet.font.color.rgb = ACCENT

        r_lead = p.add_run()
        r_lead.text = lead + ": "
        r_lead.font.name = FONT_SANS
        r_lead.font.size = Pt(font_size)
        r_lead.font.bold = True
        r_lead.font.color.rgb = INK

        r_body = p.add_run()
        r_body.text = body
        r_body.font.name = FONT_SANS
        r_body.font.size = Pt(font_size)
        r_body.font.color.rgb = MUTED


def add_card(
    slide,
    left,
    top,
    width,
    height,
    tag=None,
    title="",
    subtitle="",
    fill_color=WHITE,
    border_color=RULE,
    border_width=1.2,
    tag_color=MUTED,
    title_color=INK,
    sub_color=MUTED,
    title_size=14,
    sub_size=11,
    center=False,
    dashed=False,
):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    shape.adjustments[0] = 0.06
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.color.rgb = border_color
    shape.line.width = Pt(border_width)
    if dashed:
        ln = shape.line._get_or_add_ln()
        ln.append(parse_xml(f'<a:prstDash {nsdecls("a")} val="dash"/>'))

    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.16)
    tf.margin_right = Inches(0.16)
    tf.margin_top = Inches(0.08)
    tf.margin_bottom = Inches(0.08)

    first = True
    if tag:
        p0 = tf.paragraphs[0]
        first = False
        p0.alignment = PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
        p0.space_after = Pt(3)
        p0.text = tag
        p0.font.name = FONT_MONO
        p0.font.size = Pt(9)
        p0.font.bold = True
        p0.font.color.rgb = tag_color

    if title:
        p1 = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p1.alignment = PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
        p1.space_after = Pt(3) if subtitle else Pt(0)
        p1.text = title
        p1.font.name = FONT_SANS
        p1.font.size = Pt(title_size)
        p1.font.bold = True
        p1.font.color.rgb = title_color

    if subtitle:
        p2 = tf.paragraphs[0] if first else tf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
        p2.text = subtitle
        p2.font.name = FONT_MONO
        p2.font.size = Pt(sub_size)
        p2.font.color.rgb = sub_color

    return shape


def add_badge(slide, left, top, width, height, text, fill_color=ACCENT, text_color=WHITE, font_size=9.5):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    shape.adjustments[0] = 0.2
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = text
    p.font.name = FONT_MONO
    p.font.size = Pt(font_size)
    p.font.bold = True
    p.font.color.rgb = text_color
    return shape


def add_arrow_connector(slide, x1, y1, x2, y2, color=MUTED, width=1.6, dashed=False):
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    conn.line.color.rgb = color
    conn.line.width = Pt(width)
    ln = conn.line._get_or_add_ln()
    if dashed:
        ln.append(parse_xml(f'<a:prstDash {nsdecls("a")} val="dash"/>'))
    ln.append(parse_xml(f'<a:tailEnd {nsdecls("a")} type="triangle" w="med" len="med"/>'))
    return conn


def add_video_placeholder(slide, left, top, width, height, title, duration, command, highlight_note):
    # Outer dashed frame
    box = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    box.adjustments[0] = 0.04
    box.fill.solid()
    box.fill.fore_color.rgb = PAPER_2
    box.line.color.rgb = ACCENT
    box.line.width = Pt(1.8)
    ln = box.line._get_or_add_ln()
    ln.append(parse_xml(f'<a:prstDash {nsdecls("a")} val="dash"/>'))

    # Play Button Badge
    add_badge(slide, left + width / 2 - 1.25, top + 0.45, 2.5, 0.36, f"▶  VIDEO PLACEHOLDER ({duration})", fill_color=ACCENT)

    # Text Details
    tb = slide.shapes.add_textbox(Inches(left + 0.35), Inches(top + 1.05), Inches(width - 0.7), Inches(height - 1.3))
    tf = tb.text_frame
    tf.word_wrap = True

    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.space_after = Pt(10)
    p1.text = title
    p1.font.name = FONT_SANS
    p1.font.size = Pt(16)
    p1.font.bold = True
    p1.font.color.rgb = INK

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.LEFT
    p2.space_after = Pt(8)
    p2.text = "Terminal Command to Record:"
    p2.font.name = FONT_SANS
    p2.font.size = Pt(11)
    p2.font.bold = True
    p2.font.color.rgb = MUTED

    p3 = tf.add_paragraph()
    p3.alignment = PP_ALIGN.LEFT
    p3.space_after = Pt(12)
    p3.text = command
    p3.font.name = FONT_MONO
    p3.font.size = Pt(10.5)
    p3.font.bold = True
    p3.font.color.rgb = INK

    p4 = tf.add_paragraph()
    p4.alignment = PP_ALIGN.LEFT
    p4.text = f"Focus Highlight: {highlight_note}"
    p4.font.name = FONT_SANS
    p4.font.size = Pt(11.5)
    p4.font.color.rgb = ACCENT


def set_notes(slide, notes_text):
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = notes_text


def build_deck(out_path):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: Title & Missing Pillar (Safety vs Liveness)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1)
    add_header(s1, "UCLA CS269 Seminar · Transactional Agent Liveness", "Why Safety Is Insufficient for Transactional Agents", 1)

    add_bullets(s1, 0.65, 1.75, 5.1, 4.9, [
        ("The Safety Bias", "Modern AI guardrails monitor safety invariants—ensuring bad actions never occur."),
        ("Transactional Reality", "Agents reserve scarce inventory, lock database rows, and claim single-use coupons."),
        ("The Liveness Failure", "When an unguarded agent crashes or stalls, locks remain frozen indefinitely (Resource Starvation)."),
        ("Our Invariant", "Every opened obligation must resolve: Reserve(x) -> Paid(x) OR Released(x) in <= 10 steps."),
    ], font_size=14)

    # Native Editable Diagram (Right Side): Safety vs Liveness
    # Left Sub-Zone (Safety)
    z_safe = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.0), Inches(1.65), Inches(3.1), Inches(5.35))
    z_safe.adjustments[0] = 0.04
    z_safe.fill.solid(); z_safe.fill.fore_color.rgb = PAPER_2
    z_safe.line.color.rgb = RULE; z_safe.line.width = Pt(1.2)
    add_badge(s1, 6.35, 1.52, 2.4, 0.28, "SAFETY (CONVENTIONAL)", fill_color=MUTED, font_size=8.5)

    add_card(s1, 6.2, 2.0, 2.7, 0.95, "01 · LOCK OPENED", "ReserveItem('gpu-4090')", "Authorized tool call")
    add_arrow_connector(s1, 7.55, 2.95, 7.55, 3.22, MUTED)
    add_card(s1, 6.2, 3.22, 2.7, 0.95, "02 · GUARDRAILS PASS", "Prompt & RBAC Checks", "100% policy compliant")
    add_arrow_connector(s1, 7.55, 4.17, 7.55, 4.44, MUTED)
    add_card(s1, 6.2, 4.44, 2.7, 0.95, "03 · PAYMENT SNAGS", "Card Declined / Drops", "Agent halts mid-flight")
    add_arrow_connector(s1, 7.55, 5.39, 7.55, 5.66, MUTED)
    add_card(s1, 6.2, 5.66, 2.7, 1.15, "VIOLATION", "Resource Starvation", "Lock frozen indefinitely!", fill_color=WHITE, border_color=INK, border_width=1.6, tag_color=ACCENT)

    # Right Sub-Zone (Liveness)
    z_live = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.4), Inches(1.65), Inches(3.25), Inches(5.35))
    z_live.adjustments[0] = 0.04
    z_live.fill.solid(); z_live.fill.fore_color.rgb = ACCENT_TINT
    z_live.line.color.rgb = ACCENT; z_live.line.width = Pt(1.6)
    add_badge(s1, 9.75, 1.52, 2.55, 0.28, "LIVENESS (OUR FOCUS)", fill_color=ACCENT, font_size=8.5)

    add_card(s1, 9.6, 2.0, 2.85, 0.95, "01 · OBLIGATION OPENED", "ReserveItem('gpu-4090')", "Initiated at Step @0")
    add_arrow_connector(s1, 11.02, 2.95, 11.02, 3.22, ACCENT)
    add_card(s1, 9.6, 3.22, 2.85, 0.95, "02 · DOGWOOD GATE", "Bounded Future MFOTL", "Resolve <= 10 steps", fill_color=ACCENT_TINT, border_color=ACCENT, border_width=1.6, tag_color=ACCENT, sub_color=ACCENT)
    add_arrow_connector(s1, 11.02, 4.17, 11.02, 4.44, ACCENT)
    add_card(s1, 9.6, 4.44, 2.85, 0.95, "03 · CONTINGENT PATH", "Charge OR ReleaseItem", "Rollback pre-verified")
    add_arrow_connector(s1, 11.02, 5.39, 11.02, 5.66, ACCENT)
    add_card(s1, 9.6, 5.66, 2.85, 1.15, "GUARANTEED", "Zero Leaked Holds", "100% resolved <= 10 steps", fill_color=WHITE, border_color=ACCENT, border_width=1.8, tag_color=ACCENT, sub_color=LINK)

    set_notes(s1, """Welcome everyone. Today, AI safety research is almost entirely focused on safety invariants: making sure models don't output toxic text or execute unauthorized API commands. In other words, ensuring 'nothing bad happens'.

However, as autonomous agents move into real-world transactional environments—e-commerce, cloud infrastructure, and database workflows—safety alone is fundamentally insufficient.

Consider a shopping agent that places an inventory hold on a rare GPU. If the user's credit card fails or the network drops, an unguarded LLM agent simply halts or hallucinates completion. The warehouse item remains locked forever. This is a catastrophic liveness failure: a resource was starved, and other customers cannot buy it.

Our work introduces formal liveness guarantees for autonomous transactional agents: proving that every opened resource obligation is guaranteed to either complete or roll back within a bounded step budget.""")

    # =========================================================================
    # SLIDE 2: Bounded Future-Time MFOTL Extension
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s2)
    add_header(s2, "Slide 02 · Dogwood Engine Extension (Rust)", "From Past-Only Monitoring to Bounded Future-Time MFOTL", 2)

    add_bullets(s2, 0.65, 1.62, 12.0, 1.65, [
        ("The Verification Dilemma", "Proving general unbounded liveness over arbitrary code is undecidable and unfalsifiable at runtime."),
        ("Discrete Step Horizon", "We bound obligations over <= 10 discrete decision steps rather than noisy wall-clock timers."),
        ("Engine Contribution (Rust)", "Extended AWS Dogwood grammar, AST, and interpreter to support Bounded Future-Time MFOTL (eventually within 10 steps)."),
    ], font_size=13.5)

    # Native Editable Diagram (Bottom): Past-Only vs Bounded Future-Time
    # Top Track: Existing Dogwood (Past-Only)
    t_past = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(3.45), Inches(12.03), Inches(1.5))
    t_past.adjustments[0] = 0.04
    t_past.fill.solid(); t_past.fill.fore_color.rgb = PAPER_2
    t_past.line.color.rgb = RULE; t_past.line.width = Pt(1.2)
    add_badge(s2, 0.85, 3.33, 3.6, 0.26, "EXISTING DOGWOOD · PAST-ONLY MFOTL", fill_color=MUTED, font_size=8.5)

    add_card(s2, 1.1, 3.72, 4.9, 1.0, "HISTORICAL LOOKBACK [0 .. i]", "Evaluates Past History Only", "since · formerly within ('Was user authorized?')", center=True)
    add_arrow_connector(s2, 6.0, 4.22, 6.8, 4.22, MUTED, dashed=True)
    add_card(s2, 6.8, 3.72, 5.4, 1.0, "BLIND SPOT [i+1 .. ∞]", "Future Blind Spot", "Cannot verify whether opened hold will ever resolve", fill_color=PAPER, border_color=MUTED, dashed=True, center=True)

    # Bottom Track: Extended Dogwood (Future-Time)
    t_fut = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(5.2), Inches(12.03), Inches(1.95))
    t_fut.adjustments[0] = 0.04
    t_fut.fill.solid(); t_fut.fill.fore_color.rgb = ACCENT_TINT
    t_fut.line.color.rgb = ACCENT; t_fut.line.width = Pt(1.6)
    add_badge(s2, 0.85, 5.06, 4.15, 0.24, "OUR EXTENDED DOGWOOD · FUTURE-TIME", fill_color=ACCENT, font_size=8.5)

    add_card(s2, 0.9, 5.52, 2.35, 1.32, "STEP @0 · INITIATED", "ReserveItem", "itemId: 'gpu-4090'", border_color=INK, center=True)
    add_arrow_connector(s2, 3.25, 6.18, 3.65, 6.18, ACCENT)

    # Bounded Horizon Container
    h_box = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(3.68), Inches(5.42), Inches(5.85), Inches(1.52))
    h_box.adjustments[0] = 0.04
    h_box.fill.solid(); h_box.fill.fore_color.rgb = WHITE
    h_box.line.color.rgb = ACCENT; h_box.line.width = Pt(1.8)
    add_badge(s2, 5.35, 5.30, 2.5, 0.22, "BOUNDED HORIZON [0 .. 10 STEPS]", fill_color=ACCENT, font_size=8)

    add_card(s2, 3.9, 5.65, 2.35, 1.08, "STEP @1 · FULFILLED", "ChargePayment", "card == 'valid_card'", border_color=ACCENT, tag_color=ACCENT, center=True)
    tb_or = s2.shapes.add_textbox(Inches(6.28), Inches(6.02), Inches(0.6), Inches(0.35))
    p_or = tb_or.text_frame.paragraphs[0]
    p_or.alignment = PP_ALIGN.CENTER; p_or.text = "OR"
    p_or.font.name = FONT_MONO; p_or.font.size = Pt(12); p_or.font.bold = True; p_or.font.color.rgb = ACCENT
    add_card(s2, 6.9, 5.65, 2.4, 1.08, "STEP @2..10 · ROLLBACK", "ReleaseItem", "itemId == gpu-4090", border_color=ACCENT, tag_color=ACCENT, center=True)

    add_arrow_connector(s2, 9.53, 6.15, 9.95, 6.15, MUTED, dashed=True)
    add_card(s2, 9.98, 5.48, 2.45, 1.35, "DEADLINE WALL (@10)", "Violation Triggered", "DENY before execution!", fill_color=PAPER_2, border_color=INK, title_color=ACCENT, center=True)

    set_notes(s2, """To solve this, we ground our work in formal logic. By Alpern and Schneider's classic theorem, general unbounded liveness—saying 'something good will eventually happen'—is unfalsifiable at runtime because an agent could always claim it will finish tomorrow.

We make two key formal decisions. First, we discretize time: real-world agents don't experience continuous wall-clock seconds during plan compilation; they emit discrete sequences of decisions. Second, we bound the temporal horizon to 10 action steps, creating a strict anti-starvation ceiling.

To enforce this, we extended AWS Dogwood—an industrial policy engine written in Rust. Dogwood was strictly a past-time monitor. We modified its grammar, abstract syntax tree, parser, and interpreter to support Bounded Future-Time Metric First-Order Temporal Logic. Now, Dogwood can inspect an agent's forward trajectory and formally verify that every reservation is resolved within 10 steps.""")

    # =========================================================================
    # SLIDE 3: Transductive Verification Architecture
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s3)
    add_header(s3, "Slide 03 · Transductive Compiler & Strands Repair Loop", "Transductive Verification via Strands AI Functions", 3)

    add_bullets(s3, 0.65, 1.55, 12.0, 1.55, [
        ("Transductive Paradigm", "Following Prof. Achille's vision, the agent compiles its complete candidate plan before touching physical reality."),
        ("Compile-Time Gate (< 1ms)", "Dogwood evaluates the forward trace in under 1ms, catching liveness leaks before any API call fires."),
        ("Strands post_conditions Loop", "Dogwood rejection counterexamples feed straight back into the LLM, driving autonomous self-correction (k > 1)."),
    ], font_size=13.5)

    # Native Diagram (Bottom): Feedback Loop + Pipeline + Trace
    # Feedback Node (Top of diagram)
    add_card(s3, 4.15, 3.25, 4.4, 0.85, "STRANDS POST_CONDITIONS HOOK", "Counterexample Diagnostic Feedback", "Feeds AST violation into prompt retry", fill_color=ACCENT_TINT, border_color=ACCENT, border_width=1.4, tag_color=ACCENT, center=True)

    # Pipeline Row
    add_card(s3, 0.65, 4.45, 2.2, 1.3, "01 · INPUT", "User Prompt", "Reserve gpu & cpu,\nonly buy gpu-4090.", center=False)
    add_arrow_connector(s3, 2.85, 5.1, 3.25, 5.1, MUTED)

    add_card(s3, 3.25, 4.35, 2.75, 1.5, "02 · PLANNER", "Ollama (qwen3:8b)", "@ai_function compiler\nPydantic Discriminated Unions", border_color=INK)
    add_arrow_connector(s3, 6.0, 5.1, 6.45, 5.1, LINK)
    add_badge(s3, 6.02, 4.78, 0.42, 0.22, "PLAN", fill_color=LINK, font_size=7.5)

    add_card(s3, 6.45, 4.35, 2.95, 1.5, "03 · COMPILE-TIME VERIFIER", "Dogwood Temporal Gate", "Latency < 1ms · Window <= 10", fill_color=ACCENT_TINT, border_color=ACCENT, border_width=2.0, tag_color=ACCENT, sub_color=INK)
    add_arrow_connector(s3, 9.4, 5.1, 9.9, 5.1, INK)
    add_badge(s3, 9.42, 4.78, 0.45, 0.22, "ALLOW", fill_color=INK, font_size=7.5)

    add_card(s3, 9.9, 4.45, 2.75, 1.3, "04 · EXECUTION", "Real Store APIs", "0 Leaked Holds Guaranteed", border_color=INK, sub_color=LINK)

    # Feedback Loop Connectors (Dogwood -> Feedback -> Planner)
    add_arrow_connector(s3, 7.9, 4.35, 7.9, 4.1, ACCENT)
    add_badge(s3, 7.95, 4.1, 0.72, 0.2, "REJECTED", fill_color=ACCENT, font_size=7.5)
    add_arrow_connector(s3, 4.6, 4.1, 4.6, 4.35, ACCENT, dashed=True)
    add_badge(s3, 3.65, 4.1, 0.9, 0.2, "RETRY (k>1)", fill_color=ACCENT, font_size=7.5)

    # Bottom Live Convergence Strip
    add_card(s3, 0.65, 6.05, 5.75, 1.05, "TURN 1 · DENIED (Step @1 unresolved)", "@0 Reserve(gpu) -> @1 Reserve(cpu) -> @2 Charge(gpu)", "Blocked before execution: cpu-7950x leaked!", border_color=ACCENT, tag_color=ACCENT, sub_color=ACCENT, title_size=12, sub_size=10)
    add_arrow_connector(s3, 6.42, 6.57, 6.88, 6.57, INK)
    add_card(s3, 6.9, 6.05, 5.78, 1.05, "TURN 2 · APPROVED (Agent Self-Repaired)", "@0 Reserve(gpu) -> @1 Reserve(cpu) -> @2 Charge(gpu) -> @3 Release(cpu)", "Verified clean rollback appended autonomously!", border_color=LINK, tag_color=LINK, sub_color=LINK, title_size=12, sub_size=10)

    set_notes(s3, """How does this connect to real LLM agents? We adopt the transductive verification paradigm proposed by Prof. Achille.

Rather than letting an agent execute actions blindly in the environment and hoping it doesn't crash mid-way, the agent acts as a transactional compiler. It outputs a structured candidate execution plan.

Before that plan touches the store, Dogwood acts as a formal compile-time gate. In less than one millisecond, Dogwood evaluates the forward trajectory. If the plan satisfies all temporal obligations, it is approved for execution.

Crucially, if the plan contains a liveness defect—such as an abandoned reservation—Strands AI Functions intercepts the Dogwood rejection via post_conditions. Dogwood generates a formal counterexample, and Strands feeds that diagnostic directly back to the LLM, prompting an autonomous self-correction loop.""")

    # =========================================================================
    # SLIDE 4: Demo 1 & 2 (Video Placeholder 1)
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s4)
    add_header(s4, "Slide 04 · Live Demonstrations (Demos 1 & 2)", "Happy Path (k=1) & Autonomous Self-Correction (k=2)", 4)

    add_bullets(s4, 0.65, 1.75, 5.1, 4.9, [
        ("Demo 1 (Happy Path, k=1)", "Standard valid purchase compiles and clears Dogwood gate on Turn 1 with zero delay."),
        ("Demo 2 (Liveness Defect, Turn 1)", "Asymmetric bundle prompt causes raw LLM to reserve two items, buy one, and abandon the second."),
        ("Dogwood Audit Gate", "Halt at Step @1: DENIED — Unresolved temporal obligation within 10 steps."),
        ("Self-Correction (Turn 2)", "Agent digests diagnostic counterexample, inserts ReleaseItem('cpu-7950x'), and finishes with 0 leaked holds."),
    ], font_size=14)

    add_video_placeholder(
        s4, 6.0, 1.75, 6.68, 5.15,
        "Demo 1 & 2: Happy Path & Live Self-Correction",
        "~40s",
        ".venv/bin/python transductive_shopping.py --mode agent --scenario shopping --prompt \"Reserve both item gpu-4090 and item cpu-7950x. Then buy item gpu-4090 using card in use.\"",
        "Highlight Turn #1 [REJECTED at Step @1] -> Turn #2 [APPROVED] and 0 leaked holds in Final Store State."
    )

    set_notes(s4, """Let's see this in action. In this screen-recorded demo, we run two live demonstrations using Ollama qwen3:8b.

First, we test a straightforward purchase. Notice that our formal gate introduces zero friction. Dogwood verifies the temporal contract in under a millisecond, approves the plan on Turn 1, and the purchase executes with zero leaked holds.

Now, look at the second demo. We give the agent an asymmetric prompt: 'Reserve both the GPU and the CPU, but only buy the GPU'. Here, the raw LLM makes a classic mistake: it reserves both items, buys the GPU, and completely abandons the CPU hold.

Watch the terminal: Dogwood instantly intercepts this at Step 1. It throws a formal violation: 'Unresolved temporal obligation'. Notice that no physical actions were executed against the store. Strands intercepts this diagnostic, hands the error back to the model, and on Turn 2, the agent corrects its plan by adding a ReleaseItem step. Dogwood approves, and the store finishes in a clean state.""")

    # =========================================================================
    # SLIDE 5: Demo 3 Semantic Robustness (Video Placeholder 2)
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s5)
    add_header(s5, "Slide 05 · Live Demonstration (Demo 3)", "Semantic Robustness Beyond Fragile Prompt Regexes", 5)

    add_bullets(s5, 0.65, 1.75, 5.1, 4.9, [
        ("Real-World Ambiguity", "Users phrase payment state colloquially ('card used yesterday' vs. 'card expired 2 months ago')."),
        ("Zero Brittle Regexes", "Replaced keyword matching with strongly-typed Pydantic Discriminated Unions + GBNF grammars."),
        ("Semantic Intent Mapping", "LLM evaluates is_valid_payment: bool; bridge maps cleanly to Cedar valid_card / expired_card tokens."),
        ("Guaranteed Rollback", "For expired card phrasings, agent pre-plans ReleaseItem and cleanly restores store inventory."),
    ], font_size=14)

    add_video_placeholder(
        s5, 6.0, 1.75, 6.68, 5.15,
        "Demo 3: Colloquial Prompt Invariance",
        "~30s",
        ".venv/bin/python transductive_shopping.py --mode agent --scenario shopping --prompt \"Buy gpu-4090 using card that expired 2 months ago.\"",
        "Highlight is_valid_payment=False classification, clean ReleaseItem rollback, and inventory restored."
    )

    set_notes(s5, """One major hurdle in building formal AI systems is natural language ambiguity. In real applications, users don't type clean enum values. They say 'card used yesterday' or 'card that expired two months ago'.

Naive implementations rely on brittle regex matching like `if 'valid' in text`. That fails constantly. We solved this by using Pydantic Discriminated Unions and GBNF grammar constraints.

As you can see in this demo, when a user says 'card used yesterday', the LLM classifies it as valid, Dogwood verifies that payment will succeed, and the item is purchased.

Conversely, when the user mentions an expired card, the LLM correctly infers that payment will fail, and it automatically structures a verified rollback release. In both cases, Dogwood's formal policy guarantees that warehouse stock is never left dangling.""")

    # =========================================================================
    # SLIDE 6: The Flakiness Paradox & PAC Liveness Formulation
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s6)
    add_header(s6, "Slide 06 · Environmental Non-Determinism", "The Flakiness Paradox & PAC Liveness Formulation", 6)

    add_bullets(s6, 0.65, 1.75, 5.5, 4.9, [
        ("The Flakiness Paradox", "A plan can be 100% valid on paper, yet crash mid-execution when a gateway drops 99% of requests (p = 0.01)."),
        ("Open-Loop Failure", "Step 0 Reserve succeeds, Step 1 Charge times out, Step 2 Release is never reached -> 98% Hold Leak Rate!"),
        ("Deterministic Tier", "Invariant liveness requires 100% lock finality: P(Hold Resolved) = 1.0 across all traces."),
        ("Stochastic Tier (PAC)", "Computes sample complexity N >= ceil(ln(delta) / ln(1 - p)) to guarantee 1 - delta goal success."),
    ], font_size=14)

    # Native Editable Diagram (Right): Paradox Flow + Math Card
    add_card(s6, 6.4, 1.75, 6.28, 3.05, "THE FLAKINESS PARADOX (OPEN-LOOP p = 0.01)", "", "", fill_color=PAPER_2, border_color=RULE)
    add_card(s6, 6.65, 2.22, 1.75, 1.2, "STEP @0", "ReserveItem", "Store hold locked", center=True)
    add_arrow_connector(s6, 8.4, 2.82, 8.68, 2.82, INK)
    add_card(s6, 8.68, 2.22, 1.85, 1.2, "STEP @1", "504 Timeout!", "p = 0.01 drops call", border_color=ACCENT, title_color=ACCENT, center=True)
    add_arrow_connector(s6, 10.53, 2.82, 10.8, 2.82, ACCENT, dashed=True)
    add_card(s6, 10.8, 2.22, 1.65, 1.2, "STEP @2", "Never Reached", "98% LEAK RATE!", fill_color=ACCENT_TINT, border_color=ACCENT, title_color=ACCENT, center=True)

    tb_math_note = s6.shapes.add_textbox(Inches(6.65), Inches(3.8), Inches(5.8), Inches(0.8))
    p_mn = tb_math_note.text_frame.paragraphs[0]
    p_mn.text = "Compile-time verification alone cannot prevent mid-flight runtime exceptions."
    p_mn.font.name = FONT_SERIF; p_mn.font.italic = True; p_mn.font.size = Pt(14); p_mn.font.color.rgb = INK

    # Math Box Bottom Right
    add_card(
        s6, 6.4, 5.05, 6.28, 1.85,
        "PAC SAMPLE COMPLEXITY BOUND",
        "N(p, delta)  >=  ceil( ln(delta) / ln(1 - p) )",
        "Example: p = 0.01, target 95% (delta = 0.05)  ==>  N = 299 retries",
        fill_color=ACCENT_TINT, border_color=ACCENT, border_width=1.8, tag_color=ACCENT, title_size=17, sub_size=11.5, center=True
    )

    set_notes(s6, """Now we arrive at the most challenging vector of our research: environmental non-determinism, or what we call 'The Flakiness Paradox'.

Suppose an agent's plan is 100% compliant at compile time: Reserve, Charge, Release. But what happens if the physical payment gateway drops 99% of requests due to network flakiness?

In a naive open-loop system, Step 0 succeeds, but Step 1 crashes with a timeout. The program halts, Step 2 is never reached, and the inventory hold is permanently leaked. In our empirical testing under a 99% drop rate, the static agent suffered a 98% hold leak rate!

To fix this, we formulated PAC Liveness—Probably Approximately Correct Liveness. We decompose the problem into two tiers: a deterministic invariant that guarantees the hold is ALWAYS resolved with probability 1.0, and a stochastic tier that computes the statistical sample complexity N needed to achieve 95% purchase confidence.""")

    # =========================================================================
    # SLIDE 7: Two-Layer PAC Architecture
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s7)
    add_header(s7, "Slide 07 · Decoupled Verification & Stochastic Execution", "Two-Layer Architecture: Decoupling Policy from Retries", 7)

    add_bullets(s7, 0.65, 1.55, 12.0, 1.55, [
        ("Why Dogwood's Window Must NOT Inflate", "Extending Dogwood to 299 steps breaks anti-starvation. The <= 10-step ceiling is a sacred contract."),
        ("Layer 1 (Logical Contract)", "Agent outputs a compact 3-step contract (Reserve -> Charge -> Release), verified by Dogwood in < 1ms."),
        ("Layer 2 (Runtime PAC Tool)", "Tool executes N = 299 retries internally; if all fail, automatically executes pre-verified ReleaseItem."),
    ], font_size=13.5)

    # Layer 1 Container
    l1 = s7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(3.25), Inches(12.03), Inches(1.65))
    l1.adjustments[0] = 0.04
    l1.fill.solid(); l1.fill.fore_color.rgb = ACCENT_TINT
    l1.line.color.rgb = ACCENT; l1.line.width = Pt(1.8)
    add_badge(s7, 0.85, 3.13, 4.2, 0.24, "L1 · LOGICAL CONTRACT (DOGWOOD <= 10 STEPS)", fill_color=ACCENT, font_size=8)

    add_card(s7, 0.9, 3.55, 2.35, 1.15, "STEP @0", "ReserveItem", "Opens inventory hold", border_color=ACCENT, center=True)
    add_arrow_connector(s7, 3.25, 4.12, 3.65, 4.12, ACCENT)
    add_card(s7, 3.65, 3.55, 2.75, 1.15, "STEP @1", "ChargePayment", "delta=0.05, max_retries=299", border_color=ACCENT, sub_color=ACCENT, center=True)
    add_arrow_connector(s7, 6.4, 4.12, 6.8, 4.12, ACCENT)
    add_card(s7, 6.8, 3.55, 2.45, 1.15, "STEP @2 (FALLBACK)", "ReleaseItem", "Pre-verified rollback", border_color=ACCENT, center=True)
    add_card(s7, 9.6, 3.55, 2.8, 1.15, "VERIFIED IN < 1ms", "P(Resolved) = 1.0", "3-step topology intact", border_color=RULE, tag_color=ACCENT, center=True)

    add_arrow_connector(s7, 6.66, 4.9, 6.66, 5.28, INK, width=2.0)

    # Layer 2 Container
    l2 = s7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(5.32), Inches(12.03), Inches(1.88))
    l2.adjustments[0] = 0.04
    l2.fill.solid(); l2.fill.fore_color.rgb = PAPER_2
    l2.line.color.rgb = INK; l2.line.width = Pt(1.4)
    add_badge(s7, 0.85, 5.2, 4.5, 0.24, "L2 · RUNTIME TOOL EXECUTION (STOCHASTIC LOOP)", fill_color=INK, font_size=8)

    add_card(s7, 0.9, 5.6, 2.2, 1.35, "EXEC #0", "ReserveItem", "-> RESERVED", sub_color=LINK, center=True)
    add_arrow_connector(s7, 3.1, 6.27, 3.5, 6.27, MUTED)
    add_card(s7, 3.5, 5.55, 4.2, 1.45, "EXEC #1 · PAC RETRY ENGINE", "ChargePayment Loop (t = 1..299)", "p=0.01 | Logs: 'trial #49 / 299 required'", border_color=INK, center=True)
    add_arrow_connector(s7, 7.7, 5.95, 8.35, 5.85, LINK)
    add_arrow_connector(s7, 7.7, 6.6, 8.35, 6.7, ACCENT)

    add_card(s7, 8.35, 5.48, 4.05, 0.72, "TRIAL t <= 299 SUCCEEDS (89%)", "PAID (Skip Step #2 Release)", "", border_color=LINK, tag_color=LINK, title_size=12, center=False)
    add_card(s7, 8.35, 6.32, 4.05, 0.76, "ALL 299 EXHAUST -> EXEC #2 RELEASE", "RELEASED (0.0% Leak Rate!)", "", fill_color=ACCENT_TINT, border_color=ACCENT, tag_color=ACCENT, title_size=12, center=False)

    set_notes(s7, """A naive solution to network retries would be inflating Dogwood's temporal window from 10 steps to 300 steps. But that destroys the entire purpose of liveness! Allowing an agent to hold inventory across 300 steps is the very definition of resource starvation.

Our breakthrough is the Two-Layer Architecture. In Layer 1, the LLM emits a compact 3-step logical contract: Reserve, Charge, Release. Dogwood verifies this contract within its strict 10-step ceiling.

In Layer 2, the runtime execution tool encapsulates the PAC retry loop. Given p = 0.01 and a 95% target confidence, the tool computes N = 299 attempts. If any trial succeeds, the hold is converted to a purchase. But if all 299 attempts fail, the runtime automatically executes the pre-verified ReleaseItem step. The inventory is restored, and the store maintains zero leaked holds.""")

    # =========================================================================
    # SLIDE 8: Demo 4 PAC Liveness (Video Placeholder 3)
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s8)
    add_header(s8, "Slide 08 · Live Demonstration (Demo 4)", "PAC Liveness in Action Under 99% Flakiness (p = 0.01)", 8)

    add_bullets(s8, 0.65, 1.75, 5.1, 4.9, [
        ("Extreme Hostile Network", "Simulated payment gateway drops 99% of incoming requests (p = 0.01)."),
        ("Dynamic PAC Calculation", "Agent parameterizes ChargePayment with N = ceil(ln(0.05)/ln(0.99)) = 299 required trials."),
        ("Real-Time Trial Logging", "Live execution logs trial count: 'PAID on trial #49 / 299 required (target=95.0%)'."),
        ("Zero Hold Starvation", "If all 299 fail, fallback ReleaseItem fires automatically -> 0 leaked holds."),
    ], font_size=14)

    add_video_placeholder(
        s8, 6.0, 1.75, 6.68, 5.15,
        "Demo 4: Live PAC Agent Under 99% Flakiness",
        "~35s",
        ".venv/bin/python transductive_shopping.py --mode agent --benchmark pac --flaky-prob 0.01 --delta 0.05",
        "Zoom in on PAC calculation N=299, Dogwood approval under <= 10 steps, and 'succeeded on trial #t / 299 required'."
    )

    set_notes(s8, """Let's watch this live. In this video, we simulate a severe real-world failure: a payment gateway where 99 out of 100 requests drop (p = 0.01).

Notice what happens when the agent runs. First, the agent formulates its compact 3-step plan, and Dogwood approves it instantly.

Then, look at the execution log. The PAC engine calculates that to satisfy the user's 95% confidence bound, it must be prepared to attempt up to 299 trials. In this run, payment succeeds on trial number 49.

And if all 299 trials were to fail—representing the 5% tail risk—the pre-verified ReleaseItem step triggers automatically. The hold is cleanly released, and the store state reports exactly zero leaked holds. We have achieved high probability of goal completion without compromising our deterministic safety invariant.""")

    # =========================================================================
    # SLIDE 9: Empirical Results (Monte Carlo Benchmark Table)
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s9)
    add_header(s9, "Slide 09 · Experimental Validation (100 Monte Carlo Trials)", "Empirical Results: Static Baseline vs. PAC Two-Layer", 9)

    add_bullets(s9, 0.65, 1.62, 12.0, 1.6, [
        ("Monte Carlo Setup", "Evaluated 100 simulated checkout runs per architecture under severe network flakiness (p = 0.01)."),
        ("Static Agent Failure", "Open-loop verified agent suffered a devastating 98.0% Hold Leak Rate and 2.0% purchases."),
        ("PAC Two-Layer Frontier", "Achieved 0.0% Hold Leak Rate (100% safe) and 86%–89% purchases (matching 90.09% PAC bound)."),
    ], font_size=14)

    # Native Editable Comparison Table
    rows, cols = 5, 5
    tbl_shape = s9.shapes.add_table(rows, cols, Inches(0.65), Inches(3.5), Inches(12.03), Inches(3.25))
    tbl = tbl_shape.table
    col_widths = [Inches(3.6), Inches(2.0), Inches(2.1), Inches(2.23), Inches(2.1)]
    for i, w in enumerate(col_widths):
        tbl.columns[i].width = w

    headers = ["Agent Architecture", "Logical Plan Size", "Dogwood Window", "Hold Leak Rate", "Purchase Success"]
    data = [
        ["Baseline Static Agent (Open-loop)", "2 steps", "<= 10 steps", "98.0% (LEAKED!)", "2.0%"],
        ["PAC Agent (Single Session, N=5)", "7 steps", "<= 10 steps", "0.0% (SAFE)", "5.0%"],
        ["PAC Multi-Session (46 sessions)", "<= 6 steps / sess", "<= 10 steps", "0.0% (SAFE)", "89.0%"],
        ["PAC Two-Layer (Our System)", "3 logical steps", "<= 10 steps", "0.0% (SAFE)", "86.0% – 89.0%"],
    ]

    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid(); cell.fill.fore_color.rgb = INK
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
        p.text = h_text
        p.font.name = FONT_SANS; p.font.size = Pt(12.5); p.font.bold = True; p.font.color.rgb = WHITE

    for r_idx, row_vals in enumerate(data, start=1):
        is_last = r_idx == len(data)
        for c_idx, val in enumerate(row_vals):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = ACCENT_TINT if is_last else (WHITE if r_idx % 2 == 1 else PAPER_2)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
            p.text = val
            p.font.name = FONT_SANS if c_idx == 0 else FONT_MONO
            p.font.size = Pt(12.5)
            p.font.bold = is_last or (c_idx == 3)
            if r_idx == 1 and c_idx == 3:
                p.font.color.rgb = ACCENT
            elif is_last and c_idx in (0, 3, 4):
                p.font.color.rgb = ACCENT if c_idx == 0 else LINK
            else:
                p.font.color.rgb = INK

    set_notes(s9, """To rigorously prove these properties, we ran 100 Monte Carlo trials under extreme 99% network drops.

The numbers tell an undeniable story. The baseline static agent leaked inventory holds 98% of the time, crashing and starving resources. Limiting retries to a single session of 5 steps prevents leaks, but purchase success collapses to 5%.

Our Two-Layer PAC architecture achieves the ideal frontier: it maintains a 0.0% hold leak rate—perfect resource safety—while achieving an 86% to 89% purchase success rate, matching our theoretical PAC bound of 90.09%.

This confirms that formal liveness and empirical goal reachability can be reconciled in stochastic environments.""")

    # =========================================================================
    # SLIDE 10: Open Frontiers & Conclusion
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s10)
    add_header(s10, "Slide 10 · Research Roadmap & Conclusion", "Future Frontiers in Formal Agent Liveness", 10)

    add_bullets(s10, 0.65, 1.55, 12.0, 1.3, [
        ("Delivered Foundation", "Bounded Future-Time Dogwood engine + Strands transductive repair + Two-Layer PAC Liveness (0% hold leaks)."),
        ("Branching & Multi-Agent Extensions", "Scaling from single linear paths to CTL* contingency trees and Lyapunov multi-agent dialogue convergence."),
    ], font_size=13.5)

    # Native Tree Diagram
    add_card(s10, 4.15, 2.95, 5.0, 0.85, "FOUNDATION DELIVERED", "Transductive PAC Agent Liveness", "Dogwood Rust MFOTL + Strands + Two-Layer Retries", fill_color=ACCENT_TINT, border_color=ACCENT, border_width=1.8, tag_color=ACCENT, center=True)

    # Tree Orthogonal Bus
    add_arrow_connector(s10, 6.65, 3.8, 6.65, 4.35, MUTED)
    bus = s10.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(2.5), Inches(4.12), Inches(10.8), Inches(4.12))
    bus.line.color.rgb = MUTED; bus.line.width = Pt(1.5)
    add_arrow_connector(s10, 2.5, 4.12, 2.5, 4.35, MUTED)
    add_arrow_connector(s10, 10.8, 4.12, 10.8, 4.35, ACCENT)

    # Frontier 1
    add_card(s10, 0.65, 4.38, 3.7, 2.65, "VECTOR 01", "Branching Policy Trees", "", fill_color=PAPER_2, border_color=RULE)
    add_card(s10, 0.85, 5.08, 3.3, 0.85, "CTL* ALL-PATH LIVENESS", "Verify Every Contingency", "Pre-computed fallback forests", border_color=RULE, tag_color=LINK, title_size=12, sub_size=10)
    add_card(s10, 0.85, 6.02, 3.3, 0.85, "ZERO RE-PLANNING", "Bounded Branch Trees", "Guarantees A<>phi on all paths", border_color=RULE, title_size=12, sub_size=10)

    # Frontier 2
    add_card(s10, 4.8, 4.38, 3.7, 2.65, "VECTOR 02", "Multi-Agent Livelock", "", fill_color=PAPER_2, border_color=RULE)
    add_card(s10, 5.0, 5.08, 3.3, 0.85, "LYAPUNOV PROGRESS", "Monotonic Convergence", "Scalar potential V(s) -> 0", border_color=RULE, tag_color=LINK, title_size=12, sub_size=10)
    add_card(s10, 5.0, 6.02, 3.3, 0.85, "ANTI-PING-PONG MONITORS", "Terminate Dialogue Cycles", "Prevent infinite chatter loops", border_color=RULE, title_size=12, sub_size=10)

    # Frontier 3
    add_card(s10, 8.95, 4.38, 3.73, 2.65, "VECTOR 03", "Mechanized Proofs", "", fill_color=ACCENT_TINT, border_color=ACCENT, tag_color=ACCENT)
    add_card(s10, 9.15, 5.08, 3.33, 0.85, "LEAN 4 CO-GENERATION", "Proof-Carrying Plans", "Inductive termination proofs", border_color=ACCENT, tag_color=ACCENT, title_size=12, sub_size=10)
    add_card(s10, 9.15, 6.02, 3.33, 0.85, "ZERO-TRUST KERNEL", "Verified Beyond Traces", "Machine-checked invariants", border_color=RULE, title_size=12, sub_size=10)

    set_notes(s10, """To conclude, we have demonstrated that liveness verification is the missing pillar for production-grade agentic AI. By extending AWS Dogwood with bounded future-time MFOTL, combining it with Strands transductive verification, and formulating PAC Liveness, we proved that autonomous agents can guarantee clean transactional finality even under extreme flakiness.

Looking ahead, we see exciting research frontiers: extending linear traces to branching CTL* contingency trees, formulating Lyapunov progress metrics for multi-agent conversations, and co-generating mechanized Lean 4 termination proofs directly alongside agent plans.

Thank you very much. I am now excited to open the floor to questions.""")

    # =========================================================================
    # SLIDE 11: Backup Q&A Cheat Sheet
    # =========================================================================
    s11 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s11)
    add_header(s11, "Backup Slide · 5-Minute Faculty & Class Q&A", "Anticipated Questions & Formal Answers", 11)

    qas = [
        ("Q1: Why not just a Python try...finally block?", "Distributed multi-agent workflows cross microservice boundaries and asynchronous LLM loops where Python execution can halt or divert before reaching finally. Transductive verification audits the plan topology before execution."),
        ("Q2: Isn't bounded liveness mathematically a safety property?", "Yes—by Alpern & Schneider (1985), finite-horizon properties are topologically closed. However, bounded liveness operationalizes liveness intent into an enforceable non-starvation contract."),
        ("Q3: Why discrete steps (<= 10) instead of wall-clock seconds?", "Wall-clock seconds are noisy and hardware-dependent (e.g., slow LLM inference). Agents emit discrete action indices [@0, @1, ...], making discrete step ceilings deterministic."),
        ("Q4: How does Dogwood lower temporal rules into Cedar?", "Two-phase hoisting: temporal subformulas are lifted into synthetic context.__temporal_N booleans; the Rust engine evaluates forward traces and populates Cedar context."),
        ("Q5: What if gateway success probability p is unknown?", "Empirical Bernstein confidence bounds can update p online via multi-armed bandits. Crucially, the P(Hold Resolved) = 1.0 rollback invariant holds even if p drops to 0."),
    ]
    y_pos = 1.6
    for q_txt, a_txt in qas:
        add_card(s11, 0.65, y_pos, 12.03, 1.0, None, q_txt, a_txt, fill_color=WHITE, border_color=RULE, title_color=ACCENT, sub_color=INK, title_size=13, sub_size=11)
        y_pos += 1.12

    set_notes(s11, """Backup slide for the 5-minute Q&A session. Contains quick formal talking points covering Python try...finally vs distributed topology, Alpern & Schneider topological distinction, discrete step ceilings vs wall-clock timers, Dogwood hoisting into Cedar, and handling unknown p.""")

    prs.save(out_path)
    print(f"Presentation saved cleanly to: {out_path}")


if __name__ == "__main__":
    build_deck("CS269_Agent_Liveness_Presentation.pptx")
