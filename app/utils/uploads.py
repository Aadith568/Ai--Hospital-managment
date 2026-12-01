import os
import secrets
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


def save_validated_upload(file_storage, upload_dir: str) -> str:
    """Validate file extension and size, save with randomized name, and return filename."""
    if not file_storage or not file_storage.filename:
        raise ValueError("No file provided")

    original = secure_filename(file_storage.filename)
    ext = original.rsplit(".", 1)[-1].lower() if "." in original else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: .{ext}")

    file_storage.seek(0, os.SEEK_END)
    size = file_storage.tell()
    file_storage.seek(0)
    if size > MAX_UPLOAD_BYTES:
        raise ValueError("File exceeds 5 MB limit")

    os.makedirs(upload_dir, exist_ok=True)
    saved_name = f"{secrets.token_hex(12)}.{ext}"
    file_storage.save(os.path.join(upload_dir, saved_name))
    return saved_name
