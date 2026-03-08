"""ChordListWidget のテスト"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import json
import tempfile
import pytest
from PyQt6.QtWidgets import QApplication

app = QApplication.instance() or QApplication(sys.argv)

from chord_list_widget import ChordListWidget, load_chords, CHORD_FILE


class TestLoadChords:
    """コードデータ読み込みテスト"""

    def test_load_default_chords(self):
        """デフォルトのchords.jsonが読み込める"""
        chords = load_chords()
        assert len(chords) > 0

    def test_chord_structure(self):
        """各コードが必要なキーを持つ"""
        chords = load_chords()
        for chord in chords:
            assert 'name' in chord, f"Missing 'name' in {chord}"
            assert 'notes' in chord, f"Missing 'notes' in {chord}"
            assert 'root' in chord, f"Missing 'root' in {chord}"
            assert isinstance(chord['notes'], list)
            assert len(chord['notes']) >= 2

    def test_load_from_nonexistent_file(self):
        """存在しないファイルからは空リスト"""
        chords = load_chords("/nonexistent/path.json")
        assert chords == []

    def test_load_from_custom_file(self):
        """カスタムファイルから読み込み"""
        data = {"chords": [
            {"name": "Test", "root": "C", "notes": ["C", "E"]}
        ]}
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False,
                                         encoding='utf-8') as f:
            json.dump(data, f)
            tmp_path = f.name
        try:
            chords = load_chords(tmp_path)
            assert len(chords) == 1
            assert chords[0]['name'] == 'Test'
        finally:
            os.unlink(tmp_path)


class TestChordListWidget:
    """コードリストウィジェットのテスト"""

    def setup_method(self):
        self.widget = ChordListWidget()

    def test_initial_selection(self):
        """初期状態で最初のコードが選択されている"""
        chord = self.widget.get_current_chord()
        assert chord is not None
        assert 'name' in chord
        assert 'notes' in chord

    def test_get_all_chords(self):
        """全コード取得"""
        all_chords = self.widget.get_all_chords()
        assert len(all_chords) > 0

    def test_get_chord_by_name(self):
        """名前でコード検索"""
        chord = self.widget.get_chord_by_name('C')
        assert chord is not None
        assert chord['name'] == 'C'
        assert 'C' in chord['notes']
        assert 'E' in chord['notes']
        assert 'G' in chord['notes']

    def test_get_chord_by_name_not_found(self):
        """存在しないコード名"""
        chord = self.widget.get_chord_by_name('Xmaj99')
        assert chord is None

    def test_chord_selected_signal(self):
        """コード選択シグナルが発行される"""
        received = []
        self.widget.chord_selected.connect(lambda c: received.append(c))
        # リストの2番目を選択
        self.widget._list_widget.setCurrentRow(1)
        assert len(received) >= 1
        assert 'name' in received[-1]

    def test_filter_by_root(self):
        """基音でフィルター"""
        # "C" を選択 (index 1: 0=すべて, 1=C)
        self.widget._root_combo.setCurrentIndex(1)
        chord = self.widget.get_current_chord()
        assert chord is not None
        assert chord['root'] == 'C'
        # 全てのフィルター結果がC始まり
        for c in self.widget._filtered_chords:
            assert c['root'] == 'C'

    def test_filter_by_type(self):
        """コードタイプでフィルター: マイナー"""
        # "m" (マイナー) は type_combo の index 2 (0=すべて, 1=メジャー, 2=マイナー)
        self.widget._root_combo.setCurrentIndex(0)  # すべて
        self.widget._type_combo.setCurrentIndex(2)   # マイナー
        for c in self.widget._filtered_chords:
            root = c['root']
            chord_type = c['name'][len(root):]
            assert chord_type == 'm', f"Expected minor, got {c['name']}"

    def test_filter_major_is_distinct_from_all(self):
        """メジャーフィルターが「すべて」とは異なる結果を返すこと"""
        self.widget._root_combo.setCurrentIndex(0)
        self.widget._type_combo.setCurrentIndex(0)  # すべて
        all_count = len(self.widget._filtered_chords)

        self.widget._type_combo.setCurrentIndex(1)  # メジャー
        major_count = len(self.widget._filtered_chords)

        assert major_count < all_count, "メジャーフィルターが「すべて」と同じ結果を返している"
