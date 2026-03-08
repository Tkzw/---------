# コード覚えるゲーム

MIDIキーボードを使って和音（コード）を学習・練習するデスクトップアプリケーションです。

---

## 機能一覧

- **五線譜表示** — ト音記号と五線譜にコードの音符を表示
- **MIDIキーボード入力** — 弾いた音を薄青色で五線譜上にリアルタイム表示
- **コードリスト** — 基音・コードタイプでフィルタリング可能
- **単一コードモード** — リストから選んだコードを表示して練習
- **コード進行モード** — コード進行を設定し、正しく弾くと自動で次へ進む
- **コード進行の保存/読込** — JSON ファイルに保存、タイトル付きで複数管理
- **音名表示 ON/OFF** — 音符横に音名（C, E, G など）を表示・非表示

---

## ディレクトリ構成

```
コード覚えるゲーム/
├── main.py                 # エントリーポイント（起動スクリプト）
├── requirements.txt        # 依存ライブラリ
├── pytest.ini              # テスト設定
├── README.md               # このファイル
│
├── src/                    # ソースコード
│   ├── main_window.py          # メインウィンドウ
│   ├── midi_handler.py         # MIDI入力処理
│   ├── staff_widget.py         # 五線譜描画ウィジェット
│   ├── chord_list_widget.py    # コードリストウィジェット
│   ├── chord_progression_widget.py  # コード進行ウィジェット
│   ├── settings_dialog.py      # MIDI設定ダイアログ
│   └── data/
│       ├── chords.json         # コード定義データ
│       └── progressions.json   # 保存済みコード進行データ
│
├── tests/                  # テストコード
│   ├── test_midi_handler.py
│   ├── test_staff_widget.py
│   ├── test_chord_list.py
│   └── test_chord_progression.py
│
└── doc/                    # ドキュメント
    ├── manual.md               # ユーザーマニュアル
    ├── architecture.md         # アーキテクチャ説明
    └── chords_format.md        # コード定義JSONのフォーマット仕様
```

---

## セットアップ

### 前提条件

- Python 3.12 以上（3.14 で動作確認済み）
- Windows 10/11
- MIDIキーボード（オプション）

### インストール

```powershell
# 1. 仮想環境の作成
py -m venv venv

# 2. 仮想環境の有効化
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1

# 3. 依存ライブラリのインストール
pip install -r requirements.txt
```

---

## 起動方法

```powershell
python main.py
```

---

## テストの実行

```powershell
python -m pytest
```

全59件のテストが実行されます。

---

## 依存ライブラリ

| ライブラリ | バージョン | 用途 |
|---|---|---|
| PyQt6 | 6.10+ | GUI フレームワーク |
| mido | 1.3+ | MIDI メッセージ処理 |
| python-rtmidi | 1.5+ | MIDI デバイス入出力 |

---

## 詳細ドキュメント

- [ユーザーマニュアル](doc/manual.md)
- [アーキテクチャ説明](doc/architecture.md)
- [コード定義フォーマット](doc/chords_format.md)

---

## ライセンス

MIT License
