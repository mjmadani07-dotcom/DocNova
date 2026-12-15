"""Local source extraction. No network access or AI calls."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile
import json
import re
from . import assets, omml

MAX_FILE_BYTES = 40 * 1024 * 1024
MAX_UNPACKED_BYTES = 160 * 1024 * 1024
MAX_CHARS = 1_000_000
MAX_FILES = 20
MAX_CELLS = 100_000
MAX_PAGES = 500
SUPPORTED = {'.md', '.markdown', '.txt', '.docx', '.pdf', '.xlsx'}


@dataclass(frozen=True)
class Source:
    path: Path
    text: str
    warnings: tuple[str, ...] = ()
    assets: tuple[assets.Asset, ...] = ()


def _check_size(path):
    if not path.is_file():
        raise ValueError(f'فایل منبع پیدا نشد: {path.name}')
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f'حجم فایل از حد مجاز بیشتر است: {path.name}')
    if path.suffix.lower() in {'.docx', '.xlsx'}:
        with ZipFile(path) as z:
            if sum(x.file_size for x in z.infolist()) > MAX_UNPACKED_BYTES:
                raise ValueError(f'حجم بازشده فایل بیش از حد مجاز است: {path.name}')


def _cell(value):
    return str(value if value is not None else '').replace('\\', '\\\\').replace('|', '\\|').replace('\r\n', '\n').replace('\r', '\n').replace('\n', '<br>')


def _table(rows, header=False):
    if not rows:
        return ''
    width = max(len(r) for r in rows)
    if not width:
        return ''
    def line(row):
        return '| ' + ' | '.join(_cell(v) for v in row + [None] * (width-len(row))) + ' |'
    head = rows[0] if header else [f'ستون {i+1}' for i in range(width)]
    body = rows[1:] if header else rows
    return '\n'.join([line(head), line(['---']*width)] + [line(r) for r in body])


def _docx(path):
    from docx import Document
    from docx.text.paragraph import Paragraph
    from docx.table import Table
    from docx.oxml.ns import qn
    doc = Document(path)
    blocks, warnings, images = [], [], []
    stored = {}
    total_bytes = 0
    math_nodes = list(doc.element.body.iter(qn('m:oMath')))
    math_ids = {node: i for i, node in enumerate(math_nodes, 1)}
    math_values, math_warnings = omml.convert_equations(math_nodes)
    warnings.extend(math_warnings)
    math_seen = set()

    def collect(el, location):
        nonlocal total_bytes
        refs = []
        for blip in el.iter(qn('a:blip')):
            rid = blip.get(qn('r:embed'))
            if not rid:
                warnings.append(f'{location}: تصویر پیوندی استخراج نشد؛ هیچ درخواست شبکه‌ای ارسال نشد.')
                continue
            try:
                part = doc.part.related_parts[rid]
                data = part.blob
                drawing = next((a for a in blip.iterancestors() if a.tag == qn('w:drawing')), None)
                props = list(drawing.iter(qn('wp:docPr'))) if drawing is not None else []
                description = props[0].get('descr', '') if props else ''
                asset = assets.raster_asset(data, location, description)
                if len(images) >= assets.MAX_IMAGES:
                    raise ValueError('تعداد رخداد تصاویر بیش از حد مجاز است.')
                if asset.filename not in stored:
                    if total_bytes + len(data) > assets.MAX_TOTAL_BYTES:
                        raise ValueError('حجم تصاویر بیش از حد مجاز است.')
                    stored[asset.filename] = asset.data
                    total_bytes += len(data)
                asset = assets.Asset(asset.filename, stored[asset.filename], location, description)
                images.append(asset)
                refs.append(asset.markdown())
            except Exception as exc:
                warnings.append(f'{location}: تصویر استخراج نشد ({type(exc).__name__}).')
        return refs

    for i, el in enumerate(doc.element.body, 1):
        if el.tag == qn('w:p'):
            p = Paragraph(el, doc)
            value = omml.paragraph_text(p, math_ids, math_values, warnings, f'پاراگراف بدنه {i}', seen=math_seen)
            if value.strip():
                style = p.style.name if p.style else ''
                m = re.fullmatch(r'Heading ([1-9])', style)
                blocks.append(('#'*min(int(m.group(1)), 6)+' ' if m else '')+value)
            blocks.extend(collect(el, f'پاراگراف بدنه {i}'))
        elif el.tag == qn('w:tbl'):
            t = Table(el, doc)
            rows = [
                ['\n'.join(omml.paragraph_text(p, math_ids, math_values, warnings,
                   f'جدول بدنه {i}، ردیف {ri}، ستون {ci}', table=True, seen=math_seen)
                   for p in c.paragraphs)
                 for ci, c in enumerate(r.cells, 1)]
                for ri, r in enumerate(t.rows, 1)
            ]
            # Do not assume row 1 is a header unless explicitly marked.
            header = bool(t.rows and t.rows[0]._tr.xpath('./w:trPr/w:tblHeader'))
            blocks.append(_table(rows, header))
            refs = collect(el, f'جدول بدنه {i}')
            if refs:
                warnings.append(f'جدول بدنه {i}: تصاویر بعد از جدول قرار گرفتند؛ جایگاه داخل سلول بازسازی نشده است.')
                blocks.extend(refs)
    warnings.append('استخراج Word محدود به متن بدنه و جداول سطح اول است؛ قالب‌بندی دقیق، شماره‌گذاری خودکار، متن جعبه‌ها، سربرگ/پابرگ، پیوندها و ساختار سلول‌های ادغام‌شده ممکن است کامل نباشد.')
    if doc.element.xpath('.//w:drawing | .//w:pict'):
        warnings.append('تصاویر PNG/JPEG بدنه حفظ می‌شوند؛ شکل‌های بومی، تصاویر برداری، برش تصویر، محل دقیق در پاراگراف و تصاویر سربرگ/پابرگ بازسازی نمی‌شوند.')
    if math_nodes:
        warnings.append(f'فرمول OMML بدنه: {len(math_nodes)} رخداد؛ {len(math_values)} نتیجه LaTeX از Pandoc. تطبیق معنایی و موقعیت فرمول با اصل ضروری است؛ فرمول در ساختارهای خارج از بدنه مستقیم و جدول سطح اول ممکن است درج نشود.')
        # Explicitly mark every equation outside the supported traversal.
        for index in sorted(set(math_ids.values()) - math_seen):
            marker = f'OMML-{index:06d}'
            warnings.append(f'{marker}: موقعیت ساختاری خارج از دامنه استخراج؛ به Word اصلی رجوع کنید.')
            blocks.append(f'[فرمول {marker}؛ موقعیت نیازمند بازبینی]')
    return '\n\n'.join(b for b in blocks if b), warnings, images


class RasterCollector:
    """Bound retained image data; report extraction omissions."""
    def __init__(self, warnings):
        self.warnings = warnings
        self.images = []
        self.stored = {}
        self.total_bytes = 0

    def add(self, data, location):
        try:
            if len(self.images) >= assets.MAX_IMAGES:
                raise ValueError('Image occurrence limit')
            asset = assets.raster_asset(data, location)
            if asset.filename not in self.stored:
                if self.total_bytes + len(data) > assets.MAX_TOTAL_BYTES:
                    raise ValueError('Image byte budget')
                self.stored[asset.filename] = asset.data
                self.total_bytes += len(data)
            asset = assets.Asset(asset.filename, self.stored[asset.filename], location)
            self.images.append(asset)
            return asset.markdown()
        except Exception as exc:
            self.warnings.append(f'{location}: تصویر استخراج نشد ({type(exc).__name__}).')
            return ''


def _pdf(path, enable_ocr=False):
    from pypdf import PdfReader
    reader = PdfReader(path)
    if reader.is_encrypted:
        raise ValueError('PDF رمزگذاری‌شده پشتیبانی نمی‌شود.')
    if len(reader.pages) > MAX_PAGES:
        raise ValueError('تعداد صفحات PDF بیش از حد مجاز است.')
    blocks, warnings = [], ['ترتیب خواندن، جدول‌ها و نمودارهای PDF بازسازی نمی‌شوند. تصاویر رستری قابل استخراج به انتهای صفحه مربوط افزوده می‌شوند؛ ممکن است داده تصویری بازکدگذاری شده باشد.']
    collector = RasterCollector(warnings)
    from . import ocr
    command, attempts = None, 0
    if enable_ocr:
        try:
            command = ocr.executable()
            ocr.check_languages(command)
        except Exception as exc:
            command = None
            warnings.append(f'OCR غیرفعال ماند: {exc}')
    for i, page in enumerate(reader.pages, 1):
        value = page.extract_text() or ''
        if not value.strip():
            warnings.append(f'صفحه {i}: متن مستقیم استخراج نشد؛ احتمالاً نیاز به OCR یا بازبینی دارد.')
            if command and attempts < ocr.MAX_OCR_PAGES:
                attempts += 1
                try:
                    recognized = ocr.page_text(path, i-1, command)
                    if recognized:
                        value = '[متن حاصل از OCR؛ نیازمند تطبیق با اصل]\n\n'+recognized
                        warnings.append(f'صفحه {i}: OCR انجام شد؛ صحت متن نیازمند بازبینی است.')
                    else:
                        warnings.append(f'صفحه {i}: OCR متن قابل استفاده برنگرداند.')
                except Exception as exc:
                    warnings.append(f'صفحه {i}: OCR ناموفق ({type(exc).__name__}).')
            elif command:
                warnings.append(f'صفحه {i}: سقف صفحات OCR برای این فایل تکمیل شده است.')
        blocks.append(f'## صفحه {i}\n\n'+value)
        try:
            page_images = page.images
            for j, key in enumerate(page_images.keys(), 1):
                if len(collector.images) >= assets.MAX_IMAGES:
                    warnings.append(f'صفحه {i}: سقف تصاویر؛ تصاویر بعدی استخراج نشدند.')
                    break
                location = f'صفحه {i}، تصویر {j}'
                try:
                    ref = collector.add(page_images[key].data, location)
                    if ref:
                        blocks.append(ref)
                except Exception as exc:
                    warnings.append(f'{location}: خواندن تصویر PDF ناموفق ({type(exc).__name__}).')
        except Exception as exc:
            warnings.append(f'صفحه {i}: فهرست تصاویر قابل خواندن نیست ({type(exc).__name__}).')
        if sum(map(len, blocks)) > MAX_CHARS:
            raise ValueError('متن PDF بیش از حد مجاز است.')
    return '\n\n'.join(blocks), warnings, collector.images


def _xlsx(path):
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=False, keep_links=False)
    blocks, warnings, count = [], [], 0
    try:
        for sheet in wb.worksheets:
            rows = []
            for row in sheet.iter_rows(values_only=True):
                count += len(row)
                if count > MAX_CELLS:
                    raise ValueError('تعداد سلول‌های Excel بیش از حد مجاز است.')
                rows.append(list(row))
            blocks.append(f'## برگه: {sheet.title}\n\n'+_table(rows))
            if sheet.sheet_state != 'visible':
                warnings.append(f'برگه پنهان «{sheet.title}» نیز استخراج شده است؛ پیش از ارسال AI بررسی کنید.')
    finally:
        wb.close()
    warnings.append('فرمول‌ها به صورت متن اصلی استخراج می‌شوند؛ محاسبه نمی‌شوند. قالب عدد، نمودار و چیدمان Excel بازسازی نمی‌شوند. ردیف اول داده است مگر آنکه کاربر آن را عنوان تعیین کند.')
    collector = RasterCollector(warnings)
    # Read only package media; no external relationships, no archive extraction.
    with ZipFile(path) as z:
        refs = []
        for item in z.infolist():
            if item.is_dir() or not item.filename.startswith('xl/media/'):
                continue
            if len(collector.images) >= assets.MAX_IMAGES:
                warnings.append('سقف تصاویر Excel؛ تصاویر بعدی استخراج نشدند.')
                break
            location = 'رسانه بسته Excel: '+Path(item.filename).name
            if item.file_size > assets.MAX_IMAGE_BYTES:
                warnings.append(f'{location}: حجم بیش از حد مجاز است.')
                continue
            ref = collector.add(z.read(item), location)
            if ref:
                refs.append(ref)
        if refs:
            blocks.append('## تصاویر بسته Excel (بدون انتساب به برگه یا سلول)\n\n'+'\n\n'.join(refs))
            warnings.append('تصاویر Excel از بسته فایل استخراج شدند؛ انتساب به برگه و محل سلول یا شکل هنوز بازسازی نمی‌شود.')
    return '\n\n'.join(blocks), warnings, collector.images


TEXT_SUFFIXES={'.md','.markdown','.txt'}
TEXT_ENCODINGS=('utf-8-sig','utf-16','utf-16-le','utf-16-be','cp1256')


class TextEncodingError(ValueError):
    """Text cannot be decoded confidently without the user's choice."""


