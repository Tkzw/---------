"""StaffWidget の描画ロジックテスト（無限ループ修正の検証含む）"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import signal
import pytest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

# QApplication は 1 プロセスに 1 つ必要
app = QApplication.instance() or QApplication(sys.argv)

from staff_widget import StaffWidget


class TestStaffPositionCalculation:
    """五線譜上の位置計算テスト"""

    def setup_method(self):
        self.widget = StaffWidget()
        self.widget.resize(800, 400)

    def test_e4_position_is_zero(self):
        """E4 が position 0 (五線の一番下の線)"""
        pos = self.widget._note_to_staff_position('E', 4)
        assert pos == 0

    def test_c4_position_is_negative(self):
        """C4 は E4 より下なので負の position"""
        pos = self.widget._note_to_staff_position('C', 4)
        assert pos == -2

    def test_g4_position(self):
        """G4 は position 2 (五線の下から2番目の線)"""
        pos = self.widget._note_to_staff_position('G', 4)
        assert pos == 2

    def test_f5_position(self):
        """F5 は position 8 (五線の一番上の線)"""
        pos = self.widget._note_to_staff_position('F', 5)
        assert pos == 8

    def test_position_to_y_bottom_line(self):
        """position 0 は bottom_line_y と一致"""
        params = self.widget._get_staff_params()
        y = self.widget._position_to_y(0, params)
        assert abs(y - params['bottom_line_y']) < 0.01

    def test_higher_position_gives_lower_y(self):
        """高い音 (大きい position) ほど Y 座標は小さい（画面上方）"""
        params = self.widget._get_staff_params()
        y_low = self.widget._position_to_y(0, params)
        y_high = self.widget._position_to_y(4, params)
        assert y_high < y_low


class TestLedgerLineTermination:
    """加線描画が無限ループしないことを確認するテスト"""

    def setup_method(self):
        self.widget = StaffWidget()
        self.widget.resize(800, 400)

    def _paint_with_timeout(self, timeout_ms=2000):
        """タイムアウト付きで paint を実行"""
        timed_out = [False]

        def on_timeout():
            timed_out[0] = True
            app.quit()

        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(on_timeout)
        timer.start(timeout_ms)

        # show → paint が実行される
        self.widget.show()
        self.widget.repaint()

        timer.stop()
        self.widget.hide()

        if timed_out[0]:
            pytest.fail("Paint timed out — possible infinite loop in drawing")

    def test_c_major_no_freeze(self):
        """C メジャー (C4 が下加線を必要とする) で無限ループしないこと"""
        self.widget.set_chord_notes(['C', 'E', 'G'])
        self._paint_with_timeout()

    def test_d_chord_no_freeze(self):
        """D メジャー (D4 が五線の下) で無限ループしないこと"""
        self.widget.set_chord_notes(['D', 'F#', 'A'])
        self._paint_with_timeout()

    def test_am_chord_no_freeze(self):
        """Am (A4, C4, E4) で無限ループしないこと"""
        self.widget.set_chord_notes(['A', 'C', 'E'])
        self._paint_with_timeout()

    def test_notes_on_staff_no_freeze(self):
        """五線の線上・間の音で正常に描画"""
        self.widget.set_chord_notes(['E', 'G', 'B'])
        self._paint_with_timeout()

    def test_empty_notes_no_freeze(self):
        """音符なしでも安全"""
        self.widget.set_chord_notes([])
        self._paint_with_timeout()

    def test_all_common_chords_no_freeze(self):
        """一般的なコードの全てでフリーズしないことを包括テスト"""
        test_chords = [
            ['C', 'E', 'G'],        # C
            ['C', 'Eb', 'G'],       # Cm
            ['D', 'F#', 'A'],       # D
            ['D', 'F', 'A'],        # Dm
            ['E', 'G#', 'B'],       # E
            ['E', 'G', 'B'],        # Em
            ['F', 'A', 'C'],        # F
            ['G', 'B', 'D'],        # G
            ['A', 'C#', 'E'],       # A
            ['A', 'C', 'E'],        # Am
            ['B', 'D#', 'F#'],      # B
            ['B', 'D', 'F#'],       # Bm
            ['C', 'E', 'G', 'Bb'],  # C7
            ['C', 'E', 'G', 'B'],   # CM7
            ['C', 'F', 'G'],        # Csus4
            ['C', 'D', 'G'],        # Csus2
        ]
        for notes in test_chords:
            self.widget.set_chord_notes(notes)
            self._paint_with_timeout(1000)

    def test_midi_notes_no_freeze(self):
        """MIDI入力音符の描画でもフリーズしない"""
        self.widget.set_chord_notes(['C', 'E', 'G'])
        self.widget.set_midi_notes({60, 64, 67})  # C4, E4, G4
        self._paint_with_timeout()

    def test_midi_notes_low_octave_no_freeze(self):
        """低いオクターブのMIDI入力でフリーズしない"""
        self.widget.set_chord_notes(['C', 'E', 'G'])
        self.widget.set_midi_notes({48, 52, 55})  # C3, E3, G3
        self._paint_with_timeout()

    def test_midi_notes_high_octave_no_freeze(self):
        """高いオクターブのMIDI入力でフリーズしない"""
        self.widget.set_chord_notes(['C', 'E', 'G'])
        self.widget.set_midi_notes({84, 88, 91})  # C6, E6, G6
        self._paint_with_timeout()


class TestNoteNameDisplay:
    """音名表示オプションのテスト"""

    def setup_method(self):
        self.widget = StaffWidget()

    def test_show_note_names_default(self):
        assert self.widget.show_note_names is True

    def test_toggle_note_names(self):
        self.widget.show_note_names = False
        assert self.widget.show_note_names is False
        self.widget.show_note_names = True
        assert self.widget.show_note_names is True

    def test_accidentals_mapping(self):
        """臨時記号マッピングの確認"""
        assert StaffWidget.ACCIDENTALS['C'] == ''
        assert StaffWidget.ACCIDENTALS['C#'] == '♯'
        assert StaffWidget.ACCIDENTALS['Db'] == '♭'
        assert StaffWidget.ACCIDENTALS['F#'] == '♯'
        assert StaffWidget.ACCIDENTALS['Bb'] == '♭'
