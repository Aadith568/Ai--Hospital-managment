from decimal import Decimal
from flask import Blueprint, flash, redirect, render_template, request, url_for

from extensions import db
from app.models import InsuranceClaim, InsuranceProvider, Invoice, InvoiceItem, Patient, Payment, Refund
from app.utils.audit import log_audit
from app.utils.decorators import role_required

billing_bp = Blueprint("billing", __name__, url_prefix="/billing")


@billing_bp.route("/dashboard")
@role_required("billing")
def dashboard():
    invoices = Invoice.query.all()
    total_billed = sum(float(i.total_amount) for i in invoices)
    total_paid = sum(float(i.paid_amount) for i in invoices)
    return render_template(
        "billing/dashboard.html",
        invoice_count=len(invoices),
        total_billed=total_billed,
        total_paid=total_paid,
    )


@billing_bp.route("/invoices", methods=["GET", "POST"])
@role_required("billing")
def invoices():
    if request.method == "POST":
        patient_id = request.form.get("patient_id", type=int)
        category = request.form.get("category", "consultation")
        description = request.form.get("description", "Consultation Fee").strip()
        quantity = request.form.get("quantity", type=int, default=1)
        unit_price = Decimal(str(request.form.get("unit_price", "500")))
        tax_pct = Decimal(str(request.form.get("tax_pct", "5")))
        discount = Decimal(str(request.form.get("discount_amount", "0")))

        if patient_id and quantity > 0:
            line_total = unit_price * quantity
            tax_amount = (line_total * tax_pct / Decimal("100")).quantize(Decimal("0.01"))
            total_amount = max(Decimal("0.00"), line_total + tax_amount - discount)
            next_num = Invoice.query.count() + 1
            inv = Invoice(
                invoice_number=f"INV-{next_num:05d}",
                patient_id=patient_id,
                subtotal=line_total,
                tax_amount=tax_amount,
                discount_amount=discount,
                total_amount=total_amount,
                status="pending",
            )
            db.session.add(inv)
            db.session.flush()
            db.session.add(
                InvoiceItem(
                    invoice_id=inv.id,
                    category=category,
                    description=description,
                    quantity=quantity,
                    unit_price=unit_price,
                    line_total=line_total,
                )
            )
            log_audit("create", "invoice", inv.id, inv.invoice_number)
            db.session.commit()
            flash(f"Invoice {inv.invoice_number} created.", "success")
        return redirect(url_for("billing.invoices"))

    return render_template(
        "billing/invoices.html",
        invoices=Invoice.query.order_by(Invoice.id.desc()).all(),
        patients=Patient.query.all(),
    )


@billing_bp.route("/payments", methods=["GET", "POST"])
@role_required("billing")
def payments():
    if request.method == "POST":
        invoice_id = request.form.get("invoice_id", type=int)
        amount = Decimal(str(request.form.get("amount", "0")))
        method = request.form.get("method", "cash")
        inv = db.session.get(Invoice, invoice_id) if invoice_id else None
        if inv and amount > 0:
            db.session.add(Payment(invoice_id=inv.id, amount=amount, method=method, reference=request.form.get("reference", "")))
            inv.paid_amount = Decimal(str(inv.paid_amount)) + amount
            inv.status = "paid" if inv.paid_amount >= inv.total_amount else "partial"
            log_audit("payment", "invoice", inv.id, f"amount={amount}")
            db.session.commit()
            flash("Payment recorded.", "success")
        return redirect(url_for("billing.payments"))
    return render_template(
        "billing/payments.html",
        payments=Payment.query.order_by(Payment.id.desc()).all(),
        invoices=Invoice.query.filter(Invoice.status != "paid").all(),
    )


@billing_bp.route("/insurance", methods=["GET", "POST"])
@role_required("billing")
def insurance():
    if request.method == "POST":
        invoice_id = request.form.get("invoice_id", type=int)
        provider_id = request.form.get("provider_id", type=int)
        policy_number = request.form.get("policy_number", "").strip()
        claim_amount = Decimal(str(request.form.get("claim_amount", "0")))
        if invoice_id and provider_id and policy_number:
            db.session.add(
                InsuranceClaim(
                    invoice_id=invoice_id,
                    provider_id=provider_id,
                    policy_number=policy_number,
                    claim_amount=claim_amount,
                )
            )
            db.session.commit()
            flash("Insurance claim submitted.", "success")
        return redirect(url_for("billing.insurance"))
    return render_template(
        "billing/insurance.html",
        claims=InsuranceClaim.query.order_by(InsuranceClaim.id.desc()).all(),
        providers=InsuranceProvider.query.all(),
        invoices=Invoice.query.all(),
    )


@billing_bp.route("/refunds", methods=["GET", "POST"])
@role_required("billing")
def refunds():
    if request.method == "POST":
        invoice_id = request.form.get("invoice_id", type=int)
        amount = Decimal(str(request.form.get("amount", "0")))
        reason = request.form.get("reason", "").strip()
        inv = db.session.get(Invoice, invoice_id) if invoice_id else None
        if inv and amount > 0 and reason:
            db.session.add(Refund(invoice_id=inv.id, amount=amount, reason=reason, status="approved"))
            inv.status = "refunded"
            log_audit("refund", "invoice", inv.id, f"amount={amount}")
            db.session.commit()
            flash("Refund processed.", "success")
        return redirect(url_for("billing.refunds"))
    return render_template("billing/refunds.html", refunds=Refund.query.order_by(Refund.id.desc()).all(), invoices=Invoice.query.all())
