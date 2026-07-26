# -*- coding: utf-8 -*-
# Part of moto_web_list_actions. See LICENSE file for full copyright and licensing details.

import io
import json
import logging
from xml.sax.saxutils import escape

from werkzeug.exceptions import InternalServerError

from odoo import http
from odoo.exceptions import UserError
from odoo.http import content_disposition, request
from odoo.tools import osutil

from odoo.addons.web.controllers.export import ExportFormat

_logger = logging.getLogger(__name__)

MAX_PDF_ROWS = 5000

_DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


class PDFExport(ExportFormat, http.Controller):
    """List export as a simple PDF table (same payload shape as CSV/XLSX)."""

    @http.route("/web/export/pdf", type="http", auth="user")
    def web_export_pdf(self, data):
        try:
            return self.base(data)
        except Exception as exc:
            _logger.exception("Exception during PDF export.")
            payload = json.dumps({
                "code": 200,
                "message": "Odoo Server Error",
                "data": http.serialize_exception(exc),
            })
            raise InternalServerError(payload) from exc

    @property
    def content_type(self):
        return "application/pdf"

    @property
    def extension(self):
        return ".pdf"

    def from_group_data(self, fields, columns_headers, groups):
        raise UserError(request.env._("Exporting grouped data to PDF is not supported."))

    def from_data(self, fields, columns_headers, rows):
        if len(rows) > MAX_PDF_ROWS:
            raise UserError(
                request.env._(
                    "Too many rows (%(count)s) to print as PDF. The limit is %(limit)s. "
                    "Refine your filters or export to Excel instead."
                )
                % {"count": len(rows), "limit": MAX_PDF_ROWS}
            )

        # Lazy import so servers without reportlab fail only when the route is hit.
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        try:
            pdfmetrics.registerFont(TTFont("MotoListPdfDejaVu", _DEJAVU))
            font_name = "MotoListPdfDejaVu"
        except Exception:
            font_name = "Helvetica"

        styles = getSampleStyleSheet()
        num_cols = max(len(columns_headers), 1)
        page_size = landscape(A4) if num_cols > 9 else A4
        font_size = 6 if num_cols > 14 else 7
        leading = font_size + 2

        cell_style = ParagraphStyle(
            "moto_list_pdf_cell",
            parent=styles["Normal"],
            fontName=font_name,
            fontSize=font_size,
            leading=leading,
        )
        header_style = ParagraphStyle(
            "moto_list_pdf_header",
            parent=styles["Normal"],
            fontName=font_name,
            fontSize=font_size + 1,
            leading=leading + 1,
            textColor=colors.white,
        )

        def cell_text(val):
            if val is None or val is False:
                s = ""
            elif isinstance(val, bytes):
                s = val.decode("utf-8", errors="replace")
            else:
                s = str(val)
            if len(s) > 4000:
                s = s[:3997] + "..."
            return escape(s)

        story = []
        margin = 1 * cm
        usable_w = page_size[0] - 2 * margin
        col_widths = [usable_w / num_cols] * num_cols

        header_cells = [
            Paragraph(cell_text(h), header_style) for h in columns_headers
        ]
        body = []
        for row in rows:
            body.append([Paragraph(cell_text(c), cell_style) for c in row])

        table_data = [header_cells] + body
        table = Table(table_data, repeatRows=1, colWidths=col_widths)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#714B67")),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cccccc")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8f8f8")]),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=page_size,
            leftMargin=margin,
            rightMargin=margin,
            topMargin=margin,
            bottomMargin=margin,
            title="Export",
        )
        story.append(Spacer(1, 0.1 * cm))
        story.append(table)
        doc.build(story)
        return buffer.getvalue()
