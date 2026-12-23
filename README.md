<p align="center"><img src="docs/images/banner.png" alt="GridTile — 열려 있는 창만 세어 격자로 정리, 한 번 더 누르면 그 자리에서 회전" width="100%"/></p>

<h1 align="center">GridTile — 윈도우 원버튼 격자 정리</h1>

<p align="center">
  <a href="README.md">한국어</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.es.md">Español</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows-0ea5e9" alt="Platform: Windows"/>
  <img src="https://img.shields.io/badge/license-Proprietary-22d3ee" alt="License: Proprietary"/>
  <img src="https://img.shields.io/badge/admin-not%20required-b026d3" alt="No admin required"/>
  <a href="https://github.com/sovit79/gridtile/releases"><img src="https://img.shields.io/github/v/release/sovit79/gridtile?color=FF8C1A&label=release" alt="Release"/></a>
</p>

Windows 11이 우클릭 *창 나란히 정렬* 메뉴를 없앴고, 상시 타이링 매니저(GlazeWM, komorebi, FancyZones)는 데스크톱을 영구히 재구성한다. GridTile은 그 중간이다 — **창은 자유롭게 두고, 버튼을 누르는 순간에만** 지금 열려 있는 창 개수 그대로 격자에 맞춘다. 3개면 3칸, 4개면 2×2, 5개면 3+2. 빈칸이 없다. 한 번 더 누르면 **같은 격자가 그 자리에서 90° 회전**하고, 더블클릭하면 최대화/최소화 상태까지 그대로 되돌아온다.

