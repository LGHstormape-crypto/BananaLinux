"""Publish a new EasyRPG game cache only after carrying local saves forward."""
from pathlib import Path
import shutil
import sys

stage, current = map(Path, sys.argv[1:])
backup = current.with_name(current.name + ".previous")
if backup.exists() and not current.exists():
    backup.rename(current)
if current.exists():
    for save in current.iterdir():
        if save.suffix.lower() == ".lsd" and save.is_file():
            target = stage / save.name
            if target.is_symlink():
                raise ValueError(target)
            shutil.copyfile(save, target)
    if backup.exists():
        shutil.rmtree(backup)
    current.rename(backup)
try:
    stage.rename(current)
except OSError:
    if backup.exists():
        backup.rename(current)
    raise
if backup.exists():
    shutil.rmtree(backup)
