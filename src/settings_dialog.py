"""MIDI設定ダイアログ"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QPushButton, QGroupBox
)
from PyQt6.QtCore import Qt
from midi_handler import MidiHandler


class SettingsDialog(QDialog):
    """MIDI機器選択などの設定ダイアログ"""

    def __init__(self, current_port: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("設定")
        self.setMinimumWidth(400)

        self._selected_port = current_port

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # --- MIDI入力デバイス ---
        midi_group = QGroupBox("MIDI入力デバイス")
        midi_layout = QVBoxLayout(midi_group)

        desc_label = QLabel("使用するMIDIキーボードを選択してください。")
        desc_label.setWordWrap(True)
        midi_layout.addWidget(desc_label)

        self._port_combo = QComboBox()
        self._refresh_ports()
        midi_layout.addWidget(self._port_combo)

        refresh_btn = QPushButton("デバイス一覧を更新")
        refresh_btn.clicked.connect(self._refresh_ports)
        midi_layout.addWidget(refresh_btn)

        layout.addWidget(midi_group)

        # --- ボタン ---
        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("キャンセル")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

    def _refresh_ports(self):
        """MIDIポート一覧を更新"""
        self._port_combo.clear()
        ports = MidiHandler.get_input_ports()
        if not ports:
            self._port_combo.addItem("(MIDIデバイスが見つかりません)", "")
        else:
            for port in ports:
                self._port_combo.addItem(port, port)
            # 現在のポートを選択
            if self._selected_port:
                idx = self._port_combo.findData(self._selected_port)
                if idx >= 0:
                    self._port_combo.setCurrentIndex(idx)

    def get_selected_port(self) -> str:
        """選択されたポート名を返す"""
        return self._port_combo.currentData() or ""
