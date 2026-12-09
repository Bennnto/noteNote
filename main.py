import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QTextEdit, QWidget,
    QListWidget, QHBoxLayout, QVBoxLayout, QSplitter, QLineEdit,
    QPushButton, QMessageBox, QListWidgetItem)
from PySide6.QtCore import QTimer, Qt
from PySide6 import QtGui
from note import Note, data_file, now
from storage import load_note, save_note, CorruptNotesFile



class NoteApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.file = data_file()
        self.current_id = None
        self.setWindowTitle("Note")
        self.resize(800, 600)
        self.autosave_timer = QTimer(self)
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
        self.pin_button = QPushButton("Pin")
        self.pin_button.clicked.connect(self.toggle_pin)
        self.new_button.setShortcut(QtGui.QKeySequence.New)
        self.saved_button.setShortcut(QtGui.QKeySequence.Save)
        self.pin_button.setShortcut("Ctrl+Shift+P")
        self.delete_button.setShortcut("Ctrl+Backspace")
        self.search_box = QLineEdit(placeholderText="Search...")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.textChanged.connect(self.filter_note)
        find_shortcut = QtGui.QShortcut(QtGui.QKeySequence.Find, self)
        find_shortcut.activated.connect(self.search_box.setFocus)
        self.edit_title =QLineEdit(placeholderText="Title")
        self.edit_title.textEdited.connect(self._on_title_edited)
        self.edit_title.textEdited.connect(self._schedule_autosave)
        self.edit_content = QTextEdit(placeholderText="Content")
        self.edit_content.textChanged.connect(self._schedule_autosave)
        top_row = QWidget()
        top_layout = QHBoxLayout(top_row)
        top_layout.addWidget(self.pin_button)
        top_layout.addWidget(self.edit_title)
        top_layout.addWidget(self.saved_button)
        top_layout.addWidget(self.new_button)
        top_layout.addWidget(self.delete_button)
        left_column = QWidget()
        left_layout = QVBoxLayout(left_column)
        splitter = QSplitter()
        self.sidebar = QListWidget()
        for note in self.notes:
            item = QListWidgetItem(note.title)
            item.setData(Qt.UserRole, note.id)
            self.sidebar.addItem(item)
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
        self._set_editor_enabled(False)   # must come after the widgets are create


    def on_note_selected(self, row):
        self._commit_editor()
        if row == -1:
            self.current_id = None
            self.edit_title.clear()
            self.edit_content.clear()
            self.pin_button.setText("Pin")
            self._set_editor_enabled(False)
            return
        note_id = self.sidebar.item(row).data(Qt.UserRole)
        note = self._note_by_id(note_id)

        self.current_id = note.id
        self.edit_title.setText(note.title)
        self.edit_content.setPlainText(note.content)
        self._update_pin_button(note)
        self._set_editor_enabled(True)

    def filter_note(self, text):
        query = text.strip().casefold()
        self._commit_editor()
        for row in range(self.sidebar.count()):
            item =self.sidebar.item(row)
            note = self._note_by_id(item.data(Qt.UserRole))
            matches = query == "" or query in note.title.casefold() or query in note.content.casefold()
            item.setHidden(not matches)
        item = self._item_by_id(self.current_id)
        if item is not None and item.isHidden():
            self.sidebar.setCurrentRow(-1)

    def closeEvent(self, event):
        self.saved_note()
        event.accept()

    def saved_note(self):
        self.autosave_timer.stop()
        self._commit_editor()
        save_note(self.file, self.notes)
        self._refresh_sidebar()

    def new_note(self):
        self.search_box.clear()
        note = Note("Untitled", "")
        self.notes.append(note)
        self._refresh_sidebar()
        self.sidebar.setCurrentItem(self._item_by_id(note.id))
        self.edit_title.setFocus()
        self.edit_title.selectAll()

    def delete_note(self):
        note = self._note_by_id(self.current_id)
        if note is None :
            return
        if QMessageBox.question(self, "Delete note", f"Delete '{note.title}' ?") != QMessageBox.Yes:
            return
        self.notes.remove(note)
        self.current_id = None
        save_note(self.file, self.notes)
        self._refresh_sidebar()
        self.on_note_selected(-1)

    def _commit_editor(self):
        note = self._note_by_id(self.current_id)
        if note is None:
            return
        new_title = self.edit_title.text().strip() or "Untitled"
        new_content = self.edit_content.toPlainText()
        if new_title != note.title or new_content != note.content:
            note.title = new_title
            note.content = new_content
            note.updated = now()
        item = self._item_by_id(note.id)
        if item is not None :
            item.setText(note.title)

    def _set_editor_enabled(self, enabled: bool):
        self.edit_title.setEnabled(enabled)
        self.edit_content.setEnabled(enabled)

    def _schedule_autosave(self):
        self.autosave_timer.start()

    def _note_by_id(self, id):
        for note in self.notes:
            if id == note.id:
                return note
        return None

    def _item_by_id(self, id):
        for i in range(self.sidebar.count()):
            item = self.sidebar.item(i)
            if item.data(Qt.UserRole) == id:
                return item

    def _on_title_edited(self, text):
        item = self._item_by_id(self.current_id)
        if item is not None:
            item.setText(text.strip() or "Untitled")

    def _refresh_sidebar(self):
        self._commit_editor()
        self.notes.sort(key=lambda n: (n.pinned, n.updated), reverse=True)
        self.sidebar.blockSignals(True)
        self.sidebar.clear()
        for note in self.notes:
            item = QListWidgetItem(note.title)
            item.setData(Qt.UserRole, note.id)
            self.sidebar.addItem(item)
        item = self._item_by_id(self.current_id)
        if item is not None:
            self.sidebar.setCurrentItem(item)
        self.sidebar.blockSignals(False)
        self.filter_note(self.search_box.text())

    def toggle_pin(self):
        note = self._note_by_id(self.current_id)
        if note is None:
            return
        note.pinned = not note.pinned
        self._update_pin_button(note)
        self.saved_note()
        self._refresh_sidebar()

    def _update_pin_button(self, note):
        self.pin_button.setText("Unpin" if note.pinned else "Pin")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Notep")
    window = NoteApp()
    window.show()
    sys.exit(app.exec())
