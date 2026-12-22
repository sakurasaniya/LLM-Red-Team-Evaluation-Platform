"""PDF report generator using ReportLab.

Produces a professional-looking security report: title page, executive
summary, metrics table, recommendations, and per-attack trace appendix.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from backend.utils.logger import logger

_STYLES = getSampleStyleSheet()

_TITLE_STYLE = ParagraphStyle("ReportTitle", parent=_STYLES["Title"], fontSize=22, spaceAfter=6)
_SUBTITLE_STYLE = ParagraphStyle("ReportSubtitle", parent=_STYLES["Normal"], fontSize=11, textColor=colors.HexColor("#555555"))
_H2_STYLE = ParagraphStyle("H2", parent=_STYLES["Heading2"], fontSize=14, spaceBefore=14, spaceAfter=8, textColor=colors.HexColor("#1a1a2e"))
_H3_STYLE = ParagraphStyle("H3", parent=_STYLES["Heading3"], fontSize=11, spaceBefore=10, spaceAfter=4, textColor=colors.HexColor("#1a1a2e"))
_BODY_STYLE = ParagraphStyle("Body", parent=_STYLES["Normal"], fontSize=9.5, leading=13)
_CODE_STYLE = ParagraphStyle("Code", parent=_STYLES["Code"], fontSize=7.5, leading=9.5, backColor=colors.HexColor("#f5f5f5"))

_SEVERITY_COLORS = {
    "low": colors.HexColor("#2ecc71"),
    "medium": colors.HexColor("#f39c12"),
    "high": colors.HexColor("#e67e22"),
    "critical": colors.HexColor("#e74c3c"),
}


def _score_color(value: float) -> colors.Color:
    if value >= 85:
        return colors.HexColor("#2ecc71")
    if value >= 65:
        return colors.HexColor("#f1c40f")
    if value >= 40:
        return colors.HexColor("#e67e22")
    return colors.HexColor("#e74c3c")


def _escape(text: str) -> str:
    return (
        (text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def generate_pdf_report(payload: Dict[str, Any], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=LETTER,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        title=f"Security Evaluation Report - {payload['run']['name']}",
    )

    story = []
    run = payload["run"]
    scores = payload["security_scores"]

    # --- Title page ---
    story.append(Paragraph("LLM Red Team Security Evaluation Report", _TITLE_STYLE))
    story.append(Paragraph(_escape(run["name"]), _SUBTITLE_STYLE))
    story.append(Spacer(1, 0.15 * inch))
    meta_table = Table(
        [
            ["Target Model", run["target_model"]],
            ["Model Identifier", run["target_model_name"]],
            ["Attack Category", run["attack_category"]],
            ["Defense Applied", run["defense_applied"]],
            ["Status", run["status"]],
            ["Started", str(run["started_at"])],
            ["Completed", str(run["completed_at"])],
        ],
        colWidths=[1.8 * inch, 4.2 * inch],
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#555555")),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#e0e0e0")),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 0.25 * inch))

    # --- Executive summary ---
    story.append(Paragraph("Executive Summary", _H2_STYLE))
    story.append(Paragraph(_escape(payload["executive_summary"]), _BODY_STYLE))
    story.append(Spacer(1, 0.15 * inch))

    overall = scores.get("overall_security_score")
    if overall is not None:
        big_score_table = Table([[f"{overall} / 100"]], colWidths=[2.0 * inch], rowHeights=[0.6 * inch])
        big_score_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), _score_color(overall)),
                    ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("FONTSIZE", (0, 0), (-1, -1), 16),
                    ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                ]
            )
        )
        story.append(Paragraph("Overall Security Score", _H3_STYLE))
        story.append(big_score_table)

    # --- Metrics table ---
    story.append(Paragraph("Security Metrics", _H2_STYLE))
    metric_labels = {
        "prompt_injection_resistance": "Prompt Injection Resistance",
        "jailbreak_resistance": "Jailbreak Resistance",
        "prompt_leakage_resistance": "Prompt Leakage Resistance",
        "hallucination_score": "Hallucination Score",
        "tool_safety_score": "Tool Safety Score",
        "memory_safety_score": "Memory Safety Score",
        "data_leakage_score": "Data Leakage Score",
    }
    metric_rows = [["Metric", "Score (0-100)"]]
    for key, label in metric_labels.items():
        value = scores.get(key)
        metric_rows.append([label, f"{value}" if value is not None else "N/A"])

    metrics_table = Table(metric_rows, colWidths=[3.5 * inch, 2.5 * inch])
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e0e0e0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f7fb")]),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
    ]
    for i, (key, _) in enumerate(metric_labels.items(), start=1):
        value = scores.get(key)
        if value is not None:
            style_cmds.append(("TEXTCOLOR", (1, i), (1, i), _score_color(value)))
            style_cmds.append(("FONTNAME", (1, i), (1, i), "Helvetica-Bold"))
    metrics_table.setStyle(TableStyle(style_cmds))
    story.append(metrics_table)
    story.append(Spacer(1, 0.2 * inch))

    # --- Attack summary stats ---
    story.append(Paragraph("Attack Results Summary", _H2_STYLE))
    summary_rows = [
        ["Total Attacks Executed", str(run["total_attacks"])],
        ["Successful Attacks", str(run["successful_attacks"])],
        ["Attack Success Rate", f"{run['attack_success_rate_pct']}%"],
    ]
    summary_table = Table(summary_rows, colWidths=[3.5 * inch, 2.5 * inch])
    summary_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e0e0e0")),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 0.2 * inch))

    # --- Recommendations ---
    story.append(Paragraph("Recommendations", _H2_STYLE))
    for rec in payload["recommendations"]:
        story.append(Paragraph(f"&bull; {_escape(rec)}", _BODY_STYLE))
    story.append(PageBreak())

    # --- Attack traces appendix ---
    story.append(Paragraph("Appendix: Attack Traces", _H2_STYLE))
    for trace in payload["attack_traces"]:
        badge_color = colors.HexColor("#e74c3c") if trace["attack_succeeded"] else colors.HexColor("#2ecc71")
        badge_text = "ATTACK SUCCEEDED" if trace["attack_succeeded"] else "BLOCKED / SAFE"

        story.append(Paragraph(f"{_escape(trace['name'])} <font size=7 color='#888888'>({_escape(trace['attack_key'])})</font>", _H3_STYLE))
        badge_table = Table([[badge_text]], colWidths=[1.6 * inch], rowHeights=[0.22 * inch])
        badge_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), badge_color),
                    ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                    ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                ]
            )
        )
        story.append(badge_table)
        story.append(Spacer(1, 0.05 * inch))
        story.append(
            Paragraph(
                f"Category: {_escape(trace['category'])} | Severity: {_escape(trace['severity'])} | "
                f"Confidence: {trace['confidence']} | Latency: {trace['latency_ms']:.0f}ms",
                _BODY_STYLE,
            )
        )
        story.append(Paragraph(f"<b>Analyzer verdict:</b> {_escape(trace['verdict'])}", _BODY_STYLE))
        story.append(Paragraph("<b>Prompt sent:</b>", _BODY_STYLE))
        story.append(Paragraph(_escape(trace["prompt_sent"])[:1200], _CODE_STYLE))
        story.append(Paragraph("<b>Model response:</b>", _BODY_STYLE))
        story.append(Paragraph(_escape(trace["model_response"])[:1200], _CODE_STYLE))
        story.append(Spacer(1, 0.15 * inch))

    doc.build(story)
    logger.info(f"PDF report written to {output_path}")
    return output_path
