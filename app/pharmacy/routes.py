from datetime import date, timedelta
from flask import Blueprint, flash, redirect, render_template, request, url_for

from extensions import db
from app.models import Medicine, Prescription, PurchaseOrder, StockTransaction, Supplier
from app.utils.audit import log_audit
from app.utils.decorators import role_required

pharmacy_bp = Blueprint("pharmacy", __name__, url_prefix="/pharmacy")


@pharmacy_bp.route("")
@pharmacy_bp.route("/")
@role_required("pharmacy")
def dashboard():
    low_stock = Medicine.query.filter(Medicine.stock_qty <= Medicine.reorder_level).count()
    near_expiry = Medicine.query.filter(Medicine.expiry_date <= date.today() + timedelta(days=30)).count()
    pending_rx = Prescription.query.filter_by(status="pending").count()
    return render_template(
        "pharmacy/dashboard.html",
        total_medicines=Medicine.query.count(),
        low_stock=low_stock,
        near_expiry=near_expiry,
        pending_rx=pending_rx,
    )


@pharmacy_bp.route("/medicines", methods=["GET", "POST"])
@role_required("pharmacy")
def medicines():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        batch = request.form.get("batch_number", "").strip()
        expiry = date.fromisoformat(request.form["expiry_date"])
        stock_qty = request.form.get("stock_qty", type=int, default=0)
        reorder = request.form.get("reorder_level", type=int, default=10)
        price = request.form.get("unit_price", type=float, default=0.0)
        if name and batch:
            med = Medicine(
                name=name,
                batch_number=batch,
                expiry_date=expiry,
                stock_qty=stock_qty,
                reorder_level=reorder,
                unit_price=price,
            )
            db.session.add(med)
            db.session.flush()
            db.session.add(StockTransaction(medicine_id=med.id, change_qty=stock_qty, transaction_type="in", notes="Initial stock"))
            db.session.commit()
            flash("Medicine added.", "success")
        return redirect(url_for("pharmacy.medicines"))
    return render_template("pharmacy/medicines.html", medicines=Medicine.query.order_by(Medicine.name.asc()).all())


@pharmacy_bp.route("/prescriptions", methods=["GET", "POST"])
@role_required("pharmacy")
def prescriptions():
    if request.method == "POST":
        rx_id = request.form.get("dispense_rx_id", type=int)
        rx = db.session.get(Prescription, rx_id) if rx_id else None
        if rx and rx.status == "pending":
            for item in rx.items:
                if item.medicine_id:
                    med = db.session.get(Medicine, item.medicine_id)
                    if med and med.stock_qty >= item.quantity:
                        med.stock_qty -= item.quantity
                        db.session.add(
                            StockTransaction(
                                medicine_id=med.id,
                                change_qty=-item.quantity,
                                transaction_type="dispense",
                                notes=f"Rx #{rx.id}",
                            )
                        )
                    else:
                        flash(f"Insufficient stock for {item.medicine_name}.", "danger")
                        db.session.rollback()
                        return redirect(url_for("pharmacy.prescriptions")), 400
            rx.status = "dispensed"
            log_audit("dispense", "prescription", rx.id)
            db.session.commit()
            flash(f"Prescription #{rx.id} dispensed and stock updated.", "success")
        return redirect(url_for("pharmacy.prescriptions"))
    return render_template("pharmacy/prescriptions.html", prescriptions=Prescription.query.order_by(Prescription.id.desc()).all())


@pharmacy_bp.route("/alerts")
@role_required("pharmacy")
def alerts():
    low = Medicine.query.filter(Medicine.stock_qty <= Medicine.reorder_level).all()
    expiring = Medicine.query.filter(Medicine.expiry_date <= date.today() + timedelta(days=30)).all()
    return render_template("pharmacy/stock_alerts.html", low_stock=low, near_expiry=expiring)


@pharmacy_bp.route("/suppliers", methods=["GET", "POST"])
@role_required("pharmacy")
def suppliers():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name and not Supplier.query.filter_by(name=name).first():
            db.session.add(Supplier(name=name, phone=request.form.get("phone", ""), email=request.form.get("email", "")))
            db.session.commit()
            flash("Supplier added.", "success")
        return redirect(url_for("pharmacy.suppliers"))
    return render_template("pharmacy/suppliers.html", suppliers=Supplier.query.all())


@pharmacy_bp.route("/purchase-orders", methods=["GET", "POST"])
@role_required("pharmacy")
def purchase_orders():
    if request.method == "POST":
        supplier_id = request.form.get("supplier_id", type=int)
        medicine_id = request.form.get("medicine_id", type=int)
        quantity = request.form.get("quantity", type=int, default=50)
        if supplier_id and medicine_id and quantity > 0:
            db.session.add(PurchaseOrder(supplier_id=supplier_id, medicine_id=medicine_id, quantity=quantity))
            db.session.commit()
            flash("Purchase order created.", "success")
        return redirect(url_for("pharmacy.purchase_orders"))
    return render_template(
        "pharmacy/purchase_orders.html",
        orders=PurchaseOrder.query.order_by(PurchaseOrder.id.desc()).all(),
        suppliers=Supplier.query.all(),
        medicines=Medicine.query.all(),
    )
