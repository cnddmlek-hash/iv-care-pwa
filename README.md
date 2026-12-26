> **V25 설치는 V25_START_KR.md를 먼저 확인하세요.** 아래 공용 비밀번호와 서버 설치 설명은 이전 버전 기록입니다. V25 시트 서버는 `server-v25/ClinicServerV25.gs` 입니다. (V24 서버는 V24 배포 ZIP의 `server-v24/ClinicServerV24.gs`.)

# 수액 AI 사전 상담 (PWA)

병의원 대기실·접수처 태블릿에 설치해 쓰는 **사전 컨디션 상담 웹앱**입니다.
AI 상담원과 대화하듯 증상을 말하면, 원장님·간호사가 확인할 **요약 카드**와 함께
원내 수액 코스 1·2순위를 정리해 보여 줍니다.

> 진단·처방이 아닙니다. 모든 결과는 **원장님 진찰 전 사전 정리**이며, 코스 결정과 시술은 원장님이 합니다.

## 바로 쓰기

- 환자 화면: **https://cnddmlek-hash.github.io/iv-care-pwa/**
- 병원별 주소: **`…/iv-care-pwa/?clinic=<병원ID>`** (예: `?clinic=house`) — 병원마다 설정·메뉴·가격·병원명이 완전히 분리됩니다.
- 수액 후 주의사항(QR 목적지): **`…/iv-care-pwa/care.html?lang=ko&c=<병원명>`** (KO / EN / JA / ZH)
- 관리자 화면: **https://cnddmlek-hash.github.io/iv-care-pwa/admin.html**
- 태블릿 **홈 화면에 추가**하면 주소창 없는 전체 화면 앱으로 실행됩니다.
  - iPad(Safari): 공유 → 홈 화면에 추가
  - Android(Chrome): ⋮ → 앱 설치 / 홈 화면에 추가

## v18 — 「패키지 메뉴판」 → 「맞춤 수액 프로그램」 문구 통일

| 항목 | 내용 |
| --- | --- |
| 환자 화면 | 상단 버튼 `맞춤 수액 프로그램`(좁은 화면 `프로그램`), 모달 제목 `맞춤 수액 프로그램`, 결과 화면 버튼 `맞춤 수액 프로그램` (KO·EN·JA·ZH 사전 동일 톤: `Tailored IV Program` / `Program` · `カスタム点滴プログラム` / `プログラム` · `定制输液方案` / `方案`) |
| 관리자 화면 | 안내 문구 `환자 화면(상담·결과·접수표·맞춤 수액 프로그램)`, 가격 스위치 설명, 편집 섹션 `수액 프로그램`, 통계 설명 `프로그램에서 선택된 패키지` |
| 캐시 | `sw.js` `CACHE = 'iv-care-v18'` |
| 무수정 | `config.js` · `Code.gs` 변경 없음 |
| 검증 | `tools/verify-v18.py` — KO/EN/JA/ZH 버튼·제목 라벨, 관리자 라벨, 화면 `메뉴판` 노출 0건, `sw.js` 캐시 `iv-care-v18`, 콘솔 에러 0건 |

## v17 — 관리자 「＋ 새 병원 추가」 한글 병원명 바로 입력

