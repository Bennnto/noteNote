from pathlib import Path
from PySide6.QtCore import QStandardPaths
import uuid
from datetime import datetime

def now():
    return datetime.now().isoformat(timespec="seconds")

def data_file() -> Path:
    folder = Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "notes.json"


def _title_from(text):
    lines = text.splitlines()
    for line in lines:
        line = line.strip()
        if line:
            return line
    return "Untitled"

class Note:
    def __init__(self, title, content, id=None, created=None, updated=None, pinned=False, html=None) :
        self.id = id or uuid.uuid4().hex
        self.title = title
        self.content = content
        self.created = created or now()
        self.updated = updated or self.created
        self.pinned = pinned
        self.html = html

    def __repr__(self):
        return f"Note Title: {self.title}"

    def to_dict(self)->dict:
        return {"id": self.id, "title":self.title, "content":self.content, "created":self.created, "updated":self.updated, "pinned": self.pinned, "html": self.html}

    @classmethod
    def from_dict(cls, d):
        return cls(d["title"], d["content"], d.get("id"), d.get("created"), d.get("updated"), d.get("pinned", False), d.get("html", None))
