"""ChordProgressionWidget のテスト"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import json
import tempfile
import pytest
from PyQt6.QtWidgets import QApplication

app = QApplication.instance() or QApplication(sys.argv)

from chord_list_widget import load_chords
from chord_progression_widget import (
    ChordProgressionWidget, load_progressions, save_progressions
)


class TestProgressionPersistence:
    """コード進行の保存・読み込みテスト"""

    def test_save_and_load(self):
        """保存 → 読み込みの往復"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False,
                                         encoding='utf-8') as f:
            json.dump({'progressions': []}, f)
            tmp_path = f.name
        try:
            progs = [{'title': 'Test', 'chords': ['C', 'Am', 'F', 'G']}]
            save_progressions(progs, tmp_path)
            loaded = load_progressions(tmp_path)
            assert len(loaded) == 1
            assert loaded[0]['title'] == 'Test'
            assert loaded[0]['chords'] == ['C', 'Am', 'F', 'G']
        finally:
            os.unlink(tmp_path)

    def test_load_nonexistent(self):
        """存在しないファイルは空リスト"""
        result = load_progressions("/nonexistent/file/path.json")
        assert result == []


class TestChordProgressionWidget:
    """コード進行ウィジェットのテスト"""

    def setup_method(self):
        self.all_chords = load_chords()
        self.widget = ChordProgressionWidget(self.all_chords)

    def test_initial_state(self):
        """初期状態: 4ステップ、全て（なし）"""
        assert len(self.widget._step_combos) == 4
        assert self.widget.get_steps() == []

    def test_add_step(self):
        """ステップ追加"""
        initial = len(self.widget._step_combos)
        self.widget._add_step()
        assert len(self.widget._step_combos) == initial + 1

    def test_remove_step(self):
        """ステップ削除"""
        initial = len(self.widget._step_combos)
        self.widget._remove_last_step()
        assert len(self.widget._step_combos) == initial - 1

    def test_minimum_one_step(self):
        """最低1ステップは残る"""
        for _ in range(10):
            self.widget._remove_last_step()
        assert len(self.widget._step_combos) >= 1

    def test_set_chord_in_step(self):
        """ステップにコードを設定"""
        combo = self.widget._step_combos[0]
        idx = combo.findData('C')
        assert idx >= 0
        combo.setCurrentIndex(idx)
        steps = self.widget.get_steps()
        assert 'C' in steps

    def test_advance_to_next(self):
        """次のコードに進む"""
        # 2つのコードを設定
        c_idx = self.widget._step_combos[0].findData('C')
        g_idx = self.widget._step_combos[1].findData('G')
        self.widget._step_combos[0].setCurrentIndex(c_idx)
        self.widget._step_combos[1].setCurrentIndex(g_idx)

        # 最初は C
        chord = self.widget.get_current_chord()
        assert chord is not None
        assert chord['name'] == 'C'

        # 次に進む → G
        self.widget.advance_to_next()
        chord = self.widget.get_current_chord()
        assert chord is not None
        assert chord['name'] == 'G'

    def test_advance_wraps_around(self):
        """最後まで行ったら先頭に戻る"""
        c_idx = self.widget._step_combos[0].findData('C')
        g_idx = self.widget._step_combos[1].findData('G')
        self.widget._step_combos[0].setCurrentIndex(c_idx)
        self.widget._step_combos[1].setCurrentIndex(g_idx)

        # 他のステップは (なし) なので steps = ['C', 'G']
        steps = self.widget.get_steps()
        assert len(steps) == 2

        # 2回進むと先頭に戻る
        self.widget.advance_to_next()  # → G
        self.widget.advance_to_next()  # → C (wrap)
        chord = self.widget.get_current_chord()
        assert chord['name'] == 'C'

    def test_reset_index(self):
        """reset_index で先頭に戻る"""
        c_idx = self.widget._step_combos[0].findData('C')
        g_idx = self.widget._step_combos[1].findData('G')
        self.widget._step_combos[0].setCurrentIndex(c_idx)
        self.widget._step_combos[1].setCurrentIndex(g_idx)

        self.widget.advance_to_next()
        self.widget.reset_index()
        chord = self.widget.get_current_chord()
        assert chord['name'] == 'C'

    def test_current_chord_changed_signal(self):
        """current_chord_changed シグナルが正しく発行される"""
        received = []
        self.widget.current_chord_changed.connect(lambda c: received.append(c))

        c_idx = self.widget._step_combos[0].findData('C')
        self.widget._step_combos[0].setCurrentIndex(c_idx)
        assert len(received) >= 1
        assert received[-1]['name'] == 'C'