| 항목 | 내용 |
| --- | --- |
| 한글 병원명 입력 | `＋ 새 병원 추가` → prompt 한 번에 **병원명**(한글·영문 자유, 예: `하우스 내과`)을 입력하면 그 값이 그대로 표시 병원명(`clinic`)이 됨. 예전의 영문 ID 입력·두 번째 병원명 prompt 제거 |
| 주소 ID 자동 생성 | 주소용 `?clinic=` 슬러그는 자동 생성 — 입력값이 이미 `[a-z0-9][a-z0-9_-]{0,31}`(소문자화)이고 `default`·중복이 아니면 그대로(예: `house`), 한글이 섞이면 `h-` + 6자 영숫자 랜덤(예: `h-3tzj8e`, 중복 회피). 토스트에 생성된 주소 ID 표시 |
| 드롭다운 라벨 | `#clinicSelect` 옵션이 `하우스 내과 (h-3tzj8e)`처럼 **병원명 (주소 ID)** 로 표시. 이름은 이 기기 저장소(`ivc.clinic.<slug>`·`ivc.data.<slug>.clinic`)와 원격 `getConfig` 응답에서 읽음 |
| 같은 이름 다시 추가 | 새로 만들지 않고 기존 병원으로 전환 (중복 생성 0) |
| 검증 | `tools/verify-v17.py` — 한글 `하우스 내과` 즉시 생성 · `#cfgClinic` · `#clinicUrl` 영문 슬러그 · 원격 저장 payload `clinic` 정규식 통과 · 드롭다운 라벨 · 원격 이름 반영 · 영문 이름 · 중복 · 빈 입력/취소 · 콘솔 에러 0건 · `sw.js` 캐시 `iv-care-v17` (Code.gs 무수정) |

## v16 — English (EN) 추가 (KO · EN · JA · ZH 4개 국어)

| 항목 | 내용 |
| --- | --- |
| 언어 토글 | 상단 `KO · EN · JA · ZH` (index.html · care.html), `?lang=en` 쿼리 부팅 지원 |
| `i18n.js` EN 사전 | 부팅 인사·문진 질문/선택지·기간·생활·금기 안내·분석 연출·추천 결과·맞춤 수액 프로그램(01/02/03)·80mm 접수표·네모닉·요약·동의서 UI·care.html 주의사항 4카드 + 즉시 호출 안내 100% (ko 키 152개 UI + 데이터 전부) |
| EN 비급여 동의서 | `Self-Pay IV Therapy Consent Form` — 문서 문구 전체 영문, PNG 파일명 `YYYY-MM-DD_Consent.png`, A4 PNG 영문 줄바꿈·행 간격 보정 |
| care.html EN | `care.html?lang=en` · 접수표/네모닉 QR `care.html?lang=en&c=<병원명>` |
| 관리자 통계 | `📊 상담 통계` 언어별 비율에 `English (EN)` 라벨 · 보관함 EN 동의서 라벨 |
| 검증 | 금지어(한·영·일·중) 0건 · 키 누락 0건 · 모바일 360px 토글 한 줄·가로 넘침 0px · 콘솔 에러 0건 (`tools/verify-v16.py`) · `sw.js` 캐시 `iv-care-v16` |

## v15 — 추가된 기능 5종

| 기능 | 내용 |
| --- | --- |
| 1. 병원별 멀티 모드 | `?clinic=<slug>`(미지정 시 `default`). localStorage 키 `ivc.data.<clinic>`(default 는 기존 `ivc.data` 그대로). 관리자 상단에서 병원 선택 / 새 병원 추가 → 같은 시트·같은 Apps Script URL 로 여러 거래처 운영 |
| 2. 익명 상담 통계 | 결과 화면 도달 시 **개인정보 0건**의 무기명 이벤트만 `POST logStat` → 시트 `통계` 탭. 관리자 `📊 상담 통계` — 총 상담·금기 안내·증상 TOP·코스 TOP·패키지 TOP·언어별 비율·금기 항목 (CSS 바 차트) |
| 3. 주의사항 QR + care.html | 80mm 접수표 인쇄 영역과 네모닉 640×640 PNG 하단에 **오프라인 QR**(`qrcode-mini.js`, 외부 CDN 없음) 자동 삽입 → `care.html?lang=<lang>&c=<병원명>` (수분 섭취·주사 부위·이상 증상·일상 복귀, KO/JA/ZH → v16에서 EN 추가) |
| 4. 다국어 KO / JA / ZH | 상단 `KO · JA · ZH` 토글. 문진 질문·선택지·금기 안내·결과·맞춤 수액 프로그램·접수표·네모닉·동의서·care.html 전부 3개 국어(오프라인 로컬 사전 `i18n.js`). 관리자가 직접 바꾼 코스·제품명은 입력값 그대로 노출 |
| 5. 비급여 수액 시술 동의서 | 결과 화면 `✍️ 비급여 동의서 작성` → 미리보기 + 필수 동의 체크 2개 + 환자 성명 + **터치/마우스 서명 패드** + `원내 보관용 인쇄 (A4/80mm)` · `태블릿 보관함에 저장` · `이미지로 저장 (PNG)` |

