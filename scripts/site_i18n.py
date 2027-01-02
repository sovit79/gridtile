"""Generate the localized GridTile landing pages (site/gridtile.{lang}.html).

site/gridtile.html is the static English page; this script renders the six
localized pages (ko, ja, zh, de, fr, es) from the shared TEMPLATE below plus
the per-language strings in T, and ensures the English page carries the
hreflang alternates and language switcher (idempotent).
Run: python scripts/site_i18n.py
"""
from __future__ import annotations

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")

# code: (language-switcher label, og:locale, <html lang> attribute)
LANGS = {
    "ko": ("한국어", "ko-KR", "ko"),
    "ja": ("日本語", "ja-JP", "ja"),
    "zh": ("中文", "zh-CN", "zh-CN"),
    "de": ("Deutsch", "de-DE", "de"),
    "fr": ("Français", "fr-FR", "fr"),
    "es": ("Español", "es-ES", "es"),
}

T = {
"ko": {
 "title": "GridTile — 윈도우 11 원버튼 창 그리드",
 "desc": "GridTile은 흩어진 창을 클릭 한 번으로 균등한 그리드에 배열하는 윈도우 11 유틸리티입니다. 모든 창 제목 표시줄 버튼: 배열, 가로·세로 전환, 되돌리기. GitHub 무료 배포 — Microsoft Store에서도 이용 가능(가격은 스토어에서 확인).",
 "h1a": "모든 창을, 완벽한 그리드로.",
 "h1b": "클릭 한 번.",
 "sub": "GridTile은 모든 윈도우 11 제목 표시줄에 작은 그리드 버튼을 넣습니다. 클릭하면 흩어진 창이 균등한 레이아웃으로 정렬되고, 다시 클릭하면 가로·세로가 전환되며, 더블클릭하면 원래대로 돌아갑니다.",
 "cta": "GridTile 무료 다운로드",
 "cta2": "작동 방식 보기",
 "cta_store": "Microsoft Store에서 가격 확인",
 "h_features": "버튼 하나로 충분한 이유",
 "f": [["⊞","모든 창에 캡션 버튼","윈도우 11 스타일의 그리드 아이콘이 최소화 버튼 바로 왼쪽에 자리하며 창을 따라다니고 라이트·다크 테마에 자동 대응합니다."],
       ["⇄","재배치가 아닌 전환","창 2개는 분할 방향만 바뀌고, 4개는 칸을 유지한 채 위치를 교환하며, 5개 이상은 새 그리드로 재분할됩니다."],
       ["⟲","연쇄 되돌리기","더블클릭하면 클릭 체인 전체가 되돌아가 모든 창이 시작 위치와 크기로 돌아옵니다."],
       ["🖥","멀티 모니터 지원","모니터마다 방향 상태가 따로 저장되어 세로 화면·혼합 DPI·모니터별 범위를 모두 지원합니다."],
       ["⌨","키보드 우선","단축키: Win+Ctrl+G 배열, Win+Ctrl+Shift+G 되돌리기, Win+Ctrl+Shift+T 레이아웃 전환(이미 사용 중이면 Alt+Shift+T)."],
       ["🔒","요청할 때만","셸 상주 후크도, 상시 동작도, 데이터 수집도 없습니다. 트레이에서 호출할 때까지 대기합니다."]],
 "h_how": "작동 방식",
 "steps": ["제목 표시줄의 그리드 버튼을 클릭 — 해당 모니터의 배열 가능한 모든 창이 균등한 그리드에 배치됩니다.","다시 클릭 — 레이아웃이 가로⇄세로로 전환되고 칸 위치는 그대로입니다.","세 번째 클릭 — 다시 전환을 되돌립니다.","더블클릭 — 클릭 체인 전체가 취소되어 원래 데스크톱이 복원됩니다."],
 "who": "누구를 위한 앱인가",
 "who_p": "에디터와 터미널 여러 개를 나란히 쓰는 개발자, 대시보드와 브라우저를 함께 보는 분석가, “제발 이 창들을 고르게 배치했으면” 해 본 모든 사용자. 윈도우 10(1809 / 빌드 17763 이상) 또는 윈도우 11, 64비트, 마이크로소프트 스토어 설치, 계정별 라이선스.",
 "h_faq": "FAQ",
 "faq": [["맘대로 창을 움직이지 않나요?","아니요. 버튼 클릭이나 단축키를 누를 때만 배열하며 자동 배열은 없습니다."],
        ["전체 화면 게임과 대화창은?","툴 윈도우, 대화창, 배열 불가 표면은 자동으로 건너뛰고 일반 앱 창만 그리드에 참여합니다."],
        ["가격은 얼마인가요?","GitHub에서 무료로 내려받을 수 있습니다. <a href=\"https://apps.microsoft.com/detail/9P6PKGV0WQ3Z\">Microsoft Store 버전</a>은 프로젝트를 유지하기 위한 선택지입니다. 가격은 Microsoft Store 페이지에서 확인하세요."],
        ["데이터를 모으나요?","전혀 없습니다. 분석 도구도, 계정도, 앱발 네트워크 통신도 없습니다. 개인정보처리방침을 확인하세요."]],
 "privacy_link": "개인정보처리방침",
 "foot": "© 2026 GridTile",
 "alt": "어두운 데스크톱의 3x2 균등 그리드에 배열된 여섯 개의 창. 각 제목 표시줄 최소화 버튼 옆에 GridTile 버튼이 보입니다.",
 "figcap": "창 13개, 클릭 한 번: 자동 격자 → 그 자리 회전 → 더블클릭 원위치. 1.3.8부터 대상 모니터도 고릅니다.",
 "extra_css": "body{word-break:keep-all;overflow-wrap:anywhere}\n",
},
"ja": {
 "title": "GridTile — Windows 11 のワンクリック整列",
 "desc": "GridTile は散らばったウィンドウをワンクリックで均等なグリッドに整列させる Windows 11 ユーティリティです。タイトルバーのボタンで整列・反転・取り消し。GitHub で無料配布中 — Microsoft Store でも配信中（価格はストアで確認）。",
 "h1a": "すべてのウィンドウを、完璧なグリッドに。",
 "h1b": "ワンクリックで。",
 "sub": "GridTile は Windows 11 のすべてのタイトルバーに小さなグリッドボタンを追加します。クリックで散らばったウィンドウが均等なレイアウトに整列。もう一度クリックで行と列を反転、ダブルクリックで元に戻ります。",
 "cta": "GridTile を無料ダウンロード",
 "cta2": "使い方を見る",
 "cta_store": "Microsoft Store で価格を見る",
 "h_features": "ボタン1つで十分な理由",
 "f": [["⊞","すべてのウィンドウにキャプションボタン","Windows 11 スタイルのグリッドアイコンが最小化ボタンの左に常駐。ウィンドウに追従し、ライト/ダークテーマに自動対応します。"],
       ["⇄","並べ替えず、反転だけ","ウィンドウ2つは分割方向の入れ替え。4つはセルを維持したまま位置交換。5つ以上は新しいグリッドに再分割。"],
       ["⟲","チェーン取り消し","ダブルクリックでクリック連鎖全体を巻き戻し。すべてのウィンドウが開始時の位置に戻ります。"],
       ["🖥","マルチモニター対応","モニターごとに方向状態を保持。縦型・混在DPIの環境でも正しく動作します。"],
       ["⌨","キーボード対応","ホットキー: Win+Ctrl+G 整列、Win+Ctrl+Shift+G 取り消し、Win+Ctrl+Shift+T レイアウト切替（使用中なら Alt+Shift+T）。"],
       ["🔒","必要なときだけ","シェルへの常設フックなし、常時動作なし、データ収集なし。トレイに待機し、指示があるまで動きません。"]],
 "h_how": "使い方",
 "steps": ["タイトルバーのグリッドボタンをクリック — そのモニターのすべての整列対象ウィンドウが均等なグリッドにスナップ。","もう一度クリック — レイアウトが行⇄列で反転し、セルの位置は変わりません。","3回目のクリック — 反転を戻します。","ダブルクリック — クリック連鎖全体を取り消し、元の状態に復元。"],
 "who": "対象ユーザー",
 "who_p": "エディタとターミナルを並べる開発者、ダッシュボードとブラウザを並べる分析担当者、「このウィンドウを整列させたい」と呟いたことがあるすべての方。Windows 10 (1809 / build 17763 以降) または Windows 11 (64-bit)、Microsoft Store 配布、アカウント単位ライセンス。",
 "h_faq": "FAQ",
 "faq": [["勝手にウィンドウを動かしませんか？","いいえ。ボタンまたはホットキーを押したときだけ整列します。自動配置は一切行いません。"],
        ["全画面ゲームやダイアログは？","ツールウィンドウ・ダイアログ・整列不可の表面は自動的にスキップされます。通常のアプリウィンドウのみグリッドに参加します。"],
        ["価格は？","GitHub では無料です。<a href=\"https://apps.microsoft.com/detail/9P6PKGV0WQ3Z\">Microsoft Store 版</a>はプロジェクト維持のための選択肢です。価格は Microsoft Store のページで確認できます。トライアル・返金・更新はストアが処理します。"],
        ["データ収集は？","まったくありません。アナリティクスなし、アカウントなし、アプリからの通信なし。プライバシーポリシーをご確認ください。"]],
 "privacy_link": "プライバシーポリシー",
 "foot": "© 2026 GridTile",
 "alt": "暗いデスクトップの3×2グリッドに整列した6つのウィンドウ。各タイトルバーに最小化ボタン隣のグリッドボタンが表示されています。",
 "figcap": "13ウィンドウを一押し：自動グリッド→その場で反転→ダブルクリックで復元。1.3.8から対象モニターも選択できます。",
 "extra_css": "",
},
"zh": {
 "title": "GridTile — Windows 11 一键窗口网格",
 "desc": "GridTile 用一次点击把杂乱的窗口排列成均匀网格。每个标题栏都有按钮：排列、行列翻转、撤销。GitHub 免费下载 — Microsoft Store 也已上架（价格请在商店页面查看）。",
 "h1a": "所有窗口，完美网格。",
 "h1b": "一次点击。",
 "sub": "GridTile 在每个 Windows 11 标题栏中加入一个小小的网格按钮。点击后，杂乱的窗口立即排成整齐的布局——再次点击切换行列方向，双击撤销。",
 "cta": "免费下载 GridTile",
 "cta2": "查看用法",
 "cta_store": "在 Microsoft Store 查看价格",
 "h_features": "一个按钮就够了",
 "f": [["⊞","每个窗口都有标题栏按钮","Windows 11 风格的网格图标位于最小化按钮左侧，跟随窗口层级，自动适配浅色/深色主题。"],
       ["⇄","翻转，而不是重排","两个窗口切换分屏方向；四个窗口保持格子位置互换；五个以上重新划分网格。"],
       ["⟲","链式撤销","双击撤销整个点击链——所有窗口回到最初的位置和大小。"],
       ["🖥","多显示器感知","每个显示器保存独立的方向状态，支持竖屏与混合 DPI。"],
       ["⌨","键盘优先","快捷键：Win+Ctrl+G 排列，Win+Ctrl+Shift+G 撤销，Win+Ctrl+Shift+T 切换布局（被占用时用 Alt+Shift+T）。"],
       ["🔒","仅按需运行","不常驻钩子、不自动排列、不收集数据。它在系统托盘待命，直到你按下按钮。"]],
 "h_how": "使用方法",
 "steps": ["点击标题栏的网格按钮——该显示器上所有可排列窗口进入均匀网格。","再次点击——布局在水平⇄垂直之间翻转，格子位置不变。","第三次点击——翻回原方向。","双击——撤销整条点击链，恢复你原来的桌面。"],
 "who": "适合谁",
 "who_p": "编辑器加三个终端的开发者、仪表盘加浏览器的分析师、以及任何说过“真希望这些窗口整齐一点”的人。Windows 10（1809 / build 17763 或更高）或 Windows 11（64 位），Microsoft Store 发售，按账户授权。",
 "h_faq": "FAQ",
 "faq": [["它会擅自移动窗口吗？","不会。只有点击按钮或按快捷键时才会排列，绝不自动布局。"],
        ["全屏游戏和对话框呢？","工具窗口、对话框与不可排列的表面会自动跳过，只有普通应用窗口参与网格。"],
        ["价格是多少？","GitHub 上永久免费。<a href=\"https://apps.microsoft.com/detail/9P6PKGV0WQ3Z\">Microsoft Store 版</a>用于维持项目——具体价格请在 Microsoft Store 页面查看。试用、退款和更新均由商店处理。"],
        ["收集数据吗？","完全不。无分析、无账户、无网络请求。详见隐私政策。"]],
 "privacy_link": "隐私政策",
 "foot": "© 2026 GridTile",
 "alt": "深色桌面上六个窗口排成 3×2 均匀网格；每个标题栏在最小化按钮旁显示 GridTile 按钮。",
 "figcap": "13 个窗口，一键：自动成格、原地翻转、双击还原。1.3.8 起还可选定目标屏幕。",
 "extra_css": "",
},
"de": {
 "title": "GridTile — Ein-Klick-Fensterraster für Windows 11",
 "desc": "GridTile ordnet verstreute Fenster mit einem Klick in ein gleichmäßiges Raster. Button in jeder Titelleiste: anordnen, drehen, rückgängig machen. Kostenlos auf GitHub — auch im Microsoft Store erhältlich (Preis dort).",
 "h1a": "Alle Fenster, perfektes Raster.",
 "h1b": "Ein Klick.",
 "sub": "GridTile setzt einen kleinen Raster-Button in jede Windows-11-Titelleiste. Ein Klick ordnet alle Fenster in ein gleichmäßiges Layout — nochmal klicken dreht Zeilen und Spalten, Doppelklick macht alles rückgängig.",
 "cta": "GridTile kostenlos herunterladen",
 "cta2": "So funktioniert's",
 "cta_store": "Preis im Microsoft Store ansehen",
 "h_features": "Warum ein Button genügt",
 "f": [["⊞","Titelleisten-Button in jedem Fenster","Windows-11-Stil neben dem Minimieren-Button, folgt dem Fenster und passt sich hellen/dunklen Themes an."],
       ["⇄","Drehen statt neu würfeln","Zwei Fenster tauschen die Splittrichtung. Vier Fenster tauschen nur die Positionen in denselben Zellen. Fünf+ werden neu aufgeteilt."],
       ["⟲","Kettiges Rückgängig","Doppelklick rollt die gesamte Klick-Kette zurück — jedes Fenster ist wieder an seinem Ausgangspunkt."],
       ["🖥","Mehrmonitor-fähig","Jeder Monitor behält seinen eigenen Orientierungszustand; Hochformat und gemischtes DPI werden unterstützt."],
       ["⌨","Tastatur zuerst","Hotkeys: Win+Ctrl+G anordnen, Win+Ctrl+Shift+G zurück, Win+Ctrl+Shift+T Layout wechseln (bei Konflikt Alt+Shift+T)."],
       ["🔒","Nur auf Abruf","Keine Dauer-Hooks, nichts Statisches, keine Datensammlung. Liegt in der Tray-Bar und wartet."]],
 "h_how": "So funktioniert's",
 "steps": ["Raster-Button in der Titelleiste klicken — alle kachelbaren Fenster des Monitors rastern gleichmäßig.","Nochmal klicken — das Layout dreht horizontal ⇄ vertikal, die Zellen bleiben.","Dritter Klick — zurück drehen.","Doppelklick — die ganze Kette wird rückgängig gemacht."],
 "who": "Für wen",
 "who_p": "Entwickler mit Editor und drei Terminals, Analysten mit Dashboards und Browser — alle, die schon „wären diese Fenster doch nur gleichmäßig“ gesagt haben. Windows 10 (1809 / Build 17763) oder neuer bzw. Windows 11, 64-Bit, Microsoft Store, Lizenz pro Konto.",
 "h_faq": "FAQ",
 "faq": [["Verschiebt es Fenster unaufgefordert?","Nein. Nur bei Klick oder Hotkey — niemals automatisch."],
        ["Vollbildspiele und Dialoge?","Tool-Fenster, Dialoge und nicht kachelbare Flächen werden automatisch übersprungen."],
        ["Was kostet es?","Kostenlos auf GitHub, dauerhaft. Die <a href=\"https://apps.microsoft.com/detail/9P6PKGV0WQ3Z\">Microsoft-Store-Version</a> hält das Projekt am Leben — den aktuellen Preis finden Sie im Store-Eintrag. Testversion, Rückerstattung und Updates laufen über den Store."],
        ["Werden Daten gesammelt?","Keine. Kein Analytics, kein Konto, kein Netzwerktraffic der App. Siehe Datenschutz."]],
 "privacy_link": "Datenschutz",
 "foot": "© 2026 GridTile",
 "alt": "Sechs Fenster in einem gleichmäßigen 3×2-Raster auf einem dunklen Desktop; in jeder Titelleiste der GridTile-Button neben dem Minimieren-Button.",
 "figcap": "13 Fenster, ein Klick: automatisches Raster, Drehung an Ort und Stelle, Doppelklick stellt alles wieder her. Seit 1.3.8 wählbar: welcher Monitor.",
 "extra_css": "",
},
"fr": {
 "title": "GridTile — grille de fenêtres en un clic pour Windows 11",
 "desc": "GridTile aligne vos fenêtres dispersées en une grille régulière d'un seul clic. Bouton dans chaque barre de titre : aligner, retourner, annuler. Gratuit sur GitHub — également disponible sur le Microsoft Store (voir le prix).",
 "h1a": "Toutes les fenêtres, une grille parfaite.",
 "h1b": "Un clic.",
 "sub": "GridTile ajoute un petit bouton grille dans chaque barre de titre Windows 11. Un clic aligne toutes les fenêtres en une grille régulière — un nouveau clic retourne lignes et colonnes, double-clic annule tout.",
 "cta": "Télécharger GridTile gratuitement",
 "cta2": "Comment ça marche",
 "cta_store": "Voir le prix sur le Microsoft Store",
 "h_features": "Pourquoi un bouton suffit",
 "f": [["⊞","Un bouton dans chaque barre de titre","Icône de grille style Windows 11 à gauche du bouton réduire, suit la fenêtre et s'adapte aux thèmes clair/sombre."],
       ["⇄","Retourner, pas remélanger","Deux fenêtres : la direction change. Quatre : les cellules restent, les fenêtres s'échangent. Cinq et plus : nouvelle grille."],
       ["⟲","Annulation en chaîne","Double-cliquez pour défaire toute la chaîne de clics — chaque fenêtre retrouve sa place."],
       ["🖥","Multi-écran","Chaque moniteur garde son propre état d'orientation ; format portrait et DPI mixtes pris en charge."],
       ["⌨","Clavier d'abord","Raccourcis : Win+Ctrl+G aligner, Win+Ctrl+Shift+G annuler, Win+Ctrl+Shift+T parcourir (si occupé, Alt+Shift+T)."],
       ["🔒","À la demande seulement","Aucun hook permanent, rien d'intrusif, aucune donnée collectée. Attend dans la barre d'état."]],
 "h_how": "Comment ça marche",
 "steps": ["Cliquez le bouton grille d'une barre de titre — toutes les fenêtres alignables du moniteur se mettent en grille.","Cliquez encore — la grille se retourne horizontal ⇄ vertical sans changer de cellule.","Troisième clic — retour.","Double-clic — toute la chaîne est annulée."],
 "who": "Pour qui",
 "who_p": "Développeurs avec éditeur et trois terminaux, analystes avec tableaux de bord et navigateur, tous ceux qui ont rêvé de fenêtres « juste bien alignées ». Windows 10 (1809 / build 17763) ou version ultérieure, ou Windows 11, 64 bits, Microsoft Store, licence par compte.",
 "h_faq": "FAQ",
 "faq": [["Déplace-t-il les fenêtres sans demander ?","Non. Uniquement au clic ou au raccourci, jamais automatiquement."],
        ["Jeux plein écran et boîtes de dialogue ?","Fenêtres outils, dialogues et surfaces non alignables sont ignorés automatiquement."],
        ["Combien ça coûte ?","Gratuit sur GitHub, pour toujours. La <a href=\"https://apps.microsoft.com/detail/9P6PKGV0WQ3Z\">version Microsoft Store</a> fait vivre le projet — consultez sa fiche pour le prix actuel. Essai, remboursement et mises à jour sont gérés par le Store."],
        ["Collecte de données ?","Aucune. Pas d'analytics, pas de compte, aucun réseau depuis l'app. Voir la politique de confidentialité."]],
 "privacy_link": "Confidentialité",
 "foot": "© 2026 GridTile",
 "alt": "Six fenêtres alignées en grille 3×2 sur un bureau sombre ; le bouton GridTile apparaît dans chaque barre de titre à côté de réduire.",
 "figcap": "13 fenêtres, un clic : grille automatique, retournement sur place, double-clic pour tout restaurer. Depuis la 1.3.8, l'écran cible se choisit.",
 "extra_css": "",
},
"es": {
 "title": "GridTile — cuadrícula de ventanas con un clic para Windows 11",
 "desc": "GridTile ordena ventanas dispersas en una cuadrícula uniforme con un clic. Botón en cada barra de título: ordenar, girar, deshacer. Gratis en GitHub — también disponible en Microsoft Store (ver precio).",
 "h1a": "Todas las ventanas, cuadrícula perfecta.",
 "h1b": "Un clic.",
 "sub": "GridTile coloca un pequeño botón de cuadrícula en cada barra de título de Windows 11. Un clic ordena todas las ventanas en una cuadrícula uniforme — otro clic intercambia filas y columnas, doble clic deshace todo.",
 "cta": "Descargar GridTile gratis",
 "cta2": "Cómo funciona",
 "cta_store": "Ver precio en Microsoft Store",
 "h_features": "Por qué un botón basta",
 "f": [["⊞","Botón en cada barra de título","Glifo estilo Windows 11 junto al botón minimizar, sigue a la ventana y se adapta a temas claros/oscuros."],
       ["⇄","Girar, no barajar","Dos ventanas cambian la dirección del split. Cuatro mantienen celdas e intercambian posiciones. Cinco o más se redividen."],
       ["⟲","Deshacer en cadena","Doble clic revierte toda la cadena de clics: cada ventana vuelve a su sitio."],
       ["🖥","Multi-monitor","Cada monitor conserva su propio estado de orientación; soporta vertical y DPI mixto."],
       ["⌨","Teclado primero","Atajos: Win+Ctrl+G ordenar, Win+Ctrl+Shift+G deshacer, Win+Ctrl+Shift+T ciclar (si está ocupado, Alt+Shift+T)."],
       ["🔒","Solo cuando pides","Sin hooks permanentes, nada invasivo, cero datos. Espera en la bandeja hasta que lo llames."]],
 "h_how": "Cómo funciona",
 "steps": ["Haz clic en el botón de la barra de título — todas las ventanas ordenables del monitor entran en una cuadrícula uniforme.","Clic de nuevo — la cuadrícula gira horizontal ⇄ vertical sin mover las celdas.","Tercer clic — girar de vuelta.","Doble clic — se deshace toda la cadena; tu escritorio original vuelve."],
 "who": "Para quién",
 "who_p": "Desarrolladores con editor y tres terminales, analistas con dashboards y navegador, cualquiera que haya dicho «ojalá estas ventanas estuvieran parejas». Windows 10 (1809 / build 17763) o posterior, o Windows 11, 64 bits, Microsoft Store, licencia por cuenta.",
 "h_faq": "FAQ",
 "faq": [["¿Mueve ventanas sin preguntar?","No. Solo al clic o atajo; jamás ordena automáticamente."],
        ["¿Juegos a pantalla completa y diálogos?","Las ventanas de herramienta, diálogos y superficies no ordenables se omiten automáticamente."],
        ["¿Cuánto cuesta?","Gratis en GitHub, siempre. La <a href=\"https://apps.microsoft.com/detail/9P6PKGV0WQ3Z\">versión de Microsoft Store</a> mantiene el proyecto: consulta en su ficha el precio actual. Prueba, reembolso y actualizaciones los gestiona la tienda."],
        ["¿Recoge datos?","Ninguno. Sin analítica, sin cuentas, sin red desde la app. Consulta la política de privacidad."]],
 "privacy_link": "Privacidad",
 "foot": "© 2026 GridTile",
 "alt": "Seis ventanas en una cuadrícula uniforme 3×2 en un escritorio oscuro; cada barra de título muestra el botón GridTile junto a minimizar.",
 "figcap": "13 ventanas, un pulsado: rejilla automática, giro en su sitio y doble clic para devolverlo todo. Desde la 1.3.8 también eliges qué pantalla.",
 "extra_css": "",
},}

