"""Tests use a workspace-local temp directory (not OS temp, not mkdtemp).

The DSH Windows sandbox denies writing to OS temp and directories created by
Python's mkdtemp get a restrictive ACL here, so we make plain directories with
os.mkdir instead.
"""
import os
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TMP_ROOT = ROOT / "tests" / "_tmp"


def make_tempdir() -> str:
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    path = TMP_ROOT / f"t-{uuid.uuid4().hex[:12]}"
    os.mkdir(path)
    return str(path)


def cleanup_tempdir(path: str) -> None:
    shutil.rmtree(path, ignore_errors=True)