### 비급여 동의서 보관 방식 (확정)

- **인쇄**: A4(또는 80mm) — `IVCONSENT.print()` 가 전용 인쇄 DOM(`#ivConsentPrint`)을 만들어 `window.print()` 호출
- **태블릿 보관함**: **IndexedDB**(`iv-care-consent-db` / `consents`, 불가 시 `localStorage` fallback)에 저장.
  항목: `{id, clinic, clinicName, createdAt, dateStr, lang, patientName, courseName, items[], priceText, packageName, signatureDataUrl, consented: true}`
- **관리자 `📋 동의서 보관함`**: 같은 태블릿 브라우저에 저장된 동의서를 날짜 최신순으로 목록 표시(날짜·시간 · 환자명 · 선택 항목 · 서명 미리보기). 항목별 `보기/인쇄`(원내 보관용 A4) · `PNG 저장` · `삭제`, 상단 `전체 비우기`(확인 후)
- **절대 원칙**: 성명·서명은 **구글 시트·Apps Script·logStat 등 외부로 절대 전송되지 않습니다.** 입력 폼 값은 저장 전까지 어디에도 남기지 않고, `↺ 다음 환자`를 누르면 **입력 폼·서명 패드만** 깨끗이 초기화됩니다. 이미 보관함에 저장한 동의서는 지워지지 않습니다.
- 브라우저 데이터를 지우면 보관함도 함께 지워지므로 정기적으로 인쇄하거나 PNG 로 백업하세요.

## 상담 흐름

1. **증상** — 자유롭게 말하거나 칩으로 고릅니다. (여러 개 가능)
2. **기간** — 오늘부터인지, 며칠·일주일·한 달 넘게 이어졌는지
3. **생활** — 수면·야근·음주·자외선 등 회복 속도를 좌우하는 요인
4. **안전 확인** — 당뇨·임신·수유·신장·심장·약물 알레르기
5. **AI 정리** — 증상 패턴 → 금기 성분 필터링 → 코스 도출 (3단계 연출)
6. **결과** — 1순위 코스, 함께 볼 코스, 주의 사항, **접수처·원장님 확인용 요약**, 동의서 작성

> 다국어(EN/JA/ZH) 화면에서는 선택지 칩으로 답하면 됩니다. 자유 문장 해석은 한국어 문장 기준입니다.

## 🖨️ 접수표 출력 (80mm 감열지)

결과 화면의 **「접수표 출력」** 버튼을 누르면 영수증 프린터(80mm) 용지 폭에 맞춘
**수액 사전 상담 접수표**가 인쇄 화면으로 뜨게 됩니다.

- 출력 내용: 병원명 · 날짜·시각 · 주 증상·기간·생활 · 안전 확인(금기 있으면 굵은 경고 박스) · 1순위 코스(성분·수액 종류·소요 시간) · 함께 볼 코스 · **수액 후 주의사항 QR** · `※ 원장님 진찰 후 최종 확인이 필요합니다.`
- 용지: `@page { size: 80mm auto; margin: 4mm }`, 흑백 전용(감열지에서 흐려지는 회색·배경색 없음)
- 인쇄는 브라우저 인쇄 창(크롬 안드로이드)을 거칩니다. 블루투스/Wi-Fi 영수증 프린터를 고르고 여백은 **없음**, 배율 100%로 두면 됩니다.
- 접수번호는 표시하지 않습니다(환자 식별은 접수처에서 부여하는 번호를 사용).

## 💾 네모닉 저장 (80×80mm 메모지 이미지)

결과 화면의 **「네모닉 저장」** 버튼은 휴대용 미니 프린터 **네모닉(Nemonic)** 앱에 넣을
**640×640px 흑백(검정 글자·흰 바탕) PNG**를 만들어 바로 다운로드 폴더에 저장합니다.