def read_text_source(path,encoding=None):
    """Strict Unicode/BOM recognition. Legacy encodings require explicit choice."""
    import codecs
    path=Path(path)
    _check_size(path)
    with path.open('rb') as stream:
        raw=stream.read(MAX_FILE_BYTES+1)
    if len(raw)>MAX_FILE_BYTES:
        raise ValueError(f'حجم فایل از حد مجاز بیشتر است: {path.name}')
    selected=encoding
    if selected is None:
        if raw.startswith((codecs.BOM_UTF32_LE,codecs.BOM_UTF32_BE)):
            raise TextEncodingError(f'کدگذاری UTF-32 پشتیبانی نمی‌شود؛ {path.name} را با UTF-8 ذخیره کنید.')
        selected='utf-16' if raw.startswith((codecs.BOM_UTF16_LE,codecs.BOM_UTF16_BE)) else 'utf-8-sig'
    if selected not in TEXT_ENCODINGS:
        raise ValueError('کدگذاری انتخاب‌شده پشتیبانی نمی‌شود.')
    try:
        value=raw.decode(selected,errors='strict')
        if '\x00' in value:
            raise UnicodeError('NUL in text')
    except UnicodeError:
        raise TextEncodingError(f'کدگذاری متن {path.name} مشخص نیست. UTF-8، UTF-16 یا Windows-1256 را بررسی کنید.') from None
    value=value.replace('\r\n','\n').replace('\r','\n')
    if len(value)>MAX_CHARS:
        raise ValueError(f'متن استخراج‌شده از حد مجاز بیشتر است: {path.name}')
    warnings=[] if selected=='utf-8-sig' else [f'متن با کدگذاری {selected} خوانده شد؛ صحت نمایش را بازبینی کنید. منبع تغییر نکرده است.']
    return value,warnings


