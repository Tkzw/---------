"""MIDI入力ハンドラーモジュール"""

import mido
from PyQt6.QtCore import QObject, pyqtSignal, QThread


class MidiListener(QThread):
    """MIDIデバイスからの入力を監視するスレッド"""
    note_on = pyqtSignal(int, int)   # note, velocity
    note_off = pyqtSignal(int)        # note

    def __init__(self, port_name: str, parent=None):
        super().__init__(parent)
        self.port_name = port_name
        self._running = False

    def run(self):
        self._running = True
        try:
            with mido.open_input(self.port_name) as port:
                while self._running:
                    for msg in port.iter_pending():
                        if msg.type == 'note_on' and msg.velocity > 0:
                            self.note_on.emit(msg.note, msg.velocity)
                        elif msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0):
                            self.note_off.emit(msg.note)
                    self.msleep(10)
        except Exception as e:
            print(f"MIDI error: {e}")

    def stop(self):
        self._running = False
        if not self.wait(3000):
            self.terminate()
            self.wait(1000)


class MidiHandler(QObject):
    """MIDI入出力を管理するクラス"""
    note_on = pyqtSignal(int, int)   # note, velocity
    note_off = pyqtSignal(int)        # note
    active_notes_changed = pyqtSignal(object)  # 現在押されている音のセット (set[int])

    def __init__(self, parent=None):
        super().__init__(parent)
        self._listener: MidiListener | None = None
        self._active_notes: set[int] = set()

    @staticmethod
    def get_input_ports() -> list[str]:
        """利用可能なMIDI入力ポートの一覧を取得"""
        try:
            return mido.get_input_names()
        except Exception:
            return []

    def connect(self, port_name: str) -> bool:
        """指定したMIDIポートに接続"""
        self.disconnect()
        try:
            self._listener = MidiListener(port_name)
            self._listener.note_on.connect(self._on_note_on)
            self._listener.note_off.connect(self._on_note_off)
            self._listener.start()
            return True
        except Exception as e:
            print(f"Failed to connect to MIDI port: {e}")
            return False

    def disconnect(self):
        """MIDI接続を切断"""
        if self._listener is not None:
            self._listener.stop()
            self._listener = None
        self._active_notes.clear()

    def _on_note_on(self, note: int, velocity: int):
        self._active_notes.add(note)
        self.note_on.emit(note, velocity)
        self.active_notes_changed.emit(self._active_notes.copy())

    def _on_note_off(self, note: int):
        self._active_notes.discard(note)
        self.note_off.emit(note)
        self.active_notes_changed.emit(self._active_notes.copy())

    @property
    def active_notes(self) -> set[int]:
        return self._active_notes.copy()

    # --- 音名変換ユーティリティ ---
    NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    # enharmonic equivalents
    ENHARMONIC = {
        'C#': 'Db', 'D#': 'Eb', 'F#': 'Gb', 'G#': 'Ab', 'A#': 'Bb',
        'Db': 'C#', 'Eb': 'D#', 'Gb': 'F#', 'Ab': 'G#', 'Bb': 'A#',
    }

    @classmethod
    def midi_to_note_name(cls, midi_note: int) -> str:
        """MIDIノート番号を音名に変換 (例: 60 -> 'C')"""
        return cls.NOTE_NAMES[midi_note % 12]

    @classmethod
    def midi_to_note_name_with_octave(cls, midi_note: int) -> tuple[str, int]:
        """MIDIノート番号を音名とオクターブに変換 (例: 60 -> ('C', 4))"""
        name = cls.NOTE_NAMES[midi_note % 12]
        octave = (midi_note // 12) - 1
        return name, octave

    @classmethod
    def note_name_to_midi(cls, note_name: str, octave: int = 4) -> int:
        """音名とオクターブからMIDIノート番号を返す"""
        name = note_name
        if name in cls.ENHARMONIC and name not in cls.NOTE_NAMES:
            name = cls.ENHARMONIC[name]
        # Handle enharmonics: try both original and enharmonic name
        if name in cls.NOTE_NAMES:
            idx = cls.NOTE_NAMES.index(name)
        elif note_name in cls.NOTE_NAMES:
            idx = cls.NOTE_NAMES.index(note_name)
        else:
            # try mapping: Db->C#, Eb->D#, etc.
            mapped = cls.ENHARMONIC.get(note_name)
            if mapped and mapped in cls.NOTE_NAMES:
                idx = cls.NOTE_NAMES.index(mapped)
            else:
                raise ValueError(f"Unknown note name: {note_name}")
        return (octave + 1) * 12 + idx

    @classmethod
    def note_name_to_pitch_class(cls, note_name: str) -> int:
        """音名からピッチクラス(0-11)を返す"""
        name = note_name
        if name not in cls.NOTE_NAMES:
            mapped = cls.ENHARMONIC.get(name)
            if mapped:
                name = mapped
        if name in cls.NOTE_NAMES:
            return cls.NOTE_NAMES.index(name)
        raise ValueError(f"Unknown note name: {note_name}")

    @classmethod
    def get_pitch_classes_for_chord(cls, chord_notes: list[str]) -> set[int]:
        """コードの音名リストからピッチクラスのセットを返す"""
        return {cls.note_name_to_pitch_class(n) for n in chord_notes}

    @classmethod
    def midi_notes_to_pitch_classes(cls, midi_notes: set[int]) -> set[int]:
        """MIDIノート番号のセットからピッチクラスのセットを返す"""
        return {n % 12 for n in midi_notes}

    @classmethod
    def recognize_chord(cls, midi_notes: set[int], all_chords: list[dict]) -> str:
        """MIDIノートのセットからコード名を推定して返す。
        完全一致するコードが複数あればスラッシュ区切りで結合して返す。
        一致なしは空文字列を返す。
        """
        if not midi_notes:
            return ""
        midi_pcs = cls.midi_notes_to_pitch_classes(midi_notes)
        matches = []
        for chord in all_chords:
            try:
                chord_pcs = cls.get_pitch_classes_for_chord(chord['notes'])
            except (ValueError, KeyError):
                continue
            if chord_pcs == midi_pcs:
                matches.append(chord['name'])
        return " / ".join(matches) if matches else ""
