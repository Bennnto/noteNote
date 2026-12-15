import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QStatusBar, QTextEdit, QWidget,
    QListWidget, QHBoxLayout, QVBoxLayout, QSplitter, QLineEdit,
    QMessageBox, QListWidgetItem, QToolBar, QFontComboBox, QSpinBox, QComboBox)
from PySide6.QtCore import QTimer, Qt, QSettings, QSize
from PySide6 import QtGui
from note import Note, data_file, now, _title_from
from storage import load_note, save_note, CorruptNoteFile
from datetime import datetime

THEMES = {
    "system": Qt.ColorScheme.Unknown,
    "light": Qt.ColorScheme.Light,
    "dark": Qt.ColorScheme.Dark,
}

HEADING_SIZE =  {
    0 : 13,
    1 : 24,
    2 : 20,
    3 : 16,
}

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
        except CorruptNoteFile as e:
            self.notes = []
            QMessageBox.warning(self, "Note file damaged",
                                f"Couldn't read your notes.\nThe damaged file was moved to:\n{e}")

        self.status_bar = self.statusBar()


        self.search_box = QLineEdit(placeholderText="Search...")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.textChanged.connect(self.filter_note)
        self.edit_content = QTextEdit(placeholderText="Content")
        self.edit_content.textChanged.connect(self._schedule_autosave)
        self.edit_content.textChanged.connect(self._update_status)
        self.edit_content.Shape.NoFrame

        self.left_column = QWidget()
        left_layout = QVBoxLayout(self.left_column)
        self.splitter = QSplitter()
        self.sidebar = QListWidget()
        self.sidebar.Shape.NoFrame
        left_layout.addWidget(self.search_box)
        left_layout.addWidget(self.sidebar)
        self._refresh_sidebar()
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)
        self.splitter.addWidget(self.left_column)
        self.splitter.addWidget(self.edit_content)
        self.splitter.setHandleWidth(1)
        container = QWidget()
        v_Layout = QVBoxLayout(container)
        v_Layout.addWidget(self.splitter, 5)
        v_Layout.setSpacing(0)
        self.setCentralWidget(container)
        self.sidebar.currentRowChanged.connect(self.on_note_selected)
        self._build_menu()
        self._build_toolbar()
        settings = QSettings()
        theme = settings.value("theme", "system")
        if theme not in THEMES:
            theme = "system"
        self._apply_theme(theme)
        geometry = settings.value("geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)

        splitter_state = settings.value("splitter")
        if splitter_state is not None:
            self.splitter.restoreState(splitter_state)
        self._set_editor_enabled(False)

    def _build_menu(self):
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu("&File")
        view_menu = menu_bar.addMenu("&View")
        self._theme_group = QtGui.QActionGroup(self)

        for key, label in [("system", "System"), ("light", "Light"), ("dark", "Dark")]:
            action = QtGui.QAction(label, self)
            action.setCheckable(True)
            action.setData(key)
            self._theme_group.addAction(action)
            view_menu.addAction(action)

        self._theme_group.triggered.connect(self._on_theme_chosen)
        self.new_action = QtGui.QAction(QtGui.QIcon.fromTheme(QtGui.QIcon.ThemeIcon.DocumentNew),"New Note", self)
        self.new_action.setShortcut(QtGui.QKeySequence.New)
        self.new_action.triggered.connect(self.new_note)
        file_menu.addAction(self.new_action)

        self.save_action = QtGui.QAction(QtGui.QIcon.fromTheme(QtGui.QIcon.ThemeIcon.DocumentSave),"Save", self)
        self.save_action.setShortcut(QtGui.QKeySequence.Save)
        self.save_action.triggered.connect(self.saved_note)
        file_menu.addAction(self.save_action)
        file_menu.addSeparator()

        self.quit_action = QtGui.QAction("Quit", self)
        self.quit_action.setShortcut(QtGui.QKeySequence.Quit)
        self.quit_action.triggered.connect(self.close)
        file_menu.addAction(self.quit_action)

        self.pin_action = QtGui.QAction("Pin", self)
        self.pin_action.setShortcut("Ctrl+Shift+P")
        self.pin_action.triggered.connect(self.toggle_pin)
        file_menu.addAction(self.pin_action)

        self.delete_action = QtGui.QAction(QtGui.QIcon.fromTheme(QtGui.QIcon.ThemeIcon.EditDelete),"Delete", self)
        self.delete_action.setShortcut("Ctrl+Backspace")
        self.delete_action.triggered.connect(self.delete_note)
        file_menu.addAction(self.delete_action)

        self.find_action = QtGui.QAction(QtGui.QIcon.fromTheme(QtGui.QIcon.ThemeIcon.EditFind),"Find", self)
        self.find_action.setShortcut(QtGui.QKeySequence.Find)
        self.find_action.triggered.connect(self.search_box.setFocus)
        file_menu.addAction(self.find_action)

        self.sidebar_action = QtGui.QAction("Show/Hide Sidebar", self)
        self.sidebar_action.setShortcut("Ctrl+Alt+S")
        self.sidebar_action.setCheckable(True)
        self.sidebar_action.toggled.connect(self.left_column.setVisible)
        view_menu.addAction(self.sidebar_action)

        help_menu = menu_bar.addMenu("&Help")
        self.about = QtGui.QAction("About", self)
        self.about.triggered.connect(self.show_about)
        help_menu.addAction(self.about)


    def _build_toolbar(self):
        toolbar = QToolBar("Format")
        self.addToolBar(toolbar)

        self.heading_box = QSpinBox()
        self.heading_box.setRange(0, 3)
        self.heading_box.setValue(0)
        self.heading_box.setPrefix("H ")
        self.heading_box.setKeyboardTracking(False)
        self.heading_box.valueChanged.connect(self._heading)
        toolbar.addWidget(self.heading_box)
        toolbar.addSeparator()

        toolbar.addAction(self.pin_action)
        self.bold_action = QtGui.QAction(QtGui.QIcon.fromTheme(QtGui.QIcon.ThemeIcon.FormatTextBold), "Bold", self)
        self.bold_action.setShortcut(QtGui.QKeySequence.Bold)
        self.bold_action.setCheckable(True)
        self.bold_action.toggled.connect(self._set_bold)
        toolbar.addAction(self.bold_action)

        self.italic_action =QtGui.QAction(QtGui.QIcon.fromTheme(QtGui.QIcon.ThemeIcon.FormatTextItalic),"Italic", self)
        self.italic_action.setShortcut(QtGui.QKeySequence.Italic)
        self.italic_action.setCheckable(True)
        self.italic_action.toggled.connect(self.edit_content.setFontItalic)
        toolbar.addAction(self.italic_action)

        self.underline_action = QtGui.QAction(QtGui.QIcon.fromTheme(QtGui.QIcon.ThemeIcon.FormatTextUnderline),"Underline", self)
        self.underline_action.setShortcut(QtGui.QKeySequence.Underline)
        self.underline_action.setCheckable(True)
        self.underline_action.toggled.connect(self.edit_content.setFontUnderline)
        toolbar.addAction(self.underline_action)

        self.bullet_list_action = QtGui.QAction("•", self)
        self.bullet_list_action.setShortcut("Ctrl+Shift+L")
        self.bullet_list_action.triggered.connect(lambda: self._toggle_list(QtGui.QTextListFormat.Style.ListDisc))
        toolbar.addAction(self.bullet_list_action)

        self.number_list_action = QtGui.QAction("1.", self)
        self.number_list_action.setShortcut("Ctrl+Shift+N")
        self.number_list_action.triggered.connect(lambda: self._toggle_list(QtGui.QTextListFormat.Style.ListDecimal))
        toolbar.addAction(self.number_list_action)


        toolbar.addSeparator()
        self.font_box = QFontComboBox()
        self.font_box.currentFontChanged.connect(self._set_font_family)
        index = self.font_box.findText("GB18030 Bitmap")
        if index != -1:
            self.font_box.removeItem(index)
        toolbar.addWidget(self.font_box)

        self.highlight_box = QComboBox()
        self.highlight_box.addItem("Yellow", "#FFF59D")
        self.highlight_box.addItem("Green", "#C5E1A5")
        self.highlight_box.addItem("Pink", "#F8BBD0")
        self.highlight_box.addItem("Blue", "#B3E5FC")
        self.highlight_box.addItem("Clear", None)
        self.highlight_box.setCurrentIndex(0)
        self.highlight_box.activated.connect(self._on_highlight_picked)
        toolbar.addWidget(self.highlight_box)
        toolbar.addSeparator()

        self.size_box = QSpinBox()
        self.size_box.setRange(8, 72)
        size = int(self.edit_content.fontPointSize()) or 13
        self.size_box.setValue(size)
        self.size_box.setSuffix(" pt")
        self.size_box.setKeyboardTracking(False)
        self.size_box.valueChanged.connect(self.edit_content.setFontPointSize)
        toolbar.addWidget(self.size_box)
        self.edit_content.currentCharFormatChanged.connect(self._sync_toolbar)

        toolbar.addSeparator()
        toolbar.addAction(self.new_action)
        toolbar.addAction(self.delete_action)
        toolbar.addAction(self.save_action)
        toolbar.setIconSize(QSize(16, 16))

    def _toggle_list(self, style):
        cursor = self.edit_content.textCursor()
        current = cursor.currentList()
        if current is not None :
            block = cursor.block()
            current.remove(block)
            fmt = cursor.blockFormat()
            fmt.setIndent(0)
            cursor.setBlockFormat(fmt)
        else :
            cursor.createList(style)

    def _toggle_sidebar(self, checked):
        self.left_column.setVisible(checked)



    def _heading(self, level):
        cursor = self.edit_content.textCursor()
        fmt = cursor.blockFormat()
        fmt.setHeadingLevel(level)
        cursor.setBlockFormat(fmt)

        cursor.select(QtGui.QTextCursor.SelectionType.BlockUnderCursor)
        chr_fmt = QtGui.QTextCharFormat()
        chr_fmt.setFontPointSize(HEADING_SIZE[level])
        chr_fmt.setFontWeight(QtGui.QFont.Weight.Bold if level > 0 else QtGui.QFont.Weight.Normal)
        cursor.mergeCharFormat(chr_fmt)

    def _on_highlight_picked(self, index):
        color = self.highlight_box.itemData(index)
        self._highlight(color)

    def _color_icon(self, color):
        pixmap = QtGui.QPixmap(16, 16)
        pixmap.fill(QtGui.QColor(color))
        return QtGui.QIcon(pixmap)

    def _on_theme_chosen(self, action):
        key = action.data()
        self._apply_theme(key)
        QSettings().setValue("theme", key)

    def _apply_theme(self, key):
        QApplication.styleHints().setColorScheme(THEMES[key])
        for action in self._theme_group.actions():
            action.setChecked(action.data() == key)

    def _sync_toolbar(self, fmt):
        for widget in (self.bold_action, self.italic_action, self.underline_action, self.font_box, self.size_box, self.heading_box):
            widget.blockSignals(True)

        self.bold_action.setChecked(fmt.fontWeight() == QtGui.QFont.Bold)
        self.italic_action.setChecked(fmt.fontItalic())
        self.underline_action.setChecked(fmt.fontUnderline())
        self.font_box.setCurrentFont(fmt.font())
        self.size_box.setValue(int(fmt.fontPointSize()) or 13)
        level = self.edit_content.textCursor().blockFormat().headingLevel()
        self.heading_box.setValue(level)
        for widget in (self.bold_action, self.italic_action, self.underline_action, self.font_box, self.size_box, self.heading_box):
            widget.blockSignals(False)

    def _set_font_family(self, font):
        self.edit_content.setFontFamily(font.family())
        self.edit_content.setFocus()

    def _highlight(self, color):
        if color is None:
            self._clear_highlight()
            return
        self.edit_content.setTextBackgroundColor(QtGui.QColor(color))
        self.edit_content.setTextColor(QtGui.QColor("black"))

    def _clear_highlight(self):
        sel = self.edit_content.textCursor()
        start = sel.selectionStart()
        end = sel.selectionEnd()

        for i in range(start, end):
            one = QtGui.QTextCursor(self.edit_content.document())
            one.setPosition(i)
            one.setPosition(i + 1, QtGui.QTextCursor.MoveMode.KeepAnchor)
            fmt = one.charFormat()
            fmt.clearBackground()
            fmt.clearForeground()
            one.setCharFormat(fmt)

    def _set_bold(self, checked):
        self.edit_content.setFontWeight(QtGui.QFont.Bold if checked else QtGui.QFont.Normal)

    def show_about(self):
        QMessageBox.about(self, "About Notep", "Notep is a note-taking app.")

    def on_note_selected(self, row):
        self._commit_editor()
        if row == -1:
            self.current_id = None
            self.edit_title.clear()
            self.edit_content.clear()
            self._update_pin_button(None)
            self._set_editor_enabled(False)
            self._update_status()
            return
        note_id = self.sidebar.item(row).data(Qt.UserRole)
        note = self._note_by_id(note_id)
        self._update_status()
        self.current_id = note.id
        if note.html:
            self.edit_content.setHtml(note.html)
        else :
            self.edit_content.setPlainText(note.content)
        self._update_pin_button(note)
        self._set_editor_enabled(True)

    def filter_note(self, text):
        query = text.strip().casefold()
        self._commit_editor()
        for row in range(self.sidebar.count()):
            item =self.sidebar.item(row)
            note = self._note_by_id(item.data(Qt.UserRole))
            matches = (note.id == self.current_id or query == "" or query in note.title.casefold() or query in note.content.casefold())
            item.setHidden(not matches)
        item = self._item_by_id(self.current_id)
        if item is not None and item.isHidden():
            self.sidebar.setCurrentRow(-1)

    def closeEvent(self, event):
        self.saved_note()
        settings = QSettings()
        settings.setValue("geometry", self.saveGeometry())
        settings.setValue("splitter", self.splitter.saveState())

        event.accept()

    def saved_note(self):
        self.autosave_timer.stop()
        self._commit_editor()
        self._update_status()
        save_note(self.file, self.notes)
        self._refresh_sidebar()

    def new_note(self):
        self.search_box.clear()
        note = Note("Untitled", "")
        self.notes.append(note)
        self._refresh_sidebar()
        self.sidebar.setCurrentItem(self._item_by_id(note.id))

    def delete_note(self):
        note = self._note_by_id(self.current_id)
        if note is None :
            return
        if QMessageBox.question(self, "Delete note", f"Delete '{note.title}'?") != QMessageBox.Yes:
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
        new_title = _title_from(self.edit_content.toPlainText())
        doc = self.edit_content.document()
        if new_title != note.title or doc.isModified():
            note.title = new_title
            note.content =self.edit_content.toPlainText()
            note.html = self.edit_content.toHtml()
            note.updated = now()
            doc.setModified(False)
        item = self._item_by_id(note.id)
        if item is not None :
            item.setText(self._display_title(note))

    def _set_editor_enabled(self, enabled: bool):
        self.pin_action.setEnabled(enabled)
        self.delete_action.setEnabled(enabled)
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
        note = self._note_by_id(self.current_id)
        item = self._item_by_id(self.current_id)
        if note is not None and item is not None:
            item.setText(f"📌 {text.strip() or "Untitled"}" if note.pinned else text.strip() or "Untitled")

    def _refresh_sidebar(self):
        self._commit_editor()
        self.notes.sort(key=lambda n: (n.pinned, n.updated), reverse=True)
        self.sidebar.blockSignals(True)
        self.sidebar.clear()
        for note in self.notes:
            item = QListWidgetItem(self._display_title(note))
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

    def _update_pin_button(self, note):
        text = "Unpin" if note and  note.pinned else "Pin"
        self.pin_action.setText(text)


    def _display_title(self, note):
        return f"📌 {note.title}" if note.pinned else note.title

    def _update_status(self):
        note = self._note_by_id(self.current_id)
        if note is None :
            self.status_bar.clearMessage()
            return
        words = len(self.edit_content.toPlainText().split())
        date = datetime.fromisoformat(note.updated).strftime("%d %b %H:%M")
        self.status_bar.showMessage(f"Count : {words} words \t Edited {date}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Notep")
    app.setOrganizationName("Notep")
    window = NoteApp()
    window.setUnifiedTitleAndToolBarOnMac(True)
    window.show()
    sys.exit(app.exec())
