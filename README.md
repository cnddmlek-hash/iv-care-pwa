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

## v43 — 출력 후 「✅ 출력 요청 완료」+ 작은 「재출력」 버튼 · admin.html 「🖨️ 다시 출력」 탭 · X6 자동 재연결(getDevices)

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`core.js`·`photos.js`·`qrcode-mini.js`·`consent-doc.js`·`consent-store.js`·`manifest.json` 무수정 (**Apps Script 재배포 불필요** — `index.html`·`admin.html`·`i18n.js`·`x6-ble.js`·`receipt58.js`(신규)·`care.html`·`sw.js` 변경).

| 항목 | 내용 |
| --- | --- |
| 환자 완료 화면 | 처음에는 그대로 큰 **`🖨️ 사전 문진표 출력`** 버튼(`#consentBigPrint`). **X6 출력이 성공한 뒤**에는 큰 버튼을 숨기고 **`✅ 출력 요청 완료`**(`#consentPrintedOk`) + `사전 문진표를 프린터로 보냈어요.` 안내를 보여 주며, **`다음 환자분 · 처음으로`**(`#consentDoneNext`)를 진한 초록 기본 버튼으로 강조하고(`#consentDone.is-printed`), 바로 아래에 작은 보조 버튼 **`재출력`**(`#consentReprintBtn`, 46px · 14.5px)을 둔다(감열지가 없거나 걸렸을 때 다시 출력). 출력 실패·취소 시에는 큰 버튼 그대로 + 오류 안내 → 다시 시도 가능. 상단 녹색 `✅ 동의서 저장 완료` 배지와 중복이던 아래 `💾 동의서 저장 완료` 줄(`.cdone-saved`)은 제거 |
| 4개 국어 | `csReprint`(재출력 / 再印刷 / 重新打印 / Reprint) · `csPrintedOk`(출력 요청 완료) · `csPrintedSub` · `csReprintHint` 4개 국어 추가 |
| 사전 문진표 스냅샷 | 동의서 저장 레코드(`consent-store.js` 는 무수정)에 선택 필드 **`printSnapshot`** `{ v:1, kind:'plan'|'package', lang, savedAt, spec }` 을 함께 저장 — `spec` 은 58mm 사전 문진표의 제목·행·안전·메모·섹션·금액·QR 주소·라벨(약 1KB). 외부 전송 0건(태블릿 IndexedDB/localStorage). 기존 저장분처럼 스냅샷이 없으면 `courseName·items·priceText·dateStr` 등 기본 필드로 58mm 사전 문진표를 복원 |
| admin 「🖨️ 다시 출력」 탭 | `admin.html` 상단(동의서 보관함 바로 위) `#reprintSection` — 이 태블릿에 저장된 항목을 **최신순**으로 `시각 · 환자 성명 · 선택 코스 · 금액`과 함께 보여 주고 각 행에 **`재출력 (X6)`** 버튼. 기존 `📋 동의서 보관함`의 `보기/인쇄 · PNG 저장 · 삭제` 옆에도 **`재출력`** 버튼 추가. 성공/실패는 `#reprintNote` 짧은 안내 + 토스트, 미지원 브라우저·연결 실패는 짧은 안내 |
| 공용 58mm 렌더러 | `receipt58.js`(신규, `window.IVR58 = { WIDTH, BASE, FONT, wrapText, canvas, fileName }`) — index.html 의 384px 1비트 캔버스 렌더러를 그대로 옮겨 admin 과 함께 쓴다(중복 0 · v42 출력과 픽셀 동일). `x6-ble.js`(`X6BLE.printCanvas`) 를 그대로 재사용(연결 로직 중복 없음) |
| X6 자동 재연결 | `x6-ble.js` `ensureConnected()` — 연결된 GATT 재사용 → 없으면 `localStorage`(`ivc.x6.lastDeviceId`·`ivc.x6.lastDeviceName`)의 마지막 X6 기기 id/이름과 `navigator.bluetooth.getDevices()` 로 이전에 허용된 기기(X6/SC 이름 포함)에 **조용히 `gatt.connect()` 재시도(4초 타임아웃)** → 실패·미지원·허용 기기 없음이면 기존처럼 `requestDevice()` 페어링 창으로 폴백. 연결 성공 때마다 마지막 기기 id/이름 저장 |
| 태블릿 1회 설정 안내 | `admin.html` `#kioskGuide`(안드로이드 가이드)에 `chrome://flags/#enable-web-bluetooth-new-permissions-backend` → **Enabled** → 크롬 재시작 → 앱을 새로 열어도 페어링 창 없이 마지막 X6 프린터에 자동 연결 안내 2줄 + 「다시 출력」 섹션 아래 짧은 팁 |
| 테스트 계정(default) 보기 | `admin.html` `loadArchive()` — **`clinic === 'default'`(테스트·샘플·총괄 계정)**이면 이 태블릿에 저장된 **전체 동의서**를 `동의서 보관함`과 `🖨️ 다시 출력` 탭 모두에 표시(다른 병원 ID 항목은 `다른 병원 ID · <clinic>` 작은 배지). 특정 병원 계정(`clinic !== 'default'`)은 본인 병원 ID 항목만 보이고, 다른 병원 ID 저장분이 1건 이상이면 상단에 `참고: 이 태블릿에 다른 병원 ID(…)로 저장된 동의서 N건이 있어요.` 한 줄 안내. 환자 화면은 레코드의 `clinic` 에 현재 화면의 `clinic` 값(`CLINIC`, 주소 `?clinic=` 정규화 · admin 과 동일 규칙)을 저장 |
| 버전 | 스크립트 `?v=43` (index 9종 · admin 8종 · care 1종) · `sw.js` `CACHE='iv-care-v43'` · `receipt58.js?v=43` 프리캐시 |
| 검증 | `tools/verify-v43.py` — A 정적 · E 4개 국어 · S 서비스워커 `iv-care-v43` · B X6 자동 재연결(mock `getDevices`: 허용 기기 → `requestDevice` 0회 / 실패·무응답 4초·없음 → `requestDevice` 폴백 / 성공 시 id·이름 저장) · K 모바일 390(큰 버튼 → 출력 성공 → `✅ 출력 요청 완료` + 작은 `재출력` + 다음 환자 강조 → 재출력 X6 재호출 · `downloads/iv_v43_after_print_reprint_mobile.png`) · L en/ja/zh · R admin 다시 출력 탭·보관함 재출력·기존 저장분 복원·미지원 안내(`downloads/iv_v43_admin_reprint_tab_mobile.png`) · G 회귀(v42·v41·v40·v39) · Q v42↔v43 58mm 캔버스 픽셀 동일 |

## v42 — 동의서 완료 화면 큰 출력 버튼 문구 「🖨️ 사전 문진표 출력」 (4개 국어)

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`core.js`·`x6-ble.js`·`photos.js`·`qrcode-mini.js`·`consent-doc.js`·`consent-store.js`·`manifest.json` 무수정 (**Apps Script 재배포 불필요** — `i18n.js`·`index.html`·`admin.html`·`care.html`·`sw.js` 변경).

| 항목 | 내용 |
| --- | --- |
| 큰 버튼 라벨 | 동의서 저장 완료 화면의 큰 출력 버튼 `#consentBigPrint` 문구를 **`🖨️ 블루투스 출력` → `🖨️ 사전 문진표 출력`** — ko `사전 문진표 출력` · en `Print Pre-visit Form` · ja `事前問診票を印刷` · zh `打印预问诊表` (`i18n.js` `csDonePrint`, 4개 국어 · 🖨️ 아이콘 유지) |
| 안내 문구 | 같은 화면의 위/아래 안내도 「접수표」 → 「사전 문진표」로 통일 — `csDoneSub`(ko `아래 큰 버튼을 눌러 사전 문진표를 바로 출력하세요.`) · `csDoneHintX6`(ko `버튼을 누르면 X6 블루투스 프린터로 사전 문진표를 바로 출력해요.`) · 미사용 `csDoneAlt58` 도 같은 용어로 정리 (4개 국어) |
| 유지 | v41(서명 화면 확인·닫기 · 결과 화면 「이 수액으로 비급여 동의서 작성」 하나 · 저장 되읽기 검증 후에만 완료) · v40 단일 출력(X6 직출력 전용) · v39 키오스크 잠금 |
| 버전 | 스크립트 `?v=42`, `sw.js` `CACHE='iv-care-v42'` |
| 검증 | `tools/verify-v42.py` — A 정적 · E 4개 국어 `IVI18N.t` · S 서비스워커 `iv-care-v42` 단일 캐시 · K 모바일 390(완료 화면 큰 버튼 `🖨️ 사전 문진표 출력` · 위/아래 안내 · 콘솔 에러 0 · `downloads/iv_v42_consent_done_print_label.png`) · L en/ja/zh 실제 완료 화면 |

