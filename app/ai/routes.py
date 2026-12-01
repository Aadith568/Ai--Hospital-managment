from flask import Blueprint, render_template, request
from flask_login import current_user

from extensions import db
from app.ai.service import answer_admin_question, collect_deidentified_metrics
from app.models import AIQueryLog
from app.utils.decorators import role_required

ai_bp = Blueprint("ai", __name__, url_prefix="/ai")


@ai_bp.route("/assistant", methods=["GET", "POST"])
@role_required("admin")
def assistant():
    answer = None
    question = ""
    if request.method == "POST":
        question = request.form.get("question", "").strip()
        if question:
            clean_q, answer = answer_admin_question(question)
            db.session.add(AIQueryLog(user_id=current_user.id, prompt_summary=clean_q[:500], response_summary=answer[:1000]))
            db.session.commit()
    logs = AIQueryLog.query.order_by(AIQueryLog.id.desc()).limit(10).all()
    return render_template("ai/assistant.html", question=question, answer=answer, logs=logs)


@ai_bp.route("/analytics")
@role_required("admin")
def analytics():
    return render_template("ai/analytics.html", metrics=collect_deidentified_metrics())


@ai_bp.route("/appointments")
@role_required("admin")
def appointments():
    return render_template("ai/appointment_insights.html", metrics=collect_deidentified_metrics())


@ai_bp.route("/reports")
@role_required("admin")
def reports():
    return render_template("ai/reports.html", metrics=collect_deidentified_metrics())
