"""Extract native Office Math (OMML) through local Pandoc, without guessing."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

MAX_EQUATIONS = 250
TIMEOUT = 90
MARKER = re.compile(r'^DOCFORGEFORMULA([0-9]{6})$')


def _math_nodes(value):
    if isinstance(value, dict):
        if value.get('t') == 'Math':
            yield value.get('c')
        else:
            for child in value.values():
                yield from _math_nodes(child)
    elif isinstance(value, list):
        for child in value:
            yield from _math_nodes(child)


def _parse_output(document, count):
    """Associate exactly one Pandoc Math node with each synthetic marker."""
    groups = {}
    current = None
    for block in document.get('blocks', []):
        nodes = block.get('c', [])
        marker = None
        if block.get('t') in ('Para', 'Plain') and isinstance(nodes, list):
            if len(nodes) == 1 and isinstance(nodes[0], dict) and nodes[0].get('t') == 'Str':
                marker = MARKER.fullmatch(nodes[0].get('c', ''))
        if marker:
            current = int(marker.group(1))
            if current in groups:
                raise ValueError('Duplicate formula marker')
            groups[current] = []
        elif current is not None:
            groups[current].extend(_math_nodes(block))
    output = {}
    for i in range(1, count+1):
        found = groups.get(i, [])
        if len(found) != 1:
            continue
        pair = found[0]
        if not isinstance(pair, list) or len(pair) != 2 or not isinstance(pair[1], str):
            continue
        latex = pair[1].strip()
        # Avoid malformed Markdown math delimiters and multi-line inline output.
        if latex and '$' not in latex and not any(ord(ch) < 32 and ch not in '\n\t\r' for ch in latex):
            latex = ' '.join(latex.splitlines()).strip()
            if latex:
                output[i] = latex
    return output


def convert_equations(nodes):
    """Return {1-based occurrence: LaTeX}, plus warnings. Never use source prose."""
    from docx import Document
    if not nodes:
        return {}, []
    selected = nodes[:MAX_EQUATIONS]
    warnings = []
    if len(nodes) > MAX_EQUATIONS:
        warnings.append(f'سقف استخراج فرمول ({MAX_EQUATIONS})؛ فرمول‌های بعدی علامت‌گذاری می‌شوند.')
    from . import runtime
    command = runtime.pandoc_path()
    if not command:
        return {}, warnings+['Pandoc پیدا نشد؛ فرمول‌های OMML استخراج نشدند.']
    doc = Document()
    for i, node in enumerate(selected, 1):
        doc.add_paragraph(f'DOCFORGEFORMULA{i:06d}')
        p = doc.add_paragraph()
        p._p.append(deepcopy(node))
    try:
        with tempfile.TemporaryDirectory(prefix='docforge-omml-') as tmp:
            path = Path(tmp)/'equations.docx'
            doc.save(path)
            result = subprocess.run([command, '--from=docx', '--to=json', str(path)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=TIMEOUT,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), check=False)
        if result.returncode:
            return {}, warnings+['Pandoc نتوانست فرمول‌های OMML را تبدیل کند.']
        if result.stderr.strip():
            # Conservatively reject the batch if Pandoc reports any warning.
            return {}, warnings+['Pandoc برای تبدیل فرمول هشدار داد؛ نتیجه این دسته قابل اتکا نیست و فرمول‌ها علامت‌گذاری شدند.']
        values = _parse_output(json.loads(result.stdout.decode('utf-8')), len(selected))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        return {}, warnings+[f'استخراج OMML ناموفق ({type(exc).__name__}).']
    return values, warnings


def paragraph_text(paragraph, equations, values, warnings, location, table=False, seen=None):
    """Preserve text/math order for ordinary paragraphs and table cells."""
    from docx.oxml.ns import qn
    if not any(node.tag == qn('m:oMath') for node in paragraph._p.iter()):
        return paragraph.text
    parts = []

    def visit(node, display=False):
        tag = node.tag
        if tag == qn('m:oMathPara'):
            for child in node:
                if child.tag == qn('m:oMath'):
                    visit(child, True)
            return
        if tag == qn('m:oMath'):
            index = equations.get(node)
            if seen is not None and index is not None:
                seen.add(index)
            latex = values.get(index)
            if not latex or (table and '|' in latex):
                label = f'OMML-{index:06d}' if index else 'OMML-UNKNOWN'
                warnings.append(f'{location}: {label} قابل تبدیل مطمئن نیست؛ به فایل Word اصلی رجوع کنید.')
                parts.append(f'[فرمول {label}؛ نیازمند بازبینی]')
            elif display and not table:
                parts.append('\n\n$$\n'+latex+'\n$$\n\n')
            else:
                if display and table:
                    warnings.append(f'{location}: فرمول نمایشی داخل جدول به فرمول درون‌خطی تبدیل شد.')
                parts.append('$'+latex+'$')
            return
        if tag == qn('w:t'):
            parts.append(node.text or '')
        elif tag == qn('w:tab'):
            parts.append('\t')
        elif tag in (qn('w:br'), qn('w:cr')):
            parts.append('\n')
        elif tag in (qn('w:p'), qn('w:r'), qn('w:hyperlink')):
            for child in node:
                visit(child, display)
        # Unsupported wrappers are not silently interpreted as ordinary content.

    visit(paragraph._p)
    return ''.join(parts)