- 파일명: `iv-receipt-80x80-HHMMSS.png`
- 하단에 수액 후 주의사항 **QR** 이 함께 들어갑니다 (모듈 3px, 640px 안에 정수 배율).
- 저장 후 안내: `80×80 이미지 저장 완료! 네모닉 앱에서 불러와 출력하세요`

입력은 자유 문장도 됩니다. 예) "어제 술을 많이 마셨어요", "사흘째 머리가 아프고 피곤해요", "임신 중인데 피부가 푸석해요" — 문장에서 증상·기간·주의 사항을 나눠 읽습니다.

## 📋 맞춤 수액 프로그램

상단 **「📋 맞춤 수액 프로그램」** 버튼(결과 화면에도 있음 · 좁은 화면에서는 「프로그램」)을 누르면 원내 수액 패키지 카드가 한 번에 열립니다.

- **`01 내맘대로 10`** — 선택 10회 · 글루타치온 [백옥] · 티옥트산 [신데렐라] · 비타민 B군 · 비타민 C · 비타민D · 미네랄5 · 지질수액 · 은행엽추출물 외 · ATP
- **`02 프리미엄 내맘대로`** — 15회 / 30회 · 싸이모신알파1 · 마이어스 칵테일 · 더블 태반 · 미네랄9 · 셀레늄
- **`03 안 아파요 10`** — 선택 10회 · 비타민D(IM) · 싸이모신알파1(SC) · 더블 태반(SC) (수액 없이 빠른 IM·SC 주사)
- 카드를 누르면 선택되고(02는 회차 15회·30회 중 선택), 하단 바에서 **선택 해제 · 닫기**를 할 수 있습니다.
- **금액은 관리자 페이지의 「코스 가격 표시」를 켰을 때만** 보입니다 — 기본 숨김(30만원 / 70만원·130만원 / 40만원). 02번은 원본의 가격 역전을 고쳐 `30회 130만원`으로 정리했습니다.
- 하단에 **배합금기 주의** 안내가 있습니다 — 신데렐라(치옥트산)와 비타민C는 섞지 않고 분리·단독 투여.
- `비급여` 안내 외의 문구는 넣지 않았습니다.

## 안전 규칙 (내장)

- 임신·수유: 티옥트산(신데렐라) 성분을 코스에서 **자동 제외**
- 당뇨: 포도당 수액 제외, 생리식염수 기반으로 표기
- 신장·심장 질환: 주입 속도·용량 조절 필요 표시, 원장님 확인 전 진행 금지 문구
- 약물 알레르기: 성분 재확인 안내
- 안전 확인에 답하지 않은 경우: "확인 미응답"으로 남겨 원장님이 직접 확인

## 🔐 관리자 페이지 (admin.html)

- `config.js`의 `syncUrl`이 **비어 있으면 로컬 모드** — 로그인 없이 이 태블릿의 localStorage를 바로 편집합니다.
- `syncUrl`이 **설정돼 있으면** 관리자 비밀번호로 로그인합니다. 비밀번호는 Apps Script 스크립트 속성 `ADMIN_PASSWORD`에만 있고 코드·시트·깃허브에는 없습니다. 성공하면 `sessionStorage`에 보관하고, 로그아웃 버튼으로 지웁니다.
- **병원 (clinic 모드)** — 상단에서 `default` / 다른 병원 선택(병원명 (주소 ID) 라벨), `＋ 새 병원 추가`(병원명 한 번 입력 → 주소용 영문 슬러그 자동 생성 → 이 기기에서 편집 시작 → `원격 저장`으로 시트에 행 추가). 환자 화면 주소(`…?clinic=<id>`)도 표시·복사.
- **이 기기에 저장** — `localStorage['ivc.data.<clinic>']`(default 는 `ivc.data`)를 즉시 갱신. 같은 태블릿의 환자 화면에 바로 반영.
- **원격 저장 (전체 기기 반영)** — `POST { action:'saveConfig', password, clinic, data }` → 시트 `설정` 탭의 해당 clinic 행 저장(버전 +1).
- **📊 상담 통계** — `POST { action:'getStats', password, clinic, days }` 집계를 CSS 바 차트로 표시(최근 7/30/90일/전체).
- **📋 동의서 보관함** — 이 태블릿에만 저장된 동의서 목록(최신순) · 보기/인쇄 · PNG 저장 · 삭제 · 전체 비우기.
- 그 외: 병원명, 코스 가격 표시, 수액 제품 24종+ (추가·삭제·위로 이동·금기 체크), 추천 코스, 수액 프로그램, JSON 내보내기/가져오기(`iv-menu-backup-<clinic>.json`), 기본값 되돌리기.
- Gemini API 키(선택)는 **이 기기 전용** — localStorage에만 저장되고 시트로 전송·저장되지 않습니다. **키를 넣으면 상담 내용 일부가 구글 서버로 전송**됩니다.

