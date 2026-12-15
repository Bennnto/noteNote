import os
import main
from note import Note
from storage import save_note, load_note
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QSettings
from PySide6.QtGui import QStyleHints, QTextCursor

os.environ["QT_QPA_PLATFORM"] = "offscreen"

def make_window(tmp_path, monkeypatch):
    path = tmp_path / "notes.json"
    save_note(path, [
        Note(title="First Note", content="Go to school"),
        Note(title="Second Note", content="Go to kitchen")
    ])
    monkeypatch.setattr(main, "data_file", lambda: tmp_path / "notes.json")
    app = QApplication.instance() or QApplication([])
    return main.NoteApp(), path

def test_window_pin_save_clean_title(tmp_path, monkeypatch):
    w, path = make_window(tmp_path, monkeypatch)
    w.sidebar.setCurrentRow(0)
    w.toggle_pin()
    assert w.pin_action.text() == "Unpin"

    w.sidebar.setCurrentRow(1)
    w.toggle_pin()
    for _ in range(3):
        w.saved_note()
    assert w.sidebar.item(0).text().startswith("📌")
    assert "📌" not in path.read_text(encoding="utf-8")

def test_select_note_enableds_editor_and_status(tmp_path, monkeypatch):
    w, path = make_window(tmp_path, monkeypatch)
    w.sidebar.setCurrentRow(0)
    assert w.edit_content.isEnabled()
    assert "3 words" in w.status_bar.currentMessage()

def test_theme_switch(tmp_path, monkeypatch):
    monkeypatch.setattr(QSettings, "setValue", lambda self, key, value: None)
    requested =[]
    monkeypatch.setattr(QStyleHints, "setColorScheme", lambda self, scheme: requested.append(scheme))
    w, path = make_window(tmp_path, monkeypatch)
    dark = next(a for a in w._theme_group.actions() if a.data() == "dark")
    dark.trigger()
    assert requested[-1] == Qt.ColorScheme.Dark
    assert dark.isChecked()
    monkeypatch.setattr(QSettings, "setValue", lambda self, key, value: None)

def test_highlight_pick(tmp_path, monkeypatch):
    w, path = make_window(tmp_path, monkeypatch)
    w.sidebar.setCurrentRow(0)
    w.edit_content.setPlainText("milk eggs bread")
    cursor = w.edit_content.textCursor()
    cursor.select(QTextCursor.SelectionType.Document)
    w.edit_content.setTextCursor(cursor)
    w.highlight_box.activated.emit(1)
    assert w.edit_content.currentCharFormat().background().color().name() == "#c5e1a5"

def test_highlight_clear(tmp_path, monkeypatch):
    w, path = make_window(tmp_path, monkeypatch)
    w.sidebar.setCurrentRow(0)
    w.edit_content.setPlainText("milk eggs bread")
    cursor = w.edit_content.textCursor()
    cursor.select(QTextCursor.SelectionType.Document)
    w.edit_content.setTextCursor(cursor)
    w.highlight_box.activated.emit(0)
    w.highlight_box.activated.emit(w.highlight_box.findText("Clear"))
    assert w.edit_content.currentCharFormat().background().style() == Qt.BrushStyle.NoBrush

def test_heading_format(tmp_path, monkeypatch):
    w, path = make_window(tmp_path, monkeypatch)
    w.sidebar.setCurrentRow(0)
    w.edit_content.setPlainText("Hello Welcome")
    cursor = w.edit_content.textCursor()
    cursor.select(QTextCursor.SelectionType.Document)
    w.edit_content.setTextCursor(cursor)
    w.heading_box.setValue(1)
    assert cursor.blockFormat().headingLevel() == 1
    assert cursor.charFormat().fontPointSize() == 24

def test_toggle_sidebar(tmp_path, monkeypatch):
    w, path = make_window(tmp_path, monkeypatch)
    w.show()
    w.sidebar_action.trigger()
    assert w.left_column.isVisible()
    w.sidebar_action.trigger()
    assert not w.left_column.isVisible()
