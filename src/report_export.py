import csv
import io
import os

from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont

_FONT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "assets", "fonts", "Inter-Variable.ttf"
)

_CARD_INK = (11, 11, 12)
_CARD_WHITE = (255, 255, 255)
_CARD_LIME = (197, 217, 39)
_CARD_ROSE = (191, 142, 135)
_CARD_BLUSH = (216, 201, 199)
_CARD_YELLOW = (229, 230, 84)
_CARD_MUTED = (91, 91, 99)

_UNICODE_REPLACEMENTS = {
    "—": "-",
    "–": "-",
    "‘": "'",
    "’": "'",
    "“": '"',
    "”": '"',
    "…": "...",
    "→": "->",
    "↑": "^",
    "↓": "v",
    "·": "-",
}


def _safe(text):
    """fpdf2's core fonts only support latin-1 -- normalize the common unicode punctuation
    an LLM tends to produce (em dashes, smart quotes, arrows) before falling back to a
    lossy encode for anything else, so the PDF never crashes on generated text."""
    text = str(text)
    for src, dst in _UNICODE_REPLACEMENTS.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", "replace").decode("latin-1")


def _trend_text(trend):
    if not trend:
        return ""
    sign = "+" if trend["pct_change"] >= 0 else ""
    return f"{sign}{trend['pct_change']:.1f}% vs last run ({trend['previous']})"


