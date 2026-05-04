import magic
import io
import os

SUPPORTED_MIME_TYPES = {
    'application/pdf': 'PDF',
    'image/jpeg': 'JPEG',
    'image/png': 'PNG',
    'image/webp': 'WEBP',
    'image/x-icon': 'ICO',
    'image/vnd.microsoft.icon': 'ICO'
}

EXT_TO_FORMAT = {
    '.pdf': 'PDF',
    '.jpg': 'JPEG',
    '.jpeg': 'JPEG',
    '.png': 'PNG',
    '.webp': 'WEBP',
    '.ico': 'ICO'
}

MAX_FILE_SIZE = 15 * 1024 * 1024  # 15 MB

def is_valid_size(size: int) -> bool:
    if size is None:
        return False
    return size <= MAX_FILE_SIZE

def validate_file(file_data: io.BytesIO, file_name: str = None) -> str | None:
    """
    Validates the file based on its magic numbers and optionally its file name.
    Returns the real format (e.g., 'PDF', 'JPEG') if valid, else None.
    """
    file_data.seek(0)
    header = file_data.read(2048)
    file_data.seek(0)

    mime_type = magic.from_buffer(header, mime=True)
    real_format = SUPPORTED_MIME_TYPES.get(mime_type)

    if not real_format:
        return None

    if file_name:
        ext = os.path.splitext(file_name)[1].lower()
        claimed_format = EXT_TO_FORMAT.get(ext)
        if claimed_format and claimed_format != real_format:
            return None # The claimed format extension does not match the actual magic bytes

    return real_format
