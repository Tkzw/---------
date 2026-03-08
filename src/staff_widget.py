"""五線譜表示ウィジェット"""

import math
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QRectF, QPointF
from PyQt6.QtGui import QPainter, QPen, QColor, QFont, QPainterPath


class StaffWidget(QWidget):
    """ト音記号と五線譜を描画し、コードの音符とMIDI入力を表示するウィジェット"""

    # 五線譜の音の位置マッピング (ト音記号基準)
    # ト音記号の五線: 下からE4, G4, B4, D5, F5
    # position 0 = C4 (Middle C) = 最初の下加線
    # position は半音ではなく、音階上の位置 (C=0,D=1,E=2,F=3,G=4,A=5,B=6 per octave)

    # 音名 -> 五線譜上の相対位置 (C4=0基準、上方向が正)
    NOTE_POSITIONS = {
        'C': 0, 'D': 1, 'E': 2, 'F': 3, 'G': 4, 'A': 5, 'B': 6
    }

    # 臨時記号マッピング
    ACCIDENTALS = {
        'C': '', 'C#': '♯', 'Db': '♭',
        'D': '', 'D#': '♯', 'Eb': '♭',
        'E': '', 'Fb': '♭', 'E#': '♯',
        'F': '', 'F#': '♯', 'Gb': '♭',
        'G': '', 'G#': '♯', 'Ab': '♭',
        'A': '', 'A#': '♯', 'Bb': '♭',
        'B': '', 'Cb': '♭', 'B#': '♯',
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(400, 300)
        self.setStyleSheet("background-color: white;")

        self._chord_notes: list[str] = []      # 表示するコードの音名リスト
        self._midi_notes: list[int] = []        # MIDI入力のノート番号リスト
        self._show_note_names = True            # 音名表示フラグ

    @property
    def show_note_names(self) -> bool:
        return self._show_note_names

    @show_note_names.setter
    def show_note_names(self, value: bool):
        self._show_note_names = value
        self.update()

    def set_chord_notes(self, notes: list[str]):
        """表示するコードの音符を設定"""
        self._chord_notes = notes
        self.update()

    def set_midi_notes(self, midi_notes: set[int]):
        """MIDI入力のノートを設定"""
        self._midi_notes = sorted(midi_notes)
        self.update()

    def _get_staff_params(self):
        """五線譜描画パラメータを計算"""
        w = self.width()
        h = self.height()
        # 五線の間隔
        line_spacing = max(8, min(h // 20, 16))
        # 五線の開始Y位置 (中央付近)
        staff_center_y = h * 0.45
        # 五線の5本線のY座標 (上から下)
        staff_lines = []
        for i in range(5):
            y = staff_center_y - (2 - i) * line_spacing
            staff_lines.append(y)
        # 五線の左端と右端
        left_margin = 80
        right_margin = w - 20
        return {
            'line_spacing': line_spacing,
            'staff_center_y': staff_center_y,
            'staff_lines': staff_lines,
            'left': left_margin,
            'right': right_margin,
            'bottom_line_y': staff_lines[4],  # 一番下の線 = E4
            'top_line_y': staff_lines[0],      # 一番上の線 = F5
        }

    def _note_to_staff_position(self, note_name: str, octave: int = 4) -> float:
        """音名とオクターブから五線譜上のY位置（相対position）を計算
        position 0 = E4 (五線の一番下の線)
        """
        base_name = note_name[0]
        pos_in_octave = self.NOTE_POSITIONS.get(base_name, 0)
        # E4 を基準(0)とする
        # E4 = octave4, position 2
        ref_pos = 4 * 7 + 2  # E4の絶対位置
        abs_pos = octave * 7 + pos_in_octave
        return abs_pos - ref_pos

    def _position_to_y(self, position: float, params: dict) -> float:
        """五線譜上のポジションからY座標を計算"""
        half_spacing = params['line_spacing'] / 2.0
        # position 0 = 五線の一番下の線 (E4)
        return params['bottom_line_y'] - position * half_spacing

    def _get_note_base_and_accidental(self, note_name: str) -> tuple[str, str]:
        """音名を基本音名と臨時記号に分割"""
        accidental = self.ACCIDENTALS.get(note_name, '')
        base = note_name[0]
        return base, accidental

    def _choose_octave_for_note(self, note_name: str, index: int, total: int) -> int:
        """コードの音について表示用のオクターブを決定
        ト音記号で見やすい範囲 (C4-C6) に配置"""
        base = note_name[0]
        pos = self.NOTE_POSITIONS.get(base, 0)

        # デフォルトはオクターブ4、Cの上の音は4に、C以下も4
        # C4を基準に、コードの音を近い位置に配置する
        octave = 4
        # A,B は低い方に寄せる場合もあるが、基本は4
        if pos >= 5:  # A, B
            octave = 4
        return octave

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        params = self._get_staff_params()
        self._draw_staff_lines(painter, params)
        self._draw_treble_clef(painter, params)
        self._draw_chord_notes(painter, params)
        self._draw_midi_notes(painter, params)

        painter.end()

    def _draw_staff_lines(self, painter: QPainter, params: dict):
        """五線を描画"""
        pen = QPen(QColor(0, 0, 0), 1.5)
        painter.setPen(pen)
        for y in params['staff_lines']:
            painter.drawLine(
                int(params['left']), int(y),
                int(params['right']), int(y)
            )

    def _draw_treble_clef(self, painter: QPainter, params: dict):
        """ト音記号を描画"""
        x = params['left'] - 5
        center_y = params['staff_lines'][2]  # B4の線を中心
        line_sp = params['line_spacing']

        font = QFont("Serif", int(line_sp * 5.5))
        painter.setFont(font)
        painter.setPen(QPen(QColor(0, 0, 0)))

        # Unicode treble clef: 𝄞
        clef_char = '\U0001D11E'
        # フォントが対応していない場合のフォールバック
        fm = painter.fontMetrics()
        if fm.horizontalAdvance(clef_char) < 2:
            # シンプルなテキスト表示
            font2 = QFont("Serif", int(line_sp * 3))
            painter.setFont(font2)
            painter.drawText(int(x - 30), int(center_y + line_sp * 1.5), "𝄞")
        else:
            painter.drawText(int(x - 30), int(center_y + line_sp * 2.0), clef_char)

    def _draw_note(self, painter: QPainter, x: float, y: float, params: dict,
                   note_name: str = "", color: QColor = QColor(0, 0, 0),
                   show_name: bool = True, stem_up: bool = True):
        """四分音符を描画"""
        line_sp = params['line_spacing']
        note_rx = line_sp * 0.55
        note_ry = line_sp * 0.40

        # --- 加線の描画 ---
        pen_ledger = QPen(color, 1.2)
        painter.setPen(pen_ledger)
        bottom_y = params['bottom_line_y']
        top_y = params['top_line_y']
        ledger_half_w = note_rx + 4

        # 下加線 (E4 より下)
        if y > bottom_y + 1:
            # 下加線が必要
            ledger_pos = -2  # C4は position -2
            for _ in range(20):  # 安全上限
                ly = params['bottom_line_y'] - ledger_pos * (line_sp / 2.0)
                if ly > y + 1:
                    break
                if ly > bottom_y + 1:
                    painter.drawLine(int(x - ledger_half_w), int(ly),
                                     int(x + ledger_half_w), int(ly))
                ledger_pos -= 2

        # 上加線
        if y < top_y - 1:
            ledger_pos = 12  # A5 は position 12
            for _ in range(20):  # 安全上限
                ly = params['bottom_line_y'] - ledger_pos * (line_sp / 2.0)
                if ly < y - 1:
                    break
                if ly < top_y - 1:
                    painter.drawLine(int(x - ledger_half_w), int(ly),
                                     int(x + ledger_half_w), int(ly))
                ledger_pos += 2

        # --- 符頭（楕円、塗りつぶし）---
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)

        painter.save()
        painter.translate(x, y)
        painter.rotate(-15)  # 少し傾ける
        painter.drawEllipse(QRectF(-note_rx, -note_ry, note_rx * 2, note_ry * 2))
        painter.restore()

        # --- 符幹 ---
        pen_stem = QPen(color, 1.8)
        painter.setPen(pen_stem)
        stem_length = line_sp * 3.5
        if stem_up:
            painter.drawLine(int(x + note_rx - 1), int(y),
                             int(x + note_rx - 1), int(y - stem_length))
        else:
            painter.drawLine(int(x - note_rx + 1), int(y),
                             int(x - note_rx + 1), int(y + stem_length))

        # --- 臨時記号 ---
        base, accidental = self._get_note_base_and_accidental(note_name)
        if accidental:
            acc_font = QFont("Serif", int(line_sp * 1.5))
            painter.setFont(acc_font)
            painter.setPen(QPen(color))
            painter.drawText(int(x - note_rx - line_sp * 1.2),
                             int(y + note_ry * 0.5), accidental)

        # --- 音名表示 ---
        if show_name and note_name:
            name_font = QFont("Sans Serif", int(line_sp * 0.9))
            painter.setFont(name_font)
            painter.setPen(QPen(color))
            name_x = x + note_rx + 8
            painter.drawText(int(name_x), int(y + note_ry * 0.4), note_name)

    def _draw_chord_notes(self, painter: QPainter, params: dict):
        """コードの音符を描画"""
        if not self._chord_notes:
            return

        line_sp = params['line_spacing']
        # 音符のX位置
        note_x = params['left'] + 100

        # 各音のY位置を計算
        note_positions = []
        for note_name in self._chord_notes:
            base = note_name[0]
            octave = self._choose_octave_for_note(note_name, 0, len(self._chord_notes))
            position = self._note_to_staff_position(note_name, octave)
            y = self._position_to_y(position, params)
            note_positions.append((note_name, y, position))

        # 隣接する音符を検出して位置調整
        note_positions.sort(key=lambda x: x[2])
        x_offsets = [0.0] * len(note_positions)
        for i in range(1, len(note_positions)):
            pos_diff = abs(note_positions[i][2] - note_positions[i - 1][2])
            if pos_diff <= 1:
                x_offsets[i] = line_sp * 1.2 if x_offsets[i - 1] == 0 else 0

        # B4 (position 4) を基準に符幹の向きを決定
        avg_pos = sum(p[2] for p in note_positions) / len(note_positions) if note_positions else 0
        stem_up = avg_pos < 4  # B4より下なら上向き

        for i, (note_name, y, position) in enumerate(note_positions):
            self._draw_note(
                painter,
                note_x + x_offsets[i], y, params,
                note_name=note_name,
                color=QColor(0, 0, 0),
                show_name=self._show_note_names,
                stem_up=stem_up
            )

    def _draw_midi_notes(self, painter: QPainter, params: dict):
        """MIDI入力の音符を描画"""
        if not self._midi_notes:
            return

        line_sp = params['line_spacing']
        note_x = params['left'] + 200  # コード音符の右側に表示

        from midi_handler import MidiHandler

        note_positions = []
        for midi_note in self._midi_notes:
            note_name_sharp = MidiHandler.NOTE_NAMES[midi_note % 12]
            octave = (midi_note // 12) - 1

            # コードの音名に合わせて表示名を選択
            display_name = note_name_sharp
            for chord_note in self._chord_notes:
                if len(chord_note) > 1:
                    from midi_handler import MidiHandler as MH
                    try:
                        if MH.note_name_to_pitch_class(chord_note) == midi_note % 12:
                            display_name = chord_note
                            break
                    except ValueError:
                        pass

            position = self._note_to_staff_position(display_name, octave)
            y = self._position_to_y(position, params)
            note_positions.append((display_name, y, position))

        note_positions.sort(key=lambda x: x[2])
        x_offsets = [0.0] * len(note_positions)
        for i in range(1, len(note_positions)):
            pos_diff = abs(note_positions[i][2] - note_positions[i - 1][2])
            if pos_diff <= 1:
                x_offsets[i] = line_sp * 1.2 if x_offsets[i - 1] == 0 else 0

        avg_pos = sum(p[2] for p in note_positions) / len(note_positions) if note_positions else 0
        stem_up = avg_pos < 4

        midi_color = QColor(100, 160, 255)  # 薄青

        for i, (note_name, y, position) in enumerate(note_positions):
            self._draw_note(
                painter,
                note_x + x_offsets[i], y, params,
                note_name=note_name,
                color=midi_color,
                show_name=self._show_note_names,
                stem_up=stem_up
            )
