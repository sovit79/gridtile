"""Generate localized versions of the GridTile landing page.

Produces site/index.{lang}.html for ja, zh, de, fr, es from the same markup
used by the English page, plus a language switcher injected into every page
(including index.html itself, once, idempotently) and hreflang alternates.
Run: python scripts/site_i18n.py
"""
from __future__ import annotations

import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")

LANGS = {
    "ko": ("한국어", "ko-KR"),
    "ja": ("日本語", "ja-JP"),
    "zh": ("中文", "zh-CN"),
    "de": ("Deutsch", "de-DE"),
    "fr": ("Français", "fr-FR"),
    "es": ("Español", "es-ES"),
}

T = {

"ko": {
 "title": "GridTile — 윈도우 11 원버튼 창 그리드",
 "desc": "GridTile은 흩어진 창을 클릭 한 번으로 균등한 그리드에 배열하는 윈도우 11 유틸리티입니다. 모든 창 제목 표시줄 버튼: 배열, 가로·세로 전환, 되돌리기. 마이크로소프트 스토어 $0.99.",
 "h1a": "모든 창을, 완벽한 그리드로.",
 "h1b": "클릭 한 번.",
 "sub": "GridTile은 모든 윈도우 11 제목 표시줄에 작은 그리드 버튼을 넣습니다. 클릭하면 흩어진 창이 균등한 레이아웃으로 정렬되고, 다시 클릭하면 가로·세로가 전환되며, 더블클릭하면 원래대로 돌아갑니다.",
 "cta": "GridTile 구매 — $0.99",
 "cta2": "작동 방식 보기",
 "h_features": "버튼 하나로 충분한 이유",
 "f": [["⊞","모든 창에 캡션 버튼","윈도우 11 스타일의 그리드 글자가 최소화 버튼 바로 왼쪽에 자리하며 창을 따라다니고 라이트·다크 테마에 자동 대응합니다."],
       ["⇄","재배치가 아닌 전환","창 2개는 분할 방향만 바뀌고, 4개는 칸을 유지한 채 위치를 교환하며, 5개 이상은 새 그리드로 재분할됩니다."],
       ["⟲","연쇄 되돌리기","더블클릭하면 클릭 체인 전체가 되돌아가 모든 창이 시작 위치와 크기로 돌아옵니다."],
       ["🖥","멀티 모니터 지원","모니터마다 방향 상태가 따로 저장되어 세로 화면·혼합 DPI·모니터별 범위를 모두 지원합니다."],
       ["⌨","키보드 우선","단축키: Win+Ctrl+G 배열, Win+Ctrl+Shift+G 되돌리기, Alt+Shift+T 레이아웃 전환."],
       ["🔒","요청할 때만","셸 상주 후크도, 상시 동작도, 데이터 수집도 없습니다. 트레이에서 호출할 때까지 대기합니다."]],
 "h_how": "작동 방식",
 "steps": ["제목 표시줄의 그리드 버튼을 클릭 — 해당 모니터의 배열 가능한 모든 창이 균등한 그리드에 배치됩니다.","다시 클릭 — 레이아웃이 가로⇄세로로 전환되고 칸 위치는 그대로입니다.","세 번째 클릭 — 다시 전환을 되돌립니다.","더블클릭 — 클릭 체인 전체가 취소되어 원래 데스크톱이 복원됩니다."],
 "who": "누구를 위한 앱인가",
 "who_p": "에디터와 터미널 여러 개를 나란히 쓰는 개발자, 대시보드와 브라우저를 함께 보는 분석가, \u201c제발 이 창들을 고르게 배치했으면\u201d 해 본 모든 사용자. 윈도우 11 64비트, 마이크로소프트 스토어 설치, 계정별 라이선스.",
 "h_faq": "자주 묻는 질문",
 "faq": [["맘대로 창을 움직이지 않나요?","아니요. 버튼 클릭이나 단축키를 누를 때만 배열하며 자동 배열은 없습니다."],
        ["전체 화면 게임과 대화창은?","툴 윈도우, 대화창, 배열 불가 표면은 자동으로 건너뛰고 일반 앱 창만 그리드에 참여합니다."],
        ["가격은 왜 $0.99인가요?","프로젝트를 유지할 만큼의 값이고, 불평하는 것보다 사는 게 빠릅니다. 체험·환불·업데이트는 스토어가 처리합니다."],
        ["데이터를 모으나요?","전혀 없습니다. 분석 도구도, 계정도, 앱발 네트워크 통신도 없습니다. 개인정보처리방침을 확인하세요."]],
 "privacy_link": "개인정보처리방침",
 "foot": "© 2026 GridTile",
 "alt": "어두운 데스크톱의 3x2 균등 그리드에 배열된 여섯 개의 창. 각 제목 표시줄 최소화 버튼 옆에 GridTile 버튼이 보입니다.",
},
"ja": {
 "title": "GridTile — Windows 11 のワンクリック整列",
 "desc": "GridTile は散らばったウィンドウをワンクリックで均等なグリッドに整列させる Windows 11 ユーティリティです。タイトルバーのボタンで整列・反転・取り消し。Microsoft Store で $0.99。",
 "h1a": "すべてのウィンドウを、完璧なグリッドに。",
 "h1b": "ワンクリックで。",
 "sub": "GridTile は Windows 11 のすべてのタイトルバーに小さなグリッドボタンを追加します。クリックで散らばったウィンドウが均等なレイアウトに整列。もう一度クリックで行と列を反転、ダブルクリックで元に戻ります。",
 "cta": "GridTile を入手 — $0.99",
 "cta2": "使い方を見る",
 "h_features": "ボタン1つで十分な理由",
 "f": [["⊞","すべてのウィンドウにキャプションボタン","Windows 11 スタイルのグリッドglyphが最小化ボタンの左に常駐。ウィンドウに追従し、ライト/ダークテーマに自動対応します。"],
       ["⇄","並べ替えず、反転だけ","ウィンドウ2つは分割方向の入れ替え。4つはセルを維持したまま位置交換。5つ以上は新しいグリッドに再分割。"],
       ["⟲","チェーン取り消し","ダブルクリックでクリック連鎖全体を巻き戻し。すべてのウィンドウが開始時の位置に戻ります。"],
       ["🖥","マルチモニター対応","モニターごとに方向状態を保持。縦型・混在DPIの環境でも正しく動作します。"],
       ["⌨","キーボード対応","ホットキー: Win+Ctrl+G 整列、Win+Ctrl+Shift+G 取り消し、Alt+Shift+T レイアウト切替。"],
       ["🔒","必要なときだけ","シェルへの常設フックなし、常時動作なし、データ収集なし。トレイに待機し、指示があるまで動きません。"]],
 "h_how": "使い方",
 "steps": ["タイトルバーのグリッドボタンをクリック — そのモニターのすべての整列対象ウィンドウが均等なグリッドにスナップ。","もう一度クリック — レイアウトが行⇄列で反転し、セルの位置は変わりません。","3回目のクリック — 反転を戻します。","ダブルクリック — クリック連鎖全体を取り消し、元の状態に復元。"],
 "who": "対象ユーザー",
 "who_p": "エディタとターミナルを並べる開発者、ダッシュボードとブラウザを並べる分析担当者、「このウィンドウを整列させたい」と呟いたことがあるすべての方。Windows 11 (64-bit)、Microsoft Store 配布、アカウント単位ライセンス。",
 "h_faq": "FAQ",
 "faq": [["勝手にウィンドウを動かしませんか？","いいえ。ボタンまたはホットキーを押したときだけ整列します。自動配置は一切行いません。"],
        ["全画面ゲームやダイアログは？","ツールウィンドウ・ダイアログ・整列不可の表面は自動的にスキップされます。通常のアプリウィンドウのみグリッドに参加します。"],
        ["価格は？","$0.99 です。プロジェクト継続に十分な金額で、不満を言うより買うほうが早い価格です。トライアル・返金・更新はストアが処理します。"],
        ["データ収集は？","まったくありません。アナリティクスなし、アカウントなし、アプリからの通信なし。プライバシーポリシーをご確認ください。"]],
 "privacy_link": "プライバシーポリシー",
 "foot": "© 2026 GridTile",
 "alt": "暗いデスクトップの3×2グリッドに整列した6つのウィンドウ。各タイトルバーに最小化ボタン隣のグリッドボタンが表示されています。",
},
"zh": {
 "title": "GridTile — Windows 11 一键窗口网格",
 "desc": "GridTile 用一次点击把杂乱的窗口排列成均匀网格。每个标题栏都有按钮：排列、行列翻转、撤销。Microsoft Store 售价 $0.99。",
 "h1a": "所有窗口，完美网格。",
 "h1b": "一次点击。",
 "sub": "GridTile 在每个 Windows 11 标题栏中加入一个小小的网格按钮。点击后，杂乱的窗口立即排成整齐的布局——再次点击切换行列方向，双击撤销。",
 "cta": "获取 GridTile — $0.99",
 "cta2": "查看用法",
 "h_features": "一个按钮就够了",
 "f": [["⊞","每个窗口都有标题栏按钮","Windows 11 风格的网格图标位于最小化按钮左侧，跟随窗口层级，自动适配浅色/深色主题。"],
       ["⇄","翻转，而不是重排","两个窗口切换分屏方向；四个窗口保持格子位置互换；五个以上重新划分网格。"],
       ["⟲","链式撤销","双击撤销整个点击链——所有窗口回到最初的位置和大小。"],
       ["🖥","多显示器感知","每个显示器保存独立的方向状态，支持竖屏与混合 DPI。"],
       ["⌨","键盘优先","快捷键：Win+Ctrl+G 排列，Win+Ctrl+Shift+G 撤销，Alt+Shift+T 切换布局。"],
       ["🔒","仅按需运行","不常驻钩子、不自动排列、不收集数据。它在系统托盘待命，直到你按下按钮。"]],
 "h_how": "使用方法",
 "steps": ["点击标题栏的网格按钮——该显示器上所有可排列窗口进入均匀网格。","再次点击——布局在水平⇄垂直之间翻转，格子位置不变。","第三次点击——翻回原方向。","双击——撤销整条点击链，恢复你原来的桌面。"],
 "who": "适合谁",
 "who_p": "编辑器加三个终端的开发者、仪表盘加浏览器的分析师、以及任何说过“真希望这些窗口整齐一点”的人。Windows 11 (64 位)，Microsoft Store 发售，按账户授权。",
 "h_faq": "常见问题",
 "faq": [["它会擅自移动窗口吗？","不会。只有点击按钮或按快捷键时才会排列，绝不自动布局。"],
        ["全屏游戏和对话框呢？","工具窗口、对话框与不可排列的表面会自动跳过，只有普通应用窗口参与网格。"],
        ["为什么 $0.99？","足以维持项目，又比抱怨更快——直接买下即可。试用、退款和更新均由商店处理。"],
        ["收集数据吗？","完全不。无分析、无账户、无网络请求。详见隐私政策。"]],
 "privacy_link": "隐私政策",
 "foot": "© 2026 GridTile",
 "alt": "深色桌面上六个窗口排成 3×2 均匀网格；每个标题栏在最小化按钮旁显示 GridTile 按钮。",
},
"de": {
 "title": "GridTile — Ein-Klick-Fensterraster für Windows 11",
 "desc": "GridTile ordnet verstreute Fenster mit einem Klick in ein gleichmäßiges Raster. Button in jeder Titelleiste: anordnen, drehen, rückgängig machen. 0,99 $ im Microsoft Store.",
 "h1a": "Alle Fenster, perfektes Raster.",
 "h1b": "Ein Klick.",
 "sub": "GridTile setzt einen kleinen Raster-Button in jede Windows-11-Titelleiste. Ein Klick ordnet alle Fenster in ein gleichmäßiges Layout — nochmal klicken dreht Zeilen und Spalten, Doppelklick macht alles rückgängig.",
 "cta": "GridTile holen — 0,99 $",
 "cta2": "So funktioniert's",
 "h_features": "Warum ein Button genügt",
 "f": [["⊞","Titelleisten-Button in jedem Fenster","Windows-11-Stil neben dem Minimieren-Button, folgt dem Fenster und passt sich hellen/dunklen Themes an."],
       ["⇄","Drehen statt neu würfeln","Zwei Fenster tauschen die Splittrichtung. Vier Fenster tauschen nur die Positionen in denselben Zellen. Fünf+ werden neu aufgeteilt."],
       ["⟲","Kettiges Rückgängig","Doppelklick rollt die gesamte Klick-Kette zurück — jedes Fenster ist wieder an seinem Ausgangspunkt."],
       ["🖥","Mehrmonitor-fähig","Jeder Monitor behält seinen eigenen Orientierungszustand; Hochformat und gemischtes DPI werden unterstützt."],
       ["⌨","Tastatur zuerst","Hotkeys: Win+Ctrl+G anordnen, Win+Ctrl+Shift+G zurück, Alt+Shift+T Layout wechseln."],
       ["🔒","Nur auf Abruf","Keine Dauer-Hooks, nichts Statisches, keine Datensammlung. Liegt in der Tray-Bar und wartet."]],
 "h_how": "So funktioniert's",
 "steps": ["Raster-Button in der Titelleiste klicken — alle kachelbaren Fenster des Monitors rastern gleichmäßig.","Nochmal klicken — das Layout dreht horizontal ⇄ vertikal, die Zellen bleiben.","Dritter Klick — zurück drehen.","Doppelklick — die ganze Kette wird rückgängig gemacht."],
 "who": "Für wen",
 "who_p": "Entwickler mit Editor und drei Terminals, Analysten mit Dashboards und Browser — alle, die schon „wären diese Fenster doch nur gleichmäßig“ gesagt haben. Windows 11, 64-Bit, Microsoft Store, Lizenz pro Konto.",
 "h_faq": "FAQ",
 "faq": [["Verschiebt es Fenster unaufgefordert?","Nein. Nur bei Klick oder Hotkey — niemals automatisch."],
        ["Vollbildspiele und Dialoge?","Tool-Fenster, Dialoge und nicht kachelbare Flächen werden automatisch übersprungen."],
        ["Warum 0,99 $?","Genug, um das Projekt am Leben zu halten, und billiger als sich zu ärgern. Trial, Rückerstattung und Updates laufen über den Store."],
        ["Werden Daten gesammelt?","Keine. Kein Analytics, kein Konto, kein Netzwerktraffic der App. Siehe Datenschutz."]],
 "privacy_link": "Datenschutz",
 "foot": "© 2026 GridTile",
 "alt": "Sechs Fenster in einem gleichmäßigen 3×2-Raster auf einem dunklen Desktop; in jeder Titelleiste der GridTile-Button neben dem Minimieren-Button.",
},
"fr": {
 "title": "GridTile — grille de fenêtres en un clic pour Windows 11",
 "desc": "GridTile aligne vos fenêtres dispersées en une grille régulière d'un seul clic. Bouton dans chaque barre de titre : aligner, retourner, annuler. 0,99 $ sur le Microsoft Store.",
 "h1a": "Toutes les fenêtres, une grille parfaite.",
 "h1b": "Un clic.",
 "sub": "GridTile ajoute un petit bouton grille dans chaque barre de titre Windows 11. Un clic aligne toutes les fenêtres en une grille régulière — un nouveau clic retourne lignes et colonnes, double-clic annule tout.",
 "cta": "Obtenir GridTile — 0,99 $",
 "cta2": "Comment ça marche",
 "h_features": "Pourquoi un bouton suffit",
 "f": [["⊞","Un bouton dans chaque barre de titre","Glyph grille style Windows 11 à gauche du bouton réduire, suit la fenêtre et s'adapte aux thèmes clair/sombre."],
       ["⇄","Retourner, pas remélanger","Deux fenêtres : la direction change. Quatre : les cellules restent, les fenêtres s'échangent. Cinq et plus : nouvelle grille."],
       ["⟲","Annulation en chaîne","Double-cliquez pour défaire toute la chaîne de clics — chaque fenêtre retrouve sa place."],
       ["🖥","Multi-écran","Chaque moniteur garde son propre état d'orientation ; format portrait et DPI mixtes pris en charge."],
       ["⌨","Clavier d'abord","Raccourcis : Win+Ctrl+G aligner, Win+Ctrl+Shift+G annuler, Alt+Shift+T parcourir."],
       ["🔒","À la demande seulement","Aucun hook permanent, rien d'intrusif, aucune donnée collectée. Attend dans la barre d'état."]],
 "h_how": "Comment ça marche",
 "steps": ["Cliquez le bouton grille d'une barre de titre — toutes les fenêtres alignables du moniteur se mettent en grille.","Cliquez encore — la grille se retourne horizontal ⇄ vertical sans changer de cellule.","Troisième clic — retour.","Double-clic — toute la chaîne est annulée."],
 "who": "Pour qui",
 "who_p": "Développeurs avec éditeur et trois terminaux, analystes avec tableaux de bord et navigateur, tous ceux qui ont rêvé de fenêtres « juste bien alignées ». Windows 11 64 bits, Microsoft Store, licence par compte.",
 "h_faq": "FAQ",
 "faq": [["Déplace-t-il les fenêtres sans demander ?","Non. Uniquement au clic ou au raccourci, jamais automatiquement."],
        ["Jeux plein écran et boîtes de dialogue ?","Fenêtres outils, dialogues et surfaces non alignables sont ignorés automatiquement."],
        ["Pourquoi 0,99 $ ?","Assez pour faire vivre le projet, moins cher que de s'énerver. Essai, remboursement et mises à jour gérés par le Store."],
        ["Collecte de données ?","Aucune. Pas d'analytics, pas de compte, aucun réseau depuis l'app. Voir la politique de confidentialité."]],
 "privacy_link": "Confidentialité",
 "foot": "© 2026 GridTile",
 "alt": "Six fenêtres alignées en grille 3×2 sur un bureau sombre ; le bouton GridTile apparaît dans chaque barre de titre à côté de réduire.",
},
"es": {
 "title": "GridTile — cuadrícula de ventanas con un clic para Windows 11",
 "desc": "GridTile ordena ventanas dispersas en una cuadrícula uniforme con un clic. Botón en cada barra de título: ordenar, girar, deshacer. 0,99 $ en Microsoft Store.",
 "h1a": "Todas las ventanas, cuadrícula perfecta.",
 "h1b": "Un clic.",
 "sub": "GridTile coloca un pequeño botón de cuadrícula en cada barra de título de Windows 11. Un clic ordena todas las ventanas en una cuadrícula uniforme — otro clic intercambia filas y columnas, doble clic deshace todo.",
 "cta": "Conseguir GridTile — 0,99 $",
 "cta2": "Cómo funciona",
 "h_features": "Por qué un botón basta",
 "f": [["⊞","Botón en cada barra de título","Glifo estilo Windows 11 junto al botón minimizar, sigue a la ventana y se adapta a temas claros/oscuros."],
       ["⇄","Girar, no barajar","Dos ventanas cambian la dirección del split. Cuatro mantienen celdas e intercambian posiciones. Cinco o más se redividen."],
       ["⟲","Deshacer en cadena","Doble clic revierte toda la cadena de clics: cada ventana vuelve a su sitio."],
       ["🖥","Multi-monitor","Cada monitor conserva su propio estado de orientación; soporta vertical y DPI mixto."],
       ["⌨","Teclado primero","Atajos: Win+Ctrl+G ordenar, Win+Ctrl+Shift+G deshacer, Alt+Shift+T ciclar."],
       ["🔒","Solo cuando pides","Sin hooks permanentes, nada invasivo, cero datos. Espera en la bandeja hasta que lo llames."]],
 "h_how": "Cómo funciona",
 "steps": ["Haz clic en el botón de la barra de título — todas las ventanas ordenables del monitor entran en una cuadrícula uniforme.","Clic de nuevo — la cuadrícula gira horizontal ⇄ vertical sin mover las celdas.","Tercer clic — girar de vuelta.","Doble clic — se deshace toda la cadena; tu escritorio original vuelve."],
 "who": "Para quién",
 "who_p": "Desarrolladores con editor y tres terminales, analistas con dashboards y navegador, cualquiera que haya dicho «ojalá estas ventanas estuvieran parejas». Windows 11 64 bits, Microsoft Store, licencia por cuenta.",
 "h_faq": "FAQ",
 "faq": [["¿Mueve ventanas sin preguntar?","No. Solo al clic o atajo; jamás ordena automáticamente."],
        ["¿Juegos a pantalla completa y diálogos?","Las ventanas de herramienta, diálogos y superficies no ordenables se omiten automáticamente."],
        ["¿Por qué 0,99 $?","Suficiente para mantener el proyecto y más rápido que quejarse. Prueba, reembolso y actualizaciones los gestiona la tienda."],
        ["¿Recoge datos?","Ninguno. Sin analítica, sin cuentas, sin red desde la app. Consulta la política de privacidad."]],
 "privacy_link": "Privacidad",
 "foot": "© 2026 GridTile",
 "alt": "Seis ventanas en una cuadrícula uniforme 3×2 en un escritorio oscuro; cada barra de título muestra el botón GridTile junto a minimizar.",
},
}

