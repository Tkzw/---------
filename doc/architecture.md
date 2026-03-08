# アーキテクチャ説明

## 概要

本アプリケーションは PyQt6 を使ったシングルウィンドウの GUI アプリです。  
MIDI入力の監視を別スレッドで行い、メインスレッドの GUI とシグナル/スロットで通信します。

---

## モジュール構成

```
src/
├── main_window.py          # MainWindow — 全体統合・モード管理
├── midi_handler.py         # MidiHandler / MidiListener — MIDI I/O
├── staff_widget.py         # StaffWidget — 五線譜描画
├── chord_list_widget.py    # ChordListWidget — コード選択リスト
├── chord_progression_widget.py  # ChordProgressionWidget — コード進行管理
└── settings_dialog.py      # SettingsDialog — MIDI設定ダイアログ
```

---

## モジュール間の依存関係

```
main.py (エントリーポイント)
    └── MainWindow (main_window.py)
            ├── MidiHandler   (midi_handler.py)
            │     └── MidiListener  [QThread]
            ├── StaffWidget   (staff_widget.py)
            │     └── (MidiHandlerの変換ユーティリティを使用)
            ├── ChordListWidget    (chord_list_widget.py)
            │     └── chords.json
            ├── ChordProgressionWidget (chord_progression_widget.py)
            │     └── progressions.json
            └── SettingsDialog (settings_dialog.py)
                  └── (MidiHandlerのstaticメソッドを使用)
```

---

## クラス詳細

### `MidiListener` (QThread)

| 項目 | 内容 |
|---|---|
| 役割 | MIDIポートをポーリング監視する専用スレッド |
| シグナル | `note_on(int, int)`, `note_off(int)` |
| 実装 | `mido.open_input().iter_pending()` を10msごとにポーリング |
| 停止 | `_running = False` フラグ + `wait(3000ms)` |

### `MidiHandler` (QObject)

| 項目 | 内容 |
|---|---|
| 役割 | MidiListenerの管理と音名変換ユーティリティ |
| シグナル | `active_notes_changed(object)` — 現在押鍵中のset |
| 複数デバイス | `connect()` 呼び出し時に旧接続を切断してから再接続 |
| スレッド安全 | シグナル型を `object` にしてスレッド間の set 転送を安全化 |

### `StaffWidget` (QWidget)

| 項目 | 内容 |
|---|---|
| 役割 | 五線譜と音符の描画 |
| 描画タイミング | `set_chord_notes()` / `set_midi_notes()` 呼び出し後に `update()` |
| 位置計算 | E4 = position 0 基準。1 position = 半音符間隔 (line_spacing/2) |
| 加線 | for ループ + 回数上限 (20) で無限ループ防止 |

### `ChordListWidget` (QWidget)

| 項目 | 内容 |
|---|---|
| 役割 | コードの選択とフィルタリング |
| データ | `src/data/chords.json` をロード |
| フィルター | 基音 ("C", "D", ...) + コードタイプ ("", "m", "7", ...) |
| シグナル | `chord_selected(dict)` |

### `ChordProgressionWidget` (QWidget)

| 項目 | 内容 |
|---|---|
| 役割 | コード進行の設定・保存・ナビゲーション |
| データ | `src/data/progressions.json` を読み書き |
| 進行制御 | `advance_to_next()` → インデックスをインクリメント (mod len) |
| シグナル | `current_chord_changed(dict)`, `progression_changed(list)` |

---

## シグナル/スロット接続図

```
MidiHandler.active_notes_changed
    → MainWindow._on_midi_notes_changed()
        → StaffWidget.set_midi_notes()       (五線譜更新)
        → [進行モード時] コード一致判定
            → QTimer.singleShot(300ms)
                → ChordProgressionWidget.advance_to_next()
                    → current_chord_changed
                        → MainWindow._on_progression_chord_changed()
                            → StaffWidget.set_chord_notes()

ChordListWidget.chord_selected
    → MainWindow._on_chord_selected()
        → StaffWidget.set_chord_notes()      (単一モードのみ)

QButtonGroup.idToggled
    → MainWindow._on_mode_changed()
        → 表示切替 + 五線譜更新
```

---

## データフロー

```
MIDIキーボード
    │ (ハードウェア)
    ↓
MidiListener [別スレッド]
    │ note_on / note_off シグナル (Qt クロススレッドキュー)
    ↓
MidiHandler [メインスレッド]
    │ active_notes_changed シグナル (set[int])
    ↓
MainWindow
    ├─→ StaffWidget (描画)
    └─→ コード一致判定 → ChordProgressionWidget (進行)
```

---

## テスト方針

- GUI を伴うテスト (`StaffWidget`) は `QApplication` を 1 インスタンス生成して描画をトリガー
- `paintEvent` の無限ループ防止は `QTimer` + タイムアウト検出で確認
- MIDI接続を必要とするテストは `get_input_ports()` の戻り値のリスト型確認のみ（デバイス非依存）
- データ永続化テストは `tempfile` を使って本番データを汚染しない
