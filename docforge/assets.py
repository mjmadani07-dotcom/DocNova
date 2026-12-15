"""Content-addressed local raster assets; no network requests."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import os
import re
import tempfile

MAX_IMAGE_BYTES = 12 * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000
MAX_TOTAL_BYTES = 80 * 1024 * 1024
MAX_IMAGES = 200
FOLDER = 'docforge-assets'
REFERENCE = re.compile(r'docforge-assets/([0-9a-f]{64}\.(?:png|jpg))')


@dataclass(frozen=True)
class Asset:
    filename: str
    data: bytes
    location: str
    description: str = ''

    @property
    def reference(self):
        return FOLDER + '/' + self.filename

    def markdown(self):
        # The description is source data, not Markdown syntax.
        label = re.sub(r'[\[\]\\\r\n<>]', ' ', self.description or 'تصویر منبع')
        return f'![{label}]({self.reference})'


def raster_asset(data, location, description=''):
    """Accept original PNG/JPEG bytes only; do not silently transcode."""
    from PIL import Image
    if not data or len(data) > MAX_IMAGE_BYTES:
        raise ValueError('Image exceeds byte limit or is empty.')
    with Image.open(BytesIO(data)) as im:
        ext = {'PNG': 'png', 'JPEG': 'jpg'}.get(im.format)
        if not ext:
            raise ValueError('Only original PNG and JPEG images are supported.')
        if im.width * im.height > MAX_IMAGE_PIXELS:
            raise ValueError('Image exceeds pixel limit.')
        im.verify()
    return Asset(sha256(data).hexdigest()+'.'+ext, bytes(data), location, description)


def inventory(sources):
    """Deduplicate data while preserving separate source occurrences."""
    items = {}
    total = 0
    for index, source in enumerate(sources, 1):
        for asset in source.assets:
            if asset.filename not in items:
                total += len(asset.data)
                if len(items) >= MAX_IMAGES or total > MAX_TOTAL_BYTES:
                    raise ValueError('مجموع تصاویر از حد مجاز بیشتر است.')
                items[asset.filename] = asset
    return items


def missing_references(text, sources):
    known = set(inventory(sources))
    from markdown_it import MarkdownIt
    used = set()
    for token in MarkdownIt('commonmark').enable('table').parse(text):
        for child in token.children or ():
            if child.type == 'image':
                match = REFERENCE.fullmatch(child.attrGet('src') or '')
                if match:
                    used.add(match.group(1))
    return sorted(known - used), sorted(used - known)


def _write_new(path, data):
    # Never overwrite another file or follow a symlink for a managed asset.
    if path.is_symlink():
        raise ValueError('Symbolic links are not allowed for managed assets.')
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f'Existing asset content differs: {path.name}')
        return
    fd, name = tempfile.mkstemp(prefix='.asset-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
        # Atomic publication without overwriting an existing destination.
        try:
            os.link(name, path)
        except FileExistsError:
            if path.is_symlink() or path.read_bytes() != data:
                raise ValueError(f'Existing asset content differs: {path.name}')
    finally:
        os.unlink(name)


def save_assets(md_path, sources):
    """Keep originals beside the saved Markdown, plus a provenance manifest."""
    from .core import atomic_write
    md_path = Path(md_path)
    items = inventory(sources)
    if not items:
        return None
    folder = md_path.parent / FOLDER
    if folder.is_symlink():
        raise ValueError('Managed asset folder cannot be a symbolic link.')
    folder.mkdir(exist_ok=True)
    for asset in items.values():
        _write_new(folder / asset.filename, asset.data)
    occurrences = [
        {'source_id': f'S{i:03d}', 'source': s.path.name,
         'location': a.location, 'description': a.description,
         'reference': a.reference}
        for i, s in enumerate(sources, 1) for a in s.assets
    ]
    manifest = md_path.with_suffix('.assets.json')
    atomic_write(manifest, json.dumps({'version': 1, 'occurrences': occurrences},
                                      ensure_ascii=False, indent=2))
    return manifest
