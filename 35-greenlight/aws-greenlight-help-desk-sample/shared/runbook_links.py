"""The help desk's runbook PDFs, linked into a target's folder for AWS Greenlight to read."""

import os
import shutil
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "runbooks"


def link(folder):
    """Hard links, so Claude Code's file search finds them; copies across file systems."""
    folder = Path(folder)
    folder.mkdir(exist_ok=True)
    for source in sorted(SOURCE.glob("*.pdf")):
        target = folder / source.name
        target.unlink(missing_ok=True)
        try:
            os.link(source, target)
        except OSError:
            shutil.copy2(source, target)
