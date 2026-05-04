import io
import fitz  # PyMuPDF
from PIL import Image

# Ensure Pillow's protection against Image Decompression Bombs is active
# 89478485 is the default limit in Pillow (around 89.5 MP)
Image.MAX_IMAGE_PIXELS = 89478485

def convert_file(file_data: io.BytesIO, source_format: str, target_format: str) -> io.BytesIO:
    """
    Converts a file from source_format to target_format entirely in memory.
    """
    source_format = source_format.upper()
    target_format = target_format.upper()

    if source_format == 'JPG': source_format = 'JPEG'
    if target_format == 'JPG': target_format = 'JPEG'

    file_data.seek(0)
    output_data = io.BytesIO()

    # PDF -> Image
    if source_format == 'PDF':
        doc = fitz.open(stream=file_data.read(), filetype="pdf")
        if len(doc) == 0:
            raise ValueError("Empty PDF")
        page = doc.load_page(0)  # Convert the first page
        pix = page.get_pixmap()
        img_data = pix.tobytes("png")
        doc.close()

        if target_format == 'PNG':
            output_data.write(img_data)
            output_data.seek(0)
            return output_data

        img = Image.open(io.BytesIO(img_data))
        if target_format == 'JPEG' or target_format == 'ICO':
            img = img.convert('RGB')
        img.save(output_data, format=target_format)
        output_data.seek(0)
        return output_data

    # Image -> PDF
    elif target_format == 'PDF':
        img = Image.open(file_data)
        if img.mode in ('RGBA', 'P', 'LA'):
            img = img.convert('RGB')
        img.save(output_data, format='PDF')
        output_data.seek(0)
        return output_data

    # Image -> Image
    else:
        img = Image.open(file_data)
        if target_format == 'JPEG' and img.mode in ('RGBA', 'P', 'LA'):
            img = img.convert('RGB')
        elif target_format == 'ICO' and img.mode in ('RGBA', 'P', 'LA'):
            # ICO supports RGBA, but converting to RGBA to be safe
            img = img.convert('RGBA')

        img.save(output_data, format=target_format)
        output_data.seek(0)
        return output_data
