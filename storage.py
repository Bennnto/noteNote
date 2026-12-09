from note import Note
import json
from pathlib import Path
import os


class CorruptNotesFile(Exception):
    pass

def load_note(path) -> list[Note]:
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return []
    try:
        with path.open(encoding="utf-8") as f:
            return [Note.from_dict(n) for n in json.load(f)]
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        backup = path.with_suffix(".json.broken")
        os.replace(path, backup)           # keep the damaged file instead of overwriting it
        raise CorruptNotesFile(str(backup)) from e


def save_note(path, notes) -> None:
    path = Path(path)
    tmp = path.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump([n.to_dict() for n in notes], f, indent=4, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())          # make sure the data is actually on disk
    os.replace(tmp, path)