SWITCH_CLASS = "lang-switch"

HEAD_CSS = """
.lang-switch{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;
  font-size:.85rem;margin:0 0 8px}
.lang-switch a{color:var(--dim);text-decoration:none;padding:2px 6px;border-radius:6px}
.lang-switch a:hover{color:var(--tx)}
.lang-switch a[aria-current="page"]{color:var(--acc);border:1px solid var(--line)}
"""


def build_switcher(current: str) -> str:
    en_cur = ' aria-current="page"' if current == "en" else ""
    parts = [f'<a href="/gridtile.html"{en_cur}>English</a>']
    for code, (label, _, _) in LANGS.items():
        cur = ' aria-current="page"' if code == current else ""
        parts.append(f'<a href="/gridtile.{code}.html"{cur}>{label}</a>')
    return (f'<nav class="{SWITCH_CLASS}" aria-label="Language">'
            + " · ".join(parts) + "</nav>")


def hreflang_block(canonical_lang: str) -> str:
    lines = ['<link rel="alternate" hreflang="x-default" href="https://gridtile.xyz/gridtile.html">',
             '<link rel="alternate" hreflang="en" href="https://gridtile.xyz/gridtile.html">']
    for code in LANGS:
        href = f"https://gridtile.xyz/gridtile.{code}.html"
        lines.append(f'<link rel="alternate" hreflang="{code}" href="{href}">')
    return "\n".join(lines)


