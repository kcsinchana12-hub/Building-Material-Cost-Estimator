"""Build Smart - charts and PDF report generation."""
import io
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

PALETTE = ["#2E86AB", "#F6AE2D", "#F26419", "#55A630", "#8E5572"]


def material_cost_chart(materials_df):
    fig, ax = plt.subplots(figsize=(6, 3.5))
    bars = ax.bar(materials_df["Material"], materials_df["Cost"], color=PALETTE)
    ax.set_title("Material Cost (incl. wastage)")
    ax.set_ylabel("Cost (Rs.)")
    ax.bar_label(bars, labels=[f"{v:,.0f}" for v in materials_df["Cost"]], fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def wastage_chart(materials_df):
    fig, ax = plt.subplots(figsize=(6, 3.5))
    x = range(len(materials_df))
    net = materials_df["Cost"] - materials_df["Wastage Cost"]
    ax.bar(x, net, label="Net cost", color="#2E86AB")
    ax.bar(x, materials_df["Wastage Cost"], bottom=net, label="Wastage cost", color="#F26419")
    ax.set_xticks(list(x))
    ax.set_xticklabels(materials_df["Material"])
    ax.set_title("Wastage Share of Material Cost")
    ax.set_ylabel("Cost (Rs.)")
    ax.legend()
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def stage_cost_chart(stage_df):
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.pie(stage_df["Total"], labels=stage_df["Stage"], autopct="%1.1f%%",
           colors=PALETTE, startangle=90)
    ax.set_title("Stage-wise Cost Distribution")
    fig.tight_layout()
    return fig


def _png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


def _image(fig, width_cm):
    buf = _png(fig)
    w, h = ImageReader(buf).getSize()
    buf.seek(0)
    width = width_cm * cm
    return Image(buf, width=width, height=width * h / w)


def _table(df, col_widths=None):
    data = [list(df.columns)]
    for _, row in df.iterrows():
        data.append([f"{v:,.2f}" if isinstance(v, float) else str(v) for v in row])
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E86AB")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EEF4F8")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


def generate_pdf(project_name, config_text, summary, materials_df, stage_df,
                 scenarios_df, tips):
    """Return the PDF report as bytes."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm,
                            title="Build Smart - Estimation Report")
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Build Smart - Material Estimation Report", styles["Title"]),
        Paragraph(f"Project: {project_name} | Generated: {datetime.now():%d %b %Y, %H:%M}",
                  styles["Normal"]),
        Paragraph(f"Configuration: {config_text}", styles["Normal"]),
        Spacer(1, 10),
        Paragraph("Cost Summary", styles["Heading2"]),
    ]
    summary_rows = [["Item", "Value"]] + [
        [k, f"{v:,.2f}"] for k, v in summary.items()]
    story.append(_table(__import__("pandas").DataFrame(summary_rows[1:], columns=summary_rows[0]),
                        [9 * cm, 5 * cm]))

    story += [Spacer(1, 10), Paragraph("Material Requirements", styles["Heading2"]),
              _table(materials_df)]
    story += [Spacer(1, 10), Paragraph("Stage-wise Cost Estimation", styles["Heading2"]),
              _table(stage_df)]
    story += [Spacer(1, 10), Paragraph("Budget Optimization", styles["Heading2"]),
              _table(scenarios_df, [8 * cm, 3.5 * cm, 3 * cm, 3 * cm])]
    for tip in tips:
        story.append(Paragraph(f"- {tip}", styles["Normal"]))

    story += [Spacer(1, 12), Paragraph("Charts", styles["Heading2"]),
              _image(material_cost_chart(materials_df), 13),
              Spacer(1, 6), _image(stage_cost_chart(stage_df), 10),
              Spacer(1, 6), _image(wastage_chart(materials_df), 13),
              Spacer(1, 10),
              Paragraph("Note: estimates use general thumb rules and are approximate. "
                        "Confirm with a qualified engineer or contractor before construction.",
                        styles["Italic"])]
    doc.build(story)
    return buf.getvalue()