## v41 — 동의서 서명 화면 정리(확인·닫기만) · 결과 화면은 「이 수액으로 비급여 동의서 작성」 하나 · 저장 검증 후에만 완료 · admin 보관함 확인

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs`·`core.js`·`x6-ble.js`·`photos.js`·`qrcode-mini.js`·`consent-doc.js`(주석만)·`manifest.json` 무수정 (**Apps Script 재배포 불필요** — `index.html`·`i18n.js`·`consent-store.js`·`admin.html`·`care.html`·`sw.js` 변경).

| 항목 | 내용 |
| --- | --- |
| 동의서 서명 화면 | `원내 보관용 인쇄 (A4/80mm)`(`#consentPrint`)·`이미지로 저장 (PNG)`(`#consentPng`) 버튼과 클릭 처리를 삭제. 서명 화면 버튼은 **`확인`**(태블릿 자동 저장 → 완료 화면)과 **`닫기`** 둘만 남는다. 안내문도 `…성명 입력·서명 후 「확인」을 눌러 주세요.` 로 정리(4개 국어) |
| 결과 화면 버튼 하나 | 결과 화면의 **`🖨️ 접수표 출력`(`#resultPrint`) 버튼을 삭제** — 메인 액션은 **`이 수액으로 비급여 동의서 작성`(`#openConsent`) 하나**. 패키지 바의 직접 출력(`#pkgPrint`)도 삭제(패키지 바는 `동의서 작성`만). 이제 출력은 **수액 선택 → 비급여 동의서 작성·서명 → 확인(저장 검증) → 완료 화면의 큰 `🖨️ 블루투스 출력`** 길 하나뿐이다. 사전문진 결과(`#checkResultPrint`)는 수액 코스·동의서 흐름이 없는 단순 안내 화면이라 접수 요약 출력 버튼 하나를 유지 |
| 저장 검증 | `consent-store.js` `save()` 가 IndexedDB `put` 완료 뒤 같은 저장소에서 그 항목을 **되읽기**(id·createdAt·성명·서명)해 확인된 경우에만 `{ok:true, verified:true}` 를 돌려준다(localStorage 폴백도 `setItem` 뒤 되읽기 확인, 4초 시간 초과 시 실패 처리). `index.html` 은 `res.ok === true && res.verified === true` 일 때만 완료 배지·완료 화면을 보여 준다 |
| 저장 실패 경고 | 저장 실패(예외·용량 초과·시크릿 모드·시간 초과)는 완료 화면으로 넘어가지 않고 `#consentSaveErr` 한 줄 경고(⚠️ `태블릿에 저장하지 못했어요 — 저장되지 않았어요. 「다시 시도」를 눌러 주세요.…`) + `다시 시도`(`#consentRetry`) 버튼을 띄운다. `list()` 는 IndexedDB·localStorage 항목을 합쳐 돌려줘 `admin.html` 보관함에서 실제 저장분을 빠짐없이 보여 준다 |
| 문구 정리 | i18n 에서 죽은 키 `csBtnPrint`·`csBtnPng`·`csBtnArchive`·`csPrintUnsupported`·`csPngSaved`·`csPngFail`·`ckPrint`(4개 국어) 삭제 — 환자 화면 어디에도 `80mm`·`A4`·`PNG`·`이미지 저장`·`티니프린트`·`네모닉` 문구 0건 |
| 유지 | v40 단일 출력(X6 직출력 전용 · 진하기 보통 고정) · v39 키오스크 잠금(5탭 숨은 진입 · 뒤로가기 가드 · ⛶) · v37 동의서 완료 큰 `🖨️ 블루투스 출력` · 환자 화면 배합금기 0건 · `admin.html` 직원용 보관함 인쇄(A4)·PNG 저장 |
| 버전 | 스크립트 `?v=41`, `sw.js` `CACHE='iv-care-v41'` |
| 검증 | `tools/verify-v41.py` — A 정적 · B 업그레이드(v40→v41)·오프라인 · K 모바일 390(결과 화면 「비급여 동의서 작성」 하나뿐 · 동의서 서명 화면 확인·닫기만 → 자동 저장 검증 → 완료 큰 블루투스 출력 · `downloads/iv_v41_result_single_consent_btn_mobile.png`·`downloads/iv_v41_consent_form_clean_mobile.png`) · S 저장 실패 경고·재시도 · R admin 동의서 보관함 조회 · P 개인정보(성명·서명 외부 전송 0) · E 4개 국어 · G admin 회귀 |

## v40 — 환자 화면 출력 단일화(🖨️ 접수표 출력 1개) · X6 블루투스 직출력 전용 · 하단 X6 상태/진하기 박스 제거

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs`·`core.js`·`x6-ble.js`·`photos.js`·`qrcode-mini.js`·`consent-doc.js`·`consent-store.js`·`manifest.json` 무수정 (**Apps Script 재배포 불필요** — `index.html`·`i18n.js`·`admin.html`·`care.html`·`sw.js` 변경).

| 항목 | 내용 |
| --- | --- |
| 출력 버튼 1개 | 환자 결과 화면의 중복 출력 버튼(`⚡ X6 블루투스 바로 출력`·`접수표 출력 (58mm)`·`58mm 이미지 저장`)을 **`🖨️ 접수표 출력` 풀폭 버튼 1개(`#resultPrint`)** 로 통합 — X6 BLE 블루투스 직출력 전용. 패키지 바(`#pkgPrint`)·사전문진 결과(`#checkResultPrint`)도 출력 버튼 1개씩으로 통일 |
| 안드로이드 + X6 전용 | 아이패드(iPadOS)·티니프린트(Tiny Print)·`58mm 이미지 저장` 문구·버튼·폴백 안내를 환자 화면에서 모두 제거. Web Bluetooth 미지원 기기에서 버튼을 누르면 다운로드 없이 **“이 기기에서는 블루투스 출력이 안 돼요 — 안드로이드 Chrome에서 열어 주세요”** 짧은 안내(인라인+토스트)만 표시 |
| 하단 X6 박스 제거 | `X6 미연결 — 출력 버튼을 누르면 연결해요` 카드·`진하기(연하게/보통/진하게)` 선택기·`프린터 미연결`·`연결 해제`·진단 로그·하단 58mm 안내문을 환자 화면에서 제거. 연결 중에는 버튼 라벨만 `프린터 연결 중…`/`출력 중… N%` 로 바뀌고, 오류가 났을 때만 짧은 한 줄 안내(`#resultPrintErr`)가 보인다 |
| 진하기 보통 고정 | 부팅 시 `X6BLE.setDensity('normal')`(예전 `localStorage ivc.x6.density` 값 무시) + 출력 직전에도 `normal` 강제 |
| 동의서 완료 화면 | 자동 저장 후 뜨는 큰 풀폭 **`🖨️ 블루투스 출력`** 버튼(88px) 유지 — 항상 `data-x6-print`(X6 직출력), `data-consent-58` 폴백 제거, 미지원 기기 클릭 시 같은 짧은 안내 |
| 직원 가이드 | `admin.html` `#kioskGuide` 에서 아이패드(`사용법 유도`) 절 제거 — 안드로이드 `앱 고정` 가이드만 유지 |
| 버전 | 스크립트 `?v=40`, `sw.js` `CACHE='iv-care-v40'` |
| 검증 | `tools/verify-v40.py` — A 정적 · B 업그레이드(v39→v40)·오프라인 · K 모바일 390(X6 지원: 단일 버튼 → X6 직출력 호출 · 다운로드 0 · 동의서 자동 저장 + 큰 버튼 · `downloads/iv_v40_clean_result_mobile.png`·`downloads/iv_v40_consent_done_mobile.png`) · U Web Bluetooth 미지원(짧은 안내만) · T 태블릿 800(v39 회귀) · E 4개 국어 · G admin 키오스크 가이드 |

## v39 — 환자용 키오스크 잠금 보강 · 숨은 관리자 진입 · 전체 화면 토글 · 직원용 키오스크 가이드

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs`·`core.js`·`x6-ble.js`·`photos.js`·`qrcode-mini.js`·`consent-doc.js`·`consent-store.js`·`manifest.json` 무수정 (**Apps Script 재배포 불필요** — `index.html`·`i18n.js`·`admin.html`·`care.html`·`sw.js` 변경).

| 항목 | 내용 |
| --- | --- |
| 환자 화면 링크 정리 | 환자 화면(`index.html`)에 보이는 관리자 진입 버튼·바깥 링크 없음(`<a href>` 0개 · `target="_blank"` 0 · 바깥 http(s) 링크 0 · 본문에 '관리자' 0건). 직접 `admin.html` 주소로 들어가는 것은 그대로 동작한다 |
| 숨은 관리자 진입 | 환자 화면 맨 위 **병원명·로고(`.brand`)** 를 **2초 안에 5번 연속 탭**(`KIOSK39.ADMIN_TAPS=5`·`TAP_WINDOW_MS=2000`)하면 `admin.html?clinic=<현재 병원>` 으로 이동한다(`?clinic=` 파라미터 보존, 기본 주소는 `admin.html`). 4번 탭 · 2초를 넘긴 5탭은 이동하지 않는다 |
| 실수 방지 | `html,body{overscroll-behavior-y:contain;overscroll-behavior-x:contain}` — 당겨서 새로고침·가장자리 스와이프 뒤로가기 차단. `html.kiosk39` 에서 롱프레스 콜아웃·텍스트 선택 최소화(`-webkit-touch-callout:none`·`user-select:none`) 하고 **입력(`input`·`textarea`·`select`)·서명 캔버스(`#sigPad`·`.sigpad`)·X6 진단 로그(`[data-x6="log"]`)는 선택·복사 허용**. `contextmenu` 캡처 차단(같은 예외만 통과) |
| 뒤로가기 가드 | 로드 시 `history.pushState({ivcKiosk:39})` 로 가드를 걸고 `popstate` 때 다시 채운다 — 상담 중·결과·동의서 모달에서 브라우저 뒤로가기를 눌러도 다른 탭·빈 페이지로 나가지 않고 같은 화면을 유지한다. X6·동의서 흐름은 그대로(가드 동작 중에도 완주 확인) |
| 전체 화면 보조 | 헤더 구석의 작은 **`⛶` 토글(`#btnFullscreen`)** — 지원 브라우저(안드로이드 크롬 등)에서 `requestFullscreen({navigationUI:'hide'})`/`exitFullscreen` 로 주소창·탭 바를 숨기고, 미지원이면 버튼을 숨긴다. 폰 폭(<600px)에서는 헤더가 좁아지지 않게 CSS 로 숨기고 태블릿 폭(≥600px)에서만 보인다. `aria-label` 은 `fsEnter`/`fsExit`(4개 국어) |
| 직원용 키오스크 가이드 | `admin.html` 하단(로그인 후 `#editorView` 안) **`#kioskGuide`** 카드 — 안드로이드(`설정 → 보안 및 개인정보 보호 → 기타 보안 설정 → 앱 고정` ON → 최근 앱 → `이 앱 고정`, 해제 `뒤로 + 최근 앱` 길게 + PIN) · 아이패드(`설정 → 손쉬운 사용 → 사용법 유도` ON → 측면/홈 버튼 3번 → 시작, 해제 3번 + 암호) · 숨은 관리자 진입 방법 · `⛶ 전체 화면`/홈 화면에 추가 안내 |
| manifest | `display: "standalone"` · `display_override: [standalone, fullscreen, minimal-ui]` 유지(무수정) |
| i18n | 새 키 2종(`fsEnter`·`fsExit`) ko/en/ja/zh 4개 국어 (`전체 화면` / `Full screen` / `全画面` / `全屏`, `전체 화면 닫기` / `Exit full screen` / `全画面を終了` / `退出全屏`) |
| 버전 | 스크립트 `?v=39`, `sw.js` `CACHE='iv-care-v39'`, v36 캐시 규칙(네트워크 우선 · `cache:'reload'` 프리캐시 · `cache:'no-cache'`) 그대로 |
| 검증 | `tools/verify-v39.py` — A 정적 · B 업그레이드(v38→v39)·오프라인 · K 모바일 390(키오스크 잠금·뒤로가기 가드·v38/v37/v35 회귀 · `downloads/iv_v39_kiosk_patient_mobile.png`) · T 태블릿 800(⛶ 전체화면 진입/해제·미지원 숨김 · 숨은 관리자 진입 `?clinic=` 보존) · E 4개 국어 · G admin 키오스크 가이드(`downloads/iv_v39_kiosk_admin_guide.png`) |

