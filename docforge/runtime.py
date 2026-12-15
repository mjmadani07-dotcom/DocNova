"""Runtime paths for source and frozen Windows builds."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def frozen():
    return bool(getattr(sys,'frozen',False))


def root():
    return Path(getattr(sys,'_MEIPASS')) if frozen() else Path(__file__).resolve().parent.parent


def worker_prefix():
    if not frozen():
        return [sys.executable,str(root()/'engine'/'converter.py')]
    worker=Path(sys.executable).parent/'DocForge-Worker.exe'
    if not worker.is_file():
        raise ValueError('موتور تبدیل در بسته نصب پیدا نشد؛ نصب را بررسی کنید.')
    return [str(worker),'--converter']


def pandoc_path():
    if frozen():
        bundled=root()/'tools'/'pandoc.exe'
        return str(bundled) if bundled.is_file() else None
    return shutil.which('pandoc')


def configure():
    if not frozen():
        return
    pandoc=pandoc_path()
    if pandoc is None:
        raise RuntimeError('Pandoc بسته نصب پیدا نشد؛ نرم‌افزار را مجدداً نصب کنید.')
    # The standalone converter still uses shutil.which("pandoc").
    # Prefer the private bundled directory and disable implicit CWD lookup.
    os.environ['NoDefaultCurrentDirectoryInExePath']='1'
    os.environ['PATH']=str(Path(pandoc).parent)+os.pathsep+os.environ.get('PATH','')
