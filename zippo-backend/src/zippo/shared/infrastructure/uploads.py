"""Local/S3-ready upload validation and safe file storage helpers."""

from __future__ import annotations

from pathlib import Path

from fastapi import UploadFile

from zippo.shared.domain.exceptions import NotFoundError, ValidationError
from zippo.shared.domain.value_objects import uuid7

EXT_BY_CONTENT_TYPE: dict[str, str] = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}

CONTENT_TYPE_BY_EXT: dict[str, str] = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}

PROOF_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
DOCUMENT_TYPES = PROOF_IMAGE_TYPES | {"application/pdf"}


async def save_uploaded_file(
    *,
    uploads_dir: str,
    bucket: str,
    prefix: str,
    file: UploadFile,
    allowed_types: set[str],
    max_bytes: int = 5 * 1024 * 1024,
) -> str:
    """Validate MIME type and size, store file safely, and return its /v1/uploads path."""
    content_type = (file.content_type or "").lower().split(";")[0].strip()
    if content_type not in allowed_types:
        raise ValidationError(
            f"Unsupported file type '{content_type or 'unknown'}'",
            details={"allowed_types": sorted(allowed_types)},
        )

    data = await file.read()
    if not data:
        raise ValidationError("Uploaded file is empty")
    if len(data) > max_bytes:
        raise ValidationError(
            f"Uploaded file exceeds maximum size of {max_bytes // (1024 * 1024)} MB"
        )

    ext = EXT_BY_CONTENT_TYPE[content_type]
    safe_prefix = "".join(ch for ch in prefix if ch.isalnum() or ch in ("-", "_"))[:40] or "file"
    filename = f"{safe_prefix}_{uuid7().hex[:12]}{ext}"

    target_dir = Path(uploads_dir).resolve() / bucket
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / filename
    target_path.write_bytes(data)
    return f"/v1/uploads/{bucket}/{filename}"


def resolve_uploaded_file(*, uploads_dir: str, bucket: str, filename: str) -> tuple[Path, str]:
    """Resolve an uploaded file path safely without directory traversal."""
    if "/" in filename or "\\" in filename or ".." in filename:
        raise NotFoundError("File not found")
    base_dir = (Path(uploads_dir).resolve() / bucket).resolve()
    target = (base_dir / filename).resolve()
    if target.parent != base_dir or not target.is_file():
        raise NotFoundError("File not found")
    media_type = CONTENT_TYPE_BY_EXT.get(target.suffix.lower(), "application/octet-stream")
    return target, media_type
