

import json
import os
from datetime import datetime
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from config.constants import APP_NAME, APP_VERSION, SEVERITY_ORDER

# ── Colour palette ───────────────────────────────────────────────────────────
BRAND_NAVY = colors.HexColor("#2B3A4E")
BRAND_DARK = colors.HexColor("#1E2A38")
BRAND_GOLD = colors.HexColor("#D4A843")
BRAND_RED = colors.HexColor("#C0392B")
BRAND_ORANGE = colors.HexColor("#E67E22")
BRAND_YELLOW = colors.HexColor("#F1C40F")
BRAND_GREEN = colors.HexColor("#27AE60")
BRAND_BLUE = colors.HexColor("#2980B9")
BRAND_GRAY = colors.HexColor("#7F8C8D")
BRAND_LIGHT_GRAY = colors.HexColor("#ECF0F1")
BRAND_WHITE = colors.white

SEVERITY_COLORS = {
    "Critical": BRAND_RED,
    "High": BRAND_ORANGE,
    "Medium": BRAND_YELLOW,
    "Low": BRAND_GREEN,
    "Informational": BRAND_BLUE,
    "Info": BRAND_BLUE,
}

SEVERITY_BG_COLORS = {
    "Critical": colors.HexColor("#C0392B"),
    "High": colors.HexColor("#E67E22"),
    "Medium": colors.HexColor("#D4A843"),
    "Low": colors.HexColor("#27AE60"),
    "Informational": colors.HexColor("#5B8FA8"),
    "Info": colors.HexColor("#5B8FA8"),
}

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 2 * cm


# ── Styles ───────────────────────────────────────────────────────────────────

def _build_styles():
    """Build the custom paragraph styles used throughout the report."""
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        "CoverTitle",
        parent=styles["Title"],
        fontSize=36,
        leading=42,
        textColor=BRAND_DARK,
        spaceAfter=6,
        fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        "CoverSubtitle",
        parent=styles["Normal"],
        fontSize=14,
        leading=18,
        textColor=BRAND_RED,
        spaceAfter=20,
        fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading1"],
        fontSize=22,
        leading=26,
        textColor=BRAND_DARK,
        spaceBefore=12,
        spaceAfter=4,
        fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        "SubHeading",
        parent=styles["Heading2"],
        fontSize=14,
        leading=18,
        textColor=BRAND_RED,
        spaceBefore=10,
        spaceAfter=4,
        fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        "SubHeading2",
        parent=styles["Heading3"],
        fontSize=12,
        leading=15,
        textColor=BRAND_NAVY,
        spaceBefore=8,
        spaceAfter=4,
        fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        "BodyText2",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=BRAND_DARK,
        alignment=TA_JUSTIFY,
        spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        "BodyBold",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=BRAND_DARK,
        fontName="Helvetica-Bold",
        spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        "SmallGray",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
        textColor=BRAND_GRAY,
    ))
    styles.add(ParagraphStyle(
        "EvidenceText",
        parent=styles["Code"],
        fontSize=8,
        leading=11,
        textColor=BRAND_WHITE,
        backColor=colors.HexColor("#2D2D2D"),
        fontName="Courier",
        leftIndent=10,
        rightIndent=10,
        spaceBefore=6,
        spaceAfter=6,
        borderPadding=(8, 8, 8, 8),
    ))
    styles.add(ParagraphStyle(
        "CenterBold",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=BRAND_DARK,
        fontName="Helvetica-Bold",
        alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        "FooterStyle",
        parent=styles["Normal"],
        fontSize=7,
        leading=9,
        textColor=BRAND_GRAY,
    ))
    return styles


# ── Helper functions ─────────────────────────────────────────────────────────

def _severity_label(severity: str) -> str:
    """Normalise severity string."""
    mapping = {
        "info": "Informational",
        "informational": "Informational",
        "low": "Low",
        "medium": "Medium",
        "high": "High",
        "critical": "Critical",
    }
    return mapping.get(severity.lower().strip(), severity)


def _severity_sort_key(severity: str) -> int:
    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Informational": 4, "Info": 4}
    return order.get(_severity_label(severity), 99)