## v38 — 접수표 58mm 고정 · 네모닉 저장 제거

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs`·`core.js`·`x6-ble.js`·`photos.js`·`qrcode-mini.js`·`consent-doc.js`·`consent-store.js`·`manifest.json` 무수정 (**Apps Script 재배포 불필요** — `index.html`·`i18n.js`·`admin.html`·`care.html`·`sw.js` 변경).

| 항목 | 내용 |
| --- | --- |
| 접수표 58mm 고정 | `paperMode()` 가 늘 `'58'` 을 돌려준다 — 예전 `localStorage ivc.paper='80'` 이나 서버 설정 `paper:'80'` 이 남아 있어도 무시한다. `html.paper58` 클래스·`@page{size:58mm auto;margin:2mm}`·58mm 인쇄 CSS(폭 54mm)가 항상 적용된다 |
| 용지 토글 제거 | 환자 결과·사전문진 결과의 `접수표 용지 [80mm][58mm]` 세그먼트(`paperToggleHtml`·`.paper-seg*` CSS·`[data-paper]` 클릭 처리·`setPaper`) 삭제. 버튼 라벨은 늘 `접수표 출력 (58mm)` · `58mm 접수표 인쇄` · 패키지 `접수표 출력 (58mm)` |
| 하단 힌트 | `접수표는 58mm 감열지 고정 · 58mm 이미지 저장은 티니프린트(Tiny Print) 앱으로 불러와 출력해요` (ko/en/ja/zh) |
| 관리자 | `접수표 용지 폭` 드롭다운을 **`58mm 고정`** 표시(`#cfgPaperFixed`)로 바꾸고 저장되는 설정 JSON `paper` 도 늘 `'58'`. `#cfgMixHint` 문구를 `…경고가 자동으로 계산됩니다. 환자 화면에는 숨기고 관리자 모드·의료진 접수표에만 표시됩니다.` 로 수정 |
| 네모닉 제거 | 결과 화면 `네모닉 저장`(`#saveNemonic`) 버튼·`nemonicCanvas`/`memoWrap`/`saveNemonic`/`nemoFileName` 코드·i18n `btnNemo`·`toastNemoSaved`(4개 국어) 삭제. `58mm 이미지 저장`(티니프린트, `#saveThermal58`·`#checkThermal58`·`#pkgThermal58`)·`⚡ X6 블루투스 바로 출력`·동의서 완료 큰 `🖨️ 블루투스 출력` 버튼은 그대로 |
| 유지 | v37 환자 화면 배합금기 0건(관리자·의료진 접수표·58mm PNG·X6·요약 복사에는 유지) · 동의서 완료 → 자동 저장 → 큰 출력 버튼(모바일 84px·24px) · X6 Web Bluetooth · 4개 국어 |
| 버전 | 스크립트 `?v=38`, `sw.js` `CACHE='iv-care-v38'`, v36 캐시 규칙(네트워크 우선 · `cache:'reload'` 프리캐시 · `cache:'no-cache'`) 그대로 |
| 검증 | `tools/verify-v38.py` — A 정적 · B 업그레이드(v37→v38)·오프라인 · M 모바일 390×844(58mm 고정·토글 0·네모닉 0·접수표 인쇄 폭 54mm·58mm PNG 384px) · E 4개 국어 · F 동의서 완료 큰 버튼 · G admin |

## v37 — 환자 화면 배합금기 경고 제거(관리자·의료진 출력물 전용) · 동의서 완료 → 자동 저장 → 큰 블루투스 출력 버튼

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs`·`core.js`·`x6-ble.js`·`photos.js`·`qrcode-mini.js`·`consent-doc.js`·`consent-store.js`·`manifest.json` 무수정 (**Apps Script 재배포 불필요** — `index.html`·`i18n.js`·`sw.js` 변경, `admin.html`·`care.html` 은 스크립트 `?v=37` 승격만).

| 항목 | 내용 |
| --- | --- |
| 환자 화면 배합금기 제거 | 결과 화면 「확인해 주세요」의 `🛑 배합금기 — …` 경고 카드, 추천 수액 카드의 `⚠️ 배합금기` 배지, `사전 요약` 주의 표시, 패키지 메뉴의 상시 각주(`pkgSafeB`·`pkgSafeMix`·`pkgSafeMix2`)·카드 경고(`pkg-card__mix`)·선택 바 경고(`pkg-bar__mix`)를 표시하지 않는다. `isMixNote()` 로 `plan.notes` 중 배합금기(`mix*`)만 걸러 내고, 배합금기뿐이면 `확인해 주세요` 머리말도 내지 않는다(빈 카드 금지). 임신·당뇨·알레르기 등 다른 환자용 주의사항은 그대로 |
| 유지되는 곳 | `core.js` 의 `mixingIssues`·`buildPlan` 배합금기 안전 계산은 무변경 · `admin.html` 관리자 모드(안내 각주·코스/패키지 경고·토글) · 의료진용 출력물 — 80mm 접수표(`rcNotes`)·패키지 접수표·58mm PNG/X6/네모닉 캔버스·요약 복사(`plainSummary`) |
| 동의서 자동 저장 | 추천 3가지 중 하나 선택 → `이 수액으로 비급여 동의서 작성` → 확인(체크·성명·서명)을 누르면 기존 `IVCONSENT_STORE.save()` 로 **바로 자동 저장**(별도 저장 클릭 없음). 실패하면 조용히 넘기지 않고 한 줄 안내(`csSaveErrInline`) + `다시 시도` 버튼(`#consentRetry`) |
| 동의서 완료 화면 | 저장 성공 직후 모달이 완료 화면(`#consentDone`)으로 바뀐다 — `✅ 동의서 저장 완료` 배지 · `동의서가 저장되었어요` · **풀폭 큰 출력 버튼**(`#consentBigPrint`, 높이 84~96px · 글자 24~25px 굵게 · 진한 청록 바탕 흰 글씨) · `💾 동의서 저장 완료` · `다음 환자분 · 처음으로`(`#consentDoneNext`) |
| 큰 출력 버튼 | X6 지원(안드로이드·PC/맥 크롬): `🖨️ 블루투스 출력` → 누르면 기존 `x6Print('plan'|'package')` 실행, `출력 중… N%` → `출력 완료 · 다시 출력`. 미지원(인앱·아이패드): 같은 큰 버튼이 `🖨️ 58mm 이미지 저장 (티니프린트)` 로 바뀌어 58mm PNG 저장을 실행하고 안내 문구를 보여 준다. 패키지 전용 동의서면 패키지 접수표를 출력 |
| i18n | 새 키 10종(`csDoneBadge`·`csDoneTitle`·`csDoneSub`·`csDonePrint`·`csDonePrinted`·`csDoneAlt58`·`csDoneHintX6`·`csDoneHint58`·`csSaveErrInline`·`csRetry`) ko/en/ja/zh 4개 국어 |
| 버전 | 스크립트 `?v=37`, `sw.js` `CACHE='iv-care-v37'`, v36 캐시 규칙(네트워크 우선 · `cache:'reload'` 프리캐시 · `cache:'no-cache'`) 그대로 |
| 검증 | `tools/verify-v37.py` — A 정적 · B 업그레이드(v36→v37)·최신성·오프라인 · E i18n 14키·X6 버튼 · M 환자 화면 배합금기 0건/출력물 유지 · F 동의서 완료·자동 저장·큰 버튼(지원/미지원/실패 재시도) · G admin 배합금기 유지 |