## ☁️ 구글 시트 원격 동기화 (Apps Script v15)

- 시트: **IV_Care_설정** — https://docs.google.com/spreadsheets/d/1DsGhAHBgTzZwH35s5xHsLGHTic4anqPcfDMh3I6g1EM/edit
- ID: `1DsGhAHBgTzZwH35s5xHsLGHTic4anqPcfDMh3I6g1EM`
- 탭 `설정` — `A1:D1` 헤더 **`clinic_id · data_json · updated_at · version`**, 2행부터 병원(clinic)마다 한 행.
  기존 v13/v14 단일 행(`A1:C1` = `data_json · updated_at · version`)이 남아 있으면 첫 요청 때 **`default` 행으로 자동 이관**됩니다.
- 탭 `통계` — `A1:H1` 헤더 **`ts · clinic · lang · symptoms · course_id · course_name · package_id · flags`** (자동 생성). 개인정보 컬럼 없음.
- 백엔드 코드: `Code.gs` (Apps Script 편집기에 그대로 붙여넣기)
- 구글 독스 사본: `IV_Care_Code_gs_v15`

**API**

| 요청 | 설명 |
| --- | --- |
| `GET ?action=getConfig&clinic=<slug>` | 공개 읽기 — `{ok, clinic, data, updatedAt, version}` (clinic 생략 시 `default`) |
| `GET ?action=listClinics` | 공개 — `{ok, clinics:['default', …]}` **ID만** |
| `GET` (없음) | 헬스체크 — `{ok, configured, api:'v15'}` |
| `POST {action:'login', password}` | 비밀번호 확인 |
| `POST {action:'saveConfig', password, clinic, data}` | 해당 clinic 행 저장 (version +1) |
| `POST {action:'logStat', clinic, lang, symptoms[], courseId, courseName, packageId, contraindications[]}` | **익명** 상담 통계 1건 (비밀번호 없음 · 화이트리스트 필드만 기록) |
| `POST {action:'getStats', password, clinic, days}` | 비밀번호 확인 후 집계 반환 (clinic 생략/`all` = 전체, days 0 이하 = 전체 기간) |

- 요청 본문은 `Content-Type: text/plain; charset=utf-8` JSON (CORS preflight 회피).
- `script.google.com` 요청은 서비스 워커가 캐시하지 않고 네트워크로 통과시킵니다.
- 환자 화면은 `GET ?action=getConfig&clinic=<clinic>` 으로 최신 설정(버전이 더 높을 때)을 받아 `localStorage['ivc.data.<clinic>']` 에 캐시합니다. 오프라인이면 이 캐시로 동작합니다.

**Apps Script v15 로 올리기 — 딱 2단계**

1. Apps Script 편집기에서 `Code.gs` 전체를 최신본(`IV_Care_Code_gs_v15`)으로 교체하고 저장(💾).
2. [배포 관리] → 수정 → 버전: **새 버전** → 배포. (같은 웹앱 URL 유지, `config.js` 는 그대로)

## 파일 구성

