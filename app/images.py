"""
images.py — Product image uploads (Stage 7).

Files are saved in static/images/products/ as product_<timestamp>_<name>.
The 2 MB size limit is MAX_CONTENT_LENGTH in app/__init__.py.
"""

import os
import time

from werkzeug.utils import secure_filename

# app/static/images/products/ (static/ sits next to this file inside the package).
PRODUCT_IMAGE_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "static", "images", "products")

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


DEFAULT_PRODUCT_IMAGE = "/static/images/placeholder.svg"


def _file_looks_like_image(header, extension):
    """Check the first bytes of the file really match its extension."""
    if extension == "png":
        return header.startswith(b"\x89PNG\r\n\x1a\n")
    if extension in ("jpg", "jpeg"):
        return header.startswith(b"\xff\xd8\xff")
    if extension == "webp":
        return header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    return False


def save_product_image(file_storage):
    """Save an uploaded product image and return its URL path.

    Returns None if no file was chosen (caller keeps the old image / default).
    Raises ValueError with a readable message if the file is not allowed.
    """
    if file_storage is None or not file_storage.filename:
        return None

    safe_name = secure_filename(file_storage.filename)   # strips "../", spaces etc.
    extension = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Image must be a PNG, JPG or WEBP file.")

    header = file_storage.stream.read(12)
    file_storage.stream.seek(0)
    if not _file_looks_like_image(header, extension):
        raise ValueError("That file is not a valid image.")

    os.makedirs(PRODUCT_IMAGE_FOLDER, exist_ok=True)
    filename = f"product_{int(time.time())}_{safe_name}"
    file_storage.save(os.path.join(PRODUCT_IMAGE_FOLDER, filename))
    return f"/static/images/products/{filename}"