## v36 — 캐시 꼬임 수정: 스크립트 `?v=36` 버전 쿼리 · JS/HTML 네트워크 우선

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs`·`core.js`·`i18n.js`·`x6-ble.js`·`photos.js`·`qrcode-mini.js`·`consent-doc.js`·`consent-store.js`·`manifest.json` 무수정 (**Apps Script 재배포 불필요** — `index.html`·`admin.html`·`care.html`·`sw.js` 만 변경).

| 항목 | 내용 |
| --- | --- |
| 증상 | 폰에서 열었을 때 `btnPrint58`·`paperLabel`·`paper80`·`paper58`·`btnThermal58`·`x6Idle`·`x6Density`·`x6Light`·`x6Normal`·`x6Dark`·`x6NotConnected`·`x6Disconnect`·`paperHint58` 같은 **i18n 키 이름이 그대로 노출**되고 버튼이 반응하지 않음 |
| 원인 | `sw.js` 가 `navigate`(`index.html`)만 네트워크 우선으로 내려주고 `./i18n.js`·`./core.js`·`./x6-ble.js` 등은 `?v=` 없는 **캐시 우선**이라, 구버전 서비스워커 캐시가 남은 폰에서 **새 HTML + 옛 JS(v33/v34)** 가 섞여 실행됨. 없는 번역 키는 `IVI18N.t()` 가 키 문자열을 그대로 돌려줘 raw 키가 찍힘 |
| 스크립트 버전 쿼리 | `index.html`(8종)·`admin.html`(5종)·`care.html`(1종)의 로컬 `<script src>` 에 **`?v=36`** — HTML 과 같은 버전의 JS 세트만 불러온다. 다음 버전도 `index.html`·`admin.html`·`care.html`·`sw.js` 의 숫자를 함께 올린다 |
| `sw.js` v36 | `CACHE = 'iv-care-v36'` · `ASSETS` 를 `./config.js?v=36` … `./x6-ble.js?v=36` 로 일치 · 같은 origin 의 **`.js` / `.html` 은 네트워크 우선**(`fetch(req,{cache:'no-cache'})` 로 HTTP 캐시 `max-age=600` 재검증, 실패 시 `caches.match(req)` 폴백, 캐시 미스면 503) · `navigate` 도 `cache:'no-cache'` 로 항상 새 HTML |
| 프리캐시 | install 은 `cache.addAll` 대신 `fetch(new Request(url,{cache:'reload'}))` 로 **HTTP 캐시를 건너뛰고** 받는다 — `addAll` 기본 모드는 GitHub Pages `max-age=600` 에 걸려 방금 배포한 새 HTML 대신 옛 HTML 을 새 캐시에 넣을 수 있음(시뮬레이션에서 확인) · `skipWaiting()` · activate 에서 옛 `iv-care-*` 캐시 삭제 · `clients.claim()` 유지 |
| SW 등록 | `register('sw.js', { updateViaCache: 'none' })` — sw.js 갱신 확인이 HTTP 캐시에 막히지 않게 |
| i18n 키 | 브리프 14키(`x6Btn`·`x6Idle`·`btnPrint58`·`btnThermal58`·`paperLabel`·`paper80`·`paper58`·`paperHint58`·`x6Density`·`x6Light`·`x6Normal`·`x6Dark`·`x6NotConnected`·`x6Disconnect`) 모두 **ko/en/ja/zh 4개 국어**에 실문구 존재(내용 무변경, v34·v35에서 이미 추가됨) |
| X6 버튼 동작 | 지원 브라우저: 활성 → 클릭 시 `navigator.bluetooth.requestDevice` 호출(기기 선택 취소 시 `error/cancelled`·`busy` 해제, 고착 없음) · 미지원(인앱 브라우저·iPad Safari 등): 버튼 **비활성 + 안내 툴팁**, 버튼 자리에 `x6Unsupported` 안내 문구 표시(예외 0). **인앱 브라우저(X 닫기 버튼이 있는 Custom Tab)에서는 Chrome 에서 열어야 Web Bluetooth 가 됩니다** |
| 검증 | `tools/verify-v36.py` — A 정적 · B/C/D 업그레이드 시뮬레이션(v35 서비스워커 + v34 `i18n.js`/`core.js` 캐시에서 raw 키 재현 → v36 배포 후 reload → `?v=36` 8종 로드 · 캐시는 `iv-care-v36` 만 · 옛 캐시 삭제 · raw 키 0 → 같은 `?v=36` URL 내용 교체 즉시 반영 → 오프라인 폴백 → 오프라인→온라인 복귀) · E i18n 14키×4개 국어 실제 번역 · X6 버튼(지원 mock/미지원) · 전체 2~3분(`V36_PARTS=A` / `B` / `E` 로 나눠 실행) |

## v35 — X6 미니 감열 프린터(FCC 2A5WI-X6) Web Bluetooth 직출력

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs`·`consent-doc.js`·`consent-store.js`·`admin.html`·`core.js` 무수정 (**Apps Script 재배포 불필요** — `x6-ble.js` 신규 + `index.html`·`i18n.js`·`sw.js` 변경).

| 항목 | 내용 |
| --- | --- |
| 새 모듈 `x6-ble.js` | `window.X6BLE` — 안드로이드 크롬·PC/맥 크롬의 `navigator.bluetooth`(Web Bluetooth)로 **X6 / X6h / AF30·AE30 계열 58mm(384도트, 1bpp) BLE 감열 프린터**에 GATT 직접 연결한다. `requestDevice` filters `services AE30·AF30` + `namePrefix X6·x6·SC` · `optionalServices AE30·AF30·FF00`. Service **AE30 → 없으면 AF30** · Write **AE01**(`writeWithoutResponse` 우선, 없으면 `writeValue`) · Notify **AE02**(구독 시도, 없거나 실패해도 계속) |
| 패킷 · 프로토콜 | `51 78 <cmd> 00 <len_lo> <len_hi> <payload…> <crc8(payload)> FF` (CRC-8 poly `0x07`, init 0, payload만). 시작 `0xA4 [0x35]` 품질 → `0xAF` 열 에너지(진하기 LE u16) → `0xBD [0x19]` 공급 속도 → `0xBE [0x00]` 이미지 모드 → `0xA6` lattice start(`AA 55 17 38 44 5F 5F 5F 44 38 2C`). 이미지: **첫 줄 전체 흰 줄(0x00×48)** 1줄 → 384px 1비트 캔버스를 행마다 **48바이트(LSB=가장 왼쪽 도트, 1=검정)** `0xA2` raw single scanline 으로 전송. 끝: `0xA1` 종이 공급 100px → `0xA6` lattice end(11B `AA 55 17 00 00 00 00 00 00 00 17`, CRC `0x11`). 흐름 제어: AE02 알림 `51 78 AE 01 01 00 10 70 FF`(버퍼 참) → `… 00 00 FF`(준비) 올 때까지 pause (5초 응답 없으면 계속, 2회 후 무시) |
| 레이아웃 재사용 | 접수표 레이아웃을 새로 만들지 않고 v34 **`thermal58Canvas(spec)`** 의 가로 384px 순흑/순백 캔버스를 그대로 `X6BLE.encodeCanvas()` 로 1비트 행 인코딩해 보낸다 — 수액 상담 결과(`thermal58PlanSpec`) · 사전문진·비만(`thermal58CheckSpec`) · 패키지(`thermal58PackageSpec`) 세 가지 모두 |
| 진하기 | `진하게 / 보통 / 연하게` 3단계 (`localStorage ivc.x6.density`, 기본 보통) → `0xAF` 열 에너지 **20000 / 12000 / 8000** (LE `20 4E` / `E0 2E` / `40 1F`). 근거: `theMsfx/ppX6Tool` `--energy 1..10 → energy×4000`, 기본 3 = 12000. `cicloid/printable` 해설은 피드 속도(0xBD)가 더 큰 밝기 손잡이라고 하므로, 현장에서 흐리면 `진하게`를 쓴다 |
| 청크 · 폴백 | BLE 쓰기 최대 **100B**(56B 프레임 = 1회 쓰기) → 쓰기가 거부되면 **20B 로 낮춰 재시도**하고 `localStorage ivc.x6.chunk` 에 기억. 행 간 6ms 미세 대기. `NetworkError` 는 `gatt.connected` 로 링크 끊김과 구분 |
| 재연결 편의 | 한 번 고른 `BluetoothDevice` 를 메모리에 유지 → 다음 환자는 **기기 선택 창 없이 바로 출력**. 연결이 끊겼으면 같은 기기로 자동 재연결(`gatt.connect()`), 그것도 실패하면 선택 창을 다시 연다. `연결 해제` 는 GATT 만 끊고 기억은 유지. `다음 환자`(resetState) 때는 연결을 유지하고 상태 문구만 초기화 |
| UI | 결과 화면·사전문진 결과의 `.ractions`/`.check-acts` 와 패키지 선택 바에 **`⚡ X6 블루투스 바로 출력`**(패키지 바는 `⚡ X6 출력`). 함께 붙는 상태 패널: `연결 중… → 출력 중… N% → 출력 완료! 종이를 떼어 주세요`, 실패 시 한 줄 원인 + 접힌 **`연결 진단 로그 보기`**(기기명/id · 서비스 · 쓰기/알림 특성 UUID · 쓰기 방식·청크 · 오류). 보조 컨트롤: 진하기 세그먼트 · `연결 해제` |
| 미지원 환경 | `navigator.bluetooth` 가 없는 iPad Safari 등에서는 버튼을 **비활성 + 툴팁** `안드로이드·PC 크롬 지원 — 아이패드는 58mm PNG → 티니프린트 사용` 으로 두고, 같은 문구의 안내를 패널 자리에 보여 준다(패널 없음). 58mm PNG 저장은 그대로 |
| 오류 코드 | `cancelled`(선택 창 닫음·조용히) · `unsupported` · `permission` · `gesture`(버튼을 한 번 더) · `bluetooth_off` · `connect_failed` · `no_service` · `no_write` · `write_failed` · `disconnected` · `busy` · `empty` · `unknown` — 모두 4개 국어 (`x6Err_*`) |
| 와이어 근거 | `theMsfx/ppX6Tool` `printX6.py` · parzivail "Documenting the X6h Mini BLE Thermal Printer" · `cicloid/printable` `docs/PROTOCOL.md` §11 (X6/X6h) · `bitbank2/Thermal_Printer` lattice 상수. 2027-01-02 공개 자료 기준이며 실물 프린터 첫 테스트 전이다 |
| 캐시 | `sw.js` `CACHE = 'iv-care-v35'` · ASSETS 에 `./x6-ble.js` |
| 검증 | `tools/verify-v35.py` — CRC-8 기준 벡터 · 프레임 바이트 · LSB 48B 인코딩 · Web Bluetooth mock 으로 초기화/행/종료 시퀀스 · 진행률 · 재연결 · 진하기 · 흐름 제어(0x10/0x00) · 20B 폴백 · 오류 6종 · 미지원 환경 · 사전문진/패키지 · 4개 국어 · 모바일 390/데스크톱 1280 레이아웃 · v34 회귀. 전체 실행은 약 6~7분(셸 제한이 있으면 `V35_PARTS=A,B,C` 처럼 나눠 실행) |

