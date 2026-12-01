from flask import Blueprint, flash, redirect, render_template, request, url_for

from extensions import db
from app.models import LabOrder, LabResult, LabTest
from app.utils.audit import log_audit
from app.utils.decorators import role_required

lab_bp = Blueprint("lab", __name__, url_prefix="/lab")


@lab_bp.route("/dashboard")
@role_required("lab")
def dashboard():
    return render_template(
        "lab/dashboard.html",
        pending_orders=LabOrder.query.filter(LabOrder.status != "completed").count(),
        completed_orders=LabOrder.query.filter_by(status="completed").count(),
        tests_count=LabTest.query.count(),
    )


@lab_bp.route("/tests", methods=["GET", "POST"])
@role_required("lab")
def tests():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "General").strip()
        price = request.form.get("price", type=float, default=0.0)
        ref_range = request.form.get("reference_range", "").strip()
        if name and not LabTest.query.filter_by(name=name).first():
            db.session.add(LabTest(name=name, category=category, price=price, reference_range=ref_range))
            db.session.commit()
            flash("Lab test added.", "success")
        return redirect(url_for("lab.tests"))
    return render_template("lab/tests.html", tests=LabTest.query.all())


@lab_bp.route("/orders", methods=["GET", "POST"])
@role_required("lab")
def orders():
    if request.method == "POST":
        order_id = request.form.get("order_id", type=int)
        status = request.form.get("status", "collected")
        order = db.session.get(LabOrder, order_id) if order_id else None
        if order:
            order.status = status
            db.session.commit()
            flash("Sample status updated.", "success")
        return redirect(url_for("lab.orders"))
    return render_template("lab/orders.html", orders=LabOrder.query.order_by(LabOrder.id.desc()).all())


@lab_bp.route("/results", methods=["GET", "POST"])
@role_required("lab")
def results():
    if request.method == "POST":
        order_id = request.form.get("lab_order_id", type=int)
        result_value = request.form.get("result_value", "").strip()
        is_abnormal = bool(request.form.get("is_abnormal"))
        notes = request.form.get("notes", "").strip()
        order = db.session.get(LabOrder, order_id) if order_id else None
        if order and result_value and not order.result:
            db.session.add(LabResult(lab_order_id=order.id, result_value=result_value, is_abnormal=is_abnormal, notes=notes))
            order.status = "completed"
            log_audit("complete", "lab_order", order.id)
            db.session.commit()
            flash("Lab result saved.", "success")
        return redirect(url_for("lab.results"))
    return render_template(
        "lab/results.html",
        results=LabResult.query.order_by(LabResult.id.desc()).all(),
        open_orders=LabOrder.query.filter(LabOrder.status != "completed").all(),
    )
