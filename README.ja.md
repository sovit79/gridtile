<p align="center"><img src="docs/images/banner.png" alt="GridTile — 開いた窓の数だけ数えてグリッド化、再押下でその場回転" width="100%"/></p>

<h1 align="center">GridTile — Windows ワンボタン整列</h1>

<p align="center">
  <a href="README.md">한국어</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.es.md">Español</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows-0ea5e9" alt="プラットフォーム: Windows"/>
  <img src="https://img.shields.io/badge/license-Proprietary-22d3ee" alt="ライセンス: Proprietary"/>
  <img src="https://img.shields.io/badge/admin-not%20required-b026d3" alt="管理者権限不要"/>
  <a href="https://github.com/sovit79/gridtile/releases"><img src="https://img.shields.io/github/v/release/sovit79/gridtile?color=FF8C1A&label=release" alt="リリース"/></a>
</p>

Windows 11 は右クリックの *ウィンドウを並べて表示* を廃止し、常駐型タイラー（GlazeWM、komorebi、FancyZones）はデスクトップを恒久再構成する。GridTile はその中間 — **押した瞬間だけ**、開いている窓の数きりのグリッドに整列する。3枚→3分割、4枚→2×2、5枚→3+2、空きセルなし。再押下で**同じグリッドがその場で90°回転**、ダブルクリックで最大化・最小化まで復元。