### 첫 테스트 방법 (안드로이드 크롬)
1. 폰 크롬에서 https://cnddmlek-hash.github.io/iv-care-pwa/ 를 열고(이전 캐시가 있으면 한 번 새로고침) 블루투스와 위치 권한을 허용한다.
2. X6 프린터 전원을 켜고 상담 결과 화면에서 수액 코스를 고른 뒤 **`⚡ X6 블루투스 바로 출력`** → 뜨는 목록에서 `X6…` 기기를 선택(처음 한 번만).
3. 종이가 나오면 성공. 흐리거나 진하면 패널의 **진하기**를 바꿔 다시 출력하고, 실패하면 **`연결 진단 로그 보기`**의 내용을 확인한다.

## v34 — 58mm 감열 프린터(티니프린트 Tiny Print) · 추천 수액 3가지 선택 · 동의서는 선택 후에 · 금액 표시

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs`·`consent-doc.js`·`consent-store.js` 무수정 (**Apps Script 재배포 불필요** — `index.html`·`core.js`·`i18n.js`·`admin.html`·`sw.js` 만 변경). 새 설정 필드 `paper`(80mm/58mm)·`priceRev`(2)는 예전 서버 그대로 설정 JSON 안에 저장된다.

### 1) 58mm(실인쇄폭 48mm) 미니 감열 프린터 대응
| 항목 | 내용 |
| --- | --- |
| 접수표 용지 80mm / 58mm | 결과 화면·사전문진 결과의 인쇄 버튼 옆 **`접수표 용지 [80mm][58mm]`** 세그먼트로 한 번에 전환(기본 80mm · `localStorage ivc.paper` 기억). `admin.html` 병원 설정에도 **`접수표 용지 폭`** 선택 추가(기본 80mm, 설정 JSON `paper`로 원격 저장). 표시 라벨도 폭에 맞춰 바뀐다 — `접수표 출력 (58mm)` · `58mm 접수표 인쇄` · 패키지 `접수표 출력 (58mm)` |
| 58mm 인쇄(`@page`) | `<style id="pageStyle">` 로 `@media print{@page{size:58mm auto;margin:2mm}}` 를 끼워 넣고 `html.paper58` 전용 인쇄 CSS(인쇄 폭 54mm·2단 접지형 라벨/값 행·작은 글자·구분선·여백, QR 17mm)를 적용. 80mm 규칙은 그대로 |
| 58mm 전부 출력 | 수액 상담 접수표(`renderReceipt`) · 패키지 접수표(`renderPackageReceipt`) · 사전문진·비만 접수 요약(`renderCheckReceipt`) 모두 58mm에서 한 글자도 잘리지 않는다. v29·v30 배합금기 경고(`ATP + 미네랄`, `글루타치온 + 치옥트산`)·진찰 우선 배너·오프라인 QR(`care.html`) 포함 |
| 티니프린트(Tiny Print)용 58mm PNG | 결과 화면 **`58mm 이미지 저장`**(`#saveThermal58`) · 사전문진 결과 **`58mm 이미지 저장`**(`#checkThermal58`) · 패키지 선택 바 **`58mm 저장`**(`#pkgThermal58`). `thermal58Canvas()` 가 **가로 384px**(48mm×203dpi = 384도트 1:1) · 세로 자동 높이 · **순흑(#000)/순백(#fff) 1비트 PNG** 로 그린다 — 2배(768px)로 그린 뒤 2×2 평균 휘도 128 기준으로 깎아 회색·안티앨리어싱 0, QR 모듈은 정수배(3~7px)·조용한 영역 4모듈 포함(최대 190px). 파일명 `iv-receipt-58mm-HHMMSS.png`, 저장 안내 `58mm 이미지 저장 완료! 티니프린트(Tiny Print) 앱에서 불러와 출력하세요` |
| 기존 80mm·네모닉 유지 | `접수표 출력`(80mm `@page 80mm auto; margin 4mm`) · `네모닉 저장`(640×640 `iv-receipt-80x80-HHMMSS.png`) 그대로. 결과 화면 아래 안내 `58mm 이미지 저장은 티니프린트(Tiny Print) 앱으로 불러와 출력해요` |

### 2) 추천 수액 3가지 → 환자가 직접 선택 → 비급여 치료 동의서
| 항목 | 내용 |
| --- | --- |
| 추천 3가지 | `core.js buildPlan` 이 금기 필터를 통과한 코스 중 적합도 순 **상위 3개**(`recommendations`, 통과 코스가 3개 미만이면 가능한 만큼)를 만든다. 결과 화면 `#recPick` 에 `1순위 추천` / `2순위 추천` / `3순위 추천` 카드 3장(코스명·한 줄 설명·포함 성분·기본액·소요시간·제외 성분·배합금기 칩·금액)을 데스크톱 3열·모바일 세로로 동등하게 보여 주고, 환자가 카드를 탭해 1개를 고른다(처음엔 선택 없음) |
| 금액 표시 | 카드에 **코스 금액**을 표시한다(`admin.html` 토글 `코스 가격 표시` **기본 ON**). 비어 있거나 `0원`이면 `별도 문의`(원내 문의)로 표시. 예전(v33 이하) 저장 데이터의 `showPrice:false` 는 '기본 꺼짐'이었으므로 `priceRev` 2 이전 데이터는 새 기본값(ON)으로 본다 — v34 관리자에서 끄고 저장하면 그때부터 숨김. 선택한 코스 금액은 동의서·80mm/58mm 접수표·티니프린트 PNG·화면 요약에 모두 반영 |
| 동의서는 선택 후에만 | 분석 결과가 뜰 때 **자동으로 동의서가 열리지 않는다**(`showResult` 자동 `openConsent` 제거 · 패키지 모달 닫힘 시 자동 열림도 제거). 선택 전에는 하단 주 버튼 **`이 수액으로 비급여 동의서 작성`**(`#openConsent`, `btn--consent-go`)이 비활성이고 `먼저 원하시는 수액 코스를 선택해 주세요` 안내(`#recHint`)가 보인다. 선택 전 `접수표 출력`·`58mm 이미지 저장`·`네모닉 저장`·`요약 복사`도 같은 안내로 잠긴다 |
| 선택 후 연동 | 고른 카드가 선택 표시(`✓ 선택됨` · `is-on`)가 되고 `st.plan.primary` 로 반영 → 그 코스의 이름·포함 성분·금액이 **비급여 치료 동의서**(코스명·포함 성분·금액) · 80mm/58mm 접수표(`선택한 수액` 섹션 + `비용`) · 58mm PNG · 네모닉 · 요약 복사 · 우측 요약(선택한 수액/다른 추천)에 모두 그대로 쓰인다. 동의서 `확인`(태블릿 자동 저장) 뒤 모달을 닫으면 `접수표 출력`·`58mm 이미지 저장`·`네모닉 저장` 으로 바로 이어진다 |
| 4개 국어 | `i18n.js` — `recPickK`·`recPickHint`·`recPickOk`·`recAria`·`recRank1~3`·`recPicked`·`recNone`·`btnConsentGo`·`rcPickedK`·`btnPrint58`·`ckPrint58`·`pkgActReceipt58`·`btnThermal58`·`btnThermal58Short`·`btnThermal58Tip`·`paperLabel`·`paperAria`·`paper58Tip`·`paperHint58`·`toastPaper`·`toastThermal58Saved` + `hvPrimary`=`선택한 수액`, `hvSecondary`=`다른 추천` |
| 캐시 | `sw.js` `CACHE = 'iv-care-v34'` |
| 검증 | `tools/verify-v34.py` — 3가지 추천·선택 전 잠금·선택 후 연동·자동 열림 0 · 58mm 인쇄 폭 54mm·QR·배합금기 · 티니프린트 384px 순흑/순백 PNG(회색 0) · 사전문진·패키지 · 금액 표시(기본 ON·빈 금액 문의) · 모바일 390px · 4개 국어 · 관리자 저장 · v33 회귀 |

