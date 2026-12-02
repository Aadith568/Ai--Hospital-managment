import os

from app import create_app
from extensions import db

app = create_app("production")

if os.getenv("CAREPOINT_TIDB_URL"):
    with app.app_context():
        db.create_all()
    app.logger.info("TiDB database tables initialized")
