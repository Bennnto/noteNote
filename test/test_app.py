import os
os.environ["QT_QPA_PLATFORM"] = "offscreen"   # run Qt without opening real windows; must come before Qt is loaded

import main
from note import Note
from storage import save_note
from PySide6.QtWidgets import QApplication


def test_window_pin_save_clean_title(tmp_path, monkeypatch):
    # A temporary notes file with two unpinned notes; the real notes are never touched.
    path = tmp_path / "notes.json"
    notes = [
        Note(title="First Note", content="Go to school"),
        Note(title="Second Note", content="Go to kitchen"),
    ]
    save_note(path, notes)
    monkeypatch.setattr(main, "data_file", lambda: path)

    app = QApplication.instance() or QApplication([])
    w = main.NoteApp()

    # Do what a user does: select the first note and click Pin.
    w.sidebar.setCurrentRow(0)
    w.toggle_pin()
    assert w.pin_button.text() == "Unpin"                     # button shows the new state

    # Switch to the other note, then save a few times. The pinned note is now NOT open,
    # so the editor can't hide a 📌 that sneaks into its stored title.
    w.sidebar.setCurrentRow(1)
    for _ in range(3):
        w.saved_note()

    assert w.sidebar.item(0).text().startswith("📌")          # the sidebar shows the pin
    assert "📌" not in path.read_text(encoding="utf-8")        # but it's never saved into a title
