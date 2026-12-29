"""Publish complete JSON files on the same filesystem as their destination."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def write_json(path: Path, contents: str, *, create: bool = False) -> None:
    temporary = NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False)
    try:
        with temporary:
            temporary.write(contents)
        if create:
            os.link(temporary.name, path)
        else:
            os.replace(temporary.name, path)
    finally:
        Path(temporary.name).unlink(missing_ok=True)