def read_source(path, enable_ocr=False, *, encoding=None):
    path = Path(path).resolve()
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED:
        raise ValueError(f'نوع فایل پشتیبانی نمی‌شود: {suffix}')
    _check_size(path)
    images = []
    if suffix in {'.md', '.markdown', '.txt'}:
        value, warnings = read_text_source(path,encoding)
    elif suffix == '.docx':
        value, warnings, images = _docx(path)
    elif suffix == '.pdf':
        value, warnings, images = _pdf(path, enable_ocr=enable_ocr)
    else:
        value, warnings, images = _xlsx(path)
    if len(value) > MAX_CHARS:
        raise ValueError(f'متن استخراج‌شده از حد مجاز بیشتر است: {path.name}')
    if not value.strip():
        warnings.append('متن قابل استفاده استخراج نشد.')
    return Source(path, value, tuple(warnings), tuple(images))


def read_sources(paths, enable_ocr=False, *, encodings=None, operation=None):
    paths = list(dict.fromkeys(Path(p).resolve() for p in paths))
    if not paths or len(paths) > MAX_FILES:
        raise ValueError(f'بین ۱ تا {MAX_FILES} فایل انتخاب کنید.')
    result = []
    total = 0
    shared = {}
    image_bytes = 0
    occurrences = 0
    for path in paths:
        if operation is not None: operation.check()
        source = read_source(path, enable_ocr=enable_ocr, encoding=(encodings or {}).get(path))
        if operation is not None: operation.check()
        total += len(source.text)
        if total > MAX_CHARS:
            raise ValueError('مجموع متن منابع بیش از حد مجاز است؛ منابع را تقسیم کنید.')
        normalized = []
        for image in source.assets:
            occurrences += 1
            if occurrences > assets.MAX_IMAGES:
                raise ValueError('تعداد رخداد تصاویر منابع بیش از حد مجاز است.')
            if image.filename not in shared:
                image_bytes += len(image.data)
                if image_bytes > assets.MAX_TOTAL_BYTES:
                    raise ValueError('مجموع حجم تصاویر منابع بیش از حد مجاز است.')
                shared[image.filename] = image.data
            normalized.append(assets.Asset(image.filename, shared[image.filename], image.location, image.description))
        result.append(Source(source.path, source.text, source.warnings, tuple(normalized)))
    assets.inventory(result)
    return result


def combine_sources(sources):
    """Explicit boundaries and filenames, never absolute local paths."""
    if len(sources) == 1 and sources[0].path.suffix.lower() in {'.md', '.markdown', '.txt'}:
        return sources[0].text
    blocks = []
    for i, source in enumerate(sources, 1):
        name = json.dumps(source.path.name, ensure_ascii=False)
        note = '\n'.join('هشدار استخراج: '+w for w in source.warnings)
        blocks.append(f'--- SOURCE S{i:03d} {name} ---\n{note}\n\n{source.text}\n\n--- END SOURCE S{i:03d} ---')
    result = '\n\n'.join(blocks)
    if len(result) > MAX_CHARS:
        raise ValueError('مجموع محتوای منابع بیش از حد مجاز است.')
    return result