def build_pdf_report(inputs, quant_result, qual_result, trend_map, generated_at):
    """Renders the evaluation report as a clean, single-file PDF a marketer can hand to a
    stakeholder -- same content as the on-screen report, trend_map optional."""
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()
    pdf.set_margins(18, 18, 18)

    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(0, 10, "BENCH-FIT Evaluation Report", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(90, 90, 99)
    context_line = " | ".join(
        _safe(v)
        for v in [
            inputs["industry"],
            inputs["stage"],
            inputs["business_model"],
            inputs["channel"],
            inputs["campaign_type"],
            inputs.get("audience_type", ""),
            inputs.get("funnel_stage", ""),
        ]
        if v
    )
    pdf.multi_cell(0, 5, context_line, new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 5, f"Generated {_safe(generated_at)}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_text_color(11, 11, 12)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 7, "Executive Summary", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5.5, _safe(quant_result.get("overall_feedback", "")), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 7, "Performance Summary", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 9)
    col_widths = [38, 28, 38, 36, 34]
    headers = ["Metric", "Actual", "Benchmark", "Verdict", "vs. Last Run"]
    pdf.set_fill_color(240, 240, 242)
    for w, h in zip(col_widths, headers):
        pdf.cell(w, 7, _safe(h), border=1, fill=True)
    pdf.ln()
    pdf.set_font("Helvetica", "", 9)
    for r in quant_result["results"]:
        trend = trend_map.get(r["metric"].lower()) if trend_map else None
        row = [r["metric"], r["actual"], r["benchmark"], r["verdict"], _trend_text(trend) or "-"]
        for w, val in zip(col_widths, row):
            pdf.cell(w, 7, _safe(val)[:40], border=1)
        pdf.ln()
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 7, "Detailed Analysis", new_x="LMARGIN", new_y="NEXT")
    for r in quant_result["results"]:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 6, _safe(f"{r['metric']} -- {r['verdict']}"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9.5)
        pdf.multi_cell(0, 5, _safe(r["feedback"]), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

    recommendations = quant_result.get("recommendations", [])
    if recommendations:
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 7, "Recommended Next Steps", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9.5)
        for rec in recommendations:
            pdf.multi_cell(0, 5.5, _safe(f"- {rec}"), new_x="LMARGIN", new_y="NEXT")

    if qual_result:
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 7, "Qualitative Assessment", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9.5)
        pdf.multi_cell(
            0,
            5.5,
            _safe(
                f"Tone fit: {qual_result['tone_fit_score']}/5 -- {qual_result['tone_fit_reason']}\n"
                f"Message clarity: {qual_result['clarity_score']}/5 -- {qual_result['clarity_reason']}\n"
                f"{qual_result['overall_feedback']}"
            ),
            new_x="LMARGIN",
            new_y="NEXT",
        )

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(120, 120, 128)
    pdf.multi_cell(
        0,
        4.5,
        "Every number above traces back to: the agent's research -> the benchmark reviewed "
        "and approved by the marketer -> this comparison. Portfolio project, not a production service.",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    return bytes(pdf.output())


def build_csv_report(quant_result, trend_map):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Metric", "Actual", "Benchmark", "Verdict", "Previous Run", "% Change vs. Last Run", "Feedback"])
    for r in quant_result["results"]:
        trend = trend_map.get(r["metric"].lower()) if trend_map else None
        previous = trend["previous"] if trend else ""
        pct_change = f"{trend['pct_change']:.1f}%" if trend else ""
        writer.writerow([r["metric"], r["actual"], r["benchmark"], r["verdict"], previous, pct_change, r["feedback"]])
    return buf.getvalue()


def _card_font(size, weight=400):
    """Inter is a variable font; pick a weight on the fly instead of shipping one file per weight."""
    font = ImageFont.truetype(_FONT_PATH, size)
    try:
        font.set_variation_by_axes([32 if size >= 28 else 14, weight])
    except Exception:
        pass
    return font


def _card_wrap(draw, text, font, max_width):
    words = text.split()
    lines, current = [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _card_rounded_mask(size, radius):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return mask


def build_result_card(inputs, quant_result, generated_at):
    """Renders a shareable PNG summary of the evaluation in BenchFit's own brand --
    a result 'card' a marketer can save and post, not the full on-screen report."""
    width, height, top_h = 1080, 1350, 560

    canvas = Image.new("RGBA", (width, height), _CARD_WHITE + (255,))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, width, top_h], fill=_CARD_LIME + (255,))

    # flat, solid organic blob accents peeking in from the corners -- brand colors, no blur,
    # so they read as clean shapes rather than a muddy color blend
    blob_layer = Image.new("RGBA", (width, top_h), (0, 0, 0, 0))
    blob_draw = ImageDraw.Draw(blob_layer)
    blob_draw.ellipse([width - 360, -140, width + 120, 300], fill=_CARD_ROSE + (255,))
    blob_draw.ellipse([-160, top_h - 220, 220, top_h + 140], fill=_CARD_BLUSH + (255,))
    canvas.alpha_composite(blob_layer, (0, 0))

    # wordmark, contrast-safe on the lime band: ink "BENCH" + white "FIT"
    word_font = _card_font(46, 800)
    bench_w = draw.textlength("BENCH", font=word_font)
    fit_w = draw.textlength("FIT", font=word_font)
    wx = (width - (bench_w + fit_w)) / 2
    draw.text((wx, 64), "BENCH", font=word_font, fill=_CARD_INK)
    draw.text((wx + bench_w, 64), "FIT", font=word_font, fill=_CARD_WHITE)

    # headline stat: the dominant verdict across metrics, as a white rounded tile
    verdict_counts = {}
    for r in quant_result["results"]:
        verdict_counts[r["verdict"]] = verdict_counts.get(r["verdict"], 0) + 1
    total = len(quant_result["results"]) or 1
    dominant_verdict, dominant_count = max(verdict_counts.items(), key=lambda kv: kv[1])

    card_w, card_h = 620, 300
    card_x, card_y = (width - card_w) // 2, 170
    stat_card = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    stat_draw = ImageDraw.Draw(stat_card)
    stat_draw.rounded_rectangle([0, 0, card_w - 1, card_h - 1], radius=36, fill=_CARD_WHITE + (255,))
    num_font = _card_font(96, 800)
    label_font = _card_font(30, 700)
    num_text = f"{dominant_count}/{total}"
    num_w = stat_draw.textlength(num_text, font=num_font)
    stat_draw.text(((card_w - num_w) / 2, 46), num_text, font=num_font, fill=_CARD_INK)
    label_y = 176
    for line in _card_wrap(stat_draw, dominant_verdict, label_font, card_w - 80):
        line_w = stat_draw.textlength(line, font=label_font)
        stat_draw.text(((card_w - line_w) / 2, label_y), line, font=label_font, fill=_CARD_MUTED)
        label_y += 38
    canvas.alpha_composite(stat_card, (card_x, card_y))

    # bottom section: context + summary, on white
    pad = 72
    y = top_h + 56

    title = " · ".join(v for v in [inputs.get("industry"), inputs.get("channel")] if v)
    title_font = _card_font(50, 800)
    for line in _card_wrap(draw, title, title_font, width - pad * 2)[:2]:
        draw.text((pad, y), line, font=title_font, fill=_CARD_INK)
        y += 58
    y += 10

    chip_font = _card_font(26, 700)
    cx = pad
    for val in [inputs.get("stage"), inputs.get("business_model"), inputs.get("campaign_type")]:
        if not val:
            continue
        chip_w, chip_h = draw.textlength(val, font=chip_font) + 36, 48
        if cx + chip_w > width - pad:
            break
        draw.rounded_rectangle([cx, y, cx + chip_w, y + chip_h], radius=chip_h / 2, fill=_CARD_BLUSH + (255,))
        draw.text((cx + 18, y + 10), val, font=chip_font, fill=(107, 74, 68))
        cx += chip_w + 14
    y += 72

    summary = quant_result.get("overall_feedback", "")
    if len(summary) > 180:
        summary = summary[:177].rsplit(" ", 1)[0] + "..."
    body_font = _card_font(32, 400)
    for line in _card_wrap(draw, summary, body_font, width - pad * 2)[:4]:
        draw.text((pad, y), line, font=body_font, fill=(56, 56, 63))
        y += 42
    y += 28

    _VERDICT_DOTS = {
        "Above benchmark": (30, 123, 60),
        "Within benchmark": (138, 91, 0),
        "Below benchmark": (179, 38, 30),
        "Estimated (general benchmark)": (92, 107, 18),
        "No benchmark available": _CARD_MUTED,
    }
    metric_font = _card_font(30, 700)
    metric_sub_font = _card_font(24, 400)
    footer_top = height - 170
    for r in quant_result["results"]:
        if y + 46 > footer_top:
            break
        draw.ellipse([pad, y + 8, pad + 16, y + 24], fill=_VERDICT_DOTS.get(r["verdict"], _CARD_MUTED))
        draw.text((pad + 30, y), r["metric"], font=metric_font, fill=_CARD_INK)
        name_w = draw.textlength(r["metric"], font=metric_font)
        draw.text(
            (pad + 30 + name_w + 16, y + 4),
            f'{r["actual"]} vs. {r["benchmark"]}',
            font=metric_sub_font,
            fill=_CARD_MUTED,
        )
        y += 44

    draw.line([pad, height - 140, width - pad, height - 140], fill=(231, 231, 234), width=2)
    draw.text((pad, height - 110), "benchfit.streamlit.app", font=_card_font(26, 700), fill=_CARD_INK)
    draw.text((pad, height - 70), f"Generated {generated_at}", font=_card_font(24, 400), fill=_CARD_MUTED)

    canvas.putalpha(_card_rounded_mask((width, height), 56))

    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    return buf.getvalue()
