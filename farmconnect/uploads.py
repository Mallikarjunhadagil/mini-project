"""Safe image uploads: type check, real image check with Pillow, re-encode (drops metadata / hidden payloads)."""
import os
import uuid

from PIL import Image, UnidentifiedImageError

import config

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp"}
MAX_SIDE = 1600
Image.MAX_IMAGE_PIXELS = 40_000_000   # refuse decompression bombs


class UploadError(ValueError):
    pass


def folder(kind):
    path = os.path.join(config.UPLOAD_DIR, kind)
    os.makedirs(path, exist_ok=True)
    return path


def save_image(file_storage, kind="products"):
    """Validate and store one uploaded image; return the stored file name. Raises UploadError with a plain message."""
    name = (file_storage.filename or "").lower()
    if os.path.splitext(name)[1] not in ALLOWED_EXT:
        raise UploadError("Photos must be JPG, PNG or WebP files.")
    data = file_storage.read()
    if not data:
        raise UploadError("One of the photos was empty.")
    if len(data) > config.MAX_IMAGE_MB * 1024 * 1024:
        raise UploadError(f"Each photo must be under {config.MAX_IMAGE_MB} MB.")
    try:
        import io
        img = Image.open(io.BytesIO(data))
        img.verify()
        img = Image.open(io.BytesIO(data))
        img = img.convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise UploadError("One of the files is not a valid image.") from None
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    fname = uuid.uuid4().hex + ".jpg"
    img.save(os.path.join(folder(kind), fname), "JPEG", quality=84, optimize=True)
    return fname


def delete_image(fname, kind="products"):
    if not fname or os.path.basename(fname) != fname:
        return
    try:
        os.remove(os.path.join(folder(kind), fname))
    except OSError:
        pass
