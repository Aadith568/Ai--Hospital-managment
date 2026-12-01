import os
from apscheduler.schedulers.background import BackgroundScheduler
from flask import Flask

scheduler = BackgroundScheduler()


def init_scheduler(app: Flask) -> None:
    """Start background jobs once (disabled in tests or multi-worker unless RUN_SCHEDULER=1)."""
    is_testing = app.config.get("TESTING")
    is_prod = os.getenv("FLASK_ENV") == "production"
    run_scheduler = os.getenv("RUN_SCHEDULER", "0" if is_prod else "1") == "1"

    if is_testing or not run_scheduler or scheduler.running:
        return

    def _check_alerts():
        with app.app_context():
            from datetime import date, timedelta
            from app.models import Medicine

            low = Medicine.query.filter(Medicine.stock_qty <= Medicine.reorder_level).count()
            exp = Medicine.query.filter(Medicine.expiry_date <= date.today() + timedelta(days=30)).count()
            app.logger.info("Scheduled check: low_stock=%s near_expiry=%s", low, exp)

    scheduler.add_job(_check_alerts, "interval", hours=6, id="pharmacy_alerts", replace_existing=True)
    scheduler.start()