| 파일 | 설명 |
| --- | --- |
| `index.html` | 환자용 화면 (문진·결과·접수표·맞춤 수액 프로그램·다국어·동의서·보관함 저장) |
| `admin.html` | 관리자용 — 로그인, 병원 선택/추가, 편집, 상담 통계, 동의서 보관함 |
| `care.html` | 수액 투여 후 주의사항 (QR 목적지, KO/EN/JA/ZH, `?c=` 병원명) |
| `core.js` | 공용 코어 — 상담 로직 + 기본 시드(제품·코스·패키지) |
| `i18n.js` | 다국어 사전 (KO/EN/JA/ZH UI·증상·생활·금기·기간·코스·제품·패키지) |
| `qrcode-mini.js` | 오프라인 QR 생성기 (표준 QR Byte 모드, ECC L/M/Q/H, 버전 1~20) |
| `consent-doc.js` | 비급여 동의서 문서 텍스트(KO/EN/JA/ZH) · 인쇄 HTML · A4 PNG 렌더 |
| `consent-store.js` | 동의서 태블릿 보관함 (IndexedDB → localStorage fallback) |
| `config.js` | `window.IVC_CONFIG = { syncUrl: '…/exec' }` 단일 설정 |
| `Code.gs` | Apps Script 백엔드 (getConfig·listClinics·login·saveConfig·logStat·getStats) |
| `manifest.json` | PWA 매니페스트 |
| `sw.js` | 서비스 워커 — 오프라인 캐시 (`iv-care-v18`) |
| `icon-*.png`, `icon.svg` | 앱 아이콘 |
| `.nojekyll` | GitHub Pages Jekyll 처리 생략 |
| `tools/verify-v17.py` | v17 검증 — 관리자 새 병원 추가 한글 병원명 즉시 생성·자동 영문 슬러그·드롭다운 라벨·원격 저장 payload |
| `tools/verify-v16.py` | v16 검증 — EN 추가(KO·EN·JA·ZH)·키 누락 0·금지어 0·QR lang=en·접수표/동의서 EN·관리자 EN 라벨·모바일 360px |
| `tools/verify-v15.py` | v15 검증 — 다국어·멀티병원·QR 디코딩·동의서·보관함·개인정보 미전송·통계 |
| `tools/verify-v18.py` | v18 검증 — 「맞춤 수액 프로그램 / 프로그램」 문구 통일(KO·EN·JA·ZH)·관리자 라벨·`메뉴판` 노출 0건·`sw.js` 캐시 `iv-care-v18` |
| `tools/verify-packages.py` | 맞춤 수액 프로그램 회귀 (구성·가격 숨김/표시·선택·금지 문구 0건) |
| `tools/verify-print-nemonic.py` | 인쇄(80mm)·네모닉 저장 회귀 검증 |
| `tools/verify-v13.py` | v13 시점 검증 (역사 기록용) |
| `tools/render-receipt.py` | 접수표 미리보기 PNG 생성 |

## 개인정보

- 상담 내용(증상 선택 등)은 **개인정보 없이 무기명 집계**로만 `통계` 탭에 쌓입니다 (clinic·lang·증상 id·코스 id·패키지 번호·금기 항목 id).
- 환자 성명·서명·생년월일·전화번호는 **어디에도 전송하지 않습니다.** 동의서는 `태블릿 보관함에 저장`을 눌렀을 때만 **이 태블릿 브라우저(IndexedDB)** 에 남습니다.
- "다음 환자분"을 누르면 현재 상담과 동의서 입력 폼·서명이 초기화되고 새 상담이 시작됩니다(보관함은 유지).
- Gemini 키를 넣은 경우에만 결과 소견 문장 생성을 위해 요약 정보가 구글 API로 전송됩니다.

## 배포 메모

`cnddmlek-hash/iv-care-pwa` 저장소의 `main`과 `gh-pages` 브랜치로 서비스합니다(GitHub Pages).
`sw.js`의 `CACHE` 값을 올리면 설치된 태블릿의 캐시도 새 버전으로 갱신됩니다.
검색 노출을 막기 위해 `noindex` 메타 태그를 넣어 두었습니다.
