"""Optional local OCR of textless PDF pages; never invokes a cloud service."""
from __future__ import annotations

import io
import math
import shutil
import subprocess

LANGUAGES = 'fas+eng'
MAX_OCR_PAGES = 10
MAX_RENDER_PIXELS = 12_000_000
TIMEOUT = 45


def executable():
    path = shutil.which('tesseract')
    if not path:
        raise RuntimeError('Tesseract در PATH پیدا نشد؛ OCR انجام نشد.')
    return path


def _run(args, data=None):
    return subprocess.run(args, input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=TIMEOUT,
                          creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
                          check=False)


def check_languages(command):
    result = _run([command, '--list-langs'])
    found = set(result.stdout.decode('utf-8', errors='replace').splitlines())
    if result.returncode or not set(LANGUAGES.split('+')).issubset(found):
        raise RuntimeError('بسته‌های زبان fas و eng برای Tesseract نصب نشده‌اند.')


def page_text(path, index, command):
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(str(path))
    try:
        page = doc[index]
        try:
            width, height = page.get_size()
            if width <= 0 or height <= 0:
                raise ValueError('Invalid page size')
            scale = min(200 / 72, math.sqrt(MAX_RENDER_PIXELS / (width * height)))
            # Ceiling and PDF renderer rounding can change dimensions by one pixel.
            if math.ceil(width*scale) * math.ceil(height*scale) > MAX_RENDER_PIXELS:
                scale *= 0.99
            bitmap = page.render(scale=scale)
            try:
                image = bitmap.to_pil()
                try:
                    if image.width * image.height > MAX_RENDER_PIXELS:
                        raise ValueError('OCR rendering exceeds pixel limit')
                    buffer = io.BytesIO()
                    image.save(buffer, format='PNG')
                    png = buffer.getvalue()
                finally:
                    image.close()
            finally:
                bitmap.close()
        finally:
            page.close()
    finally:
        doc.close()
    result = _run([command, 'stdin', 'stdout', '-l', LANGUAGES, '--psm', '3'], png)
    if result.returncode:
        raise RuntimeError('Tesseract نتوانست متن صفحه را استخراج کند.')
    return result.stdout.decode('utf-8', errors='replace').strip()
