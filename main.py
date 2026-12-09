import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QTextEdit, QWidget,
    QListWidget, QHBoxLayout, QVBoxLayout, QSplitter, QLineEdit,
    QPushButton, QMessageBox)
from PySide6 import QtGui
from PySide6.QtCore import QTimer
from note import Note, data_file, now
from storage import load_note, save_note, CorruptNotesFile



class NoteApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.file = data_file()
        self.current_row = -1
        self.setWindowTitle("Note")
        self.resize(800, 600)
        self.autosave_timer = QTimer()
        self.autosave_timer.setSingleShot(True)
        self.autosave_timer.setInterval(1000)
        self.autosave_timer.timeout.connect(self.saved_note)
        try:
            self.notes = load_note(self.file)
        except CorruptNotesFile as e:
            self.notes = []
            QMessageBox.warning(self, "Note file damaged",
                                f"Couldn't read your notes.\nThe damaged file was moved to:\n{e}")
        self.notes.sort(key=lambda n : n.updated, reverse=True)
        self.new_button = QPushButton("New")
        self.new_button.clicked.connect(self.new_note)
        self.saved_button = QPushButton("Save")
        self.saved_button.clicked.connect(self.saved_note)
        self.delete_button = QPushButton("Delete")
        self.delete_button.clicked.connect(self.delete_note)
        self.new_button.setShortcut(QtGui.QKeySequence.New)
        self.saved_button.setShortcut(QtGui.QKeySequence.Save)
        self.delete_button.setShortcut("Ctrl+Backspace")
        self.search_box = QLineEdit(placeholderText="Search...")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.textChanged.connect(self.filter_note)
        find_shortcut = QtGui.QShortcut(QtGui.QKeySequence.Find, self)
        find_shortcut.activated.connect(self.search_box.setFocus)
        self.edit_title =QLineEdit(placeholderText="Title")
        self.edit_title.textEdited.connect(lambda text:self.current_row >= 0 and self.sidebar.item(self.current_row).setText(text or "Untitled"))
        self.edit_title.textEdited.connect(self._schedule_autosave)
        self.edit_content = QTextEdit(placeholderText="Content")
        self.edit_content.textChanged.connect(self._schedule_autosave)
        top_row = QWidget()
        top_layout = QHBoxLayout(top_row)
        top_layout.addWidget(self.edit_title)
        top_layout.addWidget(self.saved_button)
        top_layout.addWidget(self.new_button)
        top_layout.addWidget(self.delete_button)
        left_column = QWidget()
        left_layout = QVBoxLayout(left_column)
        splitter = QSplitter()
        self.sidebar = QListWidget()
        for note in self.notes:
            self.sidebar.addItem(note.title)
        left_layout.addWidget(self.search_box)
        left_layout.addWidget(self.sidebar)
        left_layout.setContentsMargins(0, 0, 0, 0)
        splitter.addWidget(left_column)
        splitter.addWidget(self.edit_content)
        container = QWidget()
        v_Layout = QVBoxLayout(container)
        v_Layout.addWidget(top_row)
        v_Layout.addWidget(splitter, 5)
        self.setCentralWidget(container)
        self.sidebar.currentRowChanged.connect(self.on_note_selected)
        self._set_editor_enabled(False)   # must come after the widgets are created




    def on_note_selected(self, row):
        self._commit_editor()
        self.current_row = row
        if row == -1:
            self.edit_title.clear()
            self.edit_content.clear()
            self._set_editor_enabled(False)
            return
        note = self.notes[row]
        self.edit_title.setText(note.title)
        self.edit_content.setPlainText(note.content)
        self._set_editor_enabled(True)

    def filter_note(self, text):
        query = text.strip().casefold()
        self._commit_editor()
        for row, note in enumerate(self.notes):
            matches = query == "" or query in note.title.casefold() or note.content.casefold()
            self.sidebar.item(row).setHidden(not matches)
        if self.current_row >= 0 and self.sidebar.item(self.current_row).isHidden():
            self.sidebar.setCurrentRow(-1)

    def closeEvent(self, event):
        self.saved_note()
        event.accept()

    def saved_note(self):
        self._commit_editor()
        save_note(self.file, self.notes)

    def new_note(self):
        self.search_box.clear()
        self._commit_editor()
        self.current_row = -1
        new_note = Note("Untitled", "")
        self.notes.insert(0, new_note)
        self.sidebar.insertItem(0, new_note.title)
        self.notes.append(new_note)
        self.sidebar.setCurrentRow(0)
        self.edit_title.setFocus()
        self.edit_title.selectAll()

    def delete_note(self):
        row = self.current_row
        if row < 0:
            return
        if QMessageBox.question(self, "Delete note", f"Delete '{self.notes[row].title}?") != QMessageBox.Yes:
            return
        self.current_row = -1
        del self.notes[row]
        self.sidebar.takeItem(row)
        save_note(self.file, self.notes)

    def _commit_editor(self):
        row = self.current_row
        if not (0 <= row < len(self.notes)):
            return
        note = self.notes[row]
        new_title = self.edit_title.text().strip() or "Untitled"
        new_content = self.edit_content.toPlainText()
        if new_title != note.title or new_content != note.content:
            note.title = new_title
            note.content = new_content
            note.updated = now()
        self.sidebar.item(row).setText(note.title)

    def _set_editor_enabled(self, enabled: bool):
        self.edit_title.setEnabled(enabled)
        self.edit_content.setEnabled(enabled)

    def _schedule_autosave(self):
        self.autosave_timer.start()



if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Notep")
    window = NoteApp()
    window.show()
    sys.exit(app.exec())