SWITCH_CLASS = "lang-switch"


def build_switcher(current: str) -> str:
    en_href = "index.html" if current == "en" else f"index.{current}.html"
    en_cur = ' aria-current="page"' if current == "en" else ""
    parts = [f'<a href="/{en_href}"{en_cur}>English</a>']
    for code, (label, _) in LANGS.items():
        cur = ' aria-current="page"' if code == current else ""
        parts.append(f'<a href="/index.{code}.html"{cur}>{label}</a>')
    return (f'<nav class="{SWITCH_CLASS}" aria-label="Language">'
            + " · ".join(parts) + "</nav>")


HEAD_CSS = """
.lang-switch{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;
  font-size:.85rem;margin:0 0 8px}
.lang-switch a{color:var(--dim);text-decoration:none;padding:2px 6px;border-radius:6px}
.lang-switch a:hover{color:var(--tx)}
.lang-switch a[aria-current="page"]{color:var(--acc);border:1px solid var(--line)}
"""


def hreflang_block(canonical_lang: str) -> str:
    lines = ['<link rel="alternate" hreflang="x-default" href="https://gridtile.xyz/">',
             '<link rel="alternate" hreflang="en" href="https://gridtile.xyz/">']
    for code in LANGS:
        href = ("https://gridtile.xyz/" if code == "ko"
                else f"https://gridtile.xyz/index.{code}.html")
        lines.append(f'<link rel="alternate" hreflang="{code}" href="{href}">')
    return "\n".join(lines)


