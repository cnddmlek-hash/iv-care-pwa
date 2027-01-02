/* 수액 AI 사전 상담 — 다국어 사전 (한국어 KO · English EN · 日本語 JA · 中文 ZH) · 100% 오프라인
 * window.IVI18N = { norm(lang), t(lang, key, vars), pick(lang, group, id), product(lang, name),
 *                   course(lang, c), pkg(lang, p), translateLabel/Price/Time/Base, DATA, UI }
 * 한국어는 기존 문구를 그대로 유지한다(core.js 와 동일).
 */
(function (root) {
  'use strict';

  /* ---------------- UI 문구 ---------------- */
  var UI = {
    ko: {
      brandTitle: '수액 AI 사전 상담',
      pkgBtn: '맞춤 수액 프로그램', pkgBtnShort: '프로그램', nextPatientAria: '다음 환자', nextPatientBtn: '다음 환자', langAria: '언어', priceInquiry: '별도 문의', rcOk: '해당 사항 없음',
      rail1: '증상', rail2: '기간', rail3: '생활', rail4: '안전',
      ph0: '편하게 말씀해 주세요', ph1: '예: 어제 술을 많이 마셨어요', ph2: '예: 사흘째 이어져요',
      ph3: '예: 요즘 야근이 많아요', ph4: '예: 당뇨는 없어요', ph5: '정리하고 있어요…', ph6: '정리하고 있어요…',
      priv: '입력하신 내용은 태블릿에 저장되지 않아요 · 진단이 아닌 사전 상담이에요',
      backToResult: '← 정리 결과로 돌아가기', inpAria: '상담 내용 입력', sendAria: '보내기',
      boot1: '안녕하세요 :) 오늘 컨디션을 함께 살펴볼게요.',
      boot2: '원장님 진찰 전에 미리 정리해 두는 사전 상담이에요. 어떤 이야기든 편하게 해 주시면 돼요.',
      q1: '오늘 어디가 가장 힘드신가요? 편하게 말씀해 주세요.',
      q1ex: '예: 어제 술을 많이 마셨어요 · 감기 몸살 기운이 있어요 · 피부 탄력이 떨어졌어요',
      q2: '이게 언제부터 그러셨어요? 기간에 따라 접근을 조금 다르게 봐요.',
      q3: '요즘 생활은 어떠세요? 수액 조합을 고를 때 회복 속도를 좌우하는 부분이라 여쭤봐요.',
      q4: '마지막으로 꼭 확인할 게 하나 있어요. 조제 전에 안전을 확인하는 절차예요. 해당되는 게 있으실까요?',
      bundleFlag: '{n}개 확인하고 정리하기 →', bundleCond: '{n}개 증상으로 상담 시작 →',
      ackWellness: '말씀 잘 들었어요. 특별히 아픈 데는 없으시고 컨디션 관리를 원하시는 거군요. 그럼 오늘은 기본 컨디션을 차분히 챙기는 쪽으로 볼게요.',
      ackTagsMulti: '말씀하신 결 보면 「{tags}」이 함께 보여요.',
      ackTagsOne: '말씀하신 결 보면 「{tags}」 쪽이 제일 크게 보여요.',
      ackIntensity: '많이 힘드시다고 하셨으니, 오늘은 무리하지 마시고 편하게 계시는 게 좋아요.',
      durInMsg: '말씀 중에 「{label}」{josa} 하셨으니 기간은 넘어갈게요. {say}',
      durUnknownInMsg: '기간은 잘 모르신다고 하셨으니, 오늘 컨디션 기준으로 볼게요.',
      patInMsg: '생활 패턴은 「{labels}」로 이해했어요. 그대로 반영할게요.',
      durOk: '「{label}」{josa} 하셨군요. {say}',
      durUnknown: '기간은 기억나지 않으신다고 하셨으니, 오늘 컨디션 기준으로 정리할게요.',
      patNone: '생활 패턴에 특별한 무리는 없으시다니, 기본 컨디션 관리로 충분해요.',
      patAck: '「{label}」{josa} 하셨군요.',
      triageUrgent: '「{said}」{josa} 하셨군요. 많이 놀라셨겠어요. {areaPart}수액보다 먼저 원장님 진찰이 필요해요. 피가 계속 나거나 어지럽고 통증이 심하면 지체 없이 응급실·외상 진료를 먼저 받아 주세요.',
      triageUrgentArea: '싸우거나 다친 뒤 {area} 증상이 있다면 충격·외상이 원인일 수 있어요. ',
      triageUrgentNow: '숨이 차거나 가슴이 아프고, 쓰러지거나 말이 어눌한 증상이면 119 또는 응급실을 바로 이용해 주세요.',
      triageEnt: '「{said}」{josa} 하셨군요. {areaSay} 수액만으로 다룰 수 있는 국소 증상이 아니에요. 먼저 원장님 진찰을 통해 원인을 확인하는 게 좋아요.',
      triageEntGeneric: '말씀하신 증상은',
      triageEnt2: '진찰 후 필요하시면 보조 수액 상담으로 이어갈게요. 원장님께 전달할 정리도 지금부터 함께 해 둘게요.',
      triageMind: '「{said}」{josa} 하셨군요. 그런 마음이 드시는 거 충분히 이해해요. 말씀하신 내용만으로는 수액으로 돕기 어려울 수 있어요. 수액보다 진찰이나 상담이 먼저일 수 있어요.',
      triageMind2: '혹시 오늘 가장 불편한 몸 증상이 따로 있으실까요? 편하게 말씀해 주세요.',
      triageFallback: '「{said}」{josa} 하셨군요. 말씀하신 내용만으로는 수액으로 돕기 어려울 수 있어요.',
      triageFallback2: '오늘 가장 불편한 몸 증상이 따로 있으실까요? 없으시면 아래 「특별한 증상 없음」을 눌러 주셔도 돼요.',
      q2Triage: '언제부터 그러셨는지 여쭤볼게요. 원장님께 전달할 정리라 짧게 답해 주셔도 돼요.',
      q3Triage: '요즘 생활은 어떠세요? 진찰 전에 평소 수면·일정을 함께 정리해 두면 원장님 확인에 도움이 돼요.',
      durOkTriage: '「{label}」{josa} 하셨군요. {say}',
      durTriageToday: '시작된 지 얼마 안 됐어도 원인을 먼저 확인하는 게 좋아요.',
      durTriageDays: '며칠 이어지고 있다면 수액으로 덮기보다 원장님 진찰로 원인을 확인하는 게 순서예요.',
      durTriageWeek: '일주일 넘게 이어지고 있다면 오래될수록 원인 확인이 먼저예요. 오늘 원장님께 꼭 말씀해 주세요.',
      durTriageMonth: '한 달 넘게 이어지고 있다면 원인을 꼭 확인해 보셔야 해요. 오늘 원장님께 자세히 말씀해 주세요.',
      durTriageUnknown: '기간은 잘 모르시더라도 괜찮아요. 언제부터인지 진찰 때 함께 말씀해 주세요.',
      patInMsgTriage: '생활 패턴은 「{labels}」로 이해했어요. 진찰 때 참고하실 수 있게 그대로 적어 둘게요.',
      patAckTriage: '「{label}」{josa} 하셨군요.',
      patNoneTriage: '생활 패턴에 특별한 무리는 없으시군요. 그대로 정리해 둘게요.',
      safetyUnknownSay: '확인하지 못한 항목이 있으면 조제 전에 원장님이 직접 확인하셔야 해요. 그렇게 표시해 둘게요.',
      anaHead: 'AI가 상담 내용을 정리하고 있어요', anaDone: '상담 정리 완료',
      ana1k: '증상 패턴 분석', ana1d: '「{tags}」 {n}가지 신호를 확인했어요',
      ana2k: '안전·금기 성분 필터링',
      ana3k: '맞춤 수액 조합 도출', ana3d: '{n}개 코스 중 적합도 순으로 정리했어요',
      anaFilterPregnant: '임신·수유 — 제한 성분 제외', anaFilterDiabetes: '당뇨 — 포도당 수액 제외',
      anaFilterHeart: '신장·심장 — 주입 속도·용량 조절', anaFilterAllergy: '약물 알레르기 — 성분 재확인',
      anaFilterUnknown: '안전 확인 미응답 — 원장님 확인 필요', anaFilterNone: '금기·주의 성분 없음',
      anaDoneSay: '정리됐어요. 원장님께 보여 드릴 요약과 함께 아래에 정리해 두었어요.',
      errRetry: '잠시 연결이 흔들렸어요. 다시 한 번만 말씀해 주세요.',
      rBadge: '✓ 사전 상담 완료', opK: 'AI 상담 소견', badgePrimary: '1순위 추천 코스', badgeTriageRef: '진찰 후 참고 코스', triageBannerK: '진찰 우선 안내', hvTriage: '진찰 우선', secK: '함께 고려해 볼 코스',
      priceLabel: '비용', removedFmt: '{name} 제외', notesK: '확인해 주세요',
      noticeB: '이 화면은 진단이 아니라 원장님 확인용 사전 정리예요.',
      noticeRest: '접수처에서 이 화면을 확인하고, 원장님 진찰 후 수액실로 안내해 드려요.',
      hvTitle: '접수처 · 원장님 확인용 요약', hvSymptom: '주 증상', hvDuration: '기간', hvPattern: '생활',
      hvSafety: '안전 확인', hvNotes: '주의 사항', hvPrimary: '선택한 수액', hvSecondary: '다른 추천',
      hvNone: '선택 없음', hvNoIssue: '특이사항 없음', hvOkNone: '✓ 해당 사항 없음', hvUnknown: '확인 미응답',
      hvFoot1: '원장님 진찰 후 최종 확인이 필요합니다 · {clinic}', hvFoot2: '이 화면을 접수처에 보여 주세요.',
      btnNext: '다음 환자분 · 처음으로', btnPrint: '접수표 출력', btnNemo: '네모닉 저장', btnPkg: '맞춤 수액 프로그램',
      btnSeeChat: '상담 다시 보기', btnCopySummary: '요약 복사', btnConsent: '✍️ 비급여 동의서 작성',
      legal: '이 화면은 진찰을 대신하지 않아요. AI는 상담 내용을 정리만 하고, 코스 결정과 시술은 원장님이 합니다. 입력하신 내용은 저장되지 않아요.',
      aiFallback: '💬 AI 문장 다듬기는 지금 연결되지 않아 기본 소견으로 보여 드려요.',
      primaryExcludedNote: '(제한 성분 제외 후 원장님 상담)',
      badgeDiabetes: '포도당 수액 제외', badgeHeart: '주입 속도·용량 조절 (원장님 확인)', badgeAllergy: '성분 알레르기 확인 필요',
      badgeRemoved: '{flag} — {name} 제외',
      rcTitle: '수액 사전 상담 접수표', rcUnknown: '미확인', rcRequired: '■ 복용·조제 전 필수 확인 — ',
      rcCaution: '■ 주의 — ', rcFoot: '※ 원장님 진찰 후 최종 확인이 필요합니다.',
      rcFoot2: '진단이 아닌 사전 상담 정리 · 접수처에서 원장님께 전달', rcExcluded: '제외: ', rcPickedK: '선택한 수액',
      rcCareTitle: '수액 후 주의사항', rcCareHint: 'QR을 스캔해 확인하세요', rcCareQrAria: '수액 후 주의사항 QR 코드',
      pkgKicker: '원내 수액 패키지', pkgTitle: '맞춤 수액 프로그램',
      pkgLead: '받고 싶은 패키지를 눌러 선택해 보세요. 회차 안에 원하는 항목을 골라 받는 구성이에요.',
      pkgChecked: '✓ 선택됨', pkgHint: '패키지를 누르면 선택돼요', pkgClear: '선택 해제', pkgDone: '닫기',
      pkgSafeB: '배합금기 주의', pkgSafeT: '신데렐라(치옥트산)와 비타민C는 한 수액에 섞지 않고 분리해 단독으로 투여해요. 조제 전 원장님이 확인합니다.',
      pkgMixT: 'ATP 성분과 미네랄 계열(마그네슘·미네랄5·미네랄9 등)은 혼합 금지예요. 한 수액에 섞지 않고 별도 라인으로 따로 맞으셔야 합니다.',
      pkgMixT2: '글루타치온(백옥)과 치옥트산(티옥트산·신데렐라)은 혼합 금지예요. 한 수액에 섞지 않고 별도 라인으로 따로 맞으셔야 합니다.',
      pkgMixShort: '배합금기: ATP + 미네랄 계열 혼합 금지 → 별도 라인 분리 투여',
      pkgFine: '구성·횟수·금액은 원내 기준에 따라 조정될 수 있어요. 실제 조제와 투여는 원장님 진찰 후 결정됩니다.',
      pkgAria: '선택별 패키지', pkgSelDone: '닫기', pkgSelectedVal: '✓ {no} {name}',
      pkgActConsent: '동의서 작성', pkgActReceipt: '접수표 출력', pkgActReceipt58: '접수표 출력 (58mm)',
      /* v34 58mm 감열 프린터(티니프린트 · Tiny Print) */
      paperLabel: '접수표 용지', paperAria: '접수표 용지 폭',
      paper80: '80mm', paper58: '58mm',
      paper58Tip: '58mm 미니 감열지 (실인쇄 48mm · 티니프린트 Tiny Print)',
      btnPrint58: '접수표 출력 (58mm)',
      btnThermal58: '58mm 이미지 저장', btnThermal58Short: '58mm 저장',
      btnThermal58Tip: '티니프린트(Tiny Print) 앱으로 불러와 출력하는 58mm 흑백 이미지 (가로 384px)',
      paperHint58: '58mm 이미지 저장은 티니프린트(Tiny Print) 앱으로 불러와 출력해요',
      toastPaper: '{w} 용지로 바꿨어요',
      pkgReceiptName: '선택 패키지', pkgReceiptCount: '횟수', pkgReceiptItems: '포함 성분', pkgReceiptAmount: '금액',
      sumTitle: '상담 요약', sumLead: '접수처·원장님께 전달할 요약이에요. 글자를 꾸욱 눌러 직접 복사하셔도 돼요.',
      sumCopy: '복사', sumDone: '닫기', sumAria: '상담 요약 글', closeAria: '닫기',
      toastCopied: '요약을 복사했어요', toastCopyManual: '글자를 눌러 직접 복사해 주세요',
      toastPrintUnsupported: '이 화면에서는 인쇄 창을 열 수 없어요 · 크롬에서 열어 주세요',
      toastPrintFail: '인쇄 창을 열지 못했어요 · 크롬에서 열어 주세요',
      toastImgFail: '이미지를 만들지 못했어요', toastNemoSaved: '80×80 이미지 저장 완료! 네모닉 앱에서 불러와 출력하세요',
      toastThermal58Saved: '58mm 이미지 저장 완료! 티니프린트(Tiny Print) 앱에서 불러와 출력하세요',
      /* v35 X6 미니 감열 프린터 Web Bluetooth 직출력 */
      x6Btn: '⚡ X6 블루투스 바로 출력', x6BtnShort: '⚡ X6 출력',
      x6Tip: 'X6 미니 감열 프린터로 바로 인쇄해요 (안드로이드·PC 크롬)',
      x6UnsupportedTip: '안드로이드·PC 크롬 지원 — 아이패드는 58mm PNG → 티니프린트 사용',
      x6Unsupported: '이 기기·브라우저는 Web Bluetooth를 지원하지 않아요. X6 바로 출력은 안드로이드·PC 크롬에서 되고, 아이패드는 58mm PNG → 티니프린트(Tiny Print)로 출력하세요.',
      x6Density: '진하기', x6Light: '연하게', x6Normal: '보통', x6Dark: '진하게',
      x6Disconnect: '연결 해제', x6Connected: '{name} 연결됨', x6NotConnected: '프린터 미연결',
      x6Idle: 'X6 미연결 — 출력 버튼을 누르면 연결해요',
      x6Ready: '{name} 연결됨 — 바로 출력할 수 있어요',
      x6Connecting: '프린터 연결 중…', x6Printing: '출력 중… {p}%',
      x6Done: '출력 완료! 종이를 떼어 주세요',
      x6Fail: '출력 실패 —',
      x6Disconnected: '연결이 끊어졌어요 — 출력 버튼을 누르면 다시 연결해요',
      x6LogSee: '연결 진단 로그 보기',
      x6ToastDone: 'X6 출력 완료!', x6ToastFail: 'X6 출력 실패 —',
      x6Err_cancelled: '프린터를 선택하지 않았어요',
      x6Err_unsupported: '이 브라우저는 Web Bluetooth를 지원하지 않아요',
      x6Err_permission: '블루투스 권한이 필요해요 — 크롬 설정에서 블루투스를 허용해 주세요',
      x6Err_gesture: '프린터 선택 창을 열 수 없어요 — 출력 버튼을 한 번 더 눌러 주세요',
      x6Err_bluetooth_off: '블루투스가 꺼져 있어요 — 폰·PC의 블루투스를 켜 주세요',
      x6Err_connect_failed: '프린터에 연결하지 못했어요 — 전원이 켜져 있고 가까이 있는지 확인해 주세요',
      x6Err_no_service: 'X6 서비스(AE30/AF30)를 찾지 못했어요 — X6/X6h 프린터인지 확인해 주세요',
      x6Err_no_write: '쓰기 특성(AE01)을 찾지 못했어요',
      x6Err_write_failed: '프린터로 데이터를 보내지 못했어요',
      x6Err_disconnected: '출력 중 연결이 끊어졌어요 — 전원·거리를 확인하고 다시 눌러 주세요',
      x6Err_busy: '이미 출력 중이에요',
      x6Err_empty: '출력할 접수표가 없어요',
      x6Err_unknown: '알 수 없는 오류',
      recPickK: '추천 수액 3가지 · 원하시는 코스를 하나 골라 주세요',
      recPickHint: '먼저 원하시는 수액 코스를 선택해 주세요',
      recPickOk: '「{name}」 선택 완료 · 아래 버튼으로 비급여 동의서를 작성해 주세요',
      recAria: '추천 수액 선택',
      recRank1: '1순위 추천', recRank2: '2순위 추천', recRank3: '3순위 추천',
      recPicked: '선택됨', recNone: '아직 선택 전',
      btnConsentGo: '이 수액으로 비급여 동의서 작성',
      toastSaveUnsupported: '이 화면에서는 저장이 안 돼요 · 크롬에서 열어 주세요',
      csPreviewNote: '아래 내용을 확인하고 성명 입력·서명 후 인쇄하거나 저장해 주세요.',
      csFormTitle: '확인 및 서명', csNamePlaceholder: '환자 성명을 입력해 주세요',
      csNameHint: '성명과 서명은 이 태블릿 밖으로 전송되지 않아요.',
      csSignHint: '이곳에 서명해 주세요', csSignLabel: '서명', csSignClear: '서명 지우기',
      csBtnConfirm: '확인', csBtnPrint: '원내 보관용 인쇄 (A4/80mm)', csBtnArchive: '태블릿 보관함에 저장', csBtnPng: '이미지로 저장 (PNG)', csBtnClose: '닫기',
      csNeedAgree: '필수 동의 항목을 체크해 주세요', csNeedName: '환자 성명을 입력해 주세요', csNeedSign: '서명 패드에 서명해 주세요',
      csSaved: '태블릿 보관함에 저장했어요 (관리자 페이지 → 📋 동의서 보관함)',
      csSavedDone: '동의서가 태블릿에 저장됐어요. 감사합니다.',
      csAlreadySaved: '이미 저장된 동의서예요.',
      csSaveFail: '보관함에 저장하지 못했어요', csPngSaved: '보관용 동의서 이미지를 저장했어요', csPngFail: '이미지를 만들지 못했어요',
      csPrintUnsupported: '이 화면에서는 인쇄 창을 열 수 없어요 · 크롬에서 열어 주세요',
      /* v37: 동의서 완료 화면 — 자동 저장 배지 + 어르신용 큰 블루투스 출력 버튼 */
      csDoneBadge: '동의서 저장 완료', csDoneTitle: '동의서가 저장되었어요',
      csDoneSub: '아래 큰 버튼을 눌러 접수표를 바로 출력하세요.',
      csDonePrint: '블루투스 출력', csDonePrinted: '출력 완료 · 다시 출력',
      csDoneAlt58: '58mm 이미지 저장 (티니프린트)',
      csDoneHintX6: '버튼을 누르면 X6 블루투스 프린터로 접수표를 바로 출력해요.',
      csDoneHint58: '이 브라우저는 블루투스 출력이 안 돼요. 58mm 이미지로 저장한 뒤 티니프린트(Tiny Print) 앱에서 출력해 주세요.',
      csSaveErrInline: '보관함에 저장하지 못했어요. 다시 시도해 주세요.', csRetry: '다시 시도',
      sumUnused: '',
      /* v27 첫 화면 런처 · 사전문진 · 비만·체중 문의 */
      homeHi: '어떤 상담이 필요하신가요?', homeSub: '원하시는 항목을 선택해 주세요.',
      homeFine: '진단이 아닌 진료 전 사전 정리예요 · 입력한 내용은 태블릿에 저장되지 않아요',
      homeBack: '처음', homeBackAria: '처음 화면으로 돌아가기', homeGo: '시작하기',
      ckStep: '{n} / {total}', ckPrev: '이전', ckNext: '다음', ckSee: '결과 보기',
      ckFreeSym: '기타 증상 직접 입력 (선택)', ckFreeSymPh: '예: 오른쪽 귀가 먹먹해요',
      ckMemo: '간단 메모 (선택)', ckMemoPh: '예: 혈압약 아침에 복용 중',
      ckFreeTag: '직접 입력', ckNoPick: '선택 없음',
      ckHome: '처음으로', ckNextPatient: '다음 환자', ckPrint: '80mm 접수표 인쇄', ckPrint58: '58mm 접수표 인쇄', ckCopy: '요약 복사',
      prexTitle: '사전문진 접수 요약',
      prexQ1: '오늘 어디가 가장 불편하신가요?', prexQ1h: '해당하는 곳을 모두 골라 주세요. 직접 입력도 할 수 있어요.',
      prexQ2: '언제부터 불편하셨나요?', prexQ2h: '하나만 선택해 주세요.',
      prexQ3: '발열·심한 통증·다침 같은 증상이 있으신가요?', prexQ3h: '있는 항목을 모두 골라 주세요. 없으면 ‘없음’을 선택해 주세요.',
      prexQ4: '복용약·알레르기·특이사항이 있으신가요?', prexQ4h: '있는 항목을 모두 골라 주세요. 없으면 ‘특이사항 없음’을 선택해 주세요.',
      prexWarnK: '진찰 시 꼭 알려 주세요', prexWarnT: '주의 표시가 있는 항목이 있어요',
      prexWarnD: '접수할 때 원장님께 먼저 알려 주세요. 진찰 때 상태를 함께 확인합니다.',
      prexRowSym: '불편한 부위·증상', prexRowOnset: '시작 시점', prexRowWarn: '주의 표시', prexRowMed: '복용약·알레르기·특이사항',
      prexSummaryHead: '[사전문진 접수 요약]',
      prexNote: '※ 진단이 아닌 진료 전 사전 정리예요. 원장님 진찰 후 확인됩니다.',
      obesTitle: '비만·체중 문의 요약',
      obesQ1: '어떤 부분이 가장 궁금하신가요?', obesQ1h: '해당하는 항목을 모두 골라 주세요.',
      obesQ2: '이전에 체중 관리를 해 보신 경험이 있으신가요?', obesQ2h: '하나만 선택해 주세요.',
      obesQ3: '건강 상태나 복용 중인 약이 있으신가요?', obesQ3h: '해당하는 항목을 모두 골라 주세요. 없으면 ‘특이사항 없음’을 선택해 주세요.',
      obesQ4: '원하시는 상담 방식은 무엇인가요?', obesQ4h: '하나만 선택해 주세요.',
      obesWarnK: '원장님 확인이 필요한 항목', obesWarnT: '건강 상태·복용약 등 확인이 필요한 항목이 있어요',
      obesWarnD: '접수할 때 원장님께 먼저 알려 주세요. 원장님 상담 때 함께 확인합니다.',
      obesRowGoal: '관심 목표', obesRowExp: '이전 관리 경험', obesRowHealth: '건강 상태·복용약', obesRowWay: '원하는 상담 방식',
      obesSummaryHead: '[비만·체중 문의 요약]',
      obesNote: '※ 진단이 아닌 사전 정리예요. 구체적인 방법과 비용은 원장님 상담 후 안내받아요.'
    },
    ja: {
      brandTitle: '輸液 AI 事前カウンセリング',
      pkgBtn: 'カスタム点滴プログラム', pkgBtnShort: 'プログラム', nextPatientAria: '次の患者', nextPatientBtn: '次の患者', langAria: '言語', priceInquiry: '別途お問い合わせ', rcOk: '該当なし',
      rail1: '症状', rail2: '期間', rail3: '生活', rail4: '安全',
      ph0: 'お気軽にお話しください', ph1: '例：昨日お酒をたくさん飲みました', ph2: '例：3日ほど続いています',
      ph3: '例：最近残業が多いです', ph4: '例：糖尿病はありません', ph5: '整理しています…', ph6: '整理しています…',
      priv: '入力内容はタブレットに保存されません · 診断ではなく事前カウンセリングです',
      backToResult: '← 整理結果に戻る', inpAria: '相談内容を入力', sendAria: '送信',
      boot1: 'こんにちは :) 今日のコンディションを一緒に見ていきましょう。',
      boot2: '院長の診察前にあらかじめ整理しておく事前カウンセリングです。どんなことでもお気軽にお話しください。',
      q1: '今日はどこが一番つらいですか？お気軽にお話しください。',
      q1ex: '例：昨日お酒をたくさん飲みました · 風邪の気配があります · 肌のハリが落ちました',
      q2: 'これはいつ頃からですか？期間によって見方を少し変えます。',
      q3: '最近の生活はいかがですか？輸液の組み合わせを選ぶ時に回復の速さを左右する部分なのでお聞きします。',
      q4: '最後に必ず確認したいことがあります。調合前に安全を確認する手順です。該当するものはありますか？',
      bundleFlag: '{n}個を確認して整理する →', bundleCond: '{n}個の症状で相談を始める →',
      ackWellness: 'よく分かりました。特に痛いところはなく、コンディション管理をご希望なんですね。それでは今日は基本のコンディションを穏やかに整える方向で見ますね。',
      ackTagsMulti: 'お話の感じからすると、「{tags}」が重なって見えます。',
      ackTagsOne: 'お話の感じからすると、「{tags}」が一番大きく見えます。',
      ackIntensity: 'かなりつらいとのことですので、今日は無理をせず楽にしてお過ごしください。',
      durInMsg: 'お話の中で「{label}」とのことでしたので、期間はこちらで進めます。{say}',
      durUnknownInMsg: '期間はよくわからないとのことですので、今日のコンディションを基準に見ますね。',
      patInMsg: '生活習慣は「{labels}」と理解しました。そのまま反映します。',
      durOk: '「{label}」とのことですね。{say}',
      durUnknown: '期間は思い出せないとのことですので、今日のコンディションを基準にまとめます。',
      patNone: '生活習慣に特別な負担はないとのこと、基本のコンディション管理で十分です。',
      patAck: '「{label}」とのことですね。',
      triageUrgent: '「{said}」とのこと、驚かれましたね。{areaPart}輸液より先に院長の診察が必要です。出血が続く、めまいや強い痛みがある場合は、救急・外傷診療を先に受けてください。',
      triageUrgentArea: 'けんかや怪我のあとに{area}の症状があるなら、衝撃や外傷が原因のことがあります。',
      triageUrgentNow: '息苦しさ、胸の痛み、倒れた、ろれつが回らないなどの症状があれば、119または救急外来をすぐに利用してください。',
      triageEnt: '「{said}」とのことですね。{areaSay}輸液だけで対応できる局所症状ではありません。まず院長の診察で原因を確認しましょう。',
      triageEntGeneric: 'お話しの症状は',
      triageEnt2: '診察のあと必要であれば、補助的な輸液の相談に進みます。院長にお伝えする整理もここから一緒にしておきます。',
      triageMind: '「{said}」とのこと、その気持ちはよく分かります。お話しいただいた内容だけでは、輸液でお手伝いするのが難しいことがあります。輸液より診察や相談が先になることがあります。',
      triageMind2: '今日、いちばん気になる体の不調はありますか？気軽にお話しください。',
      triageFallback: '「{said}」とのことですね。お話しいただいた内容だけでは、輸液でお手伝いするのが難しいことがあります。',
      triageFallback2: '今日、いちばん気になる体の不調はありますか？なければ下の「特に症状なし」を押していただいても大丈夫です。',
      q2Triage: 'いつ頃からでしょうか？院長にお伝えする整理ですので、簡単に答えていただいて大丈夫です。',
      q3Triage: '最近の生活はいかがですか？診察の前に睡眠や予定を一緒に整理しておくと、確認の助けになります。',
      durOkTriage: '「{label}」とのことですね。{say}',
      durTriageToday: '今朝からでも、まず原因の確認が大切です。',
      durTriageDays: '数日続いているなら、輸液で覆うより先に院長の診察で原因を確認するのが順番です。',
      durTriageWeek: '1週間以上続いているなら、長引くほど原因の確認が先です。今日は院長に必ずお伝えください。',
      durTriageMonth: '1か月以上続いているなら、原因をぜひ確認しましょう。今日の診察で院長に詳しくお伝えください。',
      durTriageUnknown: '期間が分からなくても大丈夫です。いつ頃からか、診察のときに合わせてお伝えください。',
      patInMsgTriage: '生活習慣は「{labels}」と理解しました。診察の参考になるよう、そのまま記録しておきます。',
      patAckTriage: '「{label}」とのことですね。',
      patNoneTriage: '生活習慣に特別な負担はないとのこと、そのまま記録しておきます。',
      safetyUnknownSay: '確認できなかった項目がある場合は、調合前に院長が直接確認します。そのように表示しておきます。',
      anaHead: 'AIが相談内容を整理しています', anaDone: '相談の整理が完了',
      ana1k: '症状パターンの分析', ana1d: '「{tags}」 {n}つのサインを確認しました',
      ana2k: '安全・禁忌成分のフィルタリング',
      ana3k: 'オーダーメイド輸液の導出', ana3d: '{n}コースの中から適合度順に整理しました',
      anaFilterPregnant: '妊娠・授乳 — 制限成分を除外', anaFilterDiabetes: '糖尿病 — ブドウ糖輸液を除外',
      anaFilterHeart: '腎臓・心臓 — 注入速度・容量の調整', anaFilterAllergy: '薬物アレルギー — 成分を再確認',
      anaFilterUnknown: '安全確認 未回答 — 院長の確認が必要', anaFilterNone: '禁忌・注意成分なし',
      anaDoneSay: '整理できました。院長にお見せするサマリーとあわせて下にまとめています。',
      errRetry: '接続が少し不安定でした。もう一度だけお話しください。',
      rBadge: '✓ 事前カウンセリング完了', opK: 'AIカウンセリング所見', badgePrimary: '1位 おすすめコース', badgeTriageRef: '診察後の参考コース', triageBannerK: '診察優先のご案内', hvTriage: '診察優先', secK: 'あわせて検討するコース',
      priceLabel: '料金', removedFmt: '{name} を除外', notesK: 'ご確認ください',
      noticeB: 'この画面は診断ではなく、院長確認用の事前整理です。',
      noticeRest: '受付でこの画面を確認し、院長の診察後に輸液室へご案内します。',
      hvTitle: '受付・院長確認用サマリー', hvSymptom: '主な症状', hvDuration: '期間', hvPattern: '生活習慣',
      hvSafety: '安全確認', hvNotes: '注意事項', hvPrimary: '選択した輸液', hvSecondary: '他のおすすめ',
      hvNone: '選択なし', hvNoIssue: '特記事項なし', hvOkNone: '✓ 該当なし', hvUnknown: '確認 未回答',
      hvFoot1: '院長の診察後の最終確認が必要です · {clinic}', hvFoot2: 'この画面を受付でご提示ください。',
      btnNext: '次の患者・最初へ', btnPrint: '受付票を印刷', btnNemo: 'ネモニック保存', btnPkg: 'カスタム点滴プログラム',
      btnSeeChat: '相談をもう一度見る', btnCopySummary: 'サマリーをコピー', btnConsent: '✍️ 自費同意書の作成',
      legal: 'この画面は診察の代わりではありません。AIは相談内容を整理するだけで、コースの決定と施術は院長が行います。入力内容は保存されません。',
      aiFallback: '💬 AI文章の仕上げは現在接続できないため、基本の所見を表示しています。',
      primaryExcludedNote: '（制限成分を除外し、院長と相談）',
      badgeDiabetes: 'ブドウ糖輸液を除外', badgeHeart: '注入速度・容量の調整（院長確認）', badgeAllergy: '成分アレルギーの確認が必要',
      badgeRemoved: '{flag} — {name} を除外',
      rcTitle: '輸液 事前カウンセリング受付票', rcUnknown: '未確認', rcRequired: '■ 服用・調合前の必須確認 — ',
      rcCaution: '■ 注意 — ', rcFoot: '※ 院長の診察後の最終確認が必要です。',
      rcFoot2: '診断ではない事前カウンセリングの整理 · 受付から院長へお渡しください', rcExcluded: '除外：', rcPickedK: '選択した輸液',
      rcCareTitle: '輸液後の注意事項', rcCareHint: 'QRを読み取って確認', rcCareQrAria: '輸液後の注意事項 QRコード',
      pkgKicker: '院内輸液パッケージ', pkgTitle: 'カスタム点滴プログラム',
      pkgLead: '受けたいパッケージを押して選択してください。回数内で好きな項目を選べる構成です。',
      pkgChecked: '✓ 選択済み', pkgHint: 'パッケージを押すと選択されます', pkgClear: '選択解除', pkgDone: '閉じる',
      pkgSafeB: '配合禁忌の注意', pkgSafeT: 'シンデレラ（チオクト酸）とビタミンCは同じ輸液に混ぜず、分けて単独で投与します。調合前に院長が確認します。',
      pkgMixT: 'ATP成分とミネラル系（マグネシウム・ミネラル5・ミネラル9など）は混合禁止です。同じ輸液に混ぜず、別ラインで分けて投与する必要があります。',
      pkgMixT2: 'グルタチオン（白玉）とチオクト酸（シンデレラ）は混合禁止です。同じ輸液に混ぜず、別ラインで分けて投与する必要があります。',
      pkgMixShort: '配合禁忌：ATP＋ミネラル系の混合禁止 → 別ラインで分離投与',
      pkgFine: '構成・回数・金額は院内基準により調整される場合があります。実際の調合と投与は院長の診察後に決定されます。',
      pkgAria: '選択式パッケージ', pkgSelDone: '閉じる', pkgSelectedVal: '✓ {no} {name}',
      pkgActConsent: '同意書を作成', pkgActReceipt: '受付票を印刷', pkgActReceipt58: '受付票を印刷 (58mm)',
      paperLabel: '受付票用紙', paperAria: '受付票の用紙幅',
      paper80: '80mm', paper58: '58mm',
      paper58Tip: '58mm ミニ感熱紙（印字幅 48mm・ティニプリント Tiny Print）',
      btnPrint58: '受付票を印刷 (58mm)',
      btnThermal58: '58mm画像を保存', btnThermal58Short: '58mm保存',
      btnThermal58Tip: 'ティニプリント(Tiny Print)アプリで読み込んで印刷する58mm白黒画像（横384px）',
      paperHint58: '58mm画像はティニプリント(Tiny Print)アプリで読み込んで印刷します',
      toastPaper: '{w}用紙に切り替えました',
      pkgReceiptName: '選択パッケージ', pkgReceiptCount: '回数', pkgReceiptItems: '含まれる成分', pkgReceiptAmount: '金額',
      sumTitle: '相談サマリー', sumLead: '受付・院長にお渡しするサマリーです。文字を長押しして直接コピーもできます。',
      sumCopy: 'コピー', sumDone: '閉じる', sumAria: '相談サマリー', closeAria: '閉じる',
      toastCopied: 'サマリーをコピーしました', toastCopyManual: '文字を押して直接コピーしてください',
      toastPrintUnsupported: 'この画面では印刷を開けません · Chromeで開いてください',
      toastPrintFail: '印刷画面を開けませんでした · Chromeで開いてください',
      toastImgFail: '画像を作成できませんでした', toastNemoSaved: '80×80画像の保存完了！ネモニックアプリで読み込んで印刷してください',
      toastThermal58Saved: '58mm画像の保存完了！ティニプリント(Tiny Print)アプリで読み込んで印刷してください',
      x6Btn: '⚡ X6 Bluetoothで直接印刷', x6BtnShort: '⚡ X6 印刷',
      x6Tip: 'X6 ミニ感熱プリンターで直接印刷（Android・PC Chrome）',
      x6UnsupportedTip: 'Android・PC Chrome 対応 — iPad は 58mm PNG → ティニプリント(Tiny Print)',
      x6Unsupported: 'この端末・ブラウザは Web Bluetooth に対応していません。X6 直接印刷は Android・PC Chrome で使え、iPad は 58mm PNG → ティニプリント(Tiny Print) で印刷してください。',
      x6Density: '濃さ', x6Light: '薄め', x6Normal: '標準', x6Dark: '濃いめ',
      x6Disconnect: '接続解除', x6Connected: '{name} 接続済み', x6NotConnected: 'プリンター未接続',
      x6Idle: 'X6 未接続 — 印刷ボタンを押すと接続します',
      x6Ready: '{name} 接続済み — すぐ印刷できます',
      x6Connecting: 'プリンターに接続中…', x6Printing: '印刷中… {p}%',
      x6Done: '印刷完了！紙を切り取ってください',
      x6Fail: '印刷失敗 —',
      x6Disconnected: '接続が切れました — 印刷ボタンで再接続します',
      x6LogSee: '接続診断ログを見る',
      x6ToastDone: 'X6 印刷完了！', x6ToastFail: 'X6 印刷失敗 —',
      x6Err_cancelled: 'プリンターが選択されませんでした',
      x6Err_unsupported: 'このブラウザは Web Bluetooth に対応していません',
      x6Err_permission: 'Bluetooth の権限が必要です — Chrome 設定で Bluetooth を許可してください',
      x6Err_gesture: 'プリンター選択画面を開けません — 印刷ボタンをもう一度押してください',
      x6Err_bluetooth_off: 'Bluetooth がオフです — 端末の Bluetooth をオンにしてください',
      x6Err_connect_failed: 'プリンターに接続できません — 電源と距離を確認してください',
      x6Err_no_service: 'X6 サービス（AE30/AF30）が見つかりません — X6/X6h プリンターか確認してください',
      x6Err_no_write: '書き込み特性（AE01）が見つかりません',
      x6Err_write_failed: 'プリンターにデータを送れませんでした',
      x6Err_disconnected: '印刷中に接続が切れました — 電源・距離を確認して再度押してください',
      x6Err_busy: 'すでに印刷中です',
      x6Err_empty: '印刷する受付票がありません',
      x6Err_unknown: '不明なエラー',
      recPickK: 'おすすめ輸液3つ · ご希望のコースを1つお選びください',
      recPickHint: '先にご希望の輸液コースをお選びください',
      recPickOk: '「{name}」を選択しました · 下のボタンで自費同意書を作成してください',
      recAria: 'おすすめ輸液の選択',
      recRank1: 'おすすめ1', recRank2: 'おすすめ2', recRank3: 'おすすめ3',
      recPicked: '選択中', recNone: 'まだ未選択',
      btnConsentGo: 'この輸液で自費同意書を作成',
      toastSaveUnsupported: 'この画面では保存できません · Chromeで開いてください',
      csPreviewNote: '以下の内容をご確認のうえ、氏名入力・署名のうえ印刷または保存してください。',
      csFormTitle: '確認・署名', csNamePlaceholder: '患者氏名を入力してください',
      csNameHint: '氏名と署名はこのタブレットの外へ送信されません。',
      csSignHint: 'こちらにご署名ください', csSignLabel: '署名', csSignClear: '署名を消す',
      csBtnConfirm: '確認', csBtnPrint: '院内保管用に印刷 (A4/80mm)', csBtnArchive: 'タブレット保管庫に保存', csBtnPng: '画像で保存 (PNG)', csBtnClose: '閉じる',
      csNeedAgree: '必須の同意項目にチェックしてください', csNeedName: '患者氏名を入力してください', csNeedSign: '署名欄にご署名ください',
      csSaved: 'タブレット保管庫に保存しました（管理ページ → 📋 同意書保管庫）',
      csSavedDone: '同意書をタブレットに保存しました。ありがとうございます。',
      csAlreadySaved: 'すでに保存された同意書です。',
      csSaveFail: '保管庫に保存できませんでした', csPngSaved: '保管用の同意書画像を保存しました', csPngFail: '画像を作成できませんでした',
      csPrintUnsupported: 'この画面では印刷を開けません · Chromeで開いてください',
      /* v37: 동의서 완료 화면 — 자동 저장 배지 + 큰 Bluetooth 印刷 버튼 */
      csDoneBadge: '同意書 保存完了', csDoneTitle: '同意書を保存しました',
      csDoneSub: '下の大きなボタンを押して受付票を印刷してください。',
      csDonePrint: 'Bluetooth 印刷', csDonePrinted: '印刷完了 · もう一度印刷',
      csDoneAlt58: '58mm 画像を保存 (ティニプリント)',
      csDoneHintX6: 'ボタンを押すと X6 Bluetooth プリンターで受付票を直接印刷します。',
      csDoneHint58: 'このブラウザは Bluetooth 印刷に対応していません。58mm 画像を保存し、ティニプリント(Tiny Print) アプリで印刷してください。',
      csSaveErrInline: '保管庫に保存できませんでした。もう一度お試しください。', csRetry: '再試行',
      homeHi: 'どのようなご相談をご希望ですか？', homeSub: 'ご希望の項目をお選びください。',
      homeFine: '診断ではなく診察前の事前整理です · 入力内容はタブレットに保存されません',
      homeBack: '最初', homeBackAria: '最初の画面に戻る', homeGo: 'はじめる',
      ckStep: '{n} / {total}', ckPrev: '前へ', ckNext: '次へ', ckSee: '結果を見る',
      ckFreeSym: 'その他の症状を記入（任意）', ckFreeSymPh: '例：右耳が詰まった感じがする',
      ckMemo: '簡単なメモ（任意）', ckMemoPh: '例：血圧の薬を朝服用中',
      ckFreeTag: '記入', ckNoPick: '選択なし',
      ckHome: '最初へ', ckNextPatient: '次の患者', ckPrint: '80mm受付票を印刷', ckPrint58: '58mm受付票を印刷', ckCopy: 'サマリーをコピー',
      prexTitle: '事前問診 受付サマリー',
      prexQ1: '今日はどこが一番つらいですか？', prexQ1h: '当てはまるものをすべてお選びください。直接の記入もできます。',
      prexQ2: 'いつからつらいですか？', prexQ2h: '1つだけお選びください。',
      prexQ3: '発熱・強い痛み・けがなどはありますか？', prexQ3h: '当てはまるものをすべてお選びください。なければ「なし」を選んでください。',
      prexQ4: '服用中の薬・アレルギー・特記事項はありますか？', prexQ4h: '当てはまるものをすべてお選びください。なければ「特になし」を選んでください。',
      prexWarnK: '診察の際にお伝えください', prexWarnT: '注意が必要な項目が選ばれています',
      prexWarnD: '受付で院長に先にお伝えください。診察時に状態を確認します。',
      prexRowSym: 'つらい部位・症状', prexRowOnset: 'いつから', prexRowWarn: '注意サイン', prexRowMed: '服用薬・アレルギー・特記事項',
      prexSummaryHead: '［事前問診 受付サマリー］',
      prexNote: '※ 診断ではなく診察前の事前整理です。院長の診察後に確認されます。',
      obesTitle: '体重・ボディ ご相談サマリー',
      obesQ1: 'どのようなことが一番気になりますか？', obesQ1h: '当てはまるものをすべてお選びください。',
      obesQ2: 'これまで体重管理をされた経験はありますか？', obesQ2h: '1つだけお選びください。',
      obesQ3: '持病や服用中の薬はありますか？', obesQ3h: '当てはまるものをすべてお選びください。なければ「特になし」を選んでください。',
      obesQ4: 'ご希望の相談方法はどれですか？', obesQ4h: '1つだけお選びください。',
      obesWarnK: '院長の確認が必要な項目', obesWarnT: '健康状態・服用薬など確認が必要な項目があります',
      obesWarnD: '受付で院長に先にお伝えください。診察の際に確認します。',
      obesRowGoal: '関心のある目標', obesRowExp: 'これまでの管理経験', obesRowHealth: '健康状態・服用薬', obesRowWay: '希望の相談方法',
      obesSummaryHead: '［体重・ボディ ご相談サマリー］',
      obesNote: '※ 診断ではなく事前整理です。具体的な方法や費用は院長の診察後にご案内します。'
    },
    zh: {
      brandTitle: '输液 AI 预诊咨询',
      pkgBtn: '定制输液方案', pkgBtnShort: '方案', nextPatientAria: '下一位患者', nextPatientBtn: '下一位患者', langAria: '语言', priceInquiry: '另行咨询', rcOk: '均无',
      rail1: '症状', rail2: '时间', rail3: '生活', rail4: '安全',
      ph0: '请随意说说', ph1: '例：昨天喝了很多酒', ph2: '例：已经持续三天了',
      ph3: '例：最近经常加班', ph4: '例：没有糖尿病', ph5: '正在整理…', ph6: '正在整理…',
      priv: '输入内容不会保存在平板上 · 这是预诊咨询，不是诊断',
      backToResult: '← 返回整理结果', inpAria: '输入咨询内容', sendAria: '发送',
      boot1: '您好 :) 我们一起来看看您今天的身体状况吧。',
      boot2: '这是在医生诊查前预先整理的预诊咨询。什么都可以轻松地说。',
      q1: '今天哪里最不舒服？请随意说说。',
      q1ex: '例：昨天喝了很多酒 · 有点感冒 · 皮肤弹性下降了',
      q2: '这是从什么时候开始的？根据持续时间，我们会稍微调整看法。',
      q3: '最近的生活怎么样？这会影响选择输液组合时的恢复速度，所以想了解一下。',
      q4: '最后有一项必须确认。这是调配前确认安全性的步骤。有符合的情况吗？',
      bundleFlag: '确认 {n} 项并整理 →', bundleCond: '以 {n} 个症状开始咨询 →',
      ackWellness: '好的，明白了。您没有特别不舒服，想做身体调理。那么今天我们就从容地做基础状态调理吧。',
      ackTagsMulti: '从您所说的来看，「{tags}」同时出现。',
      ackTagsOne: '从您所说的来看，「{tags}」最突出。',
      ackIntensity: '您提到非常难受，今天请不要勉强，好好休息。',
      durInMsg: '您提到「{label}」，那时间就按这个来。{say}',
      durUnknownInMsg: '您说不太清楚持续时间，那我们按今天的身体状况来看。',
      patInMsg: '生活习惯方面，我理解为「{labels}」。会照此反映。',
      durOk: '您说是「{label}」呢。{say}',
      durUnknown: '您说记不清时间，那我们就按今天的身体状况来整理。',
      patNone: '生活习惯方面没有什么特别的负担，做基础身体调理就足够了。',
      patAck: '您说是「{label}」呢。',
      triageUrgent: '您说「{said}」，一定受惊了。{areaPart}比起输液，更需要先让医生诊查。如果出血不止，或头晕、疼痛剧烈，请先去急诊或外伤门诊。',
      triageUrgentArea: '如果打架或受伤后出现{area}症状，撞击或外伤可能是原因。',
      triageUrgentNow: '如有气短、胸痛、晕倒或说话不清，请立即拨打急救电话或去急诊。',
      triageEnt: '您说「{said}」，{areaSay}不是单靠输液能处理的局部症状。请先让医生诊查确认原因。',
      triageEntGeneric: '您说的症状',
      triageEnt2: '诊查后如有需要，再进入辅助输液的咨询。给医生的整理也从现在开始一起做。',
      triageMind: '您说「{said}」，很理解您的心情。仅凭您说的内容，输液可能帮不上忙。比起输液，诊查或咨询可能更应该优先。',
      triageMind2: '今天有没有最不舒服的身体症状呢？方便的话请告诉我。',
      triageFallback: '您说「{said}」，仅凭您说的内容，输液可能帮不上忙。',
      triageFallback2: '今天有没有最不舒服的身体症状呢？如果没有，也可以点下面的「没有特别症状」。',
      q2Triage: '这是从什么时候开始的？这是给医生的简要整理，简单回答就好。',
      q3Triage: '最近的生活怎么样？诊查前一起整理一下睡眠和作息，会有助于医生确认。',
      durOkTriage: '「{label}」，了解了。{say}',
      durTriageToday: '即使是从今天开始的，也最好先确认原因。',
      durTriageDays: '如果已经持续几天，比起用输液掩盖，更重要的是先让医生诊查找原因。',
      durTriageWeek: '如果已经超过一周，持续越久越要先确认原因。今天请一定告诉医生。',
      durTriageMonth: '如果已经持续一个月以上，一定要查一查原因。今天诊查时请详细告诉医生。',
      durTriageUnknown: '记不清时间也没关系，诊查时一并告诉医生是什么时候开始的就好。',
      patInMsgTriage: '生活习惯我记为「{labels}」，会如实记录供医生参考。',
      patAckTriage: '「{label}」，了解了。',
      patNoneTriage: '生活习惯上没有特别的负担，我会如实记录下来。',
      safetyUnknownSay: '如有未能确认的项目，调配前需要医生直接确认。我会这样标注。',
      anaHead: 'AI 正在整理咨询内容', anaDone: '咨询整理完成',
      ana1k: '症状模式分析', ana1d: '确认了「{tags}」 {n} 个信号',
      ana2k: '安全·禁忌成分筛选',
      ana3k: '得出定制输液组合', ana3d: '从 {n} 个疗程中按适合度整理',
      anaFilterPregnant: '怀孕·哺乳 — 去除限制成分', anaFilterDiabetes: '糖尿病 — 去除葡萄糖输液',
      anaFilterHeart: '肾脏·心脏 — 调整输注速度·剂量', anaFilterAllergy: '药物过敏 — 再次确认成分',
      anaFilterUnknown: '未回答安全确认 — 需要医生确认', anaFilterNone: '无禁忌·注意成分',
      anaDoneSay: '整理好了。与给医生看的摘要一起，已整理在下方。',
      errRetry: '连接短暂不稳，请再说一次。',
      rBadge: '✓ 预诊咨询完成', opK: 'AI 咨询建议', badgePrimary: '首选推荐疗程', badgeTriageRef: '诊查后参考疗程', triageBannerK: '诊查优先提示', hvTriage: '诊查优先', secK: '可同时考虑的疗程',
      priceLabel: '费用', removedFmt: '去除 {name}', notesK: '请确认',
      noticeB: '本页面不是诊断，而是供医生确认的预诊整理。',
      noticeRest: '请在前台出示本页面，医生诊查后引导至输液室。',
      hvTitle: '前台·医生确认用摘要', hvSymptom: '主要症状', hvDuration: '持续时间', hvPattern: '生活习惯',
      hvSafety: '安全确认', hvNotes: '注意事项', hvPrimary: '已选输液', hvSecondary: '其他推荐',
      hvNone: '未选择', hvNoIssue: '无特别事项', hvOkNone: '✓ 均无', hvUnknown: '未回答确认',
      hvFoot1: '需要医生诊查后最终确认 · {clinic}', hvFoot2: '请将此页面出示给前台。',
      btnNext: '下一位患者 · 返回开始', btnPrint: '打印接诊单', btnNemo: '保存 Nemonic', btnPkg: '定制输液方案',
      btnSeeChat: '回看咨询', btnCopySummary: '复制摘要', btnConsent: '✍️ 填写自费同意书',
      legal: '本页面不能代替诊查。AI 只整理咨询内容，疗程决定与治疗由医生进行。输入内容不会被保存。',
      aiFallback: '💬 AI 文字润色目前未连接，显示基础建议。',
      primaryExcludedNote: '（去除限制成分后与医生商谈）',
      badgeDiabetes: '不含葡萄糖输液', badgeHeart: '调整输注速度·剂量（医生确认）', badgeAllergy: '需确认成分过敏',
      badgeRemoved: '{flag} — 去除 {name}',
      rcTitle: '输液预诊咨询接诊单', rcUnknown: '未确认', rcRequired: '■ 服用·调配前必须确认 — ',
      rcCaution: '■ 注意 — ', rcFoot: '※ 需要医生诊查后最终确认。',
      rcFoot2: '非诊断的预诊整理 · 请由前台转交医生', rcExcluded: '去除：', rcPickedK: '已选输液',
      rcCareTitle: '输液后注意事项', rcCareHint: '请扫码查看', rcCareQrAria: '输液后注意事项二维码',
      pkgKicker: '院内输液套餐', pkgTitle: '定制输液方案',
      pkgLead: '点击选择想接受的套餐。在次数内可以自选想要的项目。',
      pkgChecked: '✓ 已选择', pkgHint: '点击套餐即可选择', pkgClear: '取消选择', pkgDone: '关闭',
      pkgSafeB: '配伍禁忌注意', pkgSafeT: '辛德瑞拉（硫辛酸）与维生素C不混合在同一袋输液中，分开单独输注。调配前由医生确认。',
      pkgMixT: 'ATP成分与矿物质类（镁、矿物质5、矿物质9等）禁止混合。请勿混在同一袋输液中，需分另一条管路单独输注。',
      pkgMixT2: '谷胱甘肽（白玉）与硫辛酸（灰姑娘）禁止混合。请勿混在同一袋输液中，需分另一条管路单独输注。',
      pkgMixShort: '配伍禁忌：ATP＋矿物质类混合禁止 → 分另一条管路单独输注',
      pkgFine: '构成·次数·金额可能根据院内标准调整。实际调配和输注由医生诊查后决定。',
      pkgAria: '自选套餐', pkgSelDone: '关闭', pkgSelectedVal: '✓ {no} {name}',
      pkgActConsent: '填写同意书', pkgActReceipt: '打印接诊单', pkgActReceipt58: '打印接诊单 (58mm)',
      paperLabel: '接诊单纸张', paperAria: '接诊单纸张宽度',
      paper80: '80mm', paper58: '58mm',
      paper58Tip: '58mm 迷你热敏纸（打印宽 48mm · Tiny Print）',
      btnPrint58: '打印接诊单 (58mm)',
      btnThermal58: '保存58mm图片', btnThermal58Short: '保存58mm',
      btnThermal58Tip: '在 Tiny Print 应用中导入并打印的 58mm 黑白图片（宽 384px）',
      paperHint58: '58mm 图片请在 Tiny Print 应用中导入打印',
      toastPaper: '已切换为 {w} 纸张',
      pkgReceiptName: '已选套餐', pkgReceiptCount: '次数', pkgReceiptItems: '包含成分', pkgReceiptAmount: '金额',
      sumTitle: '咨询摘要', sumLead: '这是交给前台·医生的摘要。长按文字也可以直接复制。',
      sumCopy: '复制', sumDone: '关闭', sumAria: '咨询摘要', closeAria: '关闭',
      toastCopied: '已复制摘要', toastCopyManual: '请长按文字直接复制',
      toastPrintUnsupported: '此页面无法打开打印窗口 · 请用 Chrome 打开',
      toastPrintFail: '无法打开打印窗口 · 请用 Chrome 打开',
      toastImgFail: '无法生成图片', toastNemoSaved: '80×80 图片已保存！请在 Nemonic 应用中导入并打印',
      toastThermal58Saved: '58mm 图片已保存！请在 Tiny Print 应用中导入并打印',
      x6Btn: '⚡ X6 蓝牙直接打印', x6BtnShort: '⚡ X6 打印',
      x6Tip: '用 X6 迷你热敏打印机直接打印（安卓·电脑 Chrome）',
      x6UnsupportedTip: '安卓·电脑 Chrome 支持 — iPad 请用 58mm PNG → Tiny Print',
      x6Unsupported: '此设备/浏览器不支持 Web Bluetooth。X6 直接打印在安卓·电脑 Chrome 上可用；iPad 请用 58mm PNG → Tiny Print 打印。',
      x6Density: '浓度', x6Light: '淡', x6Normal: '标准', x6Dark: '深',
      x6Disconnect: '断开连接', x6Connected: '{name} 已连接', x6NotConnected: '打印机未连接',
      x6Idle: 'X6 未连接 — 按打印按钮即可连接',
      x6Ready: '{name} 已连接 — 可直接打印',
      x6Connecting: '正在连接打印机…', x6Printing: '打印中… {p}%',
      x6Done: '打印完成！请撕下纸条',
      x6Fail: '打印失败 —',
      x6Disconnected: '连接已断开 — 按打印按钮重新连接',
      x6LogSee: '查看连接诊断日志',
      x6ToastDone: 'X6 打印完成！', x6ToastFail: 'X6 打印失败 —',
      x6Err_cancelled: '未选择打印机',
      x6Err_unsupported: '此浏览器不支持 Web Bluetooth',
      x6Err_permission: '需要蓝牙权限 — 请在 Chrome 设置中允许蓝牙',
      x6Err_gesture: '无法打开打印机选择窗口 — 请再按一次打印按钮',
      x6Err_bluetooth_off: '蓝牙已关闭 — 请打开手机/电脑的蓝牙',
      x6Err_connect_failed: '无法连接打印机 — 请确认电源和距离',
      x6Err_no_service: '找不到 X6 服务（AE30/AF30）— 请确认是 X6/X6h 打印机',
      x6Err_no_write: '找不到写入特征（AE01）',
      x6Err_write_failed: '无法向打印机发送数据',
      x6Err_disconnected: '打印中连接断开 — 请确认电源/距离后再按',
      x6Err_busy: '正在打印中',
      x6Err_empty: '没有可打印的接诊单',
      x6Err_unknown: '未知错误',
      recPickK: '推荐输液3种 · 请选择一种您想要的疗程',
      recPickHint: '请先选择您想要的输液疗程',
      recPickOk: '已选择「{name}」· 请用下方按钮填写自费同意书',
      recAria: '选择推荐输液',
      recRank1: '推荐1', recRank2: '推荐2', recRank3: '推荐3',
      recPicked: '已选择', recNone: '尚未选择',
      btnConsentGo: '用此输液填写自费同意书',
      toastSaveUnsupported: '此页面无法保存 · 请用 Chrome 打开',
      csPreviewNote: '请确认以下内容，填写姓名并签名后打印或保存。',
      csFormTitle: '确认与签名', csNamePlaceholder: '请输入患者姓名',
      csNameHint: '姓名与签名不会发送到本平板之外。',
      csSignHint: '请在此处签名', csSignLabel: '签名', csSignClear: '清除签名',
      csBtnConfirm: '确认', csBtnPrint: '院内保管用打印 (A4/80mm)', csBtnArchive: '保存到平板保管箱', csBtnPng: '保存为图片 (PNG)', csBtnClose: '关闭',
      csNeedAgree: '请勾选必填同意项', csNeedName: '请输入患者姓名', csNeedSign: '请在签名栏签名',
      csSaved: '已保存到平板保管箱（管理页面 → 📋 同意书保管箱）',
      csSavedDone: '同意书已保存到平板电脑中。谢谢。',
      csAlreadySaved: '这份同意书已保存。',
      csSaveFail: '保存到保管箱失败', csPngSaved: '已保存同意书图片', csPngFail: '无法生成图片',
      csPrintUnsupported: '此页面无法打开打印窗口 · 请用 Chrome 打开',
      /* v37: 同意书完成画面 — 自动保存徽章 + 大号蓝牙打印按钮 */
      csDoneBadge: '同意书已保存', csDoneTitle: '同意书已保存',
      csDoneSub: '请按下方的大按钮直接打印接诊单。',
      csDonePrint: '蓝牙打印', csDonePrinted: '打印完成 · 再次打印',
      csDoneAlt58: '保存 58mm 图片 (Tiny Print)',
      csDoneHintX6: '按下按钮即可通过 X6 蓝牙打印机直接打印接诊单。',
      csDoneHint58: '此浏览器不支持蓝牙打印。请保存 58mm 图片，在 Tiny Print 应用中打印。',
      csSaveErrInline: '保存到保管箱失败，请重试。', csRetry: '重试',
      homeHi: '您今天想咨询哪一项？', homeSub: '请选择您需要的项目。',
      homeFine: '这不是诊断，而是就诊前的预先整理 · 输入内容不会保存在平板上',
      homeBack: '开始', homeBackAria: '返回开始画面', homeGo: '开始',
      ckStep: '{n} / {total}', ckPrev: '上一步', ckNext: '下一步', ckSee: '查看结果',
      ckFreeSym: '其他症状请直接填写（可选）', ckFreeSymPh: '例：右耳有闷堵感',
      ckMemo: '简单备注（可选）', ckMemoPh: '例：每天早上服用降压药',
      ckFreeTag: '直接填写', ckNoPick: '未选择',
      ckHome: '返回开始', ckNextPatient: '下一位患者', ckPrint: '打印80mm接诊单', ckPrint58: '打印58mm接诊单', ckCopy: '复制摘要',
      prexTitle: '预诊登记摘要',
      prexQ1: '今天哪里最不舒服？', prexQ1h: '可多选，也可以直接填写。',
      prexQ2: '什么时候开始不舒服的？', prexQ2h: '请选择一项。',
      prexQ3: '有发热、剧烈疼痛或受伤吗？', prexQ3h: '可多选；没有请选择“无”。',
      prexQ4: '有正在服用的药、过敏或特殊情况吗？', prexQ4h: '可多选；没有请选择“无特殊情况”。',
      prexWarnK: '就诊时请务必告知', prexWarnT: '您选择了需要留意的项目',
      prexWarnD: '请先告知前台医生，就诊时一并确认。',
      prexRowSym: '不适部位·症状', prexRowOnset: '开始时间', prexRowWarn: '注意提示', prexRowMed: '服药·过敏·特殊情况',
      prexSummaryHead: '［预诊登记摘要］',
      prexNote: '※ 这不是诊断，而是就诊前的预先整理。经医生诊查后确认。',
      obesTitle: '体重·体形咨询摘要',
      obesQ1: '您最关心哪方面？', obesQ1h: '可多选。',
      obesQ2: '之前有过体重管理经历吗？', obesQ2h: '请选择一项。',
      obesQ3: '有基础疾病或正在服用的药吗？', obesQ3h: '可多选；没有请选择“无特殊情况”。',
      obesQ4: '您希望以哪种方式咨询？', obesQ4h: '请选择一项。',
      obesWarnK: '需要医生确认的项目', obesWarnT: '您选择了需要确认的健康状况或用药项目',
      obesWarnD: '请先告知前台医生，就诊时一并确认。',
      obesRowGoal: '关注目标', obesRowExp: '以往管理经验', obesRowHealth: '健康状况·服药', obesRowWay: '希望的咨询方式',
      obesSummaryHead: '［体重·体形咨询摘要］',
      obesNote: '※ 这不是诊断，而是就诊前的预先整理。具体方法与费用将在医生诊查后说明。'
    },
    en: {
      brandTitle: 'IV Therapy AI Pre-Consult',
      pkgBtn: 'Tailored IV Program', pkgBtnShort: 'Program', nextPatientAria: 'Next patient', nextPatientBtn: 'Next patient', langAria: 'Language', priceInquiry: 'Ask at reception', rcOk: 'None reported',
      rail1: 'Symptoms', rail2: 'Duration', rail3: 'Lifestyle', rail4: 'Safety',
      ph0: 'Tell us in your own words', ph1: 'e.g. I drank a lot yesterday', ph2: 'e.g. It has lasted three days',
      ph3: 'e.g. I have been working late lately', ph4: 'e.g. I have no diabetes', ph5: 'Reviewing…', ph6: 'Reviewing…',
      priv: 'Your answers are not saved on this tablet · This is a pre-consultation, not a diagnosis',
      backToResult: '← Back to the summary', inpAria: 'Enter your message', sendAria: 'Send',
      boot1: 'Hello :) Let’s look at how you’re feeling today together.',
      boot2: 'This is a pre-consultation we prepare before the doctor sees you. Feel free to share anything.',
      q1: 'Where do you feel worst today? Please tell us in your own words.',
      q1ex: 'e.g. I drank a lot yesterday · I feel like I’m catching a cold · My skin feels dull and dry',
      q2: 'When did this start? We look at it a little differently depending on how long it has been going on.',
      q3: 'How has your daily life been lately? This affects how quickly you recover, so we ask.',
      q4: 'One last thing we must check. This is a safety step before preparation. Does any of this apply to you?',
      bundleFlag: 'Review {n} selected →', bundleCond: 'Start consultation with {n} symptom(s) →',
      ackWellness: 'I hear you. You have no particular discomfort and would like some condition care. Then let’s focus on gently supporting your basic condition today.',
      ackTagsMulti: 'From what you told us, it looks like “{tags}” are showing together.',
      ackTagsOne: 'From what you told us, “{tags}” stands out the most.',
      ackIntensity: 'You said it feels very tough, so today please don’t push yourself and rest comfortably.',
      durInMsg: 'You mentioned “{label}”, so we’ll go with that duration. {say}',
      durUnknownInMsg: 'You’re not sure how long it has been, so we’ll go by how you feel today.',
      patInMsg: 'I understand your lifestyle as “{labels}”. We’ll take that into account.',
      durOk: 'You said “{label}”. {say}',
      durUnknown: 'You don’t remember how long, so we’ll base this on how you feel today.',
      patNone: 'No particular strain in your daily life, so basic condition care should be enough.',
      patAck: 'You said “{label}”.',
      triageUrgent: 'You said “{said}”. That must have been alarming. {areaPart}Seeing the doctor comes before any IV. If bleeding continues, or you feel dizzy or have severe pain, please go to the emergency room or a trauma clinic right away.',
      triageUrgentArea: 'If {area} symptoms appeared after a fight or an injury, impact or trauma could be the cause. ',
      triageUrgentNow: 'If you are short of breath, have chest pain, fainted, or have slurred speech, call emergency services or go to the ER immediately.',
      triageEnt: 'You said “{said}”. {areaSay} is a local symptom that an IV alone cannot address. Please have the doctor examine you first to find the cause.',
      triageEntGeneric: 'The symptoms you described',
      triageEnt2: 'After the exam, we can move on to a supportive IV consultation if needed. I’ll also organize the notes to hand to the doctor.',
      triageMind: 'You said “{said}”. I understand feeling that way. From what you’ve said alone, an IV may not be able to help. Seeing a doctor or talking with a counselor may come first.',
      triageMind2: 'Is there any physical symptom that bothers you most today? Feel free to tell me.',
      triageFallback: 'You said “{said}”. From what you’ve said alone, an IV may not be able to help.',
      triageFallback2: 'Is there any physical symptom that bothers you most today? If not, you can tap “No particular symptoms” below.',
      q2Triage: 'When did this start? It’s just a short note for the doctor — a brief answer is fine.',
      q3Triage: 'How have things been lately? A quick note on your sleep and schedule will help the doctor’s check.',
      durOkTriage: '“{label}” — noted. {say}',
      durTriageToday: 'Even if it only started today, it’s best to have the cause checked first.',
      durTriageDays: 'It has lasted a few days, so seeing the doctor to find the cause comes before an IV.',
      durTriageWeek: 'It has lasted more than a week. The longer it goes on, the more important it is to check the cause first. Please be sure to tell the doctor today.',
      durTriageMonth: 'It has lasted over a month. The cause really should be checked — please tell the doctor in detail today.',
      durTriageUnknown: 'It’s okay if you’re not sure how long. Please mention when it started during the exam.',
      patInMsgTriage: 'I’ve noted your lifestyle as “{labels}” — this will help the doctor’s check.',
      patAckTriage: '“{label}” — noted.',
      patNoneTriage: 'No particular strain in your daily routine — I’ll note that as is.',
      safetyUnknownSay: 'If any items were not confirmed, the doctor will check them directly before preparation. We’ll note that here.',
      anaHead: 'AI is reviewing your answers', anaDone: 'Consultation review complete',
      ana1k: 'Analyzing symptom patterns', ana1d: 'Found {n} signal(s) for “{tags}”',
      ana2k: 'Filtering safety and restricted ingredients',
      ana3k: 'Matching your IV combination', ana3d: 'Ranked {n} courses by suitability',
      anaFilterPregnant: 'Pregnancy·Breastfeeding — restricted ingredients excluded', anaFilterDiabetes: 'Diabetes — glucose solution excluded',
      anaFilterHeart: 'Kidney·Heart — infusion rate and volume adjusted', anaFilterAllergy: 'Drug allergy — ingredients rechecked',
      anaFilterUnknown: 'Safety check unanswered — doctor review needed', anaFilterNone: 'No contraindicated or caution ingredients',
      anaDoneSay: 'All done. The summary to show the doctor is below.',
      errRetry: 'The connection wavered for a moment. Please say that once more.',
      rBadge: '✓ Pre-consultation complete', opK: 'AI consultation note', badgePrimary: 'Top recommended course', badgeTriageRef: 'Reference course after the exam', triageBannerK: 'DOCTOR FIRST', hvTriage: 'Doctor first', secK: 'Also worth considering',
      priceLabel: 'Cost', removedFmt: '{name} excluded', notesK: 'Please check',
      noticeB: 'This screen is not a diagnosis; it is a pre-consultation summary for the doctor.',
      noticeRest: 'Please show this screen at reception. After the doctor’s examination, you’ll be guided to the IV room.',
      hvTitle: 'Reception · Doctor review summary', hvSymptom: 'Main symptoms', hvDuration: 'Duration', hvPattern: 'Lifestyle',
      hvSafety: 'Safety check', hvNotes: 'Notes', hvPrimary: 'Selected IV', hvSecondary: 'Other options',
      hvNone: 'Not selected', hvNoIssue: 'No special notes', hvOkNone: '✓ None reported', hvUnknown: 'Not answered',
      hvFoot1: 'Final confirmation by the doctor is required · {clinic}', hvFoot2: 'Please show this screen at reception.',
      btnNext: 'Next patient · Start over', btnPrint: 'Print receipt', btnNemo: 'Save Nemonic image', btnPkg: 'Tailored IV Program',
      btnSeeChat: 'View conversation', btnCopySummary: 'Copy summary', btnConsent: '✍️ Complete self-pay consent',
      legal: 'This screen does not replace a doctor’s examination. AI only organizes your answers; the doctor decides the course and performs the treatment. Your answers are not saved.',
      aiFallback: '💬 AI wording is not connected right now, so a standard note is shown.',
      primaryExcludedNote: '(restricted ingredients excluded · doctor review)',
      badgeDiabetes: 'Glucose solution excluded', badgeHeart: 'Infusion rate and volume adjusted (doctor review)', badgeAllergy: 'Ingredient allergy — check required',
      badgeRemoved: '{flag} — {name} excluded',
      rcTitle: 'IV Pre-Consultation Receipt', rcUnknown: 'Not confirmed', rcRequired: '■ Must check before taking or preparing — ',
      rcCaution: '■ Caution — ', rcFoot: '※ Final confirmation by the doctor is required.',
      rcFoot2: 'Pre-consultation summary, not a diagnosis · Please hand to the doctor at reception', rcExcluded: 'Excluded: ', rcPickedK: 'Selected IV course',
      rcCareTitle: 'After-IV Care Guide', rcCareHint: 'Scan the QR code to view', rcCareQrAria: 'After-IV care guide QR code',
      pkgKicker: 'In-clinic IV packages', pkgTitle: 'Tailored IV Program',
      pkgLead: 'Tap a package you’d like. Within your sessions, you can choose the items you want.',
      pkgChecked: '✓ Selected', pkgHint: 'Tap a package to select it', pkgClear: 'Clear selection', pkgDone: 'Close',
      pkgSafeB: 'Mixing caution', pkgSafeT: 'Cinderella (thioctic acid) and vitamin C are not mixed in the same IV; they are given separately on their own. The doctor checks before preparation.',
      pkgMixT: 'ATP and mineral ingredients (magnesium, Minerals 5, Minerals 9, etc.) must not be mixed. Do not combine them in one IV — they are given separately on a separate line.',
      pkgMixT2: 'Glutathione (White Jade) and thioctic acid (Cinderella) must not be mixed. Do not combine them in one IV — they are given separately on a separate line.',
      pkgMixShort: 'Mixing warning: no ATP + mineral combination → give on a separate line',
      pkgFine: 'Contents, sessions, and prices may be adjusted by clinic policy. Actual preparation and administration are decided after the doctor’s examination.',
      pkgAria: 'Choose-your-own packages', pkgSelDone: 'Close', pkgSelectedVal: '✓ {no} {name}',
      pkgActConsent: 'Consent form', pkgActReceipt: 'Print receipt', pkgActReceipt58: 'Print receipt (58mm)',
      paperLabel: 'Receipt paper', paperAria: 'Receipt paper width',
      paper80: '80mm', paper58: '58mm',
      paper58Tip: '58mm mini thermal paper (48mm print width · Tiny Print)',
      btnPrint58: 'Print receipt (58mm)',
      btnThermal58: 'Save 58mm image', btnThermal58Short: 'Save 58mm',
      btnThermal58Tip: 'Black-and-white 58mm image (384px wide) to load and print in the Tiny Print app',
      paperHint58: 'Load the 58mm image in the Tiny Print app to print',
      toastPaper: 'Switched to {w} paper',
      pkgReceiptName: 'Selected package', pkgReceiptCount: 'Sessions', pkgReceiptItems: 'Included ingredients', pkgReceiptAmount: 'Amount',
      sumTitle: 'Consultation summary', sumLead: 'This summary is for reception and the doctor. You can also press and hold the text to copy it.',
      sumCopy: 'Copy', sumDone: 'Close', sumAria: 'Consultation summary text', closeAria: 'Close',
      toastCopied: 'Summary copied', toastCopyManual: 'Press the text to copy it manually',
      toastPrintUnsupported: 'The print window can’t open on this screen · Please open in Chrome',
      toastPrintFail: 'Couldn’t open the print window · Please open in Chrome',
      toastImgFail: 'Couldn’t create the image', toastNemoSaved: '80×80 image saved! Open it in the Nemonic app to print',
      toastThermal58Saved: '58mm image saved! Open it in the Tiny Print app to print',
      x6Btn: '⚡ Print directly on X6 (Bluetooth)', x6BtnShort: '⚡ X6 print',
      x6Tip: 'Print directly on the X6 mini thermal printer (Android · desktop Chrome)',
      x6UnsupportedTip: 'Android/PC Chrome only — on iPad use 58mm PNG → Tiny Print',
      x6Unsupported: 'This device or browser does not support Web Bluetooth. Direct X6 printing works on Android and desktop Chrome; on iPad use 58mm PNG → Tiny Print.',
      x6Density: 'Darkness', x6Light: 'Light', x6Normal: 'Normal', x6Dark: 'Dark',
      x6Disconnect: 'Disconnect', x6Connected: '{name} connected', x6NotConnected: 'Printer not connected',
      x6Idle: 'X6 not connected — press the print button to connect',
      x6Ready: '{name} connected — ready to print',
      x6Connecting: 'Connecting to printer…', x6Printing: 'Printing… {p}%',
      x6Done: 'Printed! Tear off the paper.',
      x6Fail: 'Print failed —',
      x6Disconnected: 'Connection lost — press print to reconnect',
      x6LogSee: 'Show connection diagnostics',
      x6ToastDone: 'X6 print complete!', x6ToastFail: 'X6 print failed —',
      x6Err_cancelled: 'No printer selected',
      x6Err_unsupported: 'This browser does not support Web Bluetooth',
      x6Err_permission: 'Bluetooth permission needed — allow Bluetooth for Chrome',
      x6Err_gesture: 'Could not open the printer picker — press the print button once more',
      x6Err_bluetooth_off: 'Bluetooth is off — turn on Bluetooth on your phone/PC',
      x6Err_connect_failed: 'Could not connect to the printer — check power and distance',
      x6Err_no_service: 'X6 service (AE30/AF30) not found — check it is an X6/X6h printer',
      x6Err_no_write: 'Write characteristic (AE01) not found',
      x6Err_write_failed: 'Could not send data to the printer',
      x6Err_disconnected: 'Connection lost while printing — check power/distance and press again',
      x6Err_busy: 'Already printing',
      x6Err_empty: 'Nothing to print',
      x6Err_unknown: 'Unknown error',
      recPickK: '3 recommended IV courses · choose the one you like',
      recPickHint: 'Please choose the IV course you want first',
      recPickOk: '“{name}” selected · use the button below to write the consent form',
      recAria: 'Choose a recommended IV course',
      recRank1: '1st recommendation', recRank2: '2nd recommendation', recRank3: '3rd recommendation',
      recPicked: 'Selected', recNone: 'Not selected yet',
      btnConsentGo: 'Write the consent form for this IV',
      toastSaveUnsupported: 'Saving is not supported on this screen · Please open in Chrome',
      csPreviewNote: 'Please review the content below, enter your name and sign, then print or save.',
      csFormTitle: 'Confirm and sign', csNamePlaceholder: 'Enter the patient’s name',
      csNameHint: 'Your name and signature are not sent outside this tablet.',
      csSignHint: 'Sign here', csSignLabel: 'Signature', csSignClear: 'Clear signature',
      csBtnConfirm: 'Confirm', csBtnPrint: 'Print for clinic records (A4/80mm)', csBtnArchive: 'Save to tablet archive', csBtnPng: 'Save as image (PNG)', csBtnClose: 'Close',
      csNeedAgree: 'Please tick the required consent items', csNeedName: 'Please enter the patient’s name', csNeedSign: 'Please sign on the signature pad',
      csSaved: 'Saved to the tablet archive (Admin page → 📋 Consent archive)',
      csSavedDone: 'Your consent form has been saved on this tablet. Thank you.',
      csAlreadySaved: 'This consent form is already saved.',
      csSaveFail: 'Couldn’t save to the archive', csPngSaved: 'Consent image saved for records', csPngFail: 'Couldn’t create the image',
      csPrintUnsupported: 'The print window can’t open on this screen · Please open in Chrome',
      /* v37: consent done screen — saved badge + big Bluetooth print button */
      csDoneBadge: 'Consent saved', csDoneTitle: 'Your consent has been saved',
      csDoneSub: 'Tap the big button below to print your receipt.',
      csDonePrint: 'Bluetooth print', csDonePrinted: 'Printed · Print again',
      csDoneAlt58: 'Save 58mm image (Tiny Print)',
      csDoneHintX6: 'Tap the button to print the receipt directly on the X6 Bluetooth printer.',
      csDoneHint58: 'Bluetooth printing is not available in this browser. Save a 58mm image and print it from the Tiny Print app.',
      csSaveErrInline: 'Could not save to the archive. Please try again.', csRetry: 'Try again',
      sumUnused: '',
      homeHi: 'What can we help you with today?', homeSub: 'Please choose what you’d like to do.',
      homeFine: 'This is a pre-visit summary, not a diagnosis · What you enter is not stored on this tablet',
      homeBack: 'Home', homeBackAria: 'Back to the start screen', homeGo: 'Start',
      ckStep: '{n} / {total}', ckPrev: 'Back', ckNext: 'Next', ckSee: 'See summary',
      ckFreeSym: 'Describe another symptom (optional)', ckFreeSymPh: 'e.g. My right ear feels muffled',
      ckMemo: 'Short note (optional)', ckMemoPh: 'e.g. Taking blood pressure medicine each morning',
      ckFreeTag: 'Entered', ckNoPick: 'No selection',
      ckHome: 'Start over', ckNextPatient: 'Next patient', ckPrint: 'Print 80mm slip', ckPrint58: 'Print 58mm slip', ckCopy: 'Copy summary',
      prexTitle: 'Pre-Exam Intake Summary',
      prexQ1: 'Where do you feel most uncomfortable today?', prexQ1h: 'Choose all that apply. You can also type it in.',
      prexQ2: 'How long have you felt this way?', prexQ2h: 'Please choose one.',
      prexQ3: 'Do you have fever, severe pain, or an injury?', prexQ3h: 'Choose all that apply. If none, choose “None”.',
      prexQ4: 'Any medications, allergies, or other notes?', prexQ4h: 'Choose all that apply. If none, choose “No special notes”.',
      prexWarnK: 'Please tell the doctor first', prexWarnT: 'You selected items that need attention',
      prexWarnD: 'Let the reception know so the doctor checks them first during the exam.',
      prexRowSym: 'Area · symptom', prexRowOnset: 'When it started', prexRowWarn: 'Attention signs', prexRowMed: 'Medications · allergies · notes',
      prexSummaryHead: '[Pre-Exam Intake Summary]',
      prexNote: '※ This is a pre-visit summary, not a diagnosis. The doctor confirms after the exam.',
      obesTitle: 'Weight & Body Inquiry Summary',
      obesQ1: 'What would you like help with?', obesQ1h: 'Choose all that apply.',
      obesQ2: 'Have you tried weight management before?', obesQ2h: 'Please choose one.',
      obesQ3: 'Do you have any health conditions or take medication?', obesQ3h: 'Choose all that apply. If none, choose “No special notes”.',
      obesQ4: 'How would you like to be consulted?', obesQ4h: 'Please choose one.',
      obesWarnK: 'Items for the doctor to check', obesWarnT: 'You selected health or medication items the doctor should check',
      obesWarnD: 'Let the reception know so the doctor checks them first during the consultation.',
      obesRowGoal: 'Goals', obesRowExp: 'Previous experience', obesRowHealth: 'Health · medication', obesRowWay: 'Preferred consultation',
      obesSummaryHead: '[Weight & Body Inquiry Summary]',
      obesNote: '※ This is a pre-visit summary, not a diagnosis. Options and costs are explained after the doctor’s consultation.'
    }
  };

  /* ---------------- 데이터 사전 (증상·생활·금기·기간·코스·제품·패키지) ---------------- */
  var D = {
    ko: {
      cond: {
        fatigue: { chip: '피곤·무기력', label: '자도 자도 피곤하고 무기력해요', tag: '만성피로' },
        cold: { chip: '감기 기운', label: '으슬으슬하고 감기 기운이 있어요', tag: '면역·회복' },
        hangover: { chip: '숙취·두통', label: '어제 과음해서 속이 울렁이고 머리가 아파요', tag: '숙취·간해독' },
        skin: { chip: '피부 칙칙', label: '피부 톤이 칙칙하고 푸석해요', tag: '미백·항산화' },
        muscle: { chip: '근육 뻐근', label: '운동·야근 후 근육이 뻐근하고 기력이 떨어졌어요', tag: '에너지·활력' },
        wellness: { chip: '특별한 증상 없음', label: '특별한 증상은 없지만 컨디션 관리를 받고 싶어요', tag: '기본 웰니스' }
      },
      pattern: {
        sleep: { label: '수면 부족' }, overwork: { label: '잦은 야근·스트레스' }, season: { label: '환절기 체력 저하' },
        drink: { label: '잦은 회식·음주' }, dry: { label: '피부 건조·자외선' }, none: { label: '딱히 없어요' }
      },
      flag: {
        diabetes: { label: '당뇨·혈당 관리 중', short: '당뇨' },
        pregnant: { label: '임신 중 또는 수유 중', short: '임신·수유' },
        heart: { label: '신장·심장 질환', short: '신장·심장' },
        allergy: { label: '약물 알레르기 있음', short: '알레르기' },
        none: { label: '해당 사항 없음', short: '해당 없음' }
      },
      duration: {
        today: { label: '오늘 아침부터', short: '오늘부터', say: '오늘부터 시작됐다면 오늘 한 번 컨디션을 챙기는 걸로 충분해요.' },
        days: { label: '2~3일 됐어요', short: '2~3일', say: '며칠 이어지셨으면 몸이 회복할 틈을 못 얻었다는 신호예요. 수분·전해질을 든든히 채우는 편이 좋아요.' },
        week: { label: '일주일 넘었어요', short: '1주일 이상', say: '일주일 넘게 이어지고 있다면 짧은 휴식만으로는 부족할 수 있어요. 오늘 원장님 진찰과 함께 보시는 걸 권해요.' },
        month: { label: '한 달 넘게 계속', short: '한 달 이상', say: '한 달 넘게 이어지는 피로감은 원인을 한 번 짚어보시는 게 좋아요. 오늘 상담 때 원장님께 꼭 말씀해 보세요.' },
        unknown: { label: '잘 모르겠어요', short: '기간 미확인', say: '기간이 기억나지 않으시면 오늘 컨디션 기준으로 정리할게요.' }
      },
      note: {
        diabetes: { title: '당뇨·혈당 관리 중', text: '고농도 포도당 수액은 피하고 생리식염수 기반으로 조제해요. 조제 전 원장님 확인이 필요해요.' },
        pregnant: { title: '임신·수유 중', text: '티옥트산(신데렐라)·고용량 비타민 등 제한 성분은 빼고 조제하며, 원장님 상담 후 진행해요.' },
        heart: { title: '신장·심장 질환', text: '주입 속도와 용량 조절이 필요해요. 원장님 확인 전에는 진행하지 않아요.' },
        allergy: { title: '약물 알레르기', text: '조제 전 성분을 한 번 더 확인해요. 접수처·수액실 선생님께 꼭 알려 주세요.' },
        intensity: { title: '증상이 심하다고 하심', text: '증상 정도가 심하다고 하셨어요. 접수할 때 원장님께 먼저 알려 주세요.' },
        unknown: { title: '안전 확인 미응답', text: '건강 상태 확인에 답하지 않으셨어요. 조제 전 원장님이 직접 확인해 주세요.' },
        triageUrgent: { title: '진찰 우선 — 외상·응급 증상', text: '다침·충격·출혈·갑작스러운 심한 증상은 수액보다 먼저 원장님 진찰(또는 응급·외상 진료)이 필요해요.' },
        triageEnt: { title: '진찰 우선 — 이비인후 국소 증상', text: '귀·코·목의 국소 증상은 수액만으로 다룰 수 없어요. 먼저 원장님 진찰로 원인을 확인해요.' },
        mixAtpMineral: { title: '배합금기 — ATP + 미네랄 계열', text: 'ATP 성분과 미네랄 계열(마그네슘·미네랄5·미네랄9 등)은 혼합 금지예요. 한 수액에 섞지 않고 별도 라인으로 따로 맞으셔야 합니다.', short: '배합금기: ATP + 미네랄 계열 혼합 금지 → 별도 라인 분리 투여' },
        mixGlutathioneThioctic: { title: '배합금기 — 글루타치온 + 치옥트산(티옥트산)', text: '글루타치온(백옥)과 치옥트산(티옥트산·신데렐라)은 혼합 금지예요. 한 수액에 섞지 않고 별도 라인으로 따로 맞으셔야 합니다.', short: '배합금기: 글루타치온 + 치옥트산(티옥트산) 혼합 금지 → 별도 라인 분리 투여' }
      },
      triage: {
        urgent: { tag: '진찰 우선 · 외상·응급', title: '진찰 우선 — 외상·응급 증상',
          text: '다침·충격·출혈·갑작스러운 심한 증상은 수액보다 먼저 원장님 진찰(또는 응급·외상 진료)이 필요해요. 아래 맞춤 수액 프로그램은 원장님 진찰 후 보조 상담으로만 참고해 주세요.' },
        ent: { tag: '진찰 우선 · 이비인후 증상', title: '진찰 우선 — 이비인후 국소 증상',
          text: '귀·코·목의 국소 증상은 수액만으로 다룰 수 없어요. 먼저 원장님 진찰로 원인을 확인하고, 진찰 후 필요하면 보조 수액 상담으로 이어가요. 아래 프로그램은 진찰 후 참고용이에요.' },
        area_trauma: { tag: '외상·충격' }, area_bleeding: { tag: '출혈' }, area_emergency: { tag: '갑작스러운 심한 증상' },
        area_ear: { tag: '귀 증상' }, area_nose: { tag: '코 증상' }, area_throat: { tag: '목 증상' }, area_dizzy: { tag: '어지럼·현기증' },
        word_ear: '귀', word_nose: '코', word_throat: '목', word_dizzy: '어지럼',
        say_ear: '귀가 울리거나 먹먹하고 아픈 증상은', say_nose: '코가 막히거나 콧물·코피가 나는 증상은',
        say_throat: '목이 붓거나 아프고 침 삼키기 힘든 증상은', say_dizzy: '어지럽고 현기증이 나는 증상은'
      },
      topSay: {
        fatigue: '기운이 바닥난 날엔 수분과 비타민으로 기력을 채우는 조합을 원내에서 많이 찾으세요.',
        cold: '으슬으슬할 땐 면역과 회복을 먼저 챙기는 조합이 잘 맞아요.',
        hangover: '음주 다음 날엔 수분·전해질을 먼저 채우고 간 부담을 덜어 주는 조합이 좋아요.',
        skin: '피부 톤과 항산화를 함께 보는 조합이 잘 맞아요.',
        muscle: '근육이 뻐근할 땐 마그네슘과 비타민 B군을 함께 보는 조합이 좋아요.',
        wellness: '특별한 증상이 없어도 컨디션 관리로 가볍게 찾으시는 분이 많아요.'
      },
      flagSay: {
        diabetes: '당뇨가 있으시면 포도당 수액은 빼고 조제해야 해요. 조제 전 원장님이 한 번 더 확인하십니다.',
        pregnant: '임신·수유 중이시면 티옥트산(신데렐라)은 빼고 조제해요. 이 부분은 원장님 확인 후에 진행합니다.',
        heart: '신장·심장 질환이 있으시면 주입 속도와 용량을 조절해야 해요. 원장님 확인 전에는 시작하지 않아요.',
        allergy: '약물 알레르기가 있으시면 조제 전에 성분을 한 번 더 확인해요. 접수처 선생님께도 꼭 말씀해 주세요.',
        none: '해당 사항 없음으로 확인했어요. 그럼 안전한 기본 조합으로 정리할게요.'
      },
      patternSay: {
        sleep: '잠이 부족하면 회복 속도가 느려져서, 수분과 비타민 B군을 조금 더 챙기는 조합이 잘 맞아요.',
        overwork: '일이 몰리는 시기엔 기력 소모가 커서, 마그네슘까지 함께 보는 조합을 많이 찾으세요.',
        season: '환절기엔 체력이 먼저 떨어져요. 면역 쪽을 함께 챙기는 조합이 어울려요.',
        drink: '음주가 잦으시면 수분·전해질과 간 부담을 함께 봐야 해요.',
        dry: '건조하거나 자외선을 많이 받으시면 항산화 쪽을 함께 보는 게 좋아요.'
      },
      course: {
        1: { name: '활력·피로 회복 코스', blurb: '피로가 쌓였을 때 원내에서 가장 많이 찾는 기본 조합이에요.', mood: '피로·기력 보충', base: '생리식염수 0.9% 기반', time: '약 40분' },
        2: { name: '면역·감기 회복 코스', blurb: '으슬으슬한 시기에 자주 찾는 회복 조합이에요.', mood: '면역·회복', base: '생리식염수 0.9% 기반', time: '약 35분' },
        3: { name: '숙취·간 기능 케어 코스', blurb: '음주 다음 날 수분과 전해질을 채우는 조합이에요.', mood: '숙취·간 부담 케어', base: '생리식염수 0.9% 기반', time: '약 40분' },
        4: { name: '광채·항산화 케어 코스', blurb: '피부 톤과 항산화를 함께 보는 조합이에요.', mood: '피부 톤·항산화', base: '생리식염수 0.9% (티옥트산 단독 희석)', time: '약 45분' },
        5: { name: '데일리 웰니스 베이직 코스', blurb: '특별한 증상이 없어도 컨디션 관리로 가볍게 찾는 조합이에요.', mood: '수분·기본 컨디션', base: '생리식염수 0.9% 기반', time: '약 30분' }
      },
      product: {},
      pkg: {
        '내맘대로 10': { name: '내맘대로 10', desc: '10회 중 원하는 수액을 골라 받아요' },
        '프리미엄 내맘대로': { name: '프리미엄 내맘대로', desc: '프리미엄 성분으로 골라 받아요' },
        '안 아파요 10': { name: '안 아파요 10', desc: '수액 없이 빠른 IM·SC 주사로 가볍게', legend: 'IM 근육주사 · SC 피하주사' }
      },
      home: {
        preexam: { name: '사전문진', desc: '진료 전 불편한 부위·기간·복용약을 간단히 정리해요' },
        iv: { name: '수액상담', desc: '컨디션에 맞는 맞춤 수액 프로그램을 대화로 찾아요' },
        obesity: { name: '비만·체중 문의', desc: '목표·경험·관심 사항을 체크해 원장님 상담 전 정리해요' }
      },
      preexamQ1: {
        ear: { label: '귀·청력' }, nose: { label: '코·비염' }, throat: { label: '목·인후' }, cough: { label: '기침·감기' },
        dizzy: { label: '어지럼·두통' }, feverish: { label: '발열·몸살' }, fatigue: { label: '피로·컨디션' }, other: { label: '기타' }
      },
      preexamQ2: { today: { label: '오늘' }, d23: { label: '2~3일' }, d47: { label: '4~7일' }, week: { label: '1주일 이상' } },
      preexamQ3: { fever: { label: '발열' }, pain: { label: '심한 통증' }, injury: { label: '다침·출혈' }, dizzy: { label: '어지러움' }, none: { label: '없음' } },
      preexamQ4: { meds: { label: '복용 중인 약 있음' }, allergy: { label: '약 알레르기 있음' }, pregnant: { label: '임신·수유 가능성' }, none: { label: '특이사항 없음' } },
      obesityQ1: { loss: { label: '체중 감량' }, appetite: { label: '식욕·식습관 관리' }, shape: { label: '체형·라인 관리' }, numbers: { label: '건강검진 수치 개선' }, maintain: { label: '유지·요요 관리' } },
      obesityQ2: { first: { label: '처음 문의해요' }, diet: { label: '식이·운동만 해봤어요' }, clinic: { label: '병원 상담·진료 경험 있어요' }, ongoing: { label: '다른 관리 중이에요' } },
      obesityQ3: { chronic: { label: '고혈압·당뇨 등 기저질환' }, thyroid: { label: '갑상선·심혈관 질환' }, meds: { label: '복용 중인 약 있음' }, pregnant: { label: '임신·수유 가능성' }, none: { label: '특이사항 없음' } },
      obesityQ4: { doctor: { label: '원장님 진료 시 함께 상담' }, lifestyle: { label: '식습관·생활 위주 안내' }, program: { label: '관리 프로그램·비용 안내 희망' } }
    },
    ja: {
      cond: {
        fatigue: { chip: '疲労・無気力', label: '寝ても寝ても疲れて無気力です', tag: '慢性疲労' },
        cold: { chip: '風邪気味', label: 'ぞくぞくして風邪気味です', tag: '免疫・回復' },
        hangover: { chip: '二日酔い・頭痛', label: '昨日飲みすぎて胃がムカムカして頭が痛いです', tag: '二日酔い・肝ケア' },
        skin: { chip: '肌のくすみ', label: '肌のトーンがくすんで乾燥しています', tag: '美白・抗酸化' },
        muscle: { chip: '筋肉のこり', label: '運動・残業のあと筋肉がこりて体力が落ちています', tag: 'エネルギー・活力' },
        wellness: { chip: '特に症状なし', label: '特別な症状はないがコンディション管理をしたいです', tag: 'ベーシックウェルネス' }
      },
      pattern: {
        sleep: { label: '睡眠不足' }, overwork: { label: '残業・ストレスが多い' }, season: { label: '季節の変わり目で体力低下' },
        drink: { label: '飲み会・飲酒が多い' }, dry: { label: '肌の乾燥・紫外線' }, none: { label: '特にありません' }
      },
      flag: {
        diabetes: { label: '糖尿病・血糖管理あり', short: '糖尿病' },
        pregnant: { label: '妊娠中または授乳中', short: '妊娠・授乳' },
        heart: { label: '腎臓・心臓疾患', short: '腎臓・心臓' },
        allergy: { label: '薬物アレルギーあり', short: 'アレルギー' },
        none: { label: '該当なし', short: '該当なし' }
      },
      duration: {
        today: { label: '今朝から', short: '今日から', say: '今朝からとのことですので、今日1回コンディションを整えるだけで十分です。' },
        days: { label: '2〜3日になります', short: '2〜3日', say: '数日続いているとのこと、体が回復する余裕を得られていないサインです。水分と電解質をしっかり補うとよいでしょう。' },
        week: { label: '1週間以上です', short: '1週間以上', say: '1週間以上続いているとのこと、短い休憩だけでは足りないことがあります。今日は院長の診察とあわせてご検討ください。' },
        month: { label: '1か月以上続いています', short: '1か月以上', say: '1か月以上続く疲労感は、原因を一度確認されるとよいでしょう。今日の相談で院長に必ずお伝えください。' },
        unknown: { label: 'よくわかりません', short: '期間不明', say: '期間が思い出せないとのことですので、今日のコンディションを基準にまとめます。' }
      },
      note: {
        diabetes: { title: '糖尿病・血糖管理あり', text: '高濃度ブドウ糖輸液は避け、生理食塩液ベースで調合します。調合前に院長の確認が必要です。' },
        pregnant: { title: '妊娠・授乳中', text: 'チオクト酸（シンデレラ）・高用量ビタミンなどの制限成分は外して調合し、院長の診察後に進めます。' },
        heart: { title: '腎臓・心臓疾患', text: '注入速度と容量の調整が必要です。院長の確認前には進めません。' },
        allergy: { title: '薬物アレルギー', text: '調合前に成分をもう一度確認します。受付・輸液室のスタッフに必ずお伝えください。' },
        intensity: { title: '症状が強いとのこと', text: '症状がつらいとのことでした。受付の際に院長へ先にお伝えください。' },
        unknown: { title: '安全確認 未回答', text: '健康状態の確認にお答えいただけませんでした。調合前に院長が直接確認します。' },
        triageUrgent: { title: '診察優先 — 外傷・救急の症状', text: '怪我・衝撃・出血・急な強い症状は、輸液より先に院長の診察（または救急・外傷診療）が必要です。' },
        triageEnt: { title: '診察優先 — 耳鼻咽喉の局所症状', text: '耳・鼻・のどの局所症状は輸液だけでは対応できません。まず院長の診察で原因を確認します。' },
        mixAtpMineral: { title: '配合禁忌 — ATP＋ミネラル系', text: 'ATP成分とミネラル系（マグネシウム・ミネラル5・ミネラル9など）は混合禁止です。同じ輸液に混ぜず、別ラインで分けて投与する必要があります。', short: '配合禁忌：ATP＋ミネラル系の混合禁止 → 別ラインで分離投与' },
        mixGlutathioneThioctic: { title: '配合禁忌 — グルタチオン＋チオクト酸', text: 'グルタチオン（白玉）とチオクト酸（シンデレラ）は混合禁止です。同じ輸液に混ぜず、別ラインで分けて投与する必要があります。', short: '配合禁忌：グルタチオン＋チオクト酸の混合禁止 → 別ラインで分離投与' }
      },
      triage: {
        urgent: { tag: '診察優先・外傷／救急', title: '輸液より先に院長の診察が必要です',
          text: '怪我・衝撃・出血・急な強い症状は、輸液より先に診察（または救急・外傷診療）が優先です。下のカスタム点滴プログラムは診察後の補助的な相談の参考としてご覧ください。' },
        ent: { tag: '診察優先・耳鼻咽喉の症状', title: 'まず院長の診察で原因を確認してください',
          text: '耳・鼻・のどの局所症状は輸液だけでは対応できません。まず院長の診察で原因を確認し、診察のあと必要であれば補助的な輸液相談に進みます。下のプログラムは診察後の参考です。' },
        area_trauma: { tag: '外傷・衝撃' }, area_bleeding: { tag: '出血' }, area_emergency: { tag: '急な強い症状' },
        area_ear: { tag: '耳の症状' }, area_nose: { tag: '鼻の症状' }, area_throat: { tag: 'のどの症状' }, area_dizzy: { tag: 'めまい・ふらつき' },
        word_ear: '耳', word_nose: '鼻', word_throat: 'のど', word_dizzy: 'めまい',
        say_ear: '耳が鳴る・詰まる・痛む症状は', say_nose: '鼻が詰まる・鼻水・鼻血が出る症状は',
        say_throat: 'のどが腫れる・痛む・飲み込みにくい症状は', say_dizzy: 'めまい・ふらつきは'
      },
      topSay: {
        fatigue: '体力を使い切った日は、水分とビタミンで元気を補う組み合わせが院内でよく選ばれています。',
        cold: 'ぞくぞくする時は、免疫と回復をまず整える組み合わせがよく合います。',
        hangover: '飲酒の翌日は水分・電解質を先に補い、肝臓の負担を和らげる組み合わせがおすすめです。',
        skin: '肌のトーンと抗酸化をあわせて見る組み合わせがよく合います。',
        muscle: '筋肉がこっている時はマグネシウムとビタミンB群をあわせて見る組み合わせがおすすめです。',
        wellness: '特別な症状がなくても、コンディション管理として気軽に選ばれる方が多いです。'
      },
      flagSay: {
        diabetes: '糖尿病がある場合はブドウ糖輸液を外して調合する必要があります。調合前に院長がもう一度確認します。',
        pregnant: '妊娠中・授乳中の場合はチオクト酸（シンデレラ）を外して調合します。この部分は院長の確認後に進めます。',
        heart: '腎臓・心臓疾患がある場合は注入速度と容量の調整が必要です。院長の確認前には開始しません。',
        allergy: '薬物アレルギーがある場合は調合前に成分をもう一度確認します。受付のスタッフにも必ずお伝えください。',
        none: '該当なしとのことです。それでは安全な基本の組み合わせでまとめます。'
      },
      patternSay: {
        sleep: '睡眠が足りないと回復が遅くなるため、水分とビタミンB群を多めに摂る組み合わせがよく合います。',
        overwork: '仕事が立て込む時期は体力の消耗が大きいので、マグネシウムまであわせて見る組み合わせがよく選ばれます。',
        season: '季節の変わり目は体力が先に落ちます。免疫もあわせて整える組み合わせが合います。',
        drink: '飲酒が多い場合は、水分・電解質と肝臓の負担をあわせて見る必要があります。',
        dry: '乾燥や紫外線が多い場合は、抗酸化をあわせて見るのがよいでしょう。'
      },
      course: {
        1: { name: '活力・疲労回復コース', blurb: '疲労がたまった時に院内で最もよく選ばれる基本の組み合わせです。', mood: '疲労・体力補給', base: '生理食塩液 0.9% ベース', time: '約40分' },
        2: { name: '免疫・風邪回復コース', blurb: 'ぞくぞくする季節によく選ばれる回復の組み合わせです。', mood: '免疫・回復', base: '生理食塩液 0.9% ベース', time: '約35分' },
        3: { name: '二日酔い・肝機能ケアコース', blurb: '飲酒の翌日に水分と電解質を補う組み合わせです。', mood: '二日酔い・肝臓ケア', base: '生理食塩液 0.9% ベース', time: '約40分' },
        4: { name: '輝き・抗酸化ケアコース', blurb: '肌のトーンと抗酸化をあわせて見る組み合わせです。', mood: '肌トーン・抗酸化', base: '生理食塩液 0.9%（チオクト酸は単独希釈）', time: '約45分' },
        5: { name: 'デイリーウェルネス ベーシックコース', blurb: '特別な症状がなくてもコンディション管理として気軽に選ばれる組み合わせです。', mood: '水分・基本コンディション', base: '生理食塩液 0.9% ベース', time: '約30分' }
      },
      product: {
        '마이어스 칵테일': 'マイヤーズカクテル', '비타민 B·C': 'ビタミンB・C', '마그네슘': 'マグネシウム',
        '고용량 비타민 C': '高用量ビタミンC', '아미노산': 'アミノ酸', '글루타치온': 'グルタチオン', '타우린': 'タウリン',
        '수분·전해질': '水分・電解質', '글루타치온 [백옥]': 'グルタチオン［白玉］', '티옥트산 [신데렐라]': 'チオクト酸［シンデレラ］',
        '비타민 C': 'ビタミンC', '비타민 B군': 'ビタミンB群', '비타민D': 'ビタミンD', '미네랄5': 'ミネラル5',
        '지질수액': '脂質輸液', '은행엽추출물 외': 'イチョウ葉エキス 他', 'ATP': 'ATP', '싸이모신알파1': 'サイモシンα1',
        '더블 태반': 'ダブル胎盤', '미네랄9': 'ミネラル9', '셀레늄': 'セレン', '비타민D(IM)': 'ビタミンD(IM)',
        '싸이모신알파1(SC)': 'サイモシンα1(SC)', '더블 태반(SC)': 'ダブル胎盤(SC)'
      },
      pkg: {
        '내맘대로 10': { name: 'お好み 10', desc: '10回の中で好きな輸液を選んで受けられます' },
        '프리미엄 내맘대로': { name: 'プレミアムお好み', desc: 'プレミアム成分から選んで受けられます' },
        '안 아파요 10': { name: '痛くない 10', desc: '輸液なしで素早いIM・SC注射で気軽に', legend: 'IM 筋肉注射 · SC 皮下注射' }
      },
      home: {
        preexam: { name: '事前問診', desc: '診察前に気になる部位・期間・服用薬を簡単に整理します' },
        iv: { name: '点滴相談', desc: '体調に合わせたカスタム点滴プログラムを会話で見つけます' },
        obesity: { name: '体重・ボディ相談', desc: '目標・経験・気になることをチェックして院長の診察前に整理します' }
      },
      preexamQ1: {
        ear: { label: '耳・聴力' }, nose: { label: '鼻・鼻炎' }, throat: { label: '喉・咽頭' }, cough: { label: '咳・風邪' },
        dizzy: { label: 'めまい・頭痛' }, feverish: { label: '発熱・だるさ' }, fatigue: { label: '疲労・体調' }, other: { label: 'その他' }
      },
      preexamQ2: { today: { label: '今日' }, d23: { label: '2〜3日' }, d47: { label: '4〜7日' }, week: { label: '1週間以上' } },
      preexamQ3: { fever: { label: '発熱' }, pain: { label: '強い痛み' }, injury: { label: 'けが・出血' }, dizzy: { label: 'めまい' }, none: { label: 'なし' } },
      preexamQ4: { meds: { label: '服用中の薬あり' }, allergy: { label: '薬のアレルギーあり' }, pregnant: { label: '妊娠・授乳の可能性' }, none: { label: '特になし' } },
      obesityQ1: { loss: { label: '体重減少' }, appetite: { label: '食欲・食習慣の管理' }, shape: { label: '体型・ライン管理' }, numbers: { label: '健康診断の数値改善' }, maintain: { label: '維持・リバウンド対策' } },
      obesityQ2: { first: { label: '初めての相談' }, diet: { label: '食事・運動だけ経験' }, clinic: { label: '病院での相談・診療経験あり' }, ongoing: { label: '他の管理を継続中' } },
      obesityQ3: { chronic: { label: '高血圧・糖尿病などの持病' }, thyroid: { label: '甲状腺・心血管の病気' }, meds: { label: '服用中の薬あり' }, pregnant: { label: '妊娠・授乳の可能性' }, none: { label: '特になし' } },
      obesityQ4: { doctor: { label: '院長の診察と一緒に相談' }, lifestyle: { label: '食習慣・生活中心の案内' }, program: { label: '管理プログラム・費用の案内希望' } }
    },
    zh: {
      cond: {
        fatigue: { chip: '疲劳·乏力', label: '怎么睡都觉得疲劳无力', tag: '慢性疲劳' },
        cold: { chip: '感冒征兆', label: '发冷、有感冒迹象', tag: '免疫·恢复' },
        hangover: { chip: '宿醉·头痛', label: '昨天喝多了，胃里难受、头痛', tag: '宿醉·护肝' },
        skin: { chip: '肤色暗沉', label: '肤色暗沉、皮肤干燥', tag: '美白·抗氧化' },
        muscle: { chip: '肌肉酸痛', label: '运动或加班后肌肉酸痛、没力气', tag: '能量·活力' },
        wellness: { chip: '没有特别症状', label: '没有特别症状，但想做身体调理', tag: '基础健康管理' }
      },
      pattern: {
        sleep: { label: '睡眠不足' }, overwork: { label: '经常加班·压力大' }, season: { label: '换季体力下降' },
        drink: { label: '经常聚餐饮酒' }, dry: { label: '皮肤干燥·紫外线' }, none: { label: '没什么特别的' }
      },
      flag: {
        diabetes: { label: '糖尿病·正在控制血糖', short: '糖尿病' },
        pregnant: { label: '怀孕或哺乳中', short: '怀孕·哺乳' },
        heart: { label: '肾脏·心脏疾病', short: '肾脏·心脏' },
        allergy: { label: '有药物过敏', short: '过敏' },
        none: { label: '均无', short: '均无' }
      },
      duration: {
        today: { label: '从今天早上开始', short: '今天起', say: '如果是从今天早上开始，今天做一次调理就足够了。' },
        days: { label: '已经2~3天了', short: '2~3天', say: '已经持续几天，说明身体还没得到恢复的空隙。建议充分补充水分和电解质。' },
        week: { label: '超过一周了', short: '一周以上', say: '超过一周还在持续的话，仅靠短暂休息可能不够。建议今天结合医生的诊查一起看。' },
        month: { label: '持续一个月以上', short: '一个月以上', say: '持续一个月以上的疲劳，建议查一次原因。今天咨询时请一定告诉医生。' },
        unknown: { label: '不太清楚', short: '不明', say: '如果记不清时间，就按今天的身体状况来整理。' }
      },
      note: {
        diabetes: { title: '糖尿病·正在控制血糖', text: '避免高浓度葡萄糖输液，以生理盐水为基础调配。调配前需要医生确认。' },
        pregnant: { title: '怀孕·哺乳中', text: '去除硫辛酸（灰姑娘）·高剂量维生素等限制成分后调配，经医生诊查后进行。' },
        heart: { title: '肾脏·心脏疾病', text: '需要调整输注速度和剂量。医生确认前不进行。' },
        allergy: { title: '药物过敏', text: '调配前再确认一次成分。请务必告知接诊处·输液室护士。' },
        intensity: { title: '表示症状严重', text: '您提到症状较重。接诊时请先告知医生。' },
        unknown: { title: '未回答安全确认', text: '您没有回答健康状况确认。调配前请医生直接确认。' },
        triageUrgent: { title: '诊查优先 — 外伤·急症症状', text: '受伤、撞击、出血或突发严重症状，应先让医生诊查（或去急诊、外伤门诊），输液在其后。' },
        triageEnt: { title: '诊查优先 — 耳鼻喉局部症状', text: '耳、鼻、喉的局部症状单靠输液无法处理。请先让医生诊查确认原因。' },
        mixAtpMineral: { title: '配伍禁忌 — ATP＋矿物质类', text: 'ATP成分与矿物质类（镁、矿物质5、矿物质9等）禁止混合。请勿混在同一袋输液中，需分另一条管路单独输注。', short: '配伍禁忌：ATP＋矿物质类混合禁止 → 分另一条管路单独输注' },
        mixGlutathioneThioctic: { title: '配伍禁忌 — 谷胱甘肽＋硫辛酸', text: '谷胱甘肽（白玉）与硫辛酸（灰姑娘）禁止混合。请勿混在同一袋输液中，需分另一条管路单独输注。', short: '配伍禁忌：谷胱甘肽＋硫辛酸混合禁止 → 分另一条管路单独输注' }
      },
      triage: {
        urgent: { tag: '诊查优先·外伤/急症', title: '比输液更重要的是先让医生诊查',
          text: '受伤、撞击、出血或突发严重症状，应先让医生诊查（或去急诊、外伤门诊），输液在其后。下面的定制输液方案仅作诊查后辅助咨询的参考。' },
        ent: { tag: '诊查优先·耳鼻喉症状', title: '请先让医生诊查确认原因',
          text: '耳、鼻、喉的局部症状单靠输液无法处理。请先让医生诊查确认原因，诊查后如有需要再进入辅助输液咨询。下面的方案供诊查后参考。' },
        area_trauma: { tag: '外伤·撞击' }, area_bleeding: { tag: '出血' }, area_emergency: { tag: '突发严重症状' },
        area_ear: { tag: '耳部症状' }, area_nose: { tag: '鼻部症状' }, area_throat: { tag: '咽喉症状' }, area_dizzy: { tag: '头晕·眩晕' },
        word_ear: '耳', word_nose: '鼻', word_throat: '咽喉', word_dizzy: '头晕',
        say_ear: '耳鸣、耳闷、耳痛', say_nose: '鼻塞、流鼻涕、流鼻血',
        say_throat: '咽喉肿痛、吞咽困难', say_dizzy: '头晕、眩晕'
      },
      topSay: {
        fatigue: '精力耗尽的日子里，用水分和维生素补充体力的组合在院内最常被选择。',
        cold: '发冷的时候，先顾好免疫和恢复的组合很合适。',
        hangover: '饮酒后的第二天，先补充水分·电解质、减轻肝脏负担的组合最好。',
        skin: '同时兼顾肤色和抗氧化的组合很合适。',
        muscle: '肌肉酸痛时，同时补充镁和维生素B族的组合很合适。',
        wellness: '即使没有特别症状，也有很多人把它当作身体调理轻松选择。'
      },
      flagSay: {
        diabetes: '如有糖尿病，需要去掉葡萄糖输液后调配。调配前医生会再确认一次。',
        pregnant: '如怀孕或哺乳，会去掉硫辛酸（灰姑娘）后调配。这一部分在医生确认后进行。',
        heart: '如有肾脏·心脏疾病，需要调整输注速度和剂量。医生确认前不会开始。',
        allergy: '如有药物过敏，调配前会再确认一次成分。也请务必告知接诊处护士。',
        none: '已确认均无。那么就用安全的基础组合为您整理。'
      },
      patternSay: {
        sleep: '睡眠不足会让恢复变慢，多补充水分和维生素B族的组合很合适。',
        overwork: '工作集中时精力消耗大，常选同时加入镁的组合。',
        season: '换季时体力最先下降，配合免疫调理的组合很合适。',
        drink: '经常饮酒的话，需要同时关注水分·电解质和肝脏负担。',
        dry: '皮肤干燥或常晒紫外线时，建议同时兼顾抗氧化。'
      },
      course: {
        1: { name: '活力·疲劳恢复疗程', blurb: '疲劳累积时院内最常选择的基础组合。', mood: '疲劳·补充体力', base: '0.9%生理盐水基础', time: '约40分钟' },
        2: { name: '免疫·感冒恢复疗程', blurb: '发冷季节常选的恢复组合。', mood: '免疫·恢复', base: '0.9%生理盐水基础', time: '约35分钟' },
        3: { name: '宿醉·肝功能护理疗程', blurb: '饮酒第二天补充水分和电解质的组合。', mood: '宿醉·护肝', base: '0.9%生理盐水基础', time: '约40分钟' },
        4: { name: '光泽·抗氧化护理疗程', blurb: '同时兼顾肤色和抗氧化的组合。', mood: '肤色·抗氧化', base: '0.9%生理盐水（硫辛酸单独稀释）', time: '约45分钟' },
        5: { name: '每日健康基础疗程', blurb: '即使没有特别症状，也常用作身体调理的组合。', mood: '水分·基础状态', base: '0.9%生理盐水基础', time: '约30分钟' }
      },
      product: {
        '마이어스 칵테일': '迈尔斯鸡尾酒', '비타민 B·C': '维生素B·C', '마그네슘': '镁',
        '고용량 비타민 C': '高剂量维生素C', '아미노산': '氨基酸', '글루타치온': '谷胱甘肽', '타우린': '牛磺酸',
        '수분·전해질': '水分·电解质', '글루타치온 [백옥]': '谷胱甘肽［白玉］', '티옥트산 [신데렐라]': '硫辛酸［灰姑娘］',
        '비타민 C': '维生素C', '비타민 B군': '维生素B族', '비타민D': '维生素D', '미네랄5': '矿物质5',
        '지질수액': '脂质输液', '은행엽추출물 외': '银杏叶提取物 等', 'ATP': 'ATP', '싸이모신알파1': '胸腺肽α1',
        '더블 태반': '双胎盘', '미네랄9': '矿物质9', '셀레늄': '硒', '비타민D(IM)': '维生素D(IM)',
        '싸이모신알파1(SC)': '胸腺肽α1(SC)', '더블 태반(SC)': '双胎盘(SC)'
      },
      pkg: {
        '내맘대로 10': { name: '自选 10', desc: '10次内可任选想要的输液' },
        '프리미엄 내맘대로': { name: '高级自选', desc: '从高级成分中任选' },
        '안 아파요 10': { name: '无痛 10', desc: '无需输液，快速 IM·SC 注射轻松完成', legend: 'IM 肌肉注射 · SC 皮下注射' }
      },
      home: {
        preexam: { name: '预诊登记', desc: '就诊前简单整理不适部位、时间与服药情况' },
        iv: { name: '输液咨询', desc: '通过对话寻找适合您状态的定制输液方案' },
        obesity: { name: '体重·体形咨询', desc: '勾选目标、经历与关注事项，在见医生前整理好' }
      },
      preexamQ1: {
        ear: { label: '耳·听力' }, nose: { label: '鼻·鼻炎' }, throat: { label: '咽喉' }, cough: { label: '咳嗽·感冒' },
        dizzy: { label: '头晕·头痛' }, feverish: { label: '发热·酸痛' }, fatigue: { label: '疲劳·状态' }, other: { label: '其他' }
      },
      preexamQ2: { today: { label: '今天' }, d23: { label: '2~3天' }, d47: { label: '4~7天' }, week: { label: '一周以上' } },
      preexamQ3: { fever: { label: '发热' }, pain: { label: '剧烈疼痛' }, injury: { label: '受伤·出血' }, dizzy: { label: '头晕' }, none: { label: '无' } },
      preexamQ4: { meds: { label: '正在服药' }, allergy: { label: '药物过敏' }, pregnant: { label: '可能怀孕或哺乳' }, none: { label: '无特殊情况' } },
      obesityQ1: { loss: { label: '减轻体重' }, appetite: { label: '食欲·饮食习惯管理' }, shape: { label: '体形·线条管理' }, numbers: { label: '改善体检指标' }, maintain: { label: '维持·防反弹管理' } },
      obesityQ2: { first: { label: '第一次咨询' }, diet: { label: '只做过饮食·运动' }, clinic: { label: '有医院咨询·诊疗经历' }, ongoing: { label: '正在做其他管理' } },
      obesityQ3: { chronic: { label: '高血压·糖尿病等基础病' }, thyroid: { label: '甲状腺·心血管疾病' }, meds: { label: '正在服药' }, pregnant: { label: '可能怀孕或哺乳' }, none: { label: '无特殊情况' } },
      obesityQ4: { doctor: { label: '希望就诊时与医生一起咨询' }, lifestyle: { label: '以饮食·生活方式为主指导' }, program: { label: '希望介绍管理方案·费用' } }
    },
    en: {
      cond: {
        fatigue: { chip: 'Fatigue·Low energy', label: 'I feel tired and drained even after sleeping', tag: 'Chronic fatigue' },
        cold: { chip: 'Catching a cold', label: 'I feel chilly and like I’m catching a cold', tag: 'Immunity·Recovery' },
        hangover: { chip: 'Hangover·Headache', label: 'I drank too much yesterday, and my stomach is queasy and my head aches', tag: 'Hangover·Liver care' },
        skin: { chip: 'Dull skin', label: 'My skin tone looks dull and feels rough', tag: 'Brightening·Antioxidant' },
        muscle: { chip: 'Muscle soreness', label: 'After exercise or overtime, my muscles ache and I feel low on energy', tag: 'Energy·Vitality' },
        wellness: { chip: 'No particular symptoms', label: 'No particular symptoms, but I’d like some condition care', tag: 'Basic wellness' }
      },
      pattern: {
        sleep: { label: 'Lack of sleep' }, overwork: { label: 'Frequent overtime·Stress' }, season: { label: 'Seasonal drop in energy' },
        drink: { label: 'Frequent drinking·Dining out' }, dry: { label: 'Dry skin·UV' }, none: { label: 'Nothing in particular' }
      },
      flag: {
        diabetes: { label: 'Diabetes · managing blood sugar', short: 'Diabetes' },
        pregnant: { label: 'Pregnant or breastfeeding', short: 'Pregnancy·Breastfeeding' },
        heart: { label: 'Kidney or heart condition', short: 'Kidney·Heart' },
        allergy: { label: 'Drug allergy', short: 'Allergy' },
        none: { label: 'None of the above', short: 'None' }
      },
      duration: {
        today: { label: 'Since this morning', short: 'Today', say: 'Since it started this morning, one session today to support your condition should be enough.' },
        days: { label: '2–3 days', short: '2–3 days', say: 'Several days of this is a sign your body hasn’t had time to recover. It’s good to top up fluids and electrolytes.' },
        week: { label: 'More than a week', short: 'A week or more', say: 'If it has lasted more than a week, a short rest may not be enough. We recommend seeing the doctor today.' },
        month: { label: 'Over a month', short: 'A month or more', say: 'Fatigue lasting over a month is worth checking the cause. Please be sure to tell the doctor today.' },
        unknown: { label: 'Not sure', short: 'Duration unknown', say: 'If you don’t remember how long, we’ll base this on how you feel today.' }
      },
      note: {
        diabetes: { title: 'Diabetes · managing blood sugar', text: 'High-concentration glucose is avoided; the IV is prepared on a normal saline base. The doctor must confirm before preparation.' },
        pregnant: { title: 'Pregnant or breastfeeding', text: 'Restricted ingredients such as thioctic acid (Cinderella) and high-dose vitamins are left out; proceed after the doctor reviews.' },
        heart: { title: 'Kidney or heart condition', text: 'Infusion rate and volume need adjustment. We won’t proceed until the doctor confirms.' },
        allergy: { title: 'Drug allergy', text: 'Ingredients are checked again before preparation. Please be sure to tell the reception and IV room staff.' },
        intensity: { title: 'Symptoms reported as severe', text: 'You mentioned your symptoms feel severe. Please tell the doctor first at reception.' },
        unknown: { title: 'Safety check not answered', text: 'You didn’t answer the health check. The doctor will confirm directly before preparation.' },
        triageUrgent: { title: 'Doctor first — trauma/emergency symptoms', text: 'Injury, impact, bleeding, or sudden severe symptoms need a doctor’s exam (or emergency/trauma care) before any IV.' },
        triageEnt: { title: 'Doctor first — ENT local symptoms', text: 'Local symptoms of the ear, nose, or throat need the doctor’s exam to find the cause first. An IV alone cannot address them.' },
        mixAtpMineral: { title: 'Mixing warning — ATP + minerals', text: 'ATP and mineral ingredients (magnesium, Minerals 5, Minerals 9, etc.) must not be mixed. Do not combine them in one IV — they are given separately on a separate line.', short: 'Mixing warning: no ATP + mineral combination → give on a separate line' },
        mixGlutathioneThioctic: { title: 'Mixing warning — Glutathione + thioctic acid', text: 'Glutathione (White Jade) and thioctic acid (Cinderella) must not be mixed. Do not combine them in one IV — they are given separately on a separate line.', short: 'Mixing warning: no glutathione + thioctic acid combination → give on a separate line' }
      },
      triage: {
        urgent: { tag: 'Doctor first · Trauma/Emergency', title: 'See the doctor before any IV',
          text: 'For injury, impact, bleeding, or sudden severe symptoms, a doctor’s exam (or emergency/trauma care) comes before an IV. The program below is only a reference for a supportive consultation after the exam.' },
        ent: { tag: 'Doctor first · ENT symptoms', title: 'Please have the doctor check the cause first',
          text: 'Local symptoms of the ear, nose, or throat cannot be addressed by an IV alone. Please have the doctor check the cause first; after the exam, a supportive IV consultation can follow if needed. The program below is for reference after the exam.' },
        area_trauma: { tag: 'Trauma·Impact' }, area_bleeding: { tag: 'Bleeding' }, area_emergency: { tag: 'Sudden severe symptom' },
        area_ear: { tag: 'Ear symptoms' }, area_nose: { tag: 'Nose symptoms' }, area_throat: { tag: 'Throat symptoms' }, area_dizzy: { tag: 'Dizziness·Vertigo' },
        word_ear: 'ear', word_nose: 'nose', word_throat: 'throat', word_dizzy: 'dizziness',
        say_ear: 'Ringing, fullness, or pain in the ear', say_nose: 'A blocked nose, runny nose, or nosebleed',
        say_throat: 'A swollen or sore throat or trouble swallowing', say_dizzy: 'Dizziness or vertigo'
      },
      topSay: {
        fatigue: 'On days when your energy is drained, a mix of fluids and vitamins is the combination most often chosen here to refill your energy.',
        cold: 'When you feel chilly, a combination that looks after immunity and recovery first fits well.',
        hangover: 'The day after drinking, it helps to replenish fluids and electrolytes first with a blend that eases the liver’s load.',
        skin: 'A combination that looks at skin tone and antioxidant support together fits well.',
        muscle: 'For sore muscles, a combination with magnesium and B vitamins fits well.',
        wellness: 'Even without particular symptoms, many people choose this for light condition care.'
      },
      flagSay: {
        diabetes: 'With diabetes, glucose solution should be left out. The doctor will double-check before preparation.',
        pregnant: 'If pregnant or breastfeeding, thioctic acid (Cinderella) is left out. The doctor will review this before proceeding.',
        heart: 'With a kidney or heart condition, infusion rate and volume need adjusting. We won’t start until the doctor confirms.',
        allergy: 'With a drug allergy, ingredients are checked again before preparation. Please also tell the reception staff.',
        none: 'Confirmed none of the above. We’ll organize a safe basic combination.'
      },
      patternSay: {
        sleep: 'When sleep is short, recovery slows, so a combination with a bit more fluids and B vitamins fits well.',
        overwork: 'During busy work periods, energy use is high, so many choose a combination that includes magnesium.',
        season: 'When the seasons change, stamina drops first. A combination that also supports immunity suits well.',
        drink: 'With frequent drinking, we should look at fluids, electrolytes, and the liver’s load together.',
        dry: 'With dryness or lots of sun exposure, it’s good to include antioxidant support.'
      },
      course: {
        1: { name: 'Vitality & Fatigue Recovery Course', blurb: 'The basic combination most often chosen here when fatigue has built up.', mood: 'Fatigue·Energy boost', base: '0.9% normal saline base', time: 'About 40 min' },
        2: { name: 'Immunity & Cold Recovery Course', blurb: 'A recovery combination often chosen when you feel chilly.', mood: 'Immunity·Recovery', base: '0.9% normal saline base', time: 'About 35 min' },
        3: { name: 'Hangover & Liver Care Course', blurb: 'A combination to replenish fluids and electrolytes the day after drinking.', mood: 'Hangover·Liver care', base: '0.9% normal saline base', time: 'About 40 min' },
        4: { name: 'Glow & Antioxidant Care Course', blurb: 'A combination that looks at skin tone and antioxidant support together.', mood: 'Skin tone·Antioxidant', base: '0.9% normal saline (thioctic acid diluted separately)', time: 'About 45 min' },
        5: { name: 'Daily Wellness Basic Course', blurb: 'A light combination for condition care even when you have no particular symptoms.', mood: 'Hydration·Basic condition', base: '0.9% normal saline base', time: 'About 30 min' }
      },
      product: {
        '마이어스 칵테일': 'Myers Cocktail', '비타민 B·C': 'Vitamin B·C', '마그네슘': 'Magnesium',
        '고용량 비타민 C': 'High-dose Vitamin C', '아미노산': 'Amino acids', '글루타치온': 'Glutathione', '타우린': 'Taurine',
        '수분·전해질': 'Fluids·Electrolytes', '글루타치온 [백옥]': 'Glutathione [White Jade]', '티옥트산 [신데렐라]': 'Thioctic acid [Cinderella]',
        '비타민 C': 'Vitamin C', '비타민 B군': 'Vitamin B complex', '비타민D': 'Vitamin D', '미네랄5': 'Minerals 5',
        '지질수액': 'Lipid solution', '은행엽추출물 외': 'Ginkgo leaf extract etc.', 'ATP': 'ATP', '싸이모신알파1': 'Thymosin alpha-1',
        '더블 태반': 'Double placenta', '미네랄9': 'Minerals 9', '셀레늄': 'Selenium', '비타민D(IM)': 'Vitamin D (IM)',
        '싸이모신알파1(SC)': 'Thymosin alpha-1 (SC)', '더블 태반(SC)': 'Double placenta (SC)'
      },
      pkg: {
        '내맘대로 10': { name: 'Choose Your Own 10', desc: 'Pick the IV you want across 10 sessions' },
        '프리미엄 내맘대로': { name: 'Premium Choose Your Own', desc: 'Choose from premium ingredients' },
        '안 아파요 10': { name: 'No-Pain 10', desc: 'No IV — quick IM·SC injections, light and easy', legend: 'IM intramuscular · SC subcutaneous' }
      },
      home: {
        preexam: { name: 'Pre-Exam Intake', desc: 'Organize your symptoms, timing and medications before the exam' },
        iv: { name: 'IV Consultation', desc: 'Find a tailored IV program for your condition through a chat' },
        obesity: { name: 'Weight & Body Inquiry', desc: 'Check your goals, history and interests before seeing the doctor' }
      },
      preexamQ1: {
        ear: { label: 'Ear · hearing' }, nose: { label: 'Nose · rhinitis' }, throat: { label: 'Throat' }, cough: { label: 'Cough · cold' },
        dizzy: { label: 'Dizziness · headache' }, feverish: { label: 'Fever · aches' }, fatigue: { label: 'Fatigue · condition' }, other: { label: 'Other' }
      },
      preexamQ2: { today: { label: 'Today' }, d23: { label: '2–3 days' }, d47: { label: '4–7 days' }, week: { label: 'A week or more' } },
      preexamQ3: { fever: { label: 'Fever' }, pain: { label: 'Severe pain' }, injury: { label: 'Injury · bleeding' }, dizzy: { label: 'Dizziness' }, none: { label: 'None' } },
      preexamQ4: { meds: { label: 'Taking medication' }, allergy: { label: 'Drug allergy' }, pregnant: { label: 'Pregnant or breastfeeding' }, none: { label: 'No special notes' } },
      obesityQ1: { loss: { label: 'Weight loss' }, appetite: { label: 'Appetite · eating habits' }, shape: { label: 'Body shape · line' }, numbers: { label: 'Health check numbers' }, maintain: { label: 'Maintenance · yo-yo care' } },
      obesityQ2: { first: { label: 'First time asking' }, diet: { label: 'Only tried diet or exercise' }, clinic: { label: 'Had clinic consultation or care' }, ongoing: { label: 'Under other management now' } },
      obesityQ3: { chronic: { label: 'Hypertension · diabetes etc.' }, thyroid: { label: 'Thyroid · cardiovascular disease' }, meds: { label: 'Taking medication' }, pregnant: { label: 'Pregnant or breastfeeding' }, none: { label: 'No special notes' } },
      obesityQ4: { doctor: { label: 'Consult with the doctor during the exam' }, lifestyle: { label: 'Guidance on diet and lifestyle' }, program: { label: 'Program and cost information' } }
    }
  };

  function norm(l) {
    var s = String(l || '').toLowerCase();
    if (s === 'en' || s === 'eng' || s === 'english' || s.indexOf('en-') === 0 || s.indexOf('en_') === 0) return 'en';
    if (s === 'ja' || s === 'jp' || s.indexOf('ja-') === 0) return 'ja';
    if (s === 'zh' || s === 'cn' || s.indexOf('zh-') === 0) return 'zh';
    return 'ko';
  }
  function htmlLang(l) { l = norm(l); return l === 'zh' ? 'zh-CN' : l; }

  function t(lang, key, vars) {
    lang = norm(lang);
    var v = UI[lang] && UI[lang][key];
    if (v === undefined) v = UI.ko[key];
    if (v === undefined) return key;
    if (vars) {
      v = v.replace(/\{(\w+)\}/g, function (m, k) { return vars[k] !== undefined ? String(vars[k]) : m; });
    }
    return v;
  }
  function pick(lang, group, id) {
    lang = norm(lang);
    var g = D[lang] && D[lang][group];
    if (g && g[id] !== undefined) return g[id];
    var k = D.ko[group];
    return k ? k[id] : undefined;
  }
  function product(lang, name) {
    lang = norm(lang);
    if (lang === 'ko') return name;
    var g = D[lang] && D[lang].product;
    if (g && g[name] !== undefined) return g[name];
    return name;
  }
  /* 기본 코스(이름·설명이 한국어 기본값과 같을 때)는 번역, 관리자가 수정한 코스는 입력값 그대로 */
  function course(lang, c) {
    lang = norm(lang);
    if (lang === 'ko') return c;
    var tr = D[lang].course[c.id], ko = D.ko.course[c.id];
    if (tr && ko && ko.name === c.name && ko.blurb === c.blurb) return tr;
    return { name: c.name, blurb: c.blurb, mood: c.mood, base: translateBase(lang, c.base), time: translateTime(lang, c.time) };
  }
  function pkg(lang, p) {
    lang = norm(lang);
    if (lang === 'ko') return { name: p.name, desc: p.desc, legend: p.legend || '' };
    var tr = D[lang].pkg[p.name];
    if (tr) return { name: tr.name, desc: tr.desc, legend: tr.legend !== undefined ? tr.legend : (p.legend || '') };
    return { name: p.name, desc: p.desc, legend: p.legend || '' };
  }
  function translateLabel(lang, s) {
    lang = norm(lang);
    if (lang === 'ko' || s == null) return s;
    var str = String(s);
    var m = /^선택\s*(\d+)\s*회$/.exec(str);
    if (m) {
      if (lang === 'en') return m[1] + ' sessions of your choice';
      return lang === 'ja' ? ('選択 ' + m[1] + '回') : ('自选 ' + m[1] + '次');
    }
    m = /^(\d+)\s*회$/.exec(str);
    if (m) {
      if (lang === 'en') return m[1] + (m[1] === '1' ? ' session' : ' sessions');
      return lang === 'ja' ? (m[1] + '回') : (m[1] + '次');
    }
    return str;
  }
  function translatePrice(lang, s) {
    lang = norm(lang);
    if (lang === 'ko' || s == null) return s;
    var str = String(s);
    if (str === '별도 문의') return lang === 'ja' ? '別途お問い合わせ' : (lang === 'en' ? 'Ask at reception' : '另行咨询');
    var m = /^([\d,]+)\s*만원$/.exec(str);
    if (m) {
      if (lang === 'en') {
        var won = Number(m[1].replace(/,/g, '')) * 10000;
        return 'KRW ' + String(won).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
      }
      return lang === 'ja' ? (m[1] + '万円') : (m[1] + '万韩元');
    }
    return str;
  }
  function translateTime(lang, s) {
    lang = norm(lang);
    if (lang === 'ko' || s == null) return s;
    var m = /^약\s*(\d+)\s*분$/.exec(String(s));
    if (m) {
      if (lang === 'en') return 'About ' + m[1] + ' min';
      return lang === 'ja' ? ('約' + m[1] + '分') : ('约' + m[1] + '分钟');
    }
    return String(s);
  }
  function translateBase(lang, s) {
    lang = norm(lang);
    if (lang === 'ko' || s == null) return s;
    var str = String(s);
    if (lang === 'en') {
      var enMap = {
        '생리식염수 0.9% 기반': '0.9% normal saline base',
        '생리식염수 0.9% (티옥트산 단독 희석)': '0.9% normal saline (thioctic acid diluted separately)',
        '생리식염수 0.9% 기반 · 포도당 수액 제외': '0.9% normal saline base · no glucose solution'
      };
      if (enMap[str]) return enMap[str];
      return str.replace(/생리식염수 0\.9%/g, '0.9% normal saline')
        .replace(/기반/g, 'base')
        .replace(/포도당 수액 제외/g, 'no glucose solution');
    }
    var map = {
      '생리식염수 0.9% 기반': lang === 'ja' ? '生理食塩液 0.9% ベース' : '0.9%生理盐水基础',
      '생리식염수 0.9% (티옥트산 단독 희석)': lang === 'ja' ? '生理食塩液 0.9%（チオクト酸は単独希釈）' : '0.9%生理盐水（硫辛酸单独稀释）',
      '생리식염수 0.9% 기반 · 포도당 수액 제외': lang === 'ja' ? '生理食塩液 0.9% ベース・ブドウ糖輸液を除外' : '0.9%生理盐水基础·不含葡萄糖输液'
    };
    if (map[str]) return map[str];
    return str.replace(/생리식염수 0\.9%/g, lang === 'ja' ? '生理食塩液 0.9%' : '0.9%生理盐水')
      .replace(/기반/g, lang === 'ja' ? 'ベース' : '基础');
  }

  root.IVI18N = {
    norm: norm, htmlLang: htmlLang, t: t, pick: pick, product: product, course: course, pkg: pkg,
    label: translateLabel, price: translatePrice, time: translateTime, base: translateBase,
    DATA: D, UI: UI
  };
})(typeof window !== 'undefined' ? window : globalThis);
