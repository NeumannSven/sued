from pathlib import Path
from tempfile import NamedTemporaryFile


def replace_checked(path: Path, original: bytes, updated: bytes):
    """Replace a file only after writing the complete new content beside it."""
    path = path.resolve()
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        temp.write_bytes(updated)
        temp.chmod(path.stat().st_mode & 0o777)
        if path.read_bytes() != original:
            raise ValueError(f"{path.name} wurde extern geändert. Bitte erneut öffnen.")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
