import io
import os
import uuid
from typing import Optional, Tuple
from PIL import Image, ImageOps
from app.core.config import settings
from app.core.logging import logger


class StorageService:
    """
    Storage service supporting local filesystem and Supabase storage backends.
    Handles content-sniffing, Pillow sanitization, EXIF stripping, and thumbnailing.
    """

    @staticmethod
    def process_and_sanitize_image(data: bytes, max_size: Tuple[int, int] = (512, 512)) -> Tuple[bytes, str]:
        """
        Validate and sanitize uploaded profile photo:
        - Must be <= 2 MB
        - Content-sniffing for JPEG, PNG, or WebP magic bytes
        - Strips EXIF metadata
        - Resizes to max 512x512 thumbnail keeping aspect ratio
        - Re-encodes cleanly to JPEG
        - Generates a cryptographically random filename
        """
        if len(data) > 2 * 1024 * 1024:
            raise ValueError("Photo file size must not exceed 2 MB.")

        if len(data) < 12:
            raise ValueError("File is too small to be a valid image.")

        # Magic byte content sniffing
        is_jpeg = data.startswith(b"\xff\xd8\xff")
        is_png = data.startswith(b"\x89PNG\r\n\x1a\n")
        is_webp = data.startswith(b"RIFF") and data[8:12] == b"WEBP"

        if not (is_jpeg or is_png or is_webp):
            raise ValueError("Invalid image file format. Allowed types: JPEG, PNG, WebP.")

        try:
            image = Image.open(io.BytesIO(data))
        except Exception as exc:
            raise ValueError("Corrupted image data could not be parsed.") from exc

        if image.format not in ("JPEG", "PNG", "WEBP"):
            raise ValueError(f"Unsupported image format: {image.format}")

        # Auto-orient based on EXIF before stripping
        try:
            image = ImageOps.exif_transpose(image)
        except Exception:
            pass

        # Convert to RGB (removes transparency layers, palettes, and chunk data)
        rgb_image = image.convert("RGB")

        # Strip all metadata/EXIF tags
        rgb_image.info.pop("exif", None)

        # Resize preserving aspect ratio
        rgb_image.thumbnail(max_size, Image.Resampling.LANCZOS)

        # Re-encode to clean JPEG
        out_buf = io.BytesIO()
        rgb_image.save(out_buf, format="JPEG", quality=85, optimize=True)
        out_bytes = out_buf.getvalue()

        filename = f"{uuid.uuid4().hex}.jpg"
        return out_bytes, filename

    @classmethod
    def save_photo(cls, data_bytes: bytes, filename: str) -> str:
        """Store photo bytes using the configured STORAGE_BACKEND."""
        backend = settings.STORAGE_BACKEND.lower()
        safe_filename = os.path.basename(filename)

        if backend == "supabase" and settings.SUPABASE_URL and settings.SUPABASE_KEY:
            try:
                import httpx
                # Upload to Supabase Storage REST endpoint
                url = f"{settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/{settings.SUPABASE_BUCKET}/{safe_filename}"
                headers = {
                    "Authorization": f"Bearer {settings.SUPABASE_KEY}",
                    "Content-Type": "image/jpeg",
                }
                resp = httpx.post(url, content=data_bytes, headers=headers, timeout=10.0)
                if resp.status_code in (200, 201):
                    return safe_filename
                logger.warning("Supabase upload returned %d; falling back to local storage", resp.status_code)
            except Exception as exc:
                logger.warning("Supabase upload failed (%s); falling back to local storage", exc)

        # Default local storage
        upload_dir = settings.UPLOAD_DIR
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, safe_filename)
        with open(file_path, "wb") as f:
            f.write(data_bytes)
        return safe_filename

    @classmethod
    def read_photo(cls, filename: str) -> Optional[bytes]:
        """Retrieve photo bytes using the configured STORAGE_BACKEND."""
        backend = settings.STORAGE_BACKEND.lower()
        safe_filename = os.path.basename(filename)

        if backend == "supabase" and settings.SUPABASE_URL and settings.SUPABASE_KEY:
            try:
                import httpx
                url = f"{settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/public/{settings.SUPABASE_BUCKET}/{safe_filename}"
                resp = httpx.get(url, timeout=10.0)
                if resp.status_code == 200:
                    return resp.content
            except Exception as exc:
                logger.warning("Supabase read failed (%s); checking local storage", exc)

        # Local storage fallback
        file_path = os.path.join(settings.UPLOAD_DIR, safe_filename)
        if os.path.exists(file_path):
            with open(file_path, "rb") as f:
                return f.read()
        return None

    @classmethod
    def delete_photo(cls, filename: str) -> bool:
        """Remove a photo file."""
        safe_filename = os.path.basename(filename)
        file_path = os.path.join(settings.UPLOAD_DIR, safe_filename)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                return True
            except OSError:
                return False
        return False


storage_service = StorageService()