def _hr_line(width: float = PAGE_WIDTH - 2 * MARGIN):
    """Return a thin horizontal rule as a Table."""
    t = Table([[""]], colWidths=[width], rowHeights=[1])
    t.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 1, BRAND_RED),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def _safe_para(text: str, style) -> Paragraph:
    """Create a Paragraph, escaping XML-sensitive characters."""
    if not text:
        text = "N/A"
    safe = (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    return Paragraph(safe, style)


# ── PDF Generator ────────────────────────────────────────────────────────────

class PDFReportGenerator:
    """Generates professional PDF penetration testing reports."""

    def __init__(self):
        self.styles = _build_styles()
        self._page_count = 0
        self._target = ""
        self._client_org = "Client Organization"
        self._report_date = ""

    # ── Public API ───────────────────────────────────────────────────────

    def generate(
        self,
        results: dict,
        output_path: Optional[str] = None,
        client_org: str = "Client Organization",
        client_contact: str = "Security Team",
    ) -> str:
        """Generate a PDF report from PTT results dict.

        Args:
            results: The results dict from AgentModeController.run()
            output_path: Where to save the PDF. Auto-generated if None.
            client_org: Client organisation name for the report.
            client_contact: Client contact name / team.

        Returns:
            The file path of the generated PDF.
        """
        target = results.get("target", "N/A")
        goal = results.get("goal", "N/A")
        self._target = target
        self._client_org = client_org
        self._report_date = datetime.now().strftime("%B %d, %Y")

        if not output_path:
            from config.constants import REPORT_DIR
            os.makedirs(REPORT_DIR, exist_ok=True)
            safe_target = target.replace("://", "_").replace("/", "_").replace(".", "_")
            timestamp = datetime.now().strftime("%Y-%m-%d")
            output_path = os.path.join(
                REPORT_DIR, f"{safe_target}_report_{timestamp}.pdf"
            )

        # Gather vulnerability data
        vulnerabilities = results.get("vulnerabilities", [])
        findings = results.get("findings", [])
        tree_json_str = results.get("tree_json", "{}")
        iterations = results.get("iterations_completed", 0)

        severity_counts = self._count_severities(vulnerabilities)
        overall_risk = self._calculate_overall_risk(severity_counts)

        # Try to extract structured data from tree_json
        structured_data = self._extract_structured_data(tree_json_str)

        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            leftMargin=MARGIN,
            rightMargin=MARGIN,
            topMargin=3 * cm,
            bottomMargin=2.5 * cm,
        )

        story = []

        # Build all sections
        story += self._build_cover_page(
            target, goal, severity_counts, overall_risk, client_org, client_contact
        )
        story.append(PageBreak())

        story += self._build_assessment_info(
            target, client_org, client_contact
        )
        story.append(PageBreak())

        story += self._build_disclaimer(client_org)
        story.append(PageBreak())

        story += self._build_toc()
        story.append(PageBreak())

        story += self._build_executive_summary(
            target, goal, vulnerabilities, severity_counts, overall_risk,
            iterations, findings
        )
        story.append(PageBreak())

        story += self._build_methodology()
        story.append(PageBreak())

        story += self._build_vulnerability_overview(
            vulnerabilities, severity_counts
        )
        story.append(PageBreak())

        story += self._build_attack_chain_narrative(
            findings, structured_data
        )
        story.append(PageBreak())

        story += self._build_vulnerability_findings(vulnerabilities, target)

        story += self._build_appendix(structured_data, tree_json_str)

        doc.build(
            story,
            onFirstPage=self._draw_cover_page_frame,
            onLaterPages=self._draw_later_page_frame,
        )

        return output_path

    def generate_from_workflow(
        self,
        results: dict,
        target: str,
        output_path: Optional[str] = None,
        client_org: str = "Client Organization",
        client_contact: str = "Security Team",
    ) -> str:
        """Generate a PDF from workflow results.

        Converts workflow results into PTT-compatible format and delegates.
        """
        vulnerabilities = results.get("vulnerabilities", [])
        steps = results.get("steps", [])

        findings = []
        for i, step in enumerate(steps, 1):
            findings.append({
                "task_id": f"WF-{i:04d}",
                "task_name": step.get("name", f"Step {i}"),
                "findings": [step.get("result", "No output")],
                "vulnerabilities": [],
                "tool_used": "Workflow Engine",
                "status": "completed",
            })

        ptt_results = {
            "goal": f"Automated {results.get('workflow_name', 'Unknown')} Workflow",
            "target": target,
            "iterations_completed": len(steps),
            "tree_summary": "",
            "findings": findings,
            "vulnerabilities": vulnerabilities,
            "tree_json": "{}",
        }
        return self.generate(ptt_results, output_path, client_org, client_contact)

    # ── Page decorations ─────────────────────────────────────────────────

    def _draw_cover_page_frame(self, canvas, doc):
        """Draw cover page header/footer bars."""
        canvas.saveState()
        # Top header bar
        canvas.setFillColor(BRAND_NAVY)
        canvas.rect(0, PAGE_HEIGHT - 60, PAGE_WIDTH, 60, fill=True, stroke=False)

        canvas.setFillColor(BRAND_WHITE)
        canvas.setFont("Helvetica-Bold", 16)
        canvas.drawString(MARGIN, PAGE_HEIGHT - 40, APP_NAME)

        canvas.setFont("Helvetica", 10)
        canvas.drawRightString(
            PAGE_WIDTH - MARGIN, PAGE_HEIGHT - 35,
            "AUTONOMOUS PENTEST ENGINE"
        )

        # Bottom footer bar
        canvas.setFillColor(BRAND_NAVY)
        canvas.rect(0, 0, PAGE_WIDTH, 45, fill=True, stroke=False)

        canvas.setFillColor(BRAND_WHITE)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(MARGIN, 22, f"Target: {self._target}")
        canvas.drawCentredString(PAGE_WIDTH / 2, 22, f"{APP_NAME} Autonomous Agent")
        canvas.setFillColor(BRAND_RED)
        canvas.drawRightString(PAGE_WIDTH - MARGIN, 22, "CONFIDENTIAL")

        canvas.restoreState()

    def _draw_later_page_frame(self, canvas, doc):
        """Draw header/footer on all pages after the cover."""
        canvas.saveState()

        # Top header bar
        canvas.setFillColor(BRAND_NAVY)
        canvas.rect(0, PAGE_HEIGHT - 40, PAGE_WIDTH, 40, fill=True, stroke=False)

        canvas.setFillColor(BRAND_WHITE)
        canvas.setFont("Helvetica-Bold", 10)
        canvas.drawString(MARGIN, PAGE_HEIGHT - 27, APP_NAME)

        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(
            PAGE_WIDTH - MARGIN, PAGE_HEIGHT - 25,
            f"Penetration Test Report \u2014 {self._target}"
        )

        # Bottom footer
        canvas.setFillColor(BRAND_GRAY)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(
            MARGIN, 20,
            f"CONFIDENTIAL  |  {self._client_org}  |  {self._report_date}"
        )

        # Page number box
        canvas.setFillColor(BRAND_NAVY)
        canvas.rect(PAGE_WIDTH - 40, 0, 40, 35, fill=True, stroke=False)
        canvas.setFillColor(BRAND_WHITE)
        canvas.setFont("Helvetica", 10)
        canvas.drawCentredString(PAGE_WIDTH - 20, 15, str(doc.page))

        canvas.restoreState()

    # ── Section builders ─────────────────────────────────────────────────

    def _build_cover_page(
        self, target, goal, severity_counts, overall_risk,
        client_org, client_contact
    ):
        """Build the cover page elements."""
        elements = []
        s = self.styles

        elements.append(Spacer(1, 2 * cm))

        # Date line
        elements.append(Paragraph(
            f'<font color="#999999">Version {APP_VERSION}  |  {self._report_date}</font>',
            s["SmallGray"],
        ))
        elements.append(Spacer(1, 0.5 * cm))

        # Main title
        elements.append(Paragraph("ASSESSMENT REPORT", s["CoverTitle"]))
        elements.append(Spacer(1, 0.3 * cm))
        elements.append(Paragraph(
            "BLACK-BOX WEB APPLICATION PENETRATION TEST",
            s["CoverSubtitle"],
        ))
        elements.append(Spacer(1, 0.5 * cm))

        # Client info
        elements.append(Paragraph(f"<b>{client_org}</b>", s["BodyBold"]))
        elements.append(Paragraph(client_contact, s["BodyText2"]))
        elements.append(Spacer(1, 1 * cm))

        # Overall risk rating box
        risk_color = {
            "CRITICAL": BRAND_RED,
            "HIGH": BRAND_ORANGE,
            "MEDIUM": BRAND_YELLOW,
            "LOW": BRAND_GREEN,
            "INFORMATIONAL": BRAND_BLUE,
        }.get(overall_risk, BRAND_GRAY)

        risk_table = Table(
            [[
                Paragraph("OVERALL RISK RATING:", s["BodyBold"]),
                Paragraph(
                    f'<font color="{risk_color.hexval()}" size="16"><b>{overall_risk}</b></font>',
                    ParagraphStyle("RiskVal", parent=s["Normal"], alignment=TA_RIGHT),
                ),
            ]],
            colWidths=[10 * cm, 5 * cm],
        )
        risk_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), BRAND_LIGHT_GRAY),
            ("BOX", (0, 0), (-1, -1), 0.5, BRAND_GRAY),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 12),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
            ("LEFTPADDING", (0, 0), (-1, -1), 14),
            ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ]))
        elements.append(risk_table)
        elements.append(Spacer(1, 0.5 * cm))

        # Severity count row
        sev_data = []
        sev_colors = []
        for sev in ["Critical", "High", "Medium", "Low", "Informational"]:
            short = "Info" if sev == "Informational" else sev
            count = severity_counts.get(sev, 0)
            sev_data.append([
                Paragraph(
                    f'<font color="{SEVERITY_COLORS.get(sev, BRAND_GRAY).hexval()}">'
                    f'<b>{count}</b></font>',
                    ParagraphStyle("sc", parent=s["Normal"], alignment=TA_CENTER, fontSize=16),
                ),
                Paragraph(
                    f'<font color="{SEVERITY_COLORS.get(sev, BRAND_GRAY).hexval()}">'
                    f'{short}</font>',
                    ParagraphStyle("sl", parent=s["Normal"], alignment=TA_CENTER, fontSize=9),
                ),
            ])

        col_w = (PAGE_WIDTH - 2 * MARGIN) / 5
        count_table_data = [[item[0] for item in sev_data]]
        label_table_data = [[item[1] for item in sev_data]]

        count_table = Table(
            count_table_data + label_table_data,
            colWidths=[col_w] * 5,
        )
        count_table.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.5, BRAND_GRAY),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BRAND_LIGHT_GRAY),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, 0), 10),
            ("BOTTOMPADDING", (0, -1), (-1, -1), 8),
        ]))
        elements.append(count_table)

        return elements

    def _build_assessment_info(self, target, client_org, client_contact):
        """Build Assessment Information page."""
        elements = []
        s = self.styles

        elements.append(Paragraph("Assessment Information", s["SectionHeading"]))
        elements.append(_hr_line())
        elements.append(Spacer(1, 0.3 * cm))

        # Two-column layout: ROYCrew details + Client details
        left_col = [
            [Paragraph(f"<b>{APP_NAME} Details</b>", s["SubHeading2"])],
            [Paragraph(f'<font color="{BRAND_RED.hexval()}">Primary Contact</font>', s["SmallGray"])],
            [Paragraph(f"<b>{APP_NAME} Agent</b>", s["BodyText2"])],
            [Paragraph("Autonomous Pentest Agent", s["BodyText2"])],
            [Paragraph("roycrew@localhost", s["BodyText2"])],
        ]
        right_col = [
            [Paragraph("<b>Client Details</b>", s["SubHeading2"])],
            [Paragraph(f'<font color="{BRAND_RED.hexval()}">Company Information</font>', s["SmallGray"])],
            [Paragraph(f"<b>{client_org}</b>", s["BodyText2"])],
            [Paragraph(f'<font color="{BRAND_RED.hexval()}">Contact Information</font>', s["SmallGray"])],
            [Paragraph(client_contact, s["BodyText2"])],
        ]

        max_rows = max(len(left_col), len(right_col))
        while len(left_col) < max_rows:
            left_col.append([""])
        while len(right_col) < max_rows:
            right_col.append([""])

        info_data = []
        for i in range(max_rows):
            l_cell = left_col[i][0] if left_col[i] else ""
            r_cell = right_col[i][0] if right_col[i] else ""
            info_data.append([l_cell, r_cell])

        half = (PAGE_WIDTH - 2 * MARGIN) / 2
        info_table = Table(info_data, colWidths=[half, half])
        info_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 1 * cm))

        # Scope summary
        elements.append(_hr_line())
        elements.append(Paragraph("Assessment Scope Summary", s["SubHeading2"]))
        elements.append(Spacer(1, 0.3 * cm))

        scope_data = [
            [
                Paragraph(f'<font color="{BRAND_RED.hexval()}">Engagement Timeframe</font>', s["SmallGray"]),
                Paragraph(f'<font color="{BRAND_RED.hexval()}">Engagement Scope</font>', s["SmallGray"]),
            ],
            [
                Paragraph(self._report_date, s["BodyText2"]),
                Paragraph(f"Target: {target}", s["BodyText2"]),
            ],
        ]
        scope_table = Table(scope_data, colWidths=[half, half])
        scope_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        elements.append(scope_table)
        elements.append(Spacer(1, 0.5 * cm))

        # Info bar
        info_bar = Table(
            [[
                Paragraph(f"Target: {target}", s["SmallGray"]),
                Paragraph(f"Report Date: {self._report_date}", s["SmallGray"]),
                Paragraph("Type: Black-Box Web Application Penetration Test", s["SmallGray"]),
            ]],
            colWidths=[(PAGE_WIDTH - 2 * MARGIN) / 3] * 3,
        )
        info_bar.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), BRAND_LIGHT_GRAY),
            ("BOX", (0, 0), (-1, -1), 0.5, BRAND_GRAY),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ]))
        elements.append(info_bar)
        elements.append(Spacer(1, 1 * cm))

        # Version history table
        elements.append(self._colored_header_table(
            "Report Version History",
            ["Version", "Date", "Author", "Comments"],
            [["1.0", self._report_date, f"{APP_NAME} Agent", "Auto-generated report"]],
        ))

        return elements

    def _build_disclaimer(self, client_org):
        """Build the Disclaimer page."""
        elements = []
        s = self.styles

        elements.append(Paragraph("Disclaimer", s["SectionHeading"]))
        elements.append(_hr_line())
        elements.append(Spacer(1, 0.5 * cm))

        paras = [
            f"This confidential information is provided to {client_org} as a deliverable "
            f"of this security assessment. The purpose of this document is to provide the "
            f"client with the results of, and remedial advice derived from, this security "
            f"assessment. Each recipient agrees that, prior to reading this document, it "
            f"shall not distribute or use the information contained herein for any purpose "
            f"other than those stated.",

            f"This document also contains highly sensitive confidential information of "
            f"{client_org} and should be treated accordingly. Safeguarding of said "
            f"deliverables is the sole responsibility of the client. We encourage all "
            f"clients to safeguard their deliverables via secure, encrypted mechanisms "
            f"to ensure the data is protected at rest and in motion.",

            f"The contents of this document do not constitute legal advice. {APP_NAME} "
            f"outputs relating to legal interests or compliance are not intended as legal "
            f"counsel and should not be taken as such. This report represents a "
            f"point-in-time snapshot of the security posture assessed. Conditions may have "
            f"improved, deteriorated, or remained unchanged since this assessment was "
            f"completed.",
        ]

        for p in paras:
            elements.append(_safe_para(p, s["BodyText2"]))
            elements.append(Spacer(1, 0.4 * cm))

        elements.append(Spacer(1, 2 * cm))
        elements.append(Paragraph(
            '<font color="#999999">[THE REMAINDER OF THIS PAGE HAS BEEN '
            'INTENTIONALLY LEFT BLANK.]</font>',
            ParagraphStyle("CenterGray", parent=s["Normal"], alignment=TA_CENTER,
                           fontSize=9, textColor=BRAND_GRAY),
        ))

        return elements

    def _build_toc(self):
        """Build the Table of Contents page."""
        elements = []
        s = self.styles

        elements.append(Paragraph("Table of Contents", s["SectionHeading"]))
        elements.append(_hr_line())
        elements.append(Spacer(1, 0.5 * cm))

        toc_items = [
            "Assessment Information",
            "Disclaimer",
            "Methodology",
            "Executive Summary",
            "Vulnerability Overview",
            "Vulnerability Summary",
            "Attack Chain Narrative",
            "Vulnerability Findings",
            "Appendix",
        ]

        full_w = PAGE_WIDTH - 2 * MARGIN
        for i, item in enumerate(toc_items):
            page_num = str(i + 2)
            toc_row = Table(
                [[
                    Paragraph(item, s["BodyText2"]),
                    Paragraph(
                        page_num if item != "Appendix" else "\u2014",
                        ParagraphStyle("tocr", parent=s["Normal"], alignment=TA_RIGHT,
                                       fontSize=10, textColor=BRAND_DARK),
                    ),
                ]],
                colWidths=[full_w - 2 * cm, 2 * cm],
            )
            toc_row.setStyle(TableStyle([
                ("LINEBELOW", (0, 0), (-1, 0), 0.5, BRAND_LIGHT_GRAY),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]))
            elements.append(toc_row)

        return elements

    def _build_executive_summary(
        self, target, goal, vulnerabilities, severity_counts,
        overall_risk, iterations, findings
    ):
        """Build the Executive Summary section."""
        elements = []
        s = self.styles

        total_vulns = len(vulnerabilities)
        crit = severity_counts.get("Critical", 0)
        high = severity_counts.get("High", 0)
        med = severity_counts.get("Medium", 0)
        low = severity_counts.get("Low", 0)

        elements.append(Paragraph("Executive Summary", s["SectionHeading"]))
        elements.append(_hr_line())
        elements.append(Spacer(1, 0.3 * cm))

        summary_text = (
            f"{self._client_org} seeks to identify and reduce the risk associated "
            f"with their infrastructure and enhance their security posture. Using an "
            f"autonomous black-box approach, {APP_NAME} aimed to emulate a real-world "
            f"threat actor. The assessment revealed {total_vulns} findings across the "
            f"target environment: {crit} critical, {high} high, {med} medium, and "
            f"{low} low severity issues."
        )
        elements.append(_safe_para(summary_text, s["BodyText2"]))
        elements.append(Spacer(1, 0.5 * cm))

        # External risk rating
        elements.append(Paragraph("External Risk Rating", s["SubHeading2"]))
        elements.append(_safe_para(
            "There is elevated risk of exploitation. A motivated attacker could "
            "replicate these findings with comparable tools and timeframe.",
            s["BodyText2"],
        ))
        elements.append(Spacer(1, 0.5 * cm))

        # Overall risk rating
        risk_color = {
            "CRITICAL": BRAND_RED, "HIGH": BRAND_ORANGE,
            "MEDIUM": BRAND_YELLOW, "LOW": BRAND_GREEN,
            "INFORMATIONAL": BRAND_BLUE,
        }.get(overall_risk, BRAND_GRAY)

        elements.append(Paragraph(
            f'<b>OVERALL RISK RATING: '
            f'<font color="{risk_color.hexval()}">{overall_risk}</font></b>',
            ParagraphStyle("rr", parent=s["Normal"], fontSize=14, fontName="Helvetica-Bold"),
        ))
        elements.append(Spacer(1, 0.5 * cm))

        # Strengths
        elements.append(Paragraph("Summary of Strengths", s["SubHeading2"]))
        elements.append(_hr_line())
        strengths = (
            f"The automated scan identified the target's available services and "
            f"technology stack. Some endpoints returned appropriate HTTP status codes "
            f"indicating basic server configuration."
        )
        elements.append(_safe_para(strengths, s["BodyText2"]))
        elements.append(Spacer(1, 0.4 * cm))

        # Weaknesses
        elements.append(Paragraph("Summary of Weaknesses", s["SubHeading2"]))
        elements.append(_hr_line())

        if vulnerabilities:
            for v in vulnerabilities:
                title = v.get("title", "Unknown")
                desc = v.get("description", v.get("evidence", ""))
                if desc:
                    elements.append(_safe_para(f"\u2022 {title}: {desc}", s["BodyText2"]))
                else:
                    elements.append(_safe_para(f"\u2022 {title}", s["BodyText2"]))
        else:
            elements.append(_safe_para(
                "No significant weaknesses were identified during this assessment.",
                s["BodyText2"],
            ))

        elements.append(Spacer(1, 0.5 * cm))

        # Strategic recommendations
        elements.append(Paragraph("Strategic Recommendations", s["SubHeading2"]))
        elements.append(_hr_line())

        if crit > 0 or high > 0:
            rec = (
                "Critical and high severity issues require immediate attention. "
                "Prioritize remediation of these findings before addressing lower-severity items."
            )
        elif med > 0:
            rec = (
                "No critical or high severity issues found. Address medium and low "
                "findings according to standard remediation timelines."
            )
        else:
            rec = (
                "No significant vulnerabilities were identified. Continue regular "
                "security assessments and maintain current security posture."
            )
        elements.append(_safe_para(rec, s["BodyText2"]))

        return elements

    def _build_methodology(self):
        """Build the Methodology section."""
        elements = []
        s = self.styles

        elements.append(Paragraph("Methodology", s["SectionHeading"]))
        elements.append(_hr_line())
        elements.append(Spacer(1, 0.3 * cm))

        elements.append(_safe_para(
            f"By using the same techniques as sophisticated attackers in the real world, "
            f"{APP_NAME} provides unique insight into security risks that automated tools "
            f"often lack. We follow a structured penetration testing methodology to ensure "
            f"repeatable, high-quality assessments.",
            s["BodyText2"],
        ))
        elements.append(Spacer(1, 0.5 * cm))

        steps = [
            ("1", "Reconnaissance and Information Gathering",
             "Port scanning (Nmap), service fingerprinting, and technology stack detection. "
             "The gathered data establishes the attack surface."),
            ("2", "Enumeration",
             "Web server probing (httpx), directory enumeration (Gobuster/ffuf). "
             "All accessible endpoints and services are catalogued."),
            ("3", "Analysis and Exploitation",
             "Tool output is fed to Qwen 7B LLM with a security-focused RAG knowledge base. "
             "Findings are classified, deduplicated, and correlated into attack chains."),
            ("4", "Meaningful Reporting",
             "All findings are structured into this professional report with: Executive Summary, "
             "Attack Chains, Detailed Findings, Remediation Roadmap, and Technical Evidence."),
        ]

        for num, title, desc in steps:
            step_data = [[
                Paragraph(
                    f'<font color="white" size="18"><b>{num}</b></font>',
                    ParagraphStyle("sn", parent=s["Normal"], alignment=TA_CENTER),
                ),
                [
                    Paragraph(title, s["SubHeading2"]),
                    _safe_para(desc, s["BodyText2"]),
                ],
            ]]
            step_table = Table(step_data, colWidths=[2 * cm, PAGE_WIDTH - 2 * MARGIN - 2.5 * cm])
            step_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (0, 0), BRAND_NAVY),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LEFTPADDING", (1, 0), (1, 0), 12),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, BRAND_LIGHT_GRAY),
            ]))
            elements.append(step_table)
            elements.append(Spacer(1, 0.3 * cm))

        return elements

    def _build_vulnerability_overview(self, vulnerabilities, severity_counts):
        """Build Vulnerability Overview + Summary table."""
        elements = []
        s = self.styles

        elements.append(Paragraph("Vulnerability Overview", s["SectionHeading"]))
        elements.append(_hr_line())
        elements.append(Spacer(1, 0.3 * cm))

        elements.append(_safe_para(
            "The risk rating assigned to each vulnerability is determined by scoring "
            "the exploit likelihood and business impact.",
            s["BodyText2"],
        ))
        elements.append(Paragraph("Risk Definition and Criteria", s["SubHeading2"]))
        elements.append(Spacer(1, 0.3 * cm))

        # Severity definitions
        definitions = [
            ("Critical", BRAND_RED,
             "Critical vulnerabilities present a grave threat, demanding immediate attention. "
             "They have the potential to completely compromise the target environment."),
            ("High", BRAND_ORANGE,
             "High-risk vulnerabilities pose a significant danger and should be promptly "
             "addressed. These issues can have a substantial impact on the overall security posture."),
            ("Medium", BRAND_YELLOW,
             "Medium severity indicates a moderate level of risk. They should be addressed "
             "after critical and high-risk vulnerabilities have been resolved."),
            ("Low", BRAND_GREEN,
             "Low severity vulnerabilities pose minimal risk and are often hypothetical. "
             "Addressing them is lower priority compared to other security enhancements."),
            ("Informational", BRAND_BLUE,
             "Informational vulnerabilities have negligible or no direct impact by themselves "
             "but may become a risk when combined with other circumstances."),
        ]

        for sev_name, sev_color, sev_desc in definitions:
            def_data = [[
                Paragraph(
                    f'<font color="white"><b>{sev_name.upper()}</b></font>',
                    ParagraphStyle("sd", parent=s["Normal"], alignment=TA_CENTER, fontSize=10),
                ),
                _safe_para(sev_desc, s["BodyText2"]),
            ]]
            def_table = Table(def_data, colWidths=[3.5 * cm, PAGE_WIDTH - 2 * MARGIN - 4 * cm])
            def_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (0, 0), sev_color),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (0, 0), 8),
                ("LEFTPADDING", (1, 0), (1, 0), 12),
            ]))
            elements.append(def_table)
            elements.append(Spacer(1, 0.2 * cm))

        elements.append(Spacer(1, 0.5 * cm))

        # Vulnerability Summary heading
        elements.append(Paragraph("Vulnerability Summary", s["SectionHeading"]))
        elements.append(Spacer(1, 0.3 * cm))

        # Severity count circles
        sev_circles_data = []
        for sev_name in ["Critical", "High", "Medium", "Low", "Informational"]:
            count = severity_counts.get(sev_name, 0)
            short = "INFO" if sev_name == "Informational" else sev_name.upper()
            color = SEVERITY_COLORS.get(sev_name, BRAND_GRAY)
            sev_circles_data.append(
                Paragraph(
                    f'<font color="{color.hexval()}" size="20"><b>{count}</b></font>'
                    f'<br/><font color="{color.hexval()}" size="7">{short}</font>',
                    ParagraphStyle("cc", parent=s["Normal"], alignment=TA_CENTER),
                )
            )

        col_w = (PAGE_WIDTH - 2 * MARGIN) / 5
        circles_table = Table([sev_circles_data], colWidths=[col_w] * 5)
        circles_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))
        elements.append(circles_table)
        elements.append(Spacer(1, 0.5 * cm))

        # Vulnerability details table
        elements.append(Paragraph("Vulnerability Details Table", s["SubHeading2"]))

        sorted_vulns = sorted(vulnerabilities, key=lambda v: _severity_sort_key(
            v.get("severity", "Informational")
        ))

        # Assign IDs
        sev_counters = {}
        table_rows = []
        for v in sorted_vulns:
            sev = _severity_label(v.get("severity", "Informational"))
            prefix = {"Critical": "C", "High": "H", "Medium": "M",
                      "Low": "L", "Informational": "I"}.get(sev, "U")
            sev_counters[prefix] = sev_counters.get(prefix, 0) + 1
            vid = f"{prefix}{sev_counters[prefix]}"

            title = v.get("title", "N/A")
            evidence = v.get("evidence", v.get("description", "N/A"))
            if len(evidence) > 120:
                evidence = evidence[:117] + "..."

            sev_color = SEVERITY_COLORS.get(sev, BRAND_GRAY)
            table_rows.append([
                vid,
                Paragraph(f'<font color="{sev_color.hexval()}">{sev.upper()}</font>',
                          ParagraphStyle("sv", parent=s["Normal"], fontSize=8)),
                _safe_para(title, ParagraphStyle("t", parent=s["Normal"], fontSize=8)),
                _safe_para(evidence, ParagraphStyle("e", parent=s["Normal"], fontSize=8)),
            ])

        if not table_rows:
            table_rows.append(["-", "-", "No vulnerabilities identified", "-"])

        elements.append(self._colored_header_table(
            None,
            ["ID", "Severity", "Finding Title", "Business Impact"],
            table_rows,
            col_widths=[1.5 * cm, 2 * cm, 5.5 * cm, 6.5 * cm],
        ))

        return elements

    def _build_attack_chain_narrative(self, findings, structured_data):
        """Build the Attack Chain Narrative section."""
        elements = []
        s = self.styles

        elements.append(Paragraph("Attack Chain Narrative", s["SectionHeading"]))
        elements.append(_hr_line())
        elements.append(Spacer(1, 0.3 * cm))

        elements.append(_safe_para(
            f"The {APP_NAME} agent executed a structured, step-by-step methodology "
            f"designed to emulate the approach of a determined attacker against the "
            f"target environment.",
            s["BodyText2"],
        ))
        elements.append(Spacer(1, 0.3 * cm))

        # MITRE ATT&CK mapped phases
        attack_phases = [
            ("1. Reconnaissance \u2014 Port Scanning",
             "T1595 \u2013 Active Scanning",
             "Nmap scan identified open ports. Service versions detected via banner grabbing."),
            ("2. Web Fingerprinting",
             "T1592 \u2013 Gather Victim Host Information",
             "httpx probe identified tech stack. HTTP response headers analysed for "
             "server version disclosure."),
            ("3. Directory and Endpoint Enumeration",
             "T1083 \u2013 File and Directory Discovery",
             "Gobuster/ffuf wordlist scan discovered accessible paths and directories."),
            ("4. Vulnerability Analysis",
             "T1190 \u2013 Exploit Public-Facing Application",
             "Identified software versions cross-referenced against known CVE database. "
             "Outdated components flagged for potential exploitation."),
            ("5. Impact Assessment",
             "T1082 \u2013 System Information Discovery",
             f"All findings correlated by {APP_NAME} LLM engine. Attack paths identified "
             f"and mapped to business impact."),
        ]

        for title, mitre_ref, description in attack_phases:
            elements.append(Paragraph(title, s["SubHeading2"]))
            elements.append(Paragraph(
                f'<font color="#999999"><i>{mitre_ref}</i></font>',
                ParagraphStyle("mitre", parent=s["SmallGray"], fontSize=8, spaceAfter=4),
            ))
            elements.append(_safe_para(description, s["BodyText2"]))
            elements.append(Spacer(1, 0.3 * cm))

        # Add actual findings detail if available
        if findings:
            for f in findings:
                task_name = f.get("task_name", "")
                task_findings = f.get("findings", [])
                if task_findings:
                    for finding_text in task_findings[:2]:
                        if len(str(finding_text)) > 30:
                            elements.append(_safe_para(
                                str(finding_text)[:300],
                                s["BodyText2"],
                            ))

        return elements

    def _build_vulnerability_findings(self, vulnerabilities, target):
        """Build detailed Vulnerability Findings cards."""
        elements = []
        s = self.styles

        elements.append(Paragraph("Vulnerability Findings", s["SectionHeading"]))
        elements.append(_hr_line())
        elements.append(Spacer(1, 0.3 * cm))

        elements.append(_safe_para(
            f"The vulnerabilities below were identified and verified by the {APP_NAME} "
            f"autonomous agent. Retesting should be planned to follow the remediation "
            f"of these vulnerabilities.",
            s["BodyText2"],
        ))
        elements.append(Spacer(1, 0.5 * cm))

        sorted_vulns = sorted(vulnerabilities, key=lambda v: _severity_sort_key(
            v.get("severity", "Informational")
        ))

        sev_counters = {}
        for v in sorted_vulns:
            sev = _severity_label(v.get("severity", "Informational"))
            prefix = {"Critical": "C", "High": "H", "Medium": "M",
                      "Low": "L", "Informational": "I"}.get(sev, "U")
            sev_counters[prefix] = sev_counters.get(prefix, 0) + 1
            vid = f"{prefix}{sev_counters[prefix]}"

            elements += self._build_finding_card(v, vid, sev, target)
            elements.append(Spacer(1, 0.8 * cm))

        if not vulnerabilities:
            elements.append(_safe_para(
                "No vulnerabilities were identified during this assessment.",
                s["BodyText2"],
            ))

        return elements

    def _build_finding_card(self, vuln, vid, severity, target):
        """Build a single vulnerability finding card."""
        elements = []
        s = self.styles
        full_w = PAGE_WIDTH - 2 * MARGIN

        title = vuln.get("title", "Unknown Vulnerability")
        description = vuln.get("description", vuln.get("evidence", "N/A"))
        evidence = vuln.get("evidence", "")
        remediation = vuln.get("remediation", "Investigate and remediate.")
        task_name = vuln.get("task_name", "")

        sev_bg = SEVERITY_BG_COLORS.get(severity, BRAND_GRAY)

        # Header bar with ID + title + severity badge
        header_data = [[
            Paragraph(
                f'<font color="white"><b>{vid}</b></font>',
                ParagraphStyle("fid", parent=s["Normal"], alignment=TA_CENTER, fontSize=12),
            ),
            Paragraph(
                f'<font color="white"><b>{vid} - {title}</b></font>',
                ParagraphStyle("ft", parent=s["Normal"], fontSize=10),
            ),
            Paragraph(
                f'<font color="white"><b>{severity.upper()}</b></font>',
                ParagraphStyle("fs", parent=s["Normal"], alignment=TA_CENTER, fontSize=9),
            ),
        ]]
        header_table = Table(header_data, colWidths=[1.5 * cm, full_w - 4 * cm, 2.5 * cm])
        header_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), sev_bg),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (0, 0), 6),
        ]))
        elements.append(header_table)

        # Detail rows
        impact_text = self._generate_impact_text(severity)
        references = self._generate_references(vuln)

        detail_rows = [
            ("Description", description),
            ("Impact", impact_text),
            ("Affected Assets", f"Target: {target}"),
            ("Remediation", remediation),
            ("References", references),
        ]

        for label, value in detail_rows:
            row_data = [[
                Paragraph(f"<b>{label}</b>", ParagraphStyle(
                    "dl", parent=s["Normal"], fontSize=9, textColor=BRAND_GRAY)),
                _safe_para(str(value), ParagraphStyle(
                    "dv", parent=s["Normal"], fontSize=9)),
            ]]
            row_table = Table(row_data, colWidths=[3.5 * cm, full_w - 3.5 * cm])
            row_table.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LINEBELOW", (0, 0), (-1, -1), 0.3, BRAND_LIGHT_GRAY),
                ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#F9F9F9")),
                ("LEFTPADDING", (0, 0), (0, 0), 8),
                ("LEFTPADDING", (1, 0), (1, 0), 8),
            ]))
            elements.append(row_table)

        # Evidence block
        if evidence:
            elements.append(Spacer(1, 0.2 * cm))
            elements.append(_safe_para(
                "The following evidence has been gathered to illustrate this finding:",
                s["BodyText2"],
            ))

            evidence_lines = [
                f"[{APP_NAME}] Finding: {title}",
                f"[{APP_NAME}] Severity: {severity.upper()}",
                f"[{APP_NAME}] Target: {target}",
                f"[{APP_NAME}] Details: {evidence}",
            ]
            evidence_text = "<br/>".join(
                line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                for line in evidence_lines
            )

            elements.append(Paragraph(evidence_text, s["EvidenceText"]))

        return elements

    def _build_appendix(self, structured_data, tree_json_str):
        """Build the Appendix section with technical evidence."""
        elements = []
        s = self.styles

        elements.append(PageBreak())
        elements.append(Paragraph("Appendix \u2014 Technical Evidence", s["SectionHeading"]))
        elements.append(_hr_line())
        elements.append(Spacer(1, 0.3 * cm))

        # Open ports table
        ports = structured_data.get("open_ports", [])
        services = structured_data.get("services", {})
        if ports:
            elements.append(Paragraph("Open Ports and Services", s["SubHeading2"]))
            port_rows = []
            for port in ports:
                service = services.get(str(port), "unknown")
                port_rows.append([str(port), "tcp", service])

            elements.append(self._colored_header_table(
                None,
                ["Port", "Protocol", "Service"],
                port_rows,
                col_widths=[3 * cm, 3 * cm, 9.5 * cm],
            ))
            elements.append(Spacer(1, 0.5 * cm))

        # Directories
        directories = structured_data.get("directories", [])
        if directories:
            elements.append(Paragraph("Directories Discovered", s["SubHeading2"]))
            for d in directories:
                elements.append(_safe_para(f"\u2022 {str(d)}", s["BodyText2"]))
            elements.append(Spacer(1, 0.5 * cm))

        # Tech stack
        tech_stack = structured_data.get("tech_stack", [])
        if tech_stack:
            elements.append(Paragraph("Technology Stack", s["SubHeading2"]))
            for tech in tech_stack:
                elements.append(_safe_para(f"\u2022 {tech}", s["BodyText2"]))
            elements.append(Spacer(1, 0.5 * cm))

        # Raw JSON data
        elements.append(Paragraph("Raw JSON Report Data", s["SubHeading2"]))
        elements.append(Spacer(1, 0.2 * cm))

        try:
            json_data = json.loads(tree_json_str) if isinstance(tree_json_str, str) else tree_json_str
            json_pretty = json.dumps(json_data, indent=2)
            if len(json_pretty) > 3000:
                json_pretty = json_pretty[:3000] + "\n... (truncated)"
        except (json.JSONDecodeError, TypeError):
            json_pretty = str(tree_json_str)[:2000]

        json_text = (
            json_pretty
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br/>")
            .replace("  ", "&nbsp;&nbsp;")
        )

        elements.append(Paragraph(json_text, s["EvidenceText"]))

        return elements

    # ── Utility methods ──────────────────────────────────────────────────

    def _colored_header_table(self, title, headers, rows, col_widths=None):
        """Build a table with a dark-navy header row and optional title bar."""
        s = self.styles
        full_w = PAGE_WIDTH - 2 * MARGIN

        all_rows = []

        if title:
            title_row = [Paragraph(
                f'<font color="white"><b>{title}</b></font>',
                ParagraphStyle("th", parent=s["Normal"], alignment=TA_CENTER, fontSize=10),
            )]
            # Span the title across all columns
            while len(title_row) < len(headers):
                title_row.append("")
            all_rows.append(title_row)

        header_row = [
            Paragraph(
                f'<font color="white"><b>{h}</b></font>',
                ParagraphStyle("hdr", parent=s["Normal"], fontSize=9),
            )
            for h in headers
        ]
        all_rows.append(header_row)

        for row in rows:
            formatted = []
            for cell in row:
                if isinstance(cell, (Paragraph,)):
                    formatted.append(cell)
                else:
                    formatted.append(_safe_para(str(cell),
                                                ParagraphStyle("tc", parent=s["Normal"], fontSize=9)))
            all_rows.append(formatted)

        if not col_widths:
            col_widths = [full_w / len(headers)] * len(headers)

        table = Table(all_rows, colWidths=col_widths, repeatRows=2 if title else 1)

        style_commands = [
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.3, BRAND_LIGHT_GRAY),
        ]

        if title:
            style_commands += [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_GREEN),
                ("SPAN", (0, 0), (-1, 0)),
                ("BACKGROUND", (0, 1), (-1, 1), BRAND_NAVY),
                ("ROWBACKGROUNDS", (0, 2), (-1, -1), [BRAND_WHITE, BRAND_LIGHT_GRAY]),
            ]
        else:
            style_commands += [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [BRAND_WHITE, BRAND_LIGHT_GRAY]),
            ]

        table.setStyle(TableStyle(style_commands))
        return table

    @staticmethod
    def _count_severities(vulnerabilities):
        counts = {}
        for v in vulnerabilities:
            sev = _severity_label(v.get("severity", "Informational"))
            counts[sev] = counts.get(sev, 0) + 1
        return counts

    @staticmethod
    def _calculate_overall_risk(severity_counts):
        if severity_counts.get("Critical", 0) > 0:
            return "CRITICAL"
        if severity_counts.get("High", 0) > 0:
            return "HIGH"
        if severity_counts.get("Medium", 0) > 0:
            return "MEDIUM"
        if severity_counts.get("Low", 0) > 0:
            return "LOW"
        return "INFORMATIONAL"

    @staticmethod
    def _generate_impact_text(severity):
        impacts = {
            "Critical": (
                "Successful exploitation allows an attacker to bypass authentication, "
                "extract or modify database records, and potentially achieve remote code execution."
            ),
            "High": (
                "Exploitation could lead to significant data exposure, privilege escalation, "
                "or compromise of sensitive application functionality."
            ),
            "Medium": (
                "Moderate risk that could be escalated when combined with other vulnerabilities."
            ),
            "Low": (
                "Low direct impact, but may assist attackers in reconnaissance or chaining attacks."
            ),
            "Informational": (
                "Low direct impact, but may assist attackers in reconnaissance or chaining attacks."
            ),
        }
        return impacts.get(severity, impacts["Informational"])

    @staticmethod
    def _generate_references(vuln):
        title = vuln.get("title", "").lower()
        if "sql injection" in title or "sqli" in title:
            return "OWASP: A03:2021 \u2013 Injection"
        if "xss" in title or "cross-site scripting" in title:
            return "OWASP: A03:2021 \u2013 Injection"
        if "directory traversal" in title or "path traversal" in title:
            return "OWASP: A01:2021 \u2013 Broken Access Control"
        if "information disclosure" in title:
            return "OWASP: A01:2021 \u2013 Broken Access Control"
        return "OWASP Top 10: https://owasp.org/Top10/"

    @staticmethod
    def _extract_structured_data(tree_json_str):
        """Extract structured data from the task tree JSON for appendix."""
        data = {
            "open_ports": [],
            "services": {},
            "directories": [],
            "tech_stack": [],
            "crawled_urls": [],
            "phases_completed": [],
        }

        try:
            tree = json.loads(tree_json_str) if isinstance(tree_json_str, str) else tree_json_str
            tasks = tree.get("tasks", {})

            for task_id, task in tasks.items():
                result = task.get("result", "") or ""
                findings = task.get("findings", [])
                name_lower = task.get("name", "").lower()

                # Try to extract port info
                for finding in findings:
                    finding_str = str(finding)
                    if "port" in finding_str.lower() and any(
                        c.isdigit() for c in finding_str
                    ):
                        import re
                        port_matches = re.findall(r'\b(\d{1,5})/(?:tcp|udp)\b', finding_str)
                        if not port_matches:
                            port_matches = re.findall(r'\bport\s*(\d{1,5})\b', finding_str, re.IGNORECASE)
                        for p in port_matches:
                            port_int = int(p)
                            if 1 <= port_int <= 65535 and port_int not in data["open_ports"]:
                                data["open_ports"].append(port_int)

                # Extract tech stack mentions
                tech_keywords = [
                    "ASP.NET", "PHP", "Apache", "Nginx", "IIS", "Node.js",
                    "WordPress", "Drupal", "Joomla", "React", "Angular",
                    "Django", "Flask", "Spring", "Tomcat",
                ]
                for kw in tech_keywords:
                    all_text = " ".join(str(f) for f in findings) + result
                    if kw.lower() in all_text.lower() and kw not in data["tech_stack"]:
                        data["tech_stack"].append(kw)

                # Extract directories
                for finding in findings:
                    finding_str = str(finding)
                    if "directory" in finding_str.lower() or "accessible" in finding_str.lower():
                        if finding_str not in data["directories"]:
                            data["directories"].append(finding_str)

        except (json.JSONDecodeError, TypeError, AttributeError):
            pass

        return data