TEMPLATE = """<!DOCTYPE html>
<html lang="@@LANGCODE@@">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>@@TITLE@@</title>
<meta name="description" content="@@DESC@@">
<link rel="canonical" href="@@CANON@@">
<link rel="alternate" hreflang="x-default" href="https://gridtile.xyz/gridtile.html">
<link rel="alternate" hreflang="en" href="https://gridtile.xyz/gridtile.html">
<link rel="alternate" hreflang="ko" href="https://gridtile.xyz/gridtile.ko.html">
<link rel="alternate" hreflang="ja" href="https://gridtile.xyz/gridtile.ja.html">
<link rel="alternate" hreflang="zh-CN" href="https://gridtile.xyz/gridtile.zh.html">
<link rel="alternate" hreflang="de" href="https://gridtile.xyz/gridtile.de.html">
<link rel="alternate" hreflang="fr" href="https://gridtile.xyz/gridtile.fr.html">
<link rel="alternate" hreflang="es" href="https://gridtile.xyz/gridtile.es.html">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#0d1117">
<meta property="og:type" content="website">
<meta property="og:title" content="@@TITLE@@">
<meta property="og:description" content="@@DESC@@">
<meta property="og:image" content="https://gridtile.xyz/assets/hero.png">
<meta property="og:locale" content="@@OGLOCALE@@">
<link rel="icon" href="/assets/icon-64.png" sizes="64x64" type="image/png">
<style>
:root{
  --bg:#0d1117; --panel:#151b24; --panel2:#1a2230; --line:#2b3648;
  --tx:#e6edf3; --dim:#9aa7b8; --acc:#4cc2ff; --acc2:#a374ff;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;font-family:"Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;
  background:linear-gradient(180deg,#0d1117 0%,#101725 55%,#141b2c 100%);color:var(--tx);
  line-height:1.65}
a{color:var(--acc)}
.skip{position:absolute;left:-999px;top:0;background:var(--acc);color:#04131f;padding:.6em 1em;z-index:9}
.skip:focus{left:8px;top:8px}
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.wrap{max-width:1060px;margin:0 auto;padding:0 22px}
header{position:sticky;top:0;background:rgba(13,17,23,.82);backdrop-filter:blur(10px);
  border-bottom:1px solid var(--line);z-index:5}
nav{display:flex;align-items:center;gap:22px;padding:14px 0;flex-wrap:wrap;row-gap:6px}
.logo{display:flex;align-items:center;gap:10px;font-weight:700;font-size:1.12rem;color:var(--tx);text-decoration:none}
.logo img{width:30px;height:30px;border-radius:8px}
nav .links{margin-left:auto;display:flex;gap:20px;flex-wrap:wrap;min-width:0}
nav a.link{color:var(--dim);text-decoration:none;font-size:.95rem}
nav a.link:hover{color:var(--tx)}
.btn{display:inline-block;padding:.72em 1.5em;border-radius:10px;text-decoration:none;font-weight:600}
.btn-primary{background:var(--acc);color:#052033}
.btn-primary:hover{background:#6fd0ff}
.btn-ghost{border:1px solid var(--line);color:var(--tx)}
.btn-ghost:hover{border-color:var(--acc)}
.hero{text-align:center;padding:72px 0 30px}
.hero h1{font-size:clamp(2.1rem,5vw,3.2rem);line-height:1.15;margin:0 0 18px;font-weight:750}
.hero h1 .g{background:linear-gradient(90deg,var(--acc),var(--acc2));-webkit-background-clip:text;
  background-clip:text;color:transparent}
.hero p.sub{color:var(--dim);font-size:1.18rem;max-width:640px;margin:0 auto 30px}
.cta{display:flex;gap:14px;justify-content:center;flex-wrap:wrap}
.shot{margin:44px auto 10px;max-width:960px}
.shot img{width:100%;height:auto;border-radius:14px;border:1px solid var(--line);
  box-shadow:0 24px 70px rgba(0,0,0,.5)}
section{padding:56px 0}
h2{font-size:1.7rem;margin:0 0 26px;font-weight:700}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.grid2{display:grid;grid-template-columns:repeat(2,1fr);gap:18px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:22px}
.card h3{margin:.2em 0 .5em;font-size:1.08rem}
.card p{margin:0;color:var(--dim);font-size:.97rem}
.ic{font-size:1.5rem;line-height:1;color:var(--acc)}
kbd{background:var(--panel2);border:1px solid var(--line);border-bottom-width:2px;
  border-radius:6px;padding:.1em .45em;font-family:Consolas,monospace;font-size:.9em;color:var(--tx)}
ol.steps{padding-left:1.3em;color:var(--dim)}
ol.steps b{color:var(--tx)}
details{border:1px solid var(--line);border-radius:12px;padding:14px 18px;background:var(--panel);margin-bottom:10px}
summary{cursor:pointer;font-weight:600}
details p{color:var(--dim);margin:.7em 0 0}
footer{border-top:1px solid var(--line);padding:30px 0 44px;color:var(--dim);font-size:.92rem}
footer .row{display:flex;gap:18px;flex-wrap:wrap;align-items:center}
@media (max-width:820px){.grid3,.grid2{grid-template-columns:1fr}.hero{padding-top:48px}}


.lang-switch{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;
  font-size:.85rem;margin:0 0 8px}
.lang-switch a{color:var(--dim);text-decoration:none;padding:2px 6px;border-radius:6px}
.lang-switch a:hover{color:var(--tx)}
.lang-switch a[aria-current="page"]{color:var(--acc);border:1px solid var(--line)}
@@EXTRA_CSS@@</style>

<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:site_name" content="sovit79">
<link rel="alternate" type="application/rss+xml" title="sovit79 blog" href="/feed.xml">
<meta name="twitter:title" content="@@TITLE@@">
<meta name="twitter:description" content="@@DESC@@">
<meta name="twitter:image" content="https://gridtile.xyz/assets/hero.png">
<script type="application/ld+json">
{
 "@context": "https://schema.org",
 "@graph": [
  {
   "@type": "WebSite",
   "@id": "https://gridtile.xyz/#website",
   "url": "https://gridtile.xyz/",
   "name": "sovit79 — Apps & tools",
   "inLanguage": "en",
   "publisher": {
    "@id": "https://gridtile.xyz/#person"
   }
  },
  {
   "@type": "Person",
   "@id": "https://gridtile.xyz/#person",
   "name": "sovit79",
   "url": "https://github.com/sovit79",
   "sameAs": [
    "https://github.com/sovit79",
    "https://x.com/kjin_han"
   ]
  }
 ]
}
</script>
<script type="application/ld+json">
{
 "@context": "https://schema.org",
 "@type": "BreadcrumbList",
 "itemListElement": [
  {
   "@type": "ListItem",
   "position": 1,
   "name": "Home",
   "item": "https://gridtile.xyz/"
  },
  {
   "@type": "ListItem",
   "position": 2,
   "name": "GridTile",
   "item": "@@CANON@@"
  }
 ]
}
</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header>
  <div class="wrap">
    <nav aria-label="Main">
      <a class="logo" href="/gridtile.html"><img src="/assets/icon-64.png" alt="">GridTile</a>
      <div class="links">
        <a class="link" href="#features">@@H_FEATURES@@</a>
        <a class="link" href="#how">@@H_HOW@@</a>
        <a class="link" href="#faq">FAQ</a>
        <a class="link" href="/privacy.html">@@PRIVACY@@</a>
      </div>
    </nav>
  </div>
</header>
<main id="main">
  <div class="wrap">
    @@SWITCH@@
    <div class="hero">
      <h1>@@H1A@@<br><span class="g">@@H1B@@</span></h1>
      <p class="sub">@@SUB@@</p>
      <div class="cta">
        <a class="btn btn-primary" href="https://github.com/sovit79/gridtile/releases/latest">@@CTA@@</a>
        <a class="btn btn-ghost" href="#how">@@CTA2@@</a>
        <a class="btn btn-ghost" href="https://apps.microsoft.com/detail/9P6PKGV0WQ3Z">@@CTA_STORE@@</a>
      </div>
      <figure class="shot" style="margin-inline:auto">
        <img src="/assets/hero.png" width="1600" height="1000" alt="@@ALT@@">
      </figure>
      <figure class="shot" style="margin-inline:auto">
        <video controls muted loop playsinline preload="metadata" poster="/assets/grid13-poster.v3.png" width="1600"
               style="width:100%;height:auto;border-radius:14px;border:1px solid var(--line,#333);display:block">
          <source src="/assets/gridtile-demo.mp4" type="video/mp4">
        </video>
        <figcaption>@@FIGCAP@@</figcaption>
      </figure>
    </div>
    <section id="features" aria-labelledby="h-features"><h2 id="h-features">@@H_FEATURES@@</h2>
      <div class="grid3">
@@CARDS@@
      </div>
    </section>
    <section id="how" aria-labelledby="h-how"><h2 id="h-how">@@H_HOW@@</h2>
      <div class="grid2">
        <div class="card"><ol class="steps">
@@STEPS@@
        </ol></div>
        <div class="card"><h3>@@WHO@@</h3><p>@@WHO_P@@</p></div>
      </div>
    </section>
    <section id="faq" aria-labelledby="h-faq"><h2 id="h-faq">@@H_FAQ@@</h2>
@@FAQS@@
    </section>
  </div>
</main>
<footer>
  <div class="wrap">
    <div class="row">
      <span>@@FOOT@@</span>
    <a href="/blog/">Blog</a>
      <a class="link" href="/privacy.html">@@PRIVACY@@</a>
      <a class="link" href="https://github.com/sovit79">Contact</a>
    </div>
  </div>
</footer>

<div class="share" data-share></div>
<script src="/assets/share.js?v=2" defer></script>
<script src="/assets/coupang-banner.js?v=5" defer></script>
</body>
</html>
"""