> **💜 응원은 $1로** — 설치 파일은 이 저장소 [릴리스](https://github.com/sovit79/gridtile/releases)에서 **누구나 무료로** 내려받을 수 있다. 써 보고 만족했다면 [Microsoft Store에서 $1 구매](https://apps.microsoft.com/detail/9P6PKGV0WQ3Z)로 응원해 줬으면 좋겠다. *(스토어 목록은 승인 완료 후 활성 — 기능은 동일, 구매는 오직 개발과 업데이트의 원동력.)*

- 홈페이지: https://gridtile.xyz (7개 언어) · GitHub Pages 미러: https://sovit79.github.io/gridtile/
- 개인정보 처리방침: https://gridtile.xyz/privacy.html (수집 0 — 계정·분석·네트워크 호출 없음)
- 릴리스(설치 파일, 무료): https://github.com/sovit79/gridtile/releases
- 자매 앱: [IconNest — 바탕화면 아이콘 자동 분류·정리](https://github.com/sovit79/iconnest)

## ☕ 후원 (Solana)

```
7ezFFRe8fvEPPFySXcgUZoh9sHWN7De7gDCEVceVgDGm
```

SOL·USDC·USDT 모두 이 주소 하나로 받는다 (SPL 네트워크). **SPL 외 네트워크로 보내면 회수 불가**이며, 이 주소와 다른 주소를 요구하는 사람은 전부 사기다. 스토어 구매가 가장 좋은 후원, 코인은 그 다음이다.

## 스크린샷

<p align="center"><video src="https://github.com/user-attachments/assets/2e2ccd63-d535-4ebf-a110-fd29dfe94d88" width="900" controls muted loop></video></p>
<p align="center"><b>13개 창 → 한 번 누르면 자동으로 3열 격자 → 한 번 더 누르면 제자리 회전 → 더블클릭이면 원위치.</b> 빈칸 없이, 지금 열려 있는 창 개수대로 나눕니다.</p>


<p align="center">영상이 재생되지 않으면 확장 프로그램(광고 차단 등)이 GitHub 에셋의 S3 리다이렉트를 막는 거야 — 시크릿 창이나 [직접 다운로드](https://sovit79.github.io/gridtile/media/gridtile-demo.mp4|mp4) / [mirror](https://github.com/sovit79/gridtile/releases/download/v1.3.8/gridtile-demo.mp4)</p>

<p align="center"><img src="docs/images/shot-tiled.png" alt="5개 창을 3+2 격자로 타일링 (우상단 버튼 확인)" width="900"/></p>

| 한 번 더 눌러 그 자리에서 회전 (2×2 → 열/행 교환) | 4개 창 2×2 |
|---|---|
| <img src="docs/images/shot-flipped.png" alt="회전 후" width="460"/> | <img src="docs/images/shot-2x2.png" alt="2x2 격자" width="460"/> |
|---|---|
| <img src="docs/images/shot-13-tiled.png" alt="13개 창 자동 분할" width="460"/> | <img src="docs/images/shot-13-flipped.png" alt="13개 창 회전" width="460"/> |

## 한 버튼 계약

플로팅 버튼이 제품의 전부다. 규칙은 의도적으로 밋밋하다.

| 화면 상태 | 누르면 |
| --- | --- |
| 창이 자유롭게 겹쳐 있음 | 개수 모양 격자로 타일링 (`2x2H`) |
| 타일링됨, 창 개수 그대로 | **같은 영역 안에서 격자를 90° 회전** (`2x2H → 2x2V`): 2개는 나란히 ⇄ 위아래, 4개는 셀을 유지하고 자리만 맞바꿈, 5개는 3+2가 2+2+1로 |
| 창을 열거나 닫았음 | 새 개수에 맞춰 다시 분할 |
| 더블클릭 | 첫 누르기 이전의 플로팅 좌표·최대화·최소화 상태를 전부 복원 |

처음 누르기의 창→셀 배정은 체인 동안 고정된다. 중간에 z-순서나 포커스가 바뀌어도 되돌리면 각 창이 원래 셀로 돌아온다. 버튼은 포커스된 창이 있는 모니터의 **최소화 버튼 바로 왼쪽**에 도킹한다.

| 동작 | 방법 |
| --- | --- |
| 타일링 / 회전 | 버튼 클릭 · 트레이 왼쪽 클릭 · `Win+Ctrl+G` |
| 전체 되돌리기 | 버튼 더블클릭 · 트레이 *Undo* · `Win+Ctrl+Shift+G` |
| 레이아웃 전환 (balanced ⇄ uniform) | 트레이 · `Win+Ctrl+Shift+T` |
| 적용 모니터 지정 | 트레이 → *Tile on:* (포커스 화면 → 전체 → #1 → #2 … 순환) |
| 셀 순서 변경 | 버튼 우클릭 · 트레이 |
| 버튼 이동/숨김 | 드래그 · 트레이 *Show floating button* |

핫키를 다른 프로그램이 점유하면 GridTile은 포기하지 않는다 — 대체 키 목록을 돌아 처음 빈 키를 바인딩하고 토스트로 알려준다.

## 설치

**Windows 10/11, 관리자 불필요, 상시 훅 없음.**

```powershell
# 방법 1 (권장): 릴리스 설치 파일 — python 불필요
# GitHub Releases에서 GridTile-Setup-1.3.8.exe 내려받아 실행 (per-user, 제거도 깔끔)

# 방법 2: 소스에서 (Python 3.9+, 의존성은 Pillow 하나)
git clone https://github.com/sovit79/gridtile.git
cd gridtile
pip install pillow
python -m gridtile

# 부팅 시 자동 시작
python scripts\autostart.py            # 등록 (--remove 로 해제)
```

## 이 PC에서 검증한 것 (성공 판정은 결과물로만)

| 주장 | 통과 조건 | 관측 (2026-12-08) |
| --- | --- | --- |
| 74개 단위 테스트 | `python scripts\test.py` 전부 통과 | `74 passed, 0 failed` |
| 실창 왕복 | `scripts\flipcheck.py`·`clicktest.py` — 타일→회전→원복→체인 되돌리기 실제 Win32 좌표로 검증 | PASS, 단계별 스크린샷 `%APPDATA%\GridTile` |
| 격자가 창 개수를 정확히 따름 | 1–12개 셀 모양 테이블 (`scripts\shapes.py`) + 세로/울트라와이드 어댑션 | 5개→3+2, 세로 모니터 1080×1920에서 3개→3행 확인 |
| 프리즈 안전 | 모든 이동에 `SWP_ASYNCWINDOWPOS` — 응답 없는 앱이 전체 작업을 멈추지 않음 | 코드 리뷰 + clicktest |
| 스토어 패키지 | `GridTile_1.3.7.x64.msix` makeappx 스키마 통과 + Partner Center 업로드·유효성 검사 (기존 runFullTrust 근거 유지) | 12-08 (절차 `STORE.md`) |

## 동작 구조

```
gridtile/
  layout.py    순수 기하: n개 창 -> n개 셀 (Win32 없음, 단위 테스트)
  winutil.py   ctypes Win32: 열거·필터·측정·이동
  engine.py    선택·순서·스냅샷(undo)·이동
  hotkeys.py   전용 메시지 스레드의 RegisterHotKey
  winbuttons.py 타일링된 창마다 캡션 버튼 (z-밴드 유지, topmost 아님)
  app.py       배선·워커 큐·CLI
```

- **상시 훅 없음** — 창을 감시하지 않는다. 모든 상태는 버튼 눌림 시점에만 읽힌다.
- **DPI 정확** — per-monitor-v2 인지. 125%/150%·혼합 DPI 멀티 모니터에서 격자가 정확하다.
- **진짜 필터링** — 셸 인프라·툴 윈도우·다른 가상데스크톱의 cloaked 창·위젯·팝업은 스타일/클래스/프로세스/DWM cloak로 제외.
- **정확한 undo** — 타일 전 각 창의 이전 rect + 최대화/최소화 플래그를 기록, 근사가 아니라 복원.
- **설정** `%APPDATA%\GridTile\config.json` — 잘못된 값은 기본값으로 폴백, 오타로 앱이 죽지 않는다.

자세한 설정표·CLI·트러블슈팅·비교표는 [README.en.md](README.en.md)에 전부 있다 (동일 코드, 원문 영문 상세판).

## 라이선스

독점 라이선스(All rights reserved) — 소스는 열람·참고용으로만 공개한다. 복사·수정·재배포·재판매·파생물 제작은 서면 허가 없이 금지한다. 스토어 구매는 선택적인 응원이다.