> **💜 サポートは $0.99** — インストーラーは[リリース](https://github.com/sovit79/gridtile/releases)で**誰でも無料**。気に入ったら [Store の $0.99 購入](https://apps.microsoft.com/detail/9P6PKGV0WQ3Z)で応援を。*(機能同一、購入は開発とアップデートの原資。)*

- ホーム: https://gridtile.xyz (7言語) · Pages: https://sovit79.github.io/gridtile/
- プライバシー: https://gridtile.xyz/privacy.html (収集ゼロ — 通信・分析なし)
- リリース（インストーラー、無料）: https://github.com/sovit79/gridtile/releases
- 姉妹アプリ: [IconNest — アイコン自動分類・整列](https://github.com/sovit79/iconnest)

## ☕ サポート (Solana)

```
7ezFFRe8fvEPPFySXcgUZoh9sHWN7De7gDCEVceVgDGm
```

SOL・USDC・USDT ともこの1住所で受信（SPL）。**SPL 以外への送金は回収不能**。別の住所を要求する者は全員詐欺です。

## スクリーンショット

<p align="center"><video src="https://github.com/user-attachments/assets/2e2ccd63-d535-4ebf-a110-fd29dfe94d88" width="900" controls muted loop></video></p>
<p align="center"><b>13ウィンドウ → 一押しで自動グリッド → もう一押しでその場で回転 → ダブルクリックで完全復元。開いている数だけ、余白なしに分けます。</b></p>


<p align="center">再生されない場合は拡張（広告ブロック等）がGitHubアセットのS3リダイレクトを遮断しています — シークレットタブか [直接ダウンロード](https://sovit79.github.io/gridtile/media/gridtile-demo.mp4|mp4) / [mirror](https://github.com/sovit79/gridtile/releases/download/v1.3.8/gridtile-demo.mp4)</p>

<p align="center"><img src="docs/images/shot-tiled.png" alt="5枚を3+2グリッドにタイリング（右上のボタン）" width="900"/></p>

| 再押下でその場回転（2×2→列/行入替） | 4枚を2×2 |
|---|---|
| <img src="docs/images/shot-flipped.png" alt="回転後" width="460"/> | <img src="docs/images/shot-2x2.png" alt="2x2グリッド" width="460"/> |
|---|---|
| <img src="docs/images/shot-13-tiled.png" alt="13ウィンドウを自動分割" width="460"/> | <img src="docs/images/shot-13-flipped.png" alt="回転後（13ウィンドウ）" width="460"/> |

## ワンボタンの契約

フローティングボタンが製品のすべて。ルールは意図的に単純。

| 画面の状態 | 押すと |
| --- | --- |
| 窓が自由に重なる | 枚数どおりのグリッドへ（`2x2H`） |
| タイリング済み・枚数不変 | **同じ領域で90°回転**（`2x2H → 2x2V`）: 2枚は横⇄縦、4枚は場所入替、5枚は3+2→2+2+1 |
| 窓を開いた/閉じた | 新しい枚数で再分割 |
| ダブルクリック | 押下前の座標・最大化・最小化をすべて復元 |

初回押下の窓→セル割当はチェーン中固定。z 順やフォーカスが揺れても undo で元のセルへ戻る。ボタンはフォーカス窓のモニターで**最小化ボタンの左**にドッキング。

| 操作 | 方法 |
| --- | --- |
| タイリング / 回転 | ボタン · トレイ左クリック · `Win+Ctrl+G` |
| 完全Undo | ダブルクリック · トレイ *Undo* · `Win+Ctrl+Shift+G` |
| レイアウト切替（balanced ⇄ uniform） | トレイ · `Win+Ctrl+Shift+T` |
| タイル対象モニターの指定 | トレイ → *Tile on:*（フォーカス中 → 全画面 → #1 → #2 … の順に切替） |
| セル順序変更 | ボタン右クリック · トレイ |
| 移動/非表示 | ドラッグ · トレイ *Show floating button* |

ホットキーが占有されても代替キーを順に試し、最初の空きをバインドしてトーストで通知。

## インストール

**Windows 10/11、管理者不要、常駐フックなし。**

```powershell
# 推奨: GitHub Releases の GridTile-Setup-1.3.6.exe を実行（Python 不要・per-user）
# ソースから（Python 3.9+、依存は Pillow のみ）
git clone https://github.com/sovit79/gridtile.git
cd gridtile
pip install pillow
python -m gridtile

python scripts\autostart.py   # 自動開始の登録（--remove で解除）
```

## このPCで検証した事項（成否は成果物のみで判定）

| 主張 | 合格条件 | 観測（2026-12-08） |
| --- | --- | --- |
| 74本のユニットテスト | `python scripts\test.py` 全通過 | `74 passed, 0 failed` |
| 実ウィンドウ往復 | `flipcheck.py`·`clicktest.py` でタイリング→回転→復元→Undoを実Win32座標で検証 | PASS。段階別スクショ: `%APPDATA%\GridTile` |
| 枚数を exactly 追従 | 1–12枚の形状表（`shapes.py`）+ 縦長/ウルトラワイド適応 | 5枚→3+2、縦1080×1920で3枚→3行 |
| フリーズ安全 | 全移動に `SWP_ASYNCWINDOWPOS` — 無応答窓が全体を止めない | コードレビュー + clicktest |
| ストアパッケージ | msix が makeappx 通過、test-sign で導入→起動→clicktest PASS | 12-07（手順は `STORE.md`） |

## 構成

```
gridtile/
  layout.py     純幾何: n窓 -> nセル（Win32なし・テスト対象）
  winutil.py    ctypes Win32: 列挙·フィルタ·計測·移動
  engine.py     選択·順序·スナップショット(undo)·移動
  hotkeys.py    専用メッセージスレッドで RegisterHotKey
  winbuttons.py タイル窓のキャプションボタン（z-バンド維持・topmost ではない）
  app.py        配線·ワーカーキュー·CLI
```

- **常駐フックなし** — 監視せず、状態は押下瞬間だけ読む。
- **DPI 精確** — per-monitor-v2。125%/150%・混在環境でも正確。
- **厳密なフィルタ** — シェル・ツール窓・他VDの cloaked 窓・ウィジェット・ポップアップを style/class/process/DWM cloak で除外。
- **正確な undo** — 旧 rect と最大化/最小化フラグを記録、近似でなく復元。
- **設定** `%APPDATA%\GridTile\config.json` — 不正値はフォールバック、タイプミスで落ちない。

詳細（設定表・CLI・トラブルシューティング）は [README.en.md](README.en.md) の英語版に。

## ライセンス

独占ライセンス（All rights reserved）— ソースは閲覧・参照用としてのみ公開しています。コピー・改変・再配布・再販売・派生作品の作成には事前の書面による許可が必要です。ストアでの購入は任意の応援です。
