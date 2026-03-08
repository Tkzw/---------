"""コードリストウィジェット"""

import json
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QComboBox, QLabel, QGroupBox
)
from PyQt6.QtCore import pyqtSignal


CHORD_FILE = os.path.join(os.path.dirname(__file__), "data", "chords.json")

# 基音（ルート）のリスト
ROOT_NOTES = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']

# コードタイプのリスト
CHORD_TYPES = [
    '', 'm', '7', 'M7', 'm7', 'dim', 'aug', 'sus4', 'sus2', 'add9', '6'
]


def load_chords(filepath: str = CHORD_FILE) -> list[dict]:
    """JSONからコードデータを読み込む"""
    if not os.path.exists(filepath):
        return []
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data.get('chords', [])


class ChordListWidget(QWidget):
    """コード選択リストウィジェット"""

    chord_selected = pyqtSignal(dict)  # 選択されたコード情報 {"name": ..., "notes": [...]}

    def __init__(self, parent=None):
        super().__init__(parent)
        self._chords = load_chords()
        self._filtered_chords: list[dict] = []

        self._init_ui()
        self._apply_filter()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        # --- フィルター ---
        filter_group = QGroupBox("フィルター")
        filter_layout = QVBoxLayout(filter_group)

        # 基音フィルター
        root_layout = QHBoxLayout()
        root_layout.addWidget(QLabel("基音:"))
        self._root_combo = QComboBox()
        self._root_combo.addItem("すべて", "")
        for root in ROOT_NOTES:
            self._root_combo.addItem(root, root)
        self._root_combo.currentIndexChanged.connect(self._apply_filter)
        root_layout.addWidget(self._root_combo)
        filter_layout.addLayout(root_layout)

        # コードタイプフィルター
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("種類:"))
        self._type_combo = QComboBox()
        self._type_combo.addItem("すべて", "__all__")
        type_labels = {
            '': 'メジャー', 'm': 'マイナー', '7': 'セブンス',
            'M7': 'メジャーセブンス', 'm7': 'マイナーセブンス',
            'dim': 'ディミニッシュ', 'aug': 'オーグメント',
            'sus4': 'サスフォー', 'sus2': 'サスツー',
            'add9': 'アドナインス', '6': 'シックス'
        }
        for ct in CHORD_TYPES:
            label = type_labels.get(ct, ct)
            self._type_combo.addItem(label, ct)
        self._type_combo.currentIndexChanged.connect(self._apply_filter)
        type_layout.addWidget(self._type_combo)
        filter_layout.addLayout(type_layout)

        layout.addWidget(filter_group)

        # --- コードリスト ---
        self._list_widget = QListWidget()
        self._list_widget.currentRowChanged.connect(self._on_selection_changed)
        layout.addWidget(self._list_widget)

    def _apply_filter(self):
        """フィルター条件に基づいてリストを更新"""
        root_filter = self._root_combo.currentData()
        type_filter = self._type_combo.currentData()

        self._filtered_chords = []
        for chord in self._chords:
            name = chord['name']
            root = chord.get('root', '')

            # 基音フィルター
            if root_filter and root != root_filter:
                continue

            # コードタイプフィルター
            if type_filter is not None and type_filter != "__all__":
                # コード名からルートを除いた部分がタイプ
                chord_type = name[len(root):] if root else ""
                if chord_type != type_filter:
                    continue

            self._filtered_chords.append(chord)

        # リスト更新
        self._list_widget.blockSignals(True)
        self._list_widget.clear()
        for chord in self._filtered_chords:
            item = QListWidgetItem(chord['name'])
            item.setData(256, chord)  # Qt.ItemDataRole.UserRole
            self._list_widget.addItem(item)
        self._list_widget.blockSignals(False)

        # 最初の項目を選択
        if self._list_widget.count() > 0:
            self._list_widget.setCurrentRow(0)

    def _on_selection_changed(self, row: int):
        if 0 <= row < len(self._filtered_chords):
            chord = self._filtered_chords[row]
            self.chord_selected.emit(chord)

    def get_current_chord(self) -> dict | None:
        row = self._list_widget.currentRow()
        if 0 <= row < len(self._filtered_chords):
            return self._filtered_chords[row]
        return None

    def get_all_chords(self) -> list[dict]:
        return self._chords.copy()

    def get_chord_by_name(self, name: str) -> dict | None:
        for chord in self._chords:
            if chord['name'] == name:
                return chord
        return None