def render(lang: str) -> str:
    d = T[lang]
    cards = "\n".join(
        f'''        <div class="card"><div class="ic">{ic}</div><h3>{h}</h3>
          <p>{p}</p></div>''' for ic, h, p in d["f"])
    steps = "\n".join(f"            <li>{s}</li>" for s in d["steps"])
    faqs = "\n".join(
        f'''      <details><summary>{q}</summary>
        <p>{a}</p></details>''' for q, a in d["faq"])
    return f'''<!DOCTYPE html>
<html lang="{LANGS[lang][1].split('-')[0]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{d["title"]}</title>
<meta name="description" content="{d["desc"]}">
<link rel="canonical" href="{"https://gridtile.xyz/" if lang=="ko" else f"https://gridtile.xyz/index.{lang}.html"}">
{hreflang_block(lang)}
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#0d1117">
<meta property="og:type" content="website">
<meta property="og:title" content="{d["title"]}">
<meta property="og:description" content="{d["desc"]}">
<meta property="og:image" content="https://gridtile.xyz/assets/hero.png">
<meta property="og:locale" content="{LANGS[lang][1].replace('-', '_')}">
<link rel="icon" href="/assets/icon-64.png" sizes="64x64" type="image/png">
<style>{CSS}
{HEAD_CSS}</style>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header>
  <div class="wrap">
    <nav aria-label="Main">
      <a class="logo" href="/"><img src="/assets/icon-64.png" alt="">GridTile</a>
      <div class="links">
        <a class="link" href="#features">{d["h_features"]}</a>
        <a class="link" href="#how">{d["h_how"]}</a>
        <a class="link" href="#faq">FAQ</a>
        <a class="link" href="/privacy.html">{d["privacy_link"]}</a>
      </div>
    </nav>
  </div>
</header>
<main id="main">
  <div class="wrap">
    {build_switcher(lang)}
    <div class="hero">
      <h1>{d["h1a"]}<br><span class="g">{d["h1b"]}</span></h1>
      <p class="sub">{d["sub"]}</p>
      <div class="cta">
        <a class="btn btn-primary" href="https://apps.microsoft.com/detail/9P6PKGV0WQ3Z">{d["cta"]}</a>
        <a class="btn btn-ghost" href="#how">{d["cta2"]}</a>
      </div>
      <figure class="shot" style="margin-inline:auto">
        <img src="/assets/hero.png" width="1600" height="1000" alt="{d["alt"]}">
      </figure>
    </div>
    <section id="features" aria-labelledby="h-features"><h2 id="h-features">{d["h_features"]}</h2>
      <div class="grid3">
{cards}
      </div>
    </section>
    <section id="how" aria-labelledby="h-how"><h2 id="h-how">{d["h_how"]}</h2>
      <div class="grid2">
        <div class="card"><ol class="steps">
{steps}
        </ol></div>
        <div class="card"><h3>{d["who"]}</h3><p>{d["who_p"]}</p></div>
      </div>
    </section>
    <section id="faq" aria-labelledby="h-faq"><h2 id="h-faq">FAQ</h2>
{faqs}
    </section>
  </div>
</main>
<footer>
  <div class="wrap">
    <div class="row">
      <span>{d["foot"]}</span>
      <a class="link" href="/privacy.html">{d["privacy_link"]}</a>
      <a class="link" href="https://github.com/sovit79">Contact</a>
    </div>
  </div>
</footer>
</body>
</html>
'''


CSS = ""  # filled from the live index.html at runtime


def main() -> None:
    global CSS
    eng = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
    m = re.search(r"<style>(.*?)</style>", eng, re.S)
    CSS = m.group(1) if m else CSS

    for lang in LANGS:
        out = os.path.join(SITE, f"index.{lang}.html")
        open(out, "w", encoding="utf-8").write(render(lang))
        print("wrote", out)

    # inject hreflang + switcher into the English page (idempotent)
    if SWITCH_CLASS not in eng:
        inject = hreflang_block("en") + "\n<style>" + HEAD_CSS + "</style>"
        eng = eng.replace("</head>", inject + "\n</head>")
        sw = '<div class="wrap">' + build_switcher("en") + "</div>"
        eng = eng.replace('<div class="hero">', sw + '\n    <div class="hero">')
        open(os.path.join(SITE, "index.html"), "w", encoding="utf-8").write(eng)
        print("updated index.html")


if __name__ == "__main__":
    main()
