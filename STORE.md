# GridTile — Microsoft Store 게시 완료 (US$0.99 · ₩1,200)

**게시 완료 (2027-01-02 실측)**: Microsoft Store 공개 중 —
https://apps.microsoft.com/detail/9P6PKGV0WQ3Z · 가격 US$0.99(en-US) · ₩1,200(ko-KR).
이 파일은 Store 등록 절차를 "이미 끝난 것 / 사람이 해야 하는 것"으로 나눠
정리한 기록이다(등록·게시는 2026-12~2027-01-02 완료). 2026-12-06 이 PC에서
패키징과 설치/실행 검증까지 실제로 마쳤다.

## 실제 진행 상태 (2027-01-02 갱신)

- **1.3.7 재빌드 (Antigravity 전면 수정분 포함)**: `build\GridTile_1.3.7.x64.msix`
  + `build\GridTile-Setup-1.3.7.exe`, `scripts\test.py` 74 passed.
  Partner Center 패키지 섹션에 1.3.7 업로드·저장 완료 (구 1.3.6 자동 제거).
  *경험: Store는 revision≠0 거부 (1.3.6.1 불가) — build 자릿수를 올린다.*
- 제품 등록 완료: ProductId `9P6PKGV0WQ3Z`, Submission 1 (초안) — 내부 ID
  `00014615591982248784`, submissionId `1152921505702617774`.
- Store 목록 **7개 언어 완료**: en-US, ko-KR, de-DE, es-ES, ja-JP,
  fr-FR, zh-Hans-CN — 각 언어 설명/간단설명/기능 텍스트 + 데스크톱
  스크린샷 1장 이상. 추가 언어는 목록 관리에서 체크 → **업데이트** → 저장
  (업데이트 생략 시 조용히 0개 저장됨).
- 제출 섹션 전부 완료: 가격/속성/연령/패키지/Store 목록/제출 옵션.
  제출 옵션의 runFullTrust 근거는 **500자 이하**여야 완료로 바뀐다.
- 사이트: gridtile.xyz (Firebase `gridtile-aba57`) 7개 언어 LIVE,
  `site/index.{ko,ja,zh,de,fr,es}.html` + hreflang + sitemap.
- **승인 완료·공개 (2027-01-02 실측)**: 두 앱 모두 Microsoft Store 게시 중 —
  GridTile https://apps.microsoft.com/detail/9P6PKGV0WQ3Z /
  IconNest https://apps.microsoft.com/detail/9NXLTNRFBF19. 두 페이지 모두
  HTTP 200, 가격 US$0.99(en-US)·₩1,200(ko-KR), 연령 EVERYONE(ESRB) /
  3+(IARC·ko-KR). 이전의 '남은 차단 1건(지급 프로필 미등록·계정 확인)'은
  해소됐다.

## 이미 준비된 것 (자동 검증 완료)

| 항목 | 값 | 검증 |
| --- | --- | --- |
| Store 패키지 | `build\GridTile_1.3.3.x64.msix` (25.9 MB, x64) | makeappx 스키마 통과 |
| 로컬 설치 테스트 | `GridTile_1.3.3.x64-testsigned.msix` | `Add-AppxPackage -AllowUnsigned` 설치 → `shell:AppsFolder\GridTile.WindowsTiler_kh022qxqf63qm!GridTile` 실행 → 버튼/핫키 창 생성 → `clicktest.py` PASS (타일→플립→원복→더블클릭 되돌리기) |
| 필터 (1.3.3) | `ms_store_only` 토글(트레이 메뉴 "Microsoft Store apps only") + `tile_allow`/`tile_block` 프로세스 목록 (%APPDATA%GridTilenfig.json) — MS 배포자 해시 8wekyb3d8bbwe 판별 |
| 일반 설치 프로그램 | `build\GridTile-Setup-1.3.3.exe` (19.4 MB, Inno) | /VERYSILENT 설치 → %LOCALAPPDATA%\Programs\GridTile 실행 PASS |
| 패키지 식별자 | Name=`GridTile.WindowsTiler`, Publisher=`CN=GridTile` | Partner Center에 앱 이름 **GridTile.WindowsTiler**로 등록·게시 완료 |
| 스토어 이미지 | `assets\store\` (44/150/310 로고 + 1920×1080 스크린샷 3종: tiled / flipped / grid) | vision QC 확인 (우상단 버튼 + 격자 선명) |
| 앱 동작 | 관리자 불필요, 데이터 수집 없음, 상시 훅 없음 | README의 How it works |

빌드 재생성:

```powershell
python scripts\build_exe.py                      # dist\GridTile
powershell -File scripts\build_msix.ps1          # unsigned .msix = 업로드용
powershell -File scripts\build_msix.ps1 -SelfSign  # + 로컬 테스트 서명본
"$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" installer\gridtile.iss
```

## Partner Center 계정 (개설 완료 · 등록 당시 기록)

1. https://partner.microsoft.com → Sign in (개인 마이크로소프트 계정) →
   **Account setup** → Individual 선택 → 등록비 **$19 USD 일회성**.
   결제는 사용자 본인 카드로만 진행한다(대신 누르지 않는다).
2. Tax info: 한국 거주 개인 개발자면 W-8BEN 양식, 세율은 조세조약으로
   15% 수준. 사업자로 하면 사업자정보.
3. Payout: 계좌 등록(원화/달러 모두 가능, Store는 달러 정산 후 환전).

## 앱 등록 절차 (등록 완료 · 참고 기록)

1. Dashboard → **Overview → New product → Apps**.
2. Product name = **GridTile.WindowsTiler** (패키지 Identity Name과 동일해야
   업로드 시 자동 인식. 표시 이름(Display name)은 `GridTile - One-Button Window Grid`).
3. Store languages: 현재 en/ko/de/es/ja/fr/zh-hans 7개 완료 (아래 절차는 과거 기준).
4. **Packages** 탭에 `build\GridTile_1.3.6.x64.msix` 업로드 — 완료, Validated.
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
     가장 가깝고, 한국 매장 표시 가격은 ₩1,200 (2027-01-02 실측). 더 받고 싶으면 $1.49.
   - 권장: **$0.99** ("1달러" 포지션) — 게시 후 $1.49로 올리는 것은 언제든 가능.
   - 정산: 앱 판매 수익의 대략 97%가 개발자 몫(지역·세전 기준, Partner Center
     협정서 최신 수치 확인). $0.99 판매 → 실수령 약 $0.96 − 환류세.
9. **Availability** — Release mode = Immediate. 시장: 전체(기본값)면 OK.
10. **Submission** → Submit for certification. 무설치·관리자불요구 데스크톱
    브리지 앱이라 보통 1~3일 내 승인 — 2027-01-02 실측 현재 인증 통과·게시 완료.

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

## $1 정책이 막혔을 때 (플랜B · 미사용)

- GitHub Releases에 `GridTile-Setup-1.3.3.exe` 올리고 itch.io(1달러 자유 가격)
  또는 Ko-fi/Linksale에서 판매 — Store 심사·19달러 없이 즉시.
- 단, 자동업데이트와 환불/라이선스 관리는 Store가 훨씬 편하다.
