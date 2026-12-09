import uuid
from pathlib import Path
from PySide6.QtCore import QStandardPaths


def data_file() -> Path:
    folder = Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "notes.json"

class Note:
    def __init__(self, title, content, id=None):
        self.title = title
        self.content = content
        self.id = id or uuid.uuid4().hex   # new notes get a fresh unique ID

    def __repr__(self):
        return f"Note({self.id[:8]}, {self.title!r})"

    def to_dict(self) -> dict:
        return {"id": self.id, "title": self.title, "content": self.content}

    @classmethod
    def from_dict(cls, d):
        # Old files have no "id": d.get returns None, so __init__ creates one.
        return cls(d["title"], d["content"], d.get("id"))
