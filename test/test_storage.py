import json
import pytest
from storage import load_note, save_note, CorruptNoteFile
from note import Note, now, _title_from
from pathlib import Path


def test_round_trip(tmp_path):
    notes = []
    note1 = Note(title="First Note", content="This is first Note", pinned=True)
    note2 = Note(title="Second Note", content="This is Second Note", pinned=False)
    notes.append(note1)
    notes.append(note2)
    path = tmp_path / "notes.json"
    save_note(path, notes)
    loaded = load_note(path)
    assert len(loaded) == 2
    assert [n.to_dict() for n in loaded] == [n.to_dict() for n in notes]


def test_old_file_without_new_fields(tmp_path):
    path = tmp_path / "notes.json"
    path.write_text(json.dumps([{"title": "A", "content": "a"}]))
    loaded = load_note(path)
    note = loaded[0]
    assert note.title == "A"
    assert note.content == "a"
    assert note.id
    assert len(note.id) == 32
    assert note.pinned is False
    assert note.created is not None
    assert note.updated == note.created
    first_id = note.id
    save_note(path, loaded)
    assert load_note(path)[0].id == first_id

def test_missing_file(tmp_path):
    loaded = load_note(tmp_path / "does_not_exist.json")
    assert loaded == []

def test_empty_file(tmp_path):
    path = tmp_path / "empty.json"
    path.write_text("")
    loaded = load_note(path)
    assert loaded == []


def test_damaged_file(tmp_path):
    old_path = tmp_path / "nota.json"
    old_path.write_text("{oops")
    with pytest.raises(CorruptNoteFile):
        load_note(old_path)
    new_path = Path(tmp_path / "nota.json.broken")
    assert new_path.exists() == True
    assert old_path.exists() == False
    assert new_path.read_text() == "{oops"

def test_pinned_title_has_no_pin_emoji(tmp_path):
    notes = []
    note1 = Note(title="Emoji", content="Smile Face", pinned=True)
    notes.append(note1)
    path = tmp_path / "notes.json"
    save_note(path, notes)
    loaded = load_note(path)
    note = loaded[0]
    assert note.title == "Emoji"
    assert note.pinned == True

def test_title_from():
    assert _title_from("") == "Untitled"
    assert _title_from("   Hello   ") == "Hello"
    assert _title_from("\n \n \n") == "Untitled"
    assert _title_from("\n\nShipping\n Date") == "Shipping"
