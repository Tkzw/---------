"""コード進行ウィジェット"""

import json
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit,
    QComboBox, QLabel, QGroupBox, QScrollArea, QMessageBox,
    QFrame, QSizePolicy
)
from PyQt6.QtCore import pyqtSignal, Qt


PROGRESSIONS_FILE = os.path.join(os.path.dirname(__file__), "data", "progressions.json")


def load_progressions(filepath: str = PROGRESSIONS_FILE) -> list[dict]:
    """保存されたコード進行リストを読み込む"""
    if not os.path.exists(filepath):
        return []
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data.get('progressions', [])


def save_progressions(progressions: list[dict], filepath: str = PROGRESSIONS_FILE):
    """コード進行リストを保存"""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump({'progressions': progressions}, f, ensure_ascii=False, indent=2)


class ChordProgressionWidget(QWidget):
    """コード進行の設定・表示ウィジェット"""

    progression_changed = pyqtSignal(list)  # コード進行が変更されたとき
    current_chord_changed = pyqtSignal(dict)  # 現在のコードが変更されたとき

    def __init__(self, all_chords: list[dict], parent=None):
        super().__init__(parent)
        self._all_chords = all_chords
        self._chord_name_map = {c['name']: c for c in all_chords}
        self._progressions = load_progressions()
        self._current_steps: list[str] = []  # コード名のリスト
        self._current_index = 0
        self._step_combos: list[QComboBox] = []

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        # --- 保存済みコード進行の選択 ---
        load_group = QGroupBox("保存済みコード進行")
        load_layout = QVBoxLayout(load_group)

        self._saved_combo = QComboBox()
        self._saved_combo.addItem("(新規)", "")
        for prog in self._progressions:
            self._saved_combo.addItem(prog['title'], prog['title'])
        self._saved_combo.currentIndexChanged.connect(self._on_load_selection)
        load_layout.addWidget(self._saved_combo)

        layout.addWidget(load_group)

        # --- タイトル入力 ---
        title_layout = QHBoxLayout()
        title_layout.addWidget(QLabel("タイトル:"))
        self._title_edit = QLineEdit()
        self._title_edit.setPlaceholderText("コード進行のタイトル")
        title_layout.addWidget(self._title_edit)
        layout.addLayout(title_layout)

        # --- コード進行入力エリア ---
        self._steps_group = QGroupBox("コード進行")
        self._steps_layout = QVBoxLayout(self._steps_group)

        # スクロールエリア
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self._steps_group)
        scroll.setMinimumHeight(120)
        scroll.setMaximumHeight(300)
        layout.addWidget(scroll)

        # --- 追加・削除ボタン ---
        btn_layout = QHBoxLayout()
        self._add_btn = QPushButton("＋ コード追加")
        self._add_btn.clicked.connect(self._add_step)
        btn_layout.addWidget(self._add_btn)

        self._remove_btn = QPushButton("－ 最後を削除")
        self._remove_btn.clicked.connect(self._remove_last_step)
        btn_layout.addWidget(self._remove_btn)
        layout.addLayout(btn_layout)

        # --- 保存ボタン ---
        self._save_btn = QPushButton("保存")
        self._save_btn.clicked.connect(self._save_progression)
        layout.addWidget(self._save_btn)

        # --- 進行状態表示 ---
        self._progress_label = QLabel("")
        self._progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._progress_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #336;")
        layout.addWidget(self._progress_label)

        # 初期状態: 4ステップ
        for _ in range(4):
            self._add_step()

    def _create_chord_combo(self) -> QComboBox:
        """コード選択コンボボックスを作成"""
        combo = QComboBox()
        combo.addItem("(なし)", "")
        for chord in self._all_chords:
            combo.addItem(chord['name'], chord['name'])
        combo.currentIndexChanged.connect(self._on_steps_changed)
        return combo

    def _add_step(self):
        """コード進行にステップを追加"""
        combo = self._create_chord_combo()
        step_layout = QHBoxLayout()
        step_label = QLabel(f"{len(self._step_combos) + 1}:")
        step_layout.addWidget(step_label)
        step_layout.addWidget(combo)
        self._steps_layout.addLayout(step_layout)
        self._step_combos.append(combo)
        self._on_steps_changed()

    def _remove_last_step(self):
        """最後のステップを削除"""
        if len(self._step_combos) <= 1:
            return
        combo = self._step_combos.pop()
        # レイアウトから削除
        item = self._steps_layout.takeAt(self._steps_layout.count() - 1)
        if item and item.layout():
            while item.layout().count():
                child = item.layout().takeAt(0)
                if child.widget():
                    child.widget().deleteLater()
        self._on_steps_changed()

    def _on_steps_changed(self):
        """ステップのコード選択が変更されたとき"""
        steps = []
        for combo in self._step_combos:
            name = combo.currentData()
            if name:
                steps.append(name)
        self._current_steps = steps
        self._current_index = 0
        self.progression_changed.emit(steps)
        self._update_progress_label()
        self._emit_current_chord()

    def _on_load_selection(self, index: int):
        """保存済みコード進行を読み込む"""
        if index <= 0:
            return
        title = self._saved_combo.currentData()
        for prog in self._progressions:
            if prog['title'] == title:
                self._title_edit.setText(prog['title'])
                # 既存のコンボをクリアして再作成
                while self._step_combos:
                    self._remove_last_step_silent()
                for chord_name in prog['chords']:
                    combo = self._create_chord_combo()
                    # コンボの値を設定
                    idx = combo.findData(chord_name)
                    if idx >= 0:
                        combo.setCurrentIndex(idx)
                    step_layout = QHBoxLayout()
                    step_label = QLabel(f"{len(self._step_combos) + 1}:")
                    step_layout.addWidget(step_label)
                    step_layout.addWidget(combo)
                    self._steps_layout.addLayout(step_layout)
                    self._step_combos.append(combo)
                self._on_steps_changed()
                break

    def _remove_last_step_silent(self):
        """シグナルを発さずに最後のステップを削除"""
        if not self._step_combos:
            return
        combo = self._step_combos.pop()
        combo.blockSignals(True)
        item = self._steps_layout.takeAt(self._steps_layout.count() - 1)
        if item and item.layout():
            while item.layout().count():
                child = item.layout().takeAt(0)
                if child.widget():
                    child.widget().deleteLater()

    def _save_progression(self):
        """コード進行を保存"""
        title = self._title_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "警告", "タイトルを入力してください。")
            return
        if not self._current_steps:
            QMessageBox.warning(self, "警告", "コードを1つ以上設定してください。")
            return

        # 同名チェック
        for i, prog in enumerate(self._progressions):
            if prog['title'] == title:
                reply = QMessageBox.question(
                    self, "確認",
                    f"「{title}」は既に存在します。上書きしますか？",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply == QMessageBox.StandardButton.Yes:
                    self._progressions[i] = {
                        'title': title,
                        'chords': self._current_steps.copy()
                    }
                    save_progressions(self._progressions)
                    QMessageBox.information(self, "保存", "上書き保存しました。")
                return

        # 新規保存
        self._progressions.append({
            'title': title,
            'chords': self._current_steps.copy()
        })
        save_progressions(self._progressions)
        self._saved_combo.addItem(title, title)
        QMessageBox.information(self, "保存", "保存しました。")

    def advance_to_next(self) -> bool:
        """次のコードに進む。最後なら先頭に戻る。戻り値: 進んだかどうか"""
        if not self._current_steps:
            return False
        self._current_index = (self._current_index + 1) % len(self._current_steps)
        self._update_progress_label()
        self._emit_current_chord()
        return True

    def reset_index(self):
        """進行を先頭に戻す"""
        self._current_index = 0
        self._update_progress_label()
        self._emit_current_chord()

    def _emit_current_chord(self):
        """現在のコードをシグナルで通知"""
        if self._current_steps:
            name = self._current_steps[self._current_index]
            chord = self._chord_name_map.get(name)
            if chord:
                self.current_chord_changed.emit(chord)

    def _update_progress_label(self):
        """進行状態ラベルを更新"""
        if not self._current_steps:
            self._progress_label.setText("")
            return
        parts = []
        for i, name in enumerate(self._current_steps):
            if i == self._current_index:
                parts.append(f"[{name}]")
            else:
                parts.append(name)
        self._progress_label.setText(" → ".join(parts))

    def get_current_chord(self) -> dict | None:
        """現在のコードを返す"""
        if self._current_steps:
            name = self._current_steps[self._current_index]
            return self._chord_name_map.get(name)
        return None

    def get_steps(self) -> list[str]:
        return self._current_steps.copy()
