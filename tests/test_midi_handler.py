"""MidiHandler ユーティリティのテスト"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
from midi_handler import MidiHandler


class TestNoteConversion:
    """音名変換のテスト"""

    def test_midi_to_note_name(self):
        assert MidiHandler.midi_to_note_name(60) == 'C'
        assert MidiHandler.midi_to_note_name(64) == 'E'
        assert MidiHandler.midi_to_note_name(67) == 'G'
        assert MidiHandler.midi_to_note_name(69) == 'A'

    def test_midi_to_note_name_with_octave(self):
        assert MidiHandler.midi_to_note_name_with_octave(60) == ('C', 4)
        assert MidiHandler.midi_to_note_name_with_octave(72) == ('C', 5)
        assert MidiHandler.midi_to_note_name_with_octave(48) == ('C', 3)
        assert MidiHandler.midi_to_note_name_with_octave(69) == ('A', 4)

    def test_note_name_to_midi_sharp(self):
        assert MidiHandler.note_name_to_midi('C', 4) == 60
        assert MidiHandler.note_name_to_midi('A', 4) == 69
        assert MidiHandler.note_name_to_midi('C#', 4) == 61

    def test_note_name_to_midi_flat(self):
        assert MidiHandler.note_name_to_midi('Db', 4) == 61
        assert MidiHandler.note_name_to_midi('Eb', 4) == 63
        assert MidiHandler.note_name_to_midi('Ab', 4) == 68
        assert MidiHandler.note_name_to_midi('Bb', 4) == 70

    def test_note_name_to_midi_unknown(self):
        with pytest.raises(ValueError):
            MidiHandler.note_name_to_midi('X')

    def test_note_name_to_pitch_class(self):
        assert MidiHandler.note_name_to_pitch_class('C') == 0
        assert MidiHandler.note_name_to_pitch_class('E') == 4
        assert MidiHandler.note_name_to_pitch_class('G') == 7
        assert MidiHandler.note_name_to_pitch_class('Db') == 1
        assert MidiHandler.note_name_to_pitch_class('Eb') == 3

    def test_enharmonic_equivalence(self):
        """異名同音が同じピッチクラスになることを確認"""
        assert MidiHandler.note_name_to_pitch_class('C#') == MidiHandler.note_name_to_pitch_class('Db')
        assert MidiHandler.note_name_to_pitch_class('D#') == MidiHandler.note_name_to_pitch_class('Eb')
        assert MidiHandler.note_name_to_pitch_class('F#') == MidiHandler.note_name_to_pitch_class('Gb')
        assert MidiHandler.note_name_to_pitch_class('G#') == MidiHandler.note_name_to_pitch_class('Ab')
        assert MidiHandler.note_name_to_pitch_class('A#') == MidiHandler.note_name_to_pitch_class('Bb')


class TestChordMatching:
    """コード一致判定のテスト"""

    def test_get_pitch_classes_for_chord_c_major(self):
        pcs = MidiHandler.get_pitch_classes_for_chord(['C', 'E', 'G'])
        assert pcs == {0, 4, 7}

    def test_get_pitch_classes_for_chord_am(self):
        pcs = MidiHandler.get_pitch_classes_for_chord(['A', 'C', 'E'])
        assert pcs == {9, 0, 4}

    def test_get_pitch_classes_for_chord_with_flats(self):
        pcs = MidiHandler.get_pitch_classes_for_chord(['Eb', 'G', 'Bb'])
        assert pcs == {3, 7, 10}

    def test_midi_notes_to_pitch_classes(self):
        pcs = MidiHandler.midi_notes_to_pitch_classes({60, 64, 67})
        assert pcs == {0, 4, 7}

    def test_chord_match_c_major(self):
        """Cメジャーコードの一致判定"""
        chord_pcs = MidiHandler.get_pitch_classes_for_chord(['C', 'E', 'G'])
        # C4, E4, G4
        midi_pcs = MidiHandler.midi_notes_to_pitch_classes({60, 64, 67})
        assert chord_pcs == midi_pcs

    def test_chord_match_different_octave(self):
        """異なるオクターブでも一致する"""
        chord_pcs = MidiHandler.get_pitch_classes_for_chord(['C', 'E', 'G'])
        # C3, E5, G4
        midi_pcs = MidiHandler.midi_notes_to_pitch_classes({48, 76, 67})
        assert chord_pcs == midi_pcs

    def test_chord_no_match_extra_note(self):
        """余分な音があると不一致"""
        chord_pcs = MidiHandler.get_pitch_classes_for_chord(['C', 'E', 'G'])
        midi_pcs = MidiHandler.midi_notes_to_pitch_classes({60, 64, 67, 70})
        assert chord_pcs != midi_pcs

    def test_chord_no_match_missing_note(self):
        """音が足りないと不一致"""
        chord_pcs = MidiHandler.get_pitch_classes_for_chord(['C', 'E', 'G'])
        midi_pcs = MidiHandler.midi_notes_to_pitch_classes({60, 64})
        assert chord_pcs != midi_pcs


class TestMidiHandler:
    """MidiHandlerの状態管理テスト"""

    def test_initial_state(self):
        handler = MidiHandler()
        assert handler.active_notes == set()

    def test_get_input_ports_returns_list(self):
        ports = MidiHandler.get_input_ports()
        assert isinstance(ports, list)

    def test_active_notes_is_copy(self):
        """active_notesプロパティがコピーを返すことを確認"""
        handler = MidiHandler()
        notes = handler.active_notes
        notes.add(60)
        assert handler.active_notes == set()  # 元は変わらない
