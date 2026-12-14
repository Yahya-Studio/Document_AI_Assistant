"""File validation utilities (extension, size, and binary signature checks)."""

from pathlib import Path

from config.settings import SUPPORTED_EXTENSIONS
from core.exceptions import FileTooLargeError, UnsupportedFileError
from core.models import FileType

_EXTENSION_TO_TYPE: dict[str, FileType] = {
    ".pdf": FileType.PDF,
    ".docx": FileType.DOCX,
    ".txt": FileType.TXT,
    ".md": FileType.MD,
    ".html": FileType.HTML,
}


def validate_file_extension(filename: str) -> FileType:
    """Validate that the filename has a supported extension and return its FileType."""
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS or ext not in _EXTENSION_TO_TYPE:
        raise UnsupportedFileError(
            f"Unsupported file extension: '{ext or 'none'}'.",
            error_code="unsupported_file",
            details={"filename": Path(filename).name, "extension": ext},
        )
    return _EXTENSION_TO_TYPE[ext]


def validate_file_size(size_bytes: int, max_size_mb: int) -> None:
    """Validate that file size is positive and within max_size_mb."""
    if size_bytes <= 0:
        raise UnsupportedFileError(
            "Uploaded file is empty (0 bytes).",
            error_code="empty_document",
        )
    max_bytes = max_size_mb * 1024 * 1024
    if size_bytes > max_bytes:
        raise FileTooLargeError(
            f"File size ({size_bytes} bytes) exceeds limit of {max_size_mb} MB.",
            error_code="file_too_large",
            details={"size_bytes": size_bytes, "max_size_mb": max_size_mb},
        )


def validate_file_signature(filename: str, content: bytes, file_type: FileType) -> None:
    """Verify basic file header / content signature matches the declared file type."""
    if not content:
        raise UnsupportedFileError(
            "File content is empty.",
            error_code="empty_document",
            details={"filename": Path(filename).name},
        )

    if file_type == FileType.PDF:
        # Allow leading whitespace/BOM before %PDF- header
        header = content[:1024].lstrip()
        if not header.startswith(b"%PDF-"):
            raise UnsupportedFileError(
                "File does not appear to be a valid PDF.",
                error_code="invalid_file_signature",
                details={"filename": Path(filename).name},
            )
    elif file_type == FileType.DOCX:
        # DOCX is a ZIP container starting with PK\x03\x04 (or empty zip PK\x05\x06)
        if not content[:4].startswith(b"PK"):
            raise UnsupportedFileError(
                "File does not appear to be a valid DOCX archive.",
                error_code="invalid_file_signature",
                details={"filename": Path(filename).name},
            )
    elif file_type in (FileType.TXT, FileType.MD, FileType.HTML):
        # Reject clearly binary files disguised as text
        if b"\x00" in content[:4096]:
            raise UnsupportedFileError(
                "Binary content detected in a text-based file.",
                error_code="invalid_file_signature",
                details={"filename": Path(filename).name},
            )


def validate_uploaded_file(
    filename: str, content: bytes, max_size_mb: int
) -> FileType:
    """Run extension, size, and signature checks for an uploaded file."""
    file_type = validate_file_extension(filename)
    validate_file_size(len(content), max_size_mb)
    validate_file_signature(filename, content, file_type)
    return file_type