## v33 — 문진 칩 자동 줄바꿈 · 비급여 치료 동의서 · 「확인」 자동 태블릿 저장 · 패키지 바로 실행

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs`·`core.js`·`consent-store.js` 무수정 (**Apps Script 재배포 불필요** — `index.html`·`consent-doc.js`·`i18n.js`·`admin.html`·`sw.js` 만 변경)

| 항목 | 내용 |
| --- | --- |
| 빠른 선택 칩 자동 줄바꿈 | `index.html` `.chips` — 가로 스크롤(`overflow-x:auto`) 제거 → `flex-wrap:wrap`, `.chip` 에 `flex:0 1 auto;min-width:0;max-width:100%`. 증상·기간·생활 패턴·안전 확인 모든 단계에서 칩이 오른쪽에서 잘리지 않고 다음 줄로 내려간다. 커스텀 증상 13개(기본 6 + 7)·생활 패턴 12개 기준 데스크톱 1280×800(2줄)·태블릿 1024×768(2줄)·모바일 390×844(5줄) 모두 잘림·가로 넘침 0, 입력창과 겹침 0. 컴포저 상단 페이드도 고정 10px 로 바꿔 여러 줄 칩이 페이드 위에 걸치지 않는다 |
| 동의서 이름·내용 | `consent-doc.js` 4개 국어 — 제목 **`비급여 치료 동의서`**(EN `Non-covered Treatment Consent Form` · JA `自費治療 同意書` · ZH `自费治疗同意书`), 동의문 **`본 비급여 치료를 받는 것에 동의합니다.`**. `3. 배합금기 및 분리 투여 안내` 섹션(sec3·sec3a~d)과 배합금기 성분 문구를 동의서 HTML·인쇄·A4 PNG 에서 **완전히 제거** → `1. 치료 안내 (비급여)` · `2. 주요 주의사항 및 부작용` · `3. 확인 및 서명` 만 남는다. `index.html` 모달 기본 제목·`admin.html` 보관함 모달 제목도 `비급여 치료 동의서` 로 통일 |
| 배합금기 경고 유지 | 원내 의료진·간호사 확인용 배합금기 경고는 **그대로 유지** — 결과 화면·80mm 접수표·패키지 모달 각주·선택 바·관리자 화면의 `배합금기: ATP + 미네랄 계열…` / `글루타치온 + 치옥트산…` 경고(v29·v30), `admin.html` 배합금기 안내 문구도 결과·접수표 기준으로만 표기 |
| 동의서 「확인」 자동 저장 | 동의서 모달의 환자용 메인(강조) 버튼 **`확인`**(`#consentConfirm`, 4개 국어 KO 확인 · EN Confirm · JA 確認 · ZH 确认). 체크 2개·성명·서명을 검증한 뒤 `IVCONSENT_STORE.save`(기존 태블릿 보관함, IndexedDB)로 **즉시 자동 저장** → `동의서가 태블릿에 저장됐어요. 감사합니다.` 안내 후 모달이 깔끔하게 닫힌다 |
| 중복 저장 방지 | `consentSaving` 으로 저장 중 연타 차단, `consentFingerprint(병원·언어·날짜·성명·코스·포함 성분·패키지·금액)` 로 같은 동의서 재클릭 시 `이미 저장된 동의서예요.` 안내만 하고 저장하지 않는다. `다음 환자`(resetConsentForm) 시 지문 초기화 |
| 인쇄·PNG 보조 유지 | 기존 `원내 보관용 인쇄 (A4/80mm)` · `이미지로 저장 (PNG)` · `닫기` 버튼은 보조 버튼으로 유지(인쇄·PNG 는 저장을 만들지 않음). 수동 `태블릿 보관함에 저장` 버튼은 `확인` 자동 저장으로 통합(제거). 관리자 `📋 동의서 보관함` 에서 언제든 보기·PNG·A4 인쇄 가능 |
| 패키지 바로 실행 | `맞춤 수액 프로그램` 패키지 모달 하단 선택 바(`#pkgBar`)에 선택 시 **`동의서 작성`** · **`접수표 출력`** 버튼 추가(4개 국어 — EN `Consent form` · `Print receipt`, JA `同意書を作成` · `受付票を印刷`, ZH `填写同意书` · `打印接诊单`). `선택 해제`·`닫기` 는 그대로, `.pkg-bar__act` `flex-wrap:wrap` 으로 모바일 390px 에서도 줄바꿈만 되고 넘침 0 |
| 패키지 → 동의서 작성 | 상담 전이라도 선택한 패키지명·횟수·포함 성분으로 **비급여 치료 동의서**(배합금기 문구 없음)를 바로 연다(`packageConsentVals`, 상담 결과 뒤에는 기존 코스+패키지 동의서). 환자가 `확인` 하면 보관함에 1건 자동 저장(코스명 `01 내맘대로 10 · 선택 10회`, 포함 성분 9개) |
| 패키지 → 접수표 출력 | 선택한 패키지명·횟수·포함 성분으로 기존 80mm 접수표(`#receiptOut`·`@page 80mm`)를 바로 만들어 인쇄한다(`renderPackageReceipt`). 원내 의료진용 배합금기 경고 2종(`data-mix="atpMineral"`·`"glutathioneThioctic"`)을 기존과 같이 포함 |
| 캐시 | `sw.js` `CACHE = 'iv-care-v33'` |
| 검증 | `tools/verify-v33.py` — 366 PASS (정적 · 커스텀 칩 13개 줄바꿈 데스크톱·태블릿·모바일·EN · 동의서 모달·A4 PNG 문구 검증 · 확인 자동 저장 1건·성공 안내·연타·재클릭 중복 0 · 인쇄/PNG 보조 · 배합금기 경고 유지 · 패키지 01 접수표·동의서·확인 저장 · 모바일 390px 버튼 줄바꿈 · 4개 국어 라벨) |

## v32 — 관리자 자동 임시 초안(드래프트) · 세션 만료 보호

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs`·`core.js`·`index.html` 무수정 (**Apps Script 재배포 불필요** — `admin.html`·`sw.js` 만 변경)

| 항목 | 내용 |
| --- | --- |
| 자동 임시 저장 | 편집 중인 `draft` 스냅샷을 병원별로 `localStorage` 에 자동 저장 — 기본 병원 `ivc.draft`, 그 외 병원 `ivc.draft.<clinic>`. `{ v:1, clinic, savedAt, data }` 형식. 입력칸(`input`)·선택/체크(`change`)·제품·증상·생활 패턴·메뉴·패키지·코스 추가/삭제/이동/순서 변경·색상·로고·배경·광고·이전 설정 불러오기·JSON 가져오기 등 모든 편집 뒤 **400ms 디바운스**로 저장하고 상태줄에 `임시 초안 자동 저장 · HH:MM:SS — 저장 버튼을 눌러야 반영돼요` 를 표시한다 |
| 초안 삭제 | 「이 기기에 저장」 또는 「원격 저장」이 **성공**하면 해당 병원의 임시 초안을 삭제(`dirty=false`). 편집을 되돌려 현재 내용이 저장본과 같아져도 초안을 지운다 |
| 복구 배너 | 로그인 후 편집 화면 진입·병원 전환 시 해당 병원 임시 초안이 현재 저장본과 다르면 상단 배너 **「저장되지 않은 작성 중 초안이 있어요 (저장 시각). 불러올까요?」** + `초안 복구` / `버리기` 버튼 표시. 복구하면 편집 화면에 되살려 저장 대기 상태로 두고, 버리기는 confirm 후 초안만 삭제(저장본 유지) |
| 세션 만료 보호 | `setInterval` 의 `expires` 도달·`apiPost` 의 `SESSION` 오류·`pageshow(bfcache)` 시 `lockScreen('expired')` 가 화면을 닫기 **전에 현재 `draft` 를 임시 초안으로 무조건 저장**. 로그인 화면에 `세션이 만료돼 자동 로그아웃됐어요. 작성 중이던 내용은 이 기기에 임시 저장돼 있어요 (시각). 다시 로그인하면 그대로 복구할 수 있어요.` 배너 표시 |
| 직접 로그아웃 | 미저장 변경이 있으면 `저장되지 않은 변경 내용이 있어요. 로그아웃하면 임시 초안으로 보관돼요. 로그아웃할까요?` confirm(취소 시 유지). 확인하면 임시 초안으로 보관 후 로그아웃 |
| 창 닫기 보호 | `beforeunload` — 저장되지 않은 변경(`dirty`)이 있으면 탭 닫기·새로고침 시 브라우저 기본 확인창 + 임시 초안 플러시. 저장을 마치면(`dirty=false`) 확인창이 뜨지 않는다 |
| 서버 세션 만료 시간 | `server-v25/ClinicServerV25.gs` — 로그인 시 `expires = Date.now() + 7200000` (**2시간**, 캐시 TTL 7200초, 요청해도 연장되지 않음) |
| 캐시 | `sw.js` `CACHE = 'iv-care-v32'` |
| 검증 | `tools/verify-v32.py` — 자동 임시 저장·디바운스 · beforeunload · 배너 복구·버리기 · SESSION 만료·setInterval 만료 · 로그아웃 confirm · 병원별 키·병원 전환 · 저장 시 초안 삭제 · v28~v31 회귀 · 모바일 390px · 콘솔 에러 0 · saveConfig 0 |

## v31 — 관리자 추천 코스 '추천할 증상'·'추천할 생활 패턴' 직접 추가·삭제

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs` 무수정 (**Apps Script 재배포 불필요** — `admin.html`·`core.js`·`index.html` 만 변경, 설정 JSON 에 `conditions`·`patterns` 가 함께 저장됨)

| 항목 | 내용 |
| --- | --- |
| 추천할 증상 추가 | 각 추천 코스 카드의 `추천할 증상` 아래 `새 증상명` 입력칸 + `+ 증상 추가` 버튼(입력칸에서 Enter로도 추가). 추가하면 `draft.conditions` 에 `{id, emoji, chip, label, tag, weights, kw}` 새 항목이 생기고 현재 코스의 `cw` 에 자동 체크(`=3`), 모든 코스의 증상 목록에 즉시 나타난다. 같은 이름이 이미 있으면 새로 만들지 않고 기존 항목을 자동 체크 + 토스트 안내 |
| 추천할 생활 패턴 추가 | `추천할 생활 패턴` 아래 `새 생활 패턴` 입력칸 + `+ 패턴 추가`(Enter 지원) → `draft.patterns` 에 `{id, emoji, label, weights, kw}` 추가 · 현재 코스 `pw` 에 자동 체크. 중복 이름은 기존 항목을 자동 체크 |
| 삭제 | 각 증상·생활 패턴 칩 옆 `×` 버튼(aria-label·title `「증상명」 증상 삭제` / `「패턴명」 생활 패턴 삭제`) → confirm `「이름」 증상을 전체 목록에서 삭제할까요?` 확인 후 목록과 모든 코스의 `cw`·`pw` 에서 제거. 증상·생활 패턴은 각각 1개 이상 남아야 하며, 마지막 1개는 confirm 없이 안내 토스트로 보호 |
| 하위 호환 | 기존 병원 설정 JSON 에 `conditions`·`patterns` 가 없으면 항상 기본값(`CORE.CONDITIONS`·`CORE.PATTERNS`)으로 fallback. 저장·원격 저장·JSON 백업·기기 저장에 함께 포함되며 `config.js`·서버 변경 없음 |
| 환자 화면 | `index.html` 은 `config.conditions`·`config.patterns` 가 있으면 그 목록을 문진 칩·결과·접수표·요약에 사용하고, 없으면 기존 기본값을 쓴다. 커스텀 항목은 `kw` 로 자유 문장 입력도 매칭하며, 번역이 없으면 입력한 한글 그대로 표시(4개 국어). 기본 항목(`wellness`·`none`)을 지워도 첫 항목으로 정상 동작 |
| 캐시 | `sw.js` `CACHE = 'iv-care-v31'` |
| 검증 | `tools/verify-v31.py` — 175 PASS (정적 · core 정규화/커스텀 매칭·점수 · admin 추가/중복/빈 이름/Enter/× 취소·확인 삭제/마지막 1개 보호 · 환자 화면 칩·결과·접수표·자유 문장·EN · 필드 없는 기존 데이터 fallback · v28~v30 회귀 · 모바일 390px · 콘솔 에러 0) |