def render(lang: str) -> str:
    d = T[lang]
    _, locale, html_lang = LANGS[lang]
    cards = "\n".join(
        f'        <div class="card"><div class="ic">{ic}</div><h3>{h}</h3>\n'
        f'          <p>{p}</p></div>' for ic, h, p in d["f"])
    steps = "\n".join(f"            <li>{s}</li>" for s in d["steps"])
    faqs = "\n".join(
        f'      <details><summary>{q}</summary>\n'
        f'        <p>{a}</p></details>' for q, a in d["faq"])
    html = TEMPLATE
    for key, val in {
        "@@LANGCODE@@": html_lang,
        "@@TITLE@@": d["title"],
        "@@DESC@@": d["desc"],
        "@@CANON@@": f"https://gridtile.xyz/gridtile.{lang}.html",
        "@@OGLOCALE@@": locale.replace("-", "_"),
        "@@SWITCH@@": build_switcher(lang),
        "@@H_FEATURES@@": d["h_features"],
        "@@H_HOW@@": d["h_how"],
        "@@H_FAQ@@": d["h_faq"],
        "@@PRIVACY@@": d["privacy_link"],
        "@@H1A@@": d["h1a"],
        "@@H1B@@": d["h1b"],
        "@@SUB@@": d["sub"],
        "@@CTA_STORE@@": d["cta_store"],
        "@@CTA2@@": d["cta2"],
        "@@CTA@@": d["cta"],
        "@@ALT@@": d["alt"],
        "@@FIGCAP@@": d["figcap"],
        "@@CARDS@@": cards,
        "@@STEPS@@": steps,
        "@@WHO@@": d["who"],
        "@@WHO_P@@": d["who_p"],
        "@@FAQS@@": faqs,
        "@@EXTRA_CSS@@": d["extra_css"],
        "@@FOOT@@": d["foot"],
    }.items():
        html = html.replace(key, val)
    return html


def main() -> None:
    for lang in LANGS:
        out = os.path.join(SITE, f"gridtile.{lang}.html")
        with open(out, "w", encoding="utf-8", newline="") as fh:
            fh.write(render(lang))
        print("wrote", out)

    # English page: keep hreflang + switcher present (idempotent, no-op when already there)
    en_path = os.path.join(SITE, "gridtile.html")
    eng = open(en_path, encoding="utf-8").read()
    if SWITCH_CLASS not in eng:
        inject = hreflang_block("en") + "\n<style>" + HEAD_CSS + "</style>"
        eng = eng.replace("</head>", inject + "\n</head>")
        sw = build_switcher("en")
        eng = eng.replace('<div class="hero">', sw + '\n    <div class="hero">')
        with open(en_path, "w", encoding="utf-8", newline="") as fh:
            fh.write(eng)
        print("updated gridtile.html")


if __name__ == "__main__":
    main()
