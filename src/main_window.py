"""メインウィンドウ"""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QSplitter, QCheckBox, QRadioButton, QButtonGroup,
    QGroupBox, QLabel, QMenuBar, QStatusBar
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction

from midi_handler import MidiHandler
from staff_widget import StaffWidget
from chord_list_widget import ChordListWidget
from chord_progression_widget import ChordProgressionWidget
from settings_dialog import SettingsDialog


class MainWindow(QMainWindow):
    """アプリケーションのメインウィンドウ"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("コード覚えるゲーム")
        self.setMinimumSize(1000, 600)
        self.resize(1200, 700)

        self._midi_handler = MidiHandler(self)
        self._current_port = ""
        self._current_chord: dict | None = None
        self._mode = "single"  # "single" or "progression"

        self._init_ui()
        self._connect_signals()

    def _init_ui(self):
        # --- メニューバー ---
        menubar = self.menuBar()
        settings_menu = menubar.addMenu("設定")
        midi_action = QAction("MIDI設定...", self)
        midi_action.triggered.connect(self._open_settings)
        settings_menu.addAction(midi_action)

        # --- ステータスバー ---
        self._status_bar = self.statusBar()
        self._status_bar.showMessage("MIDIデバイス未接続")

        # --- 中央ウィジェット ---
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        # --- 左側パネル ---
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        # モード選択
        mode_group = QGroupBox("モード")
        mode_layout = QVBoxLayout(mode_group)
        self._mode_group = QButtonGroup(self)

        self._single_radio = QRadioButton("単一コードモード")
        self._single_radio.setChecked(True)
        self._mode_group.addButton(self._single_radio, 0)
        mode_layout.addWidget(self._single_radio)

        self._progression_radio = QRadioButton("コード進行モード")
        self._mode_group.addButton(self._progression_radio, 1)
        mode_layout.addWidget(self._progression_radio)

        left_layout.addWidget(mode_group)

        # コードリスト
        self._chord_list = ChordListWidget()
        left_layout.addWidget(self._chord_list, stretch=1)

        # --- 右側パネル ---
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)

        # オプション
        option_layout = QHBoxLayout()
        self._show_names_cb = QCheckBox("音名を表示する")
        self._show_names_cb.setChecked(True)
        self._show_names_cb.toggled.connect(self._on_show_names_toggled)
        option_layout.addWidget(self._show_names_cb)

        # 現在のコード名表示
        self._chord_name_label = QLabel("")
        self._chord_name_label.setStyleSheet(
            "font-size: 24px; font-weight: bold; color: #333; margin-left: 20px;"
        )
        option_layout.addWidget(self._chord_name_label)

        # MIDI入力で認識したコード名（薄青色）
        self._midi_chord_label = QLabel("")
        self._midi_chord_label.setStyleSheet(
            "font-size: 24px; font-weight: bold; color: #6cb4ff; margin-left: 16px;"
        )
        option_layout.addWidget(self._midi_chord_label)

        option_layout.addStretch()
        right_layout.addLayout(option_layout)

        # 五線譜
        self._staff_widget = StaffWidget()
        right_layout.addWidget(self._staff_widget, stretch=2)

        # コード進行ウィジェット
        all_chords = self._chord_list.get_all_chords()
        self._progression_widget = ChordProgressionWidget(all_chords)
        self._progression_widget.setVisible(False)
        right_layout.addWidget(self._progression_widget, stretch=1)

        # --- スプリッター ---
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        main_layout.addWidget(splitter)

    def _connect_signals(self):
        """シグナルの接続"""
        # コードリスト選択
        self._chord_list.chord_selected.connect(self._on_chord_selected)

        # モード切替
        self._mode_group.idToggled.connect(self._on_mode_changed)

        # コード進行
        self._progression_widget.current_chord_changed.connect(
            self._on_progression_chord_changed
        )

        # MIDI入力
        self._midi_handler.active_notes_changed.connect(self._on_midi_notes_changed)

    def _open_settings(self):
        """設定ダイアログを開く"""
        dialog = SettingsDialog(self._current_port, self)
        if dialog.exec():
            port = dialog.get_selected_port()
            if port:
                if self._midi_handler.connect(port):
                    self._current_port = port
                    self._status_bar.showMessage(f"MIDI接続: {port}")
                else:
                    self._status_bar.showMessage(f"MIDI接続失敗: {port}")
            else:
                self._midi_handler.disconnect()
                self._current_port = ""
                self._status_bar.showMessage("MIDIデバイス未接続")

    def _on_chord_selected(self, chord: dict):
        """コードリストでコードが選択されたとき"""
        if self._mode == "single":
            self._current_chord = chord
            self._update_staff()

    def _on_mode_changed(self, button_id: int, checked: bool):
        """モード切替"""
        if not checked:
            return
        if button_id == 0:
            self._mode = "single"
            self._progression_widget.setVisible(False)
            # 現在のコードリスト選択を反映
            chord = self._chord_list.get_current_chord()
            if chord:
                self._current_chord = chord
                self._update_staff()
        else:
            self._mode = "progression"
            self._progression_widget.setVisible(True)
            self._progression_widget.reset_index()
            chord = self._progression_widget.get_current_chord()
            if chord:
                self._current_chord = chord
                self._update_staff()

    def _on_progression_chord_changed(self, chord: dict):
        """コード進行のコードが変更されたとき"""
        if self._mode == "progression":
            self._current_chord = chord
            self._update_staff()

    def _on_show_names_toggled(self, checked: bool):
        """音名表示切替"""
        self._staff_widget.show_note_names = checked

    def _on_midi_notes_changed(self, active_notes: set):
        """MIDI入力が変更されたとき"""
        self._staff_widget.set_midi_notes(active_notes)

        # MIDI入力コードを認識してラベルに表示
        all_chords = self._chord_list.get_all_chords()
        recognized = MidiHandler.recognize_chord(active_notes, all_chords)
        self._midi_chord_label.setText(recognized)

        # コード進行モードで一致判定
        if self._mode == "progression" and self._current_chord and active_notes:
            chord_pcs = MidiHandler.get_pitch_classes_for_chord(
                self._current_chord['notes']
            )
            midi_pcs = MidiHandler.midi_notes_to_pitch_classes(active_notes)
            if chord_pcs == midi_pcs:
                # 一致 → 次のコードへ
                QTimer.singleShot(300, self._progression_widget.advance_to_next)

    def _update_staff(self):
        """五線譜の表示を更新"""
        if self._current_chord:
            self._staff_widget.set_chord_notes(self._current_chord['notes'])
            self._chord_name_label.setText(self._current_chord['name'])
        else:
            self._staff_widget.set_chord_notes([])
            self._chord_name_label.setText("")

    def closeEvent(self, event):
        """ウィンドウを閉じるときにMIDI接続を切断"""
        self._midi_handler.disconnect()
        super().closeEvent(event)