## v30 — 배합금기: 글루타치온(백옥) + 치옥트산·티옥트산(신데렐라) 혼합 금지 → 별도 라인 분리 투여

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs` 무수정 (**Apps Script 재배포 불필요** — 프론트엔드·문서만 변경)

| 항목 | 내용 |
| --- | --- |
| 감지 규칙 | `core.js` `mixingIssues()` — 제품명·id 기준으로 글루타치온 계열(`글루타치온`·`백옥`·`glutathione`·`グルタチオン`·`谷胱甘肽`)과 치옥트산·티옥트산 계열(`치옥트산`·`티옥트산`·`신데렐라`·`thioctic`·`lipoic`·`알파리포산`·`チオクト`·`硫辛酸`)이 한 코스/패키지에 함께 있으면 감지. v29 ATP+미네랄 규칙과 함께 최대 2건 반환(코스는 조제 제외 성분을 뺀 최종 구성 `adaptCourse` 기준) |
| 핵심 문구 | **글루타치온(백옥)과 치옥트산(티옥트산·신데렐라)은 혼합 금지예요. 한 수액에 섞지 않고 별도 라인으로 따로 맞으셔야 합니다.** · 접수표/의료진용 간결: `배합금기: 글루타치온 + 치옥트산(티옥트산) 혼합 금지 → 별도 라인 분리 투여` |
| 기본 데이터 | 기본 코스 4 `광채·항산화 케어 코스`(글루타치온 [백옥] + 티옥트산 [신데렐라] + 비타민 C)를 자동 감지 → 피부 상담 결과에 경고. 기본 패키지 `01 내맘대로 10`은 ATP+미네랄(미네랄5+ATP)과 글루타치온+치옥트산 두 규칙에 모두 해당(카드·선택 바 경고 2종), `02`·`03`은 없음 |
| 환자 결과 화면 | 1순위·보조 코스에 감지되면 `확인해 주세요` 영역에 강한 경고 box(`배합금기 — 글루타치온 + 치옥트산(티옥트산)`) + 1순위 카드 pill + 접수처·원장님 확인용 요약(hv) 주의 사항 pill |
| 맞춤 수액 프로그램 | 하단 각주에 기존 치옥트산+비타민C · ATP+미네랄 각주 아래 글루타치온+치옥트산 각주 상시 표시. 패키지 항목에 해당 성분이 함께 있으면 규칙마다 카드·선택 바 경고 |
| 80mm 접수표·네모닉 | `rcNotes`·`nemonicCanvas`가 간결 문구(`short`)를 `■ 복용·조제 전 필수 확인` 경고로 표시(두 규칙이면 경고 블록 2개) |
| 동의서 | `consent-doc.js` `sec3d` (KO·EN·JA·ZH) — HTML·A4 PNG·인쇄 모두. 기존 sec3a(치옥트산+비타민C)·sec3c(ATP+미네랄) 유지 |
| 요약 복사 | `배합금기: 글루타치온 + 치옥트산(티옥트산) 혼합 금지 → 별도 라인 분리 투여` 줄 추가 |
| 관리자 | `admin.html` 배합금기 자동 안내 각주에 두 규칙 안내. 포함 제품에 해당 성분이 함께 있으면 규칙별 카드 경고(체크박스 토글 시 즉시 갱신, 기본 코스 4는 처음부터 경고 표시) |
| 4개 국어 | `i18n.js` `pkgMixT2` UI + `note.mixGlutathioneThioctic`(title·text·short) KO·EN·JA·ZH |
| 캐시 | `sw.js` `CACHE = 'iv-care-v30'` |
| 검증 | `tools/verify-v30.py` — 219 PASS (정적 · core 감지/오탐지 · 기본 패키지 각주·카드 경고 2종 · 기본 피부/숙취 코스 · 커스텀 결과·접수표·네모닉·요약·동의서(PNG) · 단독 성분 오탐지 0 · v29 ATP+미네랄 회귀 · 두 규칙 동시 · EN · admin · 모바일 390px · 콘솔 에러 0) |

## v29 — 배합금기: ATP 성분 + 미네랄 계열 혼합 금지 → 별도 라인 분리 투여

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs` 무수정 (**Apps Script 재배포 불필요** — 프론트엔드·문서만 변경)

| 항목 | 내용 |
| --- | --- |
| 감지 규칙 | `core.js` `mixingIssues()` — 제품명·id 기준으로 ATP 성분(`ATP`·`아데노신`·`트리포스페이트`·`adenosine`·`triphosphate`)과 미네랄 계열(`미네랄`·`미네랄5`·`미네랄9`·`마그네슘`·`mineral`·`magnesium`)이 한 코스/패키지 선택 항목에 함께 있으면 감지. 코스는 조제 제외 성분을 뺀 최종 구성(`adaptCourse`) 기준 |
| 핵심 문구 | **ATP 성분과 미네랄 계열(마그네슘·미네랄5·미네랄9 등)은 혼합 금지예요. 한 수액에 섞지 않고 별도 라인으로 따로 맞으셔야 합니다.** · 접수표/의료진용 간결: `배합금기: ATP + 미네랄 계열 혼합 금지 → 별도 라인 분리 투여` |
| 환자 결과 화면 | 1순위·보조 코스에 감지되면 `확인해 주세요` 영역에 강한 경고 box(`배합금기 — ATP + 미네랄 계열`) + 1순위 카드 pill + 접수처·원장님 확인용 요약(hv) 주의 사항 pill |
| 맞춤 수액 프로그램 | 하단 각주에 기존 치옥트산+비타민C 각주 바로 아래 ATP+미네랄 각주 상시 표시. 패키지 항목에 둘 다 들어 있으면(기본 `01 내맘대로 10` = 미네랄5+ATP) 카드·선택 바에 경고 — 미네랄만 있는 `02`, 해당 없는 `03`은 표시 안 함 |
| 80mm 접수표·네모닉 | `rcNotes`·`nemonicCanvas`가 간결 문구(`short`)를 `■ 복용·조제 전 필수 확인` 경고로 표시 |
| 동의서 | `consent-doc.js` `sec3c` (KO·EN·JA·ZH) — HTML·A4 PNG·인쇄 모두. 기존 sec3a(치옥트산+비타민C) 유지 |
| 요약 복사 | `배합금기: ATP + 미네랄 계열 혼합 금지 → 별도 라인 분리 투여` 줄 추가 |
| 관리자 | `admin.html` 코스·패키지 편집 상단에 배합금기 자동 안내 각주, 포함 제품에 ATP+미네랄이 함께 있으면 카드 경고(체크박스 토글 시 즉시 갱신) |
| 4개 국어 | `i18n.js` `pkgMixT`·`pkgMixShort` UI + `note.mixAtpMineral`(title·text·short) KO·EN·JA·ZH |
| 캐시 | `sw.js` `CACHE = 'iv-care-v29'` |
| 검증 | `tools/verify-v29.py` — ALL PASS (정적 · core 감지/오탐지 · 기본 패키지 각주·카드 경고 · 커스텀 코스 결과·접수표·네모닉·요약·동의서(PNG) · ATP만/미네랄만 오탐지 0 · EN · admin · 모바일 390px · 콘솔 에러 0) |

## v28 — 관리자 '포함 제품'에서 제품 직접 추가·삭제 (추천 코스 · 패키지)

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs` 무수정 (**Apps Script 재배포 불필요** — `admin.html` 편집 화면만 변경)

| 항목 | 내용 |
| --- | --- |
| 포함 제품 추가 | `추천 코스` 카드와 `패키지` 카드의 `포함 제품` 아래에 `새 제품명` 입력칸 + `+ 제품 추가` 버튼(입력칸에서 Enter로도 추가). 이름을 넣고 추가하면 `draft.products`에 `{id, name, exclude:[]}`가 생기고, 그 코스의 `components`(또는 패키지의 `items`)에 자동 체크되며, 위 `수액 제품` 섹션과 다른 모든 코스·패키지의 `포함 제품` 목록에도 즉시 나타난다 |
| 중복 이름 | 같은 이름의 제품이 이미 있으면 새로 만들지 않고 그 제품을 현재 코스/패키지에 자동 체크 + 토스트 안내. 이미 체크되어 있으면 `이미 포함되어 있어요` 안내만 |
| 포함 제품 삭제 | 각 `포함 제품` 체크박스 옆 `×` 버튼(aria-label·title `「제품명」 제품 삭제`) → confirm `「제품명」 제품을 전체 목록에서 삭제할까요?` 확인 후 `draft.products`와 모든 코스 `components`·패키지 `items`에서 제거. `×`는 체크박스 라벨 밖에 있어 토글과 충돌하지 않음 |
| 기존 기능 | 위쪽 `수액 제품` 섹션의 `+ 제품 추가`·`삭제`·금기(`exclude`)·`↑ 위로`, 체크박스 토글, JSON 백업·복원, 원격 저장, PhotoDrive, 멀티병원(`?clinic=`) 그대로 |
| 캐시 | `sw.js` `CACHE = 'iv-care-v28'` |
| 검증 | `tools/verify-v28.py` — 83 PASS (정적 · 모의 서버 로그인 admin.html에서 코스/패키지 추가·중복·빈 이름·Enter·confirm 취소/확인 삭제·전체 목록 반영·기존 기능 회귀·모바일 390px 넘침 0·원격 저장 미호출·콘솔 에러 0) |

## v27 — 첫 화면 3개 선택지 런처 + 사전문진 / 비만·체중 문의 체크 → 접수표 요약

> 외부 API 추가 없음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs` 무수정 (**Apps Script 재배포 불필요** — `admin.html` 의 `homeModes` 토글은 기존 `saveConfig`·`getConfig` 가 data JSON 을 그대로 저장·반환하므로 서버 변경 없음)

