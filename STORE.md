# GridTile — Microsoft Store 판매 준비 (1달러)

이 파일은 Store 등록 절차를 "이미 끝난 것 / 사람이 해야 하는 것"으로 나눠
그대로 따라하면 올라가도록 쓴 체크리스트다. 2026-12-06 이 PC에서 패키징과
설치/실행 검증까지 실제로 마쳤다.

## 이미 준비된 것 (자동 검증 완료)

| 항목 | 값 | 검증 |
| --- | --- | --- |
| Store 패키지 | `build\GridTile_1.3.3.x64.msix` (25.9 MB, x64) | makeappx 스키마 통과 |
| 로컬 설치 테스트 | `GridTile_1.3.3.x64-testsigned.msix` | `Add-AppxPackage -AllowUnsigned` 설치 → `shell:AppsFolder\GridTile.WindowsTiler_kh022qxqf63qm!GridTile` 실행 → 버튼/핫키 창 생성 → `clicktest.py` PASS (타일→플립→원복→더블클릭 되돌리기) |
| 필터 (1.3.3) | `ms_store_only` 토글(트레이 메뉴 "Microsoft Store apps only") + `tile_allow`/`tile_block` 프로세스 목록 (%APPDATA%GridTilenfig.json) — MS 배포자 해시 8wekyb3d8bbwe 판별 |
| 일반 설치 프로그램 | `build\GridTile-Setup-1.3.3.exe` (19.4 MB, Inno) | /VERYSILENT 설치 → %LOCALAPPDATA%\Programs\GridTile 실행 PASS |
| 패키지 식별자 | Name=`GridTile.WindowsTiler`, Publisher=`CN=GridTile` | Partner Center에서 앱 이름을 **GridTile.WindowsTiler**로 예약하면 그대로 매칭 |
| 스토어 이미지 | `assets\store\` (44/150/310 로고 + 1920×1080 스크린샷 3종: tiled / flipped / grid) | vision QC 확인 (우상단 버튼 + 격자 선명) |
| 앱 동작 | 관리자 불필요, 데이터 수집 없음, 상시 훅 없음 | README의 How it works |

빌드 재생성:

```powershell
python scripts\build_exe.py                      # dist\GridTile
powershell -File scripts\build_msix.ps1          # unsigned .msix = 업로드용
powershell -File scripts\build_msix.ps1 -SelfSign  # + 로컬 테스트 서명본
"$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" installer\gridtile.iss
```

## 사람이 1번만 할 일: Partner Center 계정 (유료)

1. https://partner.microsoft.com → Sign in (개인 마이크로소프트 계정) →
   **Account setup** → Individual 선택 → 등록비 **$19 USD 일회성**.
   결제는 사용자 본인 카드로만 진행한다(대신 누르지 않는다).
2. Tax info: 한국 거주 개인 개발자면 W-8BEN 양식, 세율은 조세조약으로
   15% 수준. 사업자로 하면 사업자정보.
3. Payout: 계좌 등록(원화/달러 모두 가능, Store는 달러 정산 후 환전).

## 앱 등록 절차 (계정 생기면 30분)

1. Dashboard → **Overview → New product → Apps**.
2. Product name = **GridTile.WindowsTiler** (패키지 Identity Name과 동일해야
   업로드 시 자동 인식. 표시 이름(Display name)은 `GridTile - One-Button Window Grid`).
3. Store languages: English + Korean 추가.
4. **Packages** 탭에 `build\GridTile_1.3.3.x64.msix` 업로드.
   - 서명 없음 경고가 뜨면 "Continue" — Store가 자체 인증서로 재서명하므로
     EV 코드서명 인증서가 필요 없다.
5. **Properties**
   - Short description (≤50 chars): `One button. Tile windows, flip the grid, undo.`
   - Description (아래 문구 사용 가능):
     ```
     GridTile puts the old "Show windows side by side" back into Windows 11.

     • One button, top-right of your screen: every open window snaps into a
       grid that matches how many are open. 2 → side by side, 4 → 2x2, 5 → 3+2.
     • Press again: the grid turns sideways in place. Sides become stacked,
       the 2x2 swaps seats. No new zones, no empty slots.
     • A window opens or closes? The next press re-partitions automatically.
     • Double-click: everything flies back to exactly where it was, including
       minimized and maximized windows.

     It never watches your desktop, never hijacks the keyboard, never asks
     for admin. Settings live in one small JSON file. Hotkeys optional.
     ```
   - Screenshots: `assets\store\shot-tiled.png`, `shot-flipped.png`,
     `shot-grid.png` (1920×1080, Store 최소 720p 통과).
   - App icon은 패키지 내 로고로 자동.
6. **Age rating** — 간단한 설문(모두 "no") → 3+ 자동 산출.
7. **Privacy policy** — 개인신원정보/결제정보를 전혀 수집·전송하지 않으므로
   Store 요구상 URL은 선택. 제출 시 한 줄 선언:
   `GridTile does not collect, transmit, or store any personal information.
   All window management happens locally in memory.`
   (GitHub Pages 블로그가 있으니 원하면 그 URL을 privacy policy로 등록.)
8. **Pricing**
   - "Paid app: one-time payment" 선택.
   - **Microsoft Store 가격 티어에 정확히 $1.00은 없다.** $0.99 티어가 1달러와
     가장 가깝고 한국 매장에서 약 1,500원대로 표시된다. 더 받고 싶으면 $1.49.
   - 권장: **$0.99** ("1달러" 포지션) — 출시 후 $1.49로 올리는 것은 언제든 가능.
   - 정산: 앱 판매 수익의 대략 97%가 개발자 몫(지역·세전 기준, Partner Center
     협정서 최신 수치 확인). $0.99 판매 → 실수령 약 $0.96 − 환류세.
9. **Availability** — Release mode = Immediate. 시장: 전체(기본값)면 OK.
10. **Submission** → Submit for certification. 무설치·관리자불요구 데스크톱
    브리지 앱이라 보통 1~3일 내 승인. 승인 직후 구매 가능.

## 심사 자주 걸리는 항목 (미리 대응됨)

- **무단 자동실행**: 설치 후 런치 체크박스는 사용자 동의 하 1회, 부팅자동실행은
  Inno 태스크(기본 끔)뿐 — Store 패키지에는 자동실행 없음. ✓
- **테스트 창/개발 흔적**: 스토어 패키지에는 scripts/, tests/, LICENSE만 포함
  (PyInstaller 산출물만 pack). ✓
- **핫키 충돌**: 등록 실패 시 대체 키로 자동 이동 + 토스트 안내. ✓

## 업로드 전 최종 확인 (이 PC에서 통과)

```powershell
python scripts\test.py          # 52 passed
python scripts\selfcheck.py 4   # all runtime checks passed
python scripts\flipcheck.py 2   # PASS (engine path)
python scripts\clicktest.py 4   # PASS (real button, MSIX 설치본 기준)
```

## $1 정책이 막히면 (플랜B)

- GitHub Releases에 `GridTile-Setup-1.3.3.exe` 올리고 itch.io(1달러 자유 가격)
  또는 Ko-fi/Linksale에서 판매 — Store 심사·19달러 없이 즉시.
- 단, 자동업데이트와 환불/라이선스 관리는 Store가 훨씬 편하다.
