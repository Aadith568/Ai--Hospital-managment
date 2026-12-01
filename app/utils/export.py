import base64
import csv
import io
from flask import Response
import qrcode
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def generate_csv_response(filename: str, headers: list[str], rows: list[list]) -> Response:
    """Build a downloadable CSV HTTP response."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(rows)
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def generate_invoice_pdf(invoice, patient) -> bytes:
    """Generate a PDF invoice using ReportLab and return raw bytes."""
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf, pagesize=A4)
    y = 790

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, "CarePoint Hospital Management System")
    y -= 24
    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, y, f"Invoice: {invoice.invoice_number}   |   Status: {invoice.status.upper()}")
    y -= 18
    pdf.drawString(50, y, f"Patient: {patient.full_name} ({patient.patient_code})")
    y -= 30

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(50, y, "Category")
    pdf.drawString(140, y, "Description")
    pdf.drawString(380, y, "Qty")
    pdf.drawString(430, y, "Unit")
    pdf.drawString(500, y, "Total")
    y -= 14
    pdf.line(50, y, 550, y)
    y -= 16

    pdf.setFont("Helvetica", 10)
    for item in invoice.items:
        pdf.drawString(50, y, str(item.category))
        pdf.drawString(140, y, str(item.description)[:38])
        pdf.drawString(380, y, str(item.quantity))
        pdf.drawString(430, y, f"{float(item.unit_price):.2f}")
        pdf.drawString(500, y, f"{float(item.line_total):.2f}")
        y -= 18
        if y < 100:
            pdf.showPage()
            y = 790

    y -= 12
    pdf.line(350, y, 550, y)
    y -= 18
    pdf.drawString(380, y, f"Subtotal: {float(invoice.subtotal):.2f}")
    y -= 16
    pdf.drawString(380, y, f"Tax: {float(invoice.tax_amount):.2f}")
    y -= 16
    pdf.drawString(380, y, f"Discount: -{float(invoice.discount_amount):.2f}")
    y -= 18
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(380, y, f"Total: {float(invoice.total_amount):.2f}")
    y -= 16
    pdf.setFont("Helvetica", 10)
    pdf.drawString(380, y, f"Paid: {float(invoice.paid_amount):.2f}")

    pdf.showPage()
    pdf.save()
    return buf.getvalue()


def generate_qr_data_uri(payload: str) -> str:
    """Return a base64 PNG data URI for a QR code."""
    img = qrcode.make(payload)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"