| 항목 | 내용 |
| --- | --- |
| 첫 화면 런처 | 앱을 열면 대화 대신 3개 카드(데스크톱 3열 · 모바일 1열 스택) — `🩺 사전문진` / `💧 수액상담` / `⚖️ 비만·체중 문의`. 병원 로고·병원명·테마 색·언어 토글(KO/EN/JA/ZH)·우측 상단 `맞춤 수액 프로그램` 그대로 |
| `💧 수액상담` | 클릭 시 기존 v26 채팅 1단계 그대로 진입 (대화·진찰 우선 배너·맞춤 수액 프로그램·동의서·접수표 100% 유지). 모드 상단 `← 처음` 으로 런처 복귀 |
| `🩺 사전문진` | 4문항 객관식(① 불편한 부위·증상 다중 + 한 줄 직접 입력 ② 시작 시점 ③ 발열·심한 통증·다침·어지러움 ④ 복용약·알레르기·임신·수유 + 간단 메모) → **사전문진 접수 요약** (주의 표시 상단 강조 배너 · 80mm 접수표 인쇄 · 요약 복사 · 처음으로 / 다음 환자) |
| `⚖️ 비만·체중 문의` | 4문항 객관식(① 관심 목표 ② 이전 관리 경험 ③ 건강 상태·복용약 ④ 원하는 상담 방식) → **비만·체중 문의 요약** (기저질환·임신 등 주의 배너 · 80mm 접수표 · 요약 복사 · 처음으로 / 다음 환자). `처방`·효능 보장·특정 의약품명 등 단정 표현 0 |
| 탐색·초기화 | 각 모드 상단 `← 처음` 즉시 런처 복귀, `다음 환자` 는 어떤 모드에서도 입력 초기화 후 런처. 자동 초기화(idle)도 런처로 복귀 |
| 4개 국어 | 런처·안내·체크 4문항·선택지·요약·주의 배너·접수표·복사 텍스트 KO·EN·JA·ZH 완전 대응 |
| 관리자 토글 | `admin.html` 병원 설정 탭 `첫 화면 선택지` 체크박스 3개(기본 모두 ON, 최소 1개 유지) → data JSON `homeModes` 로 저장. 끈 카드는 환자 화면에서 숨기고 남은 카드를 가운데 정렬(2개 2열 / 1개 1열) |
| URL 파라미터 | `?clinic=` · `?c=` · `?lang=` 기존 호환 + `?mode=iv\|preexam\|obesity` 로 해당 모드 바로 진입 |
| 캐시 | `sw.js` `CACHE = 'iv-care-v27'` |
| 검증 | `tools/verify-v27.py` — 342 PASS (정적 · 4개 국어 키 · KO 런처 데스크톱/모바일 · 사전문진·비만 전체 체크/요약/배너/복사/80mm · v26 회귀 · EN/JA/ZH · admin 모의 서버 ON/OFF 저장·로드 · 환자 화면 반영 · 콘솔 에러 0) |

## v26 — 규칙 기반 대화 흐름 개선 (외상·응급 / 이비인후 국소 / 감정·무관 되묻기)

> 외부 API 추가 없음 · 입력은 기기 밖으로 나가지 않음 · `config.js`·`Code.gs`·`server-v25/ClinicServerV25.gs`·`admin.html` 무수정 (**Apps Script 재배포 불필요** — 프론트엔드 전용)

| 항목 | 내용 |
| --- | --- |
| 외상·폭행·사고·출혈·갑작스러운 심한 증상 | (`싸워`·`맞았`·`넘어져`·`부딪`·`다쳤`·`찢어졌`·`피가`·`출혈`·`골절`·`화상`·`숨이차`·`가슴이아`·`실신` 등) 사용자 말을 되받아치며 **"수액보다 먼저 원장님 진찰(또는 응급·외상 진료)이 필요해요"** 로 단호하게 안내. 숨참·가슴통증·실신 등에는 119·응급실 안내를 덧붙임 |
| 이비인후 국소 증상 | 귀(이명·중이염·먹먹·귀가 이상/아픔), 코(코막힘·비염·콧물·코피·부비동), 목(인후통·편도·목쉼·침 삼키기·기침), 어지럼·현기증 → **"수액만으로 다룰 수 있는 국소 증상이 아니에요. 먼저 원장님 진찰을 통해 원인을 확인하는 게 좋아요"** + 진찰 후 보조 수액 상담으로 연결. 두통이 함께 있어도 숙취 코스로 새지 않음 |
| 감정·관계·무관 입력 | `속상`·`우울`·`불안`·`잠이 안` 등 감정 입력과 매칭 없는 자유 입력(`그냥 심심해서 눌러봤어요` 등) → 사용자 말을 짧게 되받아치고 **"말씀하신 내용만으로는 수액으로 돕기 어려울 수 있어요 / 수액보다 진찰이나 상담이 먼저일 수 있어요"**, "오늘 가장 불편한 몸 증상이 따로 있으실까요?" 로 되묻고 **같은 단계 유지**(선택지 칩 그대로). `특별한 증상 없음` 등 명시적 웰니스 입력은 기존대로 웰니스 상담 |
| Step 2·3 연결 | 진찰 우선이면 기간 질문 `진찰 전에 평소 수면·일정을…`, 기간 답변 `원인 확인이 먼저예요`, 생활 답변은 수액 조합 문구 없이 진찰용 정리만. 일반 증상 흐름은 기존 그대로(문법 보정: `「일주일 넘었어요」라고`) |
| 결과 화면 | 상단에 **진찰 우선 안내 배너**(urgent 로즈/ent 앰버, `data-triage`), 1순위 배지 → **`진찰 후 참고 코스`**, 주 증상 태그 `외상·충격·출혈·귀·코·목 증상`, 주의 사항(강한 경고) · 접수표(80mm) · 요약 복사에 `진찰 우선` 줄, 소견 문장 전용 틀. 일반 결과(숙취·피로·미용 등)는 기존과 동일 |
| 4개 국어 | KO·EN·JA·ZH 모두 같은 분기·문구·배너·배지 (키워드도 4개 국어 대조) |
| 옛 고정 멘트 제거 | `딱 짚어 말하기 어려운 날도 많죠` 문구 삭제 |
| 캐시 | `sw.js` `CACHE = 'iv-care-v26'` |
| 검증 | `tools/verify-v26.py` — 157 PASS (정적 · 4개 국어 키 · KO 사용자 시나리오 · 외상/응급 · 이비인후 귀/목/코 · 감정/무관 되묻기 · 회귀 · EN/JA/ZH · 모바일 390px · 콘솔 에러 0) |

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
- 하단에 **배합금기 주의** 안내가 있습니다 — 신데렐라(치옥트산)와 비타민C는 섞지 않고 분리·단독 투여 · ATP 성분과 미네랄 계열(마그네슘·미네랄5·미네랄9 등)은 혼합 금지, 별도 라인으로 따로 맞기.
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
| `x6-ble.js` | v35 — X6/X6h 미니 BLE 감열 프린터 Web Bluetooth 직출력 (`window.X6BLE`: GATT 연결 · 51 78 프레임/CRC-8 · 0xA2 48B 스캔라인 · AE02 흐름 제어 · 진하기) |
| `config.js` | `window.IVC_CONFIG = { syncUrl: '…/exec' }` 단일 설정 |
| `Code.gs` | Apps Script 백엔드 (getConfig·listClinics·login·saveConfig·logStat·getStats) |
| `manifest.json` | PWA 매니페스트 |
| `sw.js` | 서비스 워커 — 오프라인 캐시 (`iv-care-v36`, JS/HTML 네트워크 우선 · 스크립트 `?v=36` 프리캐시) |
| `icon-*.png`, `icon.svg` | 앱 아이콘 |
| `.nojekyll` | GitHub Pages Jekyll 처리 생략 |
| `tools/verify-v17.py` | v17 검증 — 관리자 새 병원 추가 한글 병원명 즉시 생성·자동 영문 슬러그·드롭다운 라벨·원격 저장 payload |
| `tools/verify-v16.py` | v16 검증 — EN 추가(KO·EN·JA·ZH)·키 누락 0·금지어 0·QR lang=en·접수표/동의서 EN·관리자 EN 라벨·모바일 360px |
| `tools/verify-v15.py` | v15 검증 — 다국어·멀티병원·QR 디코딩·동의서·보관함·개인정보 미전송·통계 |
| `tools/verify-v36.py` | v36 검증 — `?v=36` 스크립트 태그 · sw 네트워크 우선/프리캐시 reload · v35→v36 업그레이드 시뮬레이션(raw 키 재현→0) · 오프라인 폴백 · 온라인 최신성 · i18n 14키×4개 국어 · X6 버튼 동작 |
| `tools/verify-v35.py` | v35 검증 — X6 Web Bluetooth 직출력: CRC-8·프레임·48B LSB 인코딩·mock AE30/AE01 시퀀스·진행률·재연결·흐름 제어·20B 폴백·오류·미지원 환경·4개 국어·레이아웃 |
| `tools/verify-v34.py` | v34 검증 — 58mm 인쇄(@page 58mm auto·폭 54mm·QR 17mm)·티니프린트 384px 순흑/순백 PNG(회색 0)·추천 수액 3가지 선택→동의서(자동 열림 0)·금액 표시 기본 ON·관리자 용지/금액 저장·4개 국어·모바일 390px |
| `tools/verify-v33.py` | v33 검증 — 문진 칩 자동 줄바꿈(1280·1024·390·EN) · 비급여 치료 동의서(배합금기 제거) · 확인 자동 보관함 저장·중복 방지 · 패키지 동의서/접수표 바로 실행 |
| `tools/verify-v30.py` | v30 검증 — 글루타치온+치옥트산 배합금기 감지·오탐지 0·두 규칙 동시·결과·접수표·네모닉·동의서·패키지 각주·admin·4개 국어 |
| `tools/verify-v29.py` | v29 검증 — ATP+미네랄 배합금기 감지·오탐지 0·결과·접수표·네모닉·동의서·패키지 각주·admin·4개 국어 |
| `tools/verify-v28.py` | v28 검증 — 관리자 '포함 제품' 제품 직접 추가·삭제 |
| `tools/verify-v26.py` | v26 검증 — 규칙 기반 대화 흐름: 외상·응급 / 이비인후 국소 / 감정·무관 되묻기 / 회귀(숙취·피로·미용) · 진찰 우선 배너 · 4개 국어 · 모바일 390px |
| `tools/verify-v25.py` | v25 검증 — 계정 지정·사진 프록시·저장 바 (Apps Script 모의 + admin UI) |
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
