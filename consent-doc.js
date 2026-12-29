/* 비급여 수액 시술 동의서 — 문서 텍스트(KO/EN/JA/ZH) · 인쇄(A4/80mm) · PNG 렌더 (index.html · admin.html 공용)
 * 환자 성명·서명은 이 파일의 어느 함수에서도 외부로 전송하지 않는다.
 * window.IVCONSENT = { text(lang), build(v), html(v), print(v), pngBlob(v), download(blob, name), fileBase(dateStr, lang) }
 */
(function (root) {
  'use strict';

  var TEXT = {
    ko: {
      title: '비급여 수액 시술 동의서',
      sub: '비급여(자비) 수액 시술에 대한 안내 및 동의',
      date: '날짜', patient: '환자 성명', signature: '서명',
      course: '선택 코스', components: '포함 성분', pkg: '패키지', amount: '금액', none: '—',
      sec1: '1. 시술 안내 (비급여)',
      sec1body: '본 시술은 비급여(자비 부담) 시술로, 의료진의 진찰 후 시행 여부가 결정됩니다. 같은 시술이라도 개인의 건강 상태와 체질에 따라 반응과 회복 속도에 개인차가 있을 수 있습니다.',
      sec2: '2. 주요 주의사항 및 부작용',
      sec2a: '주사 부위에 멍, 부기, 통증이 생길 수 있습니다.',
      sec2b: '드물게 어지럼증, 메스꺼움, 두드러기, 발진, 호흡 불편 등 알레르기 반응이 나타날 수 있습니다.',
      sec2c: '이런 증상이 나타나면 즉시 의료진에게 말씀해 주세요.',
      sec2d: '시술 후에는 충분한 수분을 섭취하고, 당일 음주와 격한 운동은 피해 주세요.',
      sec3: '3. 배합금기 및 분리 투여 안내',
      sec3a: '신데렐라(치옥트산)와 비타민C는 한 수액에 섞지 않고 분리하여 단독으로 투여합니다.',
      sec3c: 'ATP 성분과 미네랄 계열(마그네슘·미네랄5·미네랄9 등)은 한 수액에 섞지 않고 별도 라인으로 분리하여 투여합니다.',
      sec3d: '글루타치온(백옥)과 치옥트산(티옥트산·신데렐라)은 한 수액에 섞지 않고 별도 라인으로 분리하여 투여합니다.',
      sec3b: '조제 전 원장님이 환자의 건강 상태와 금기 여부를 확인합니다.',
      sec4: '4. 동의',
      agree1: '위 시술 안내와 주의사항을 안내받았으며 이해했습니다.',
      agree2: '본 비급여 수액 시술을 받는 것에 동의합니다.',
      agreed: '동의함',
      signLabel: '환자 성명 (서명)',
      signDate: '작성일',
      keepNote: '※ 작성된 동의서는 원내 보관을 위해 인쇄하거나 원내 기기(또는 병원 전용 드라이브)에 저장해 주세요.',
      privacy: '입력한 성명과 서명은 외부로 전송되지 않으며, 「다음 환자」를 누르면 입력 화면에서 바로 지워집니다.',
      footer: '본 동의서는 원내 보관용입니다.'
    },
    ja: {
      title: '自費輸液施術 同意書',
      sub: '自費輸液施術に関するご案内と同意',
      date: '日付', patient: '患者氏名', signature: '署名',
      course: '選択コース', components: '含まれる成分', pkg: 'パッケージ', amount: '金額', none: '—',
      sec1: '1. 施術のご案内（自費）',
      sec1body: '本施術は自費負担の施術であり、医師の診察後に実施の可否を決定します。同じ施術でも、健康状態や体質によって反応や回復の早さに個人差があります。',
      sec2: '2. 主な注意事項・副作用',
      sec2a: '注射部位に内出血、腫れ、痛みが出ることがあります。',
      sec2b: 'まれにめまい、吐き気、じんましん、発疹、息苦しさなどのアレルギー反応が現れることがあります。',
      sec2c: 'このような症状が現れた場合は、すぐに医療スタッフにお伝えください。',
      sec2d: '施術後は十分に水分をとり、当日の飲酒や激しい運動はお控えください。',
      sec3: '3. 配合禁忌・分離投与のご案内',
      sec3a: 'シンデレラ（チオクト酸）とビタミンCは同じ輸液に混ぜず、分けて単独で投与します。',
      sec3c: 'ATP成分とミネラル系（マグネシウム・ミネラル5・ミネラル9など）は同じ輸液に混ぜず、別ラインに分けて投与します。',
      sec3d: 'グルタチオン（白玉）とチオクト酸（シンデレラ）は同じ輸液に混ぜず、別ラインに分けて投与します。',
      sec3b: '調合前に医師が患者さんの健康状態と禁忌の有無を確認します。',
      sec4: '4. 同意',
      agree1: '上記の施術説明と注意事項の説明を受け、理解しました。',
      agree2: '本日の自費輸液施術を受けることに同意します。',
      agreed: '同意する',
      signLabel: '患者氏名（署名）',
      signDate: '作成日',
      keepNote: '※ 作成した同意書は院内保管のため、印刷するか院内端末（または院内専用ドライブ）に保存してください。',
      privacy: '入力した氏名と署名は外部へ送信されず、「次の患者」を押すと入力画面からすぐに消去されます。',
      footer: '本同意書は院内保管用です。'
    },
    zh: {
      title: '自费输液治疗同意书',
      sub: '关于自费输液治疗的说明与同意',
      date: '日期', patient: '患者姓名', signature: '签名',
      course: '选择方案', components: '包含成分', pkg: '套餐', amount: '金额', none: '—',
      sec1: '1. 治疗说明（自费）',
      sec1body: '本项目为自费治疗，是否实施由医生诊查后决定。即使项目相同，因健康状况和体质不同，反应与恢复速度也会有个体差异。',
      sec2: '2. 主要注意事项及不良反应',
      sec2a: '注射部位可能出现淤青、肿胀或疼痛。',
      sec2b: '少数情况下可能出现头晕、恶心、荨麻疹、皮疹、呼吸不畅等过敏反应。',
      sec2c: '如出现上述症状，请立即告知医护人员。',
      sec2d: '治疗后请充分补水，当天避免饮酒和剧烈运动。',
      sec3: '3. 配伍禁忌及分开输注说明',
      sec3a: '辛德瑞拉（硫辛酸）与维生素C不混合在同一袋输液中，分开单独输注。',
      sec3c: 'ATP成分与矿物质类（镁、矿物质5、矿物质9等）不混合在同一袋输液中，分另一条管路单独输注。',
      sec3d: '谷胱甘肽（白玉）与硫辛酸（灰姑娘）不混合在同一袋输液中，分另一条管路单独输注。',
      sec3b: '调配前由医生确认患者的健康状况及禁忌情况。',
      sec4: '4. 同意',
      agree1: '我已接受上述治疗说明及注意事项的告知，并已理解。',
      agree2: '我同意接受本次自费输液治疗。',
      agreed: '同意',
      signLabel: '患者姓名（签名）',
      signDate: '填写日期',
      keepNote: '※ 填写的同意书请在院内打印或保存至院内设备（或医院专用云端硬盘）以便院内保管。',
      privacy: '输入的姓名与签名不会对外发送，点击「下一位患者」后会立即从输入界面清除。',
      footer: '本同意书仅供院内保管使用。'
    },
    en: {
      title: 'Self-Pay IV Therapy Consent Form',
      sub: 'Information and consent for self-pay IV therapy',
      date: 'Date', patient: 'Patient name', signature: 'Signature',
      course: 'Selected course', components: 'Included ingredients', pkg: 'Package', amount: 'Amount', none: '—',
      sec1: '1. About the treatment (self-pay)',
      sec1body: 'This treatment is self-pay (not covered). Whether it is performed is decided after the doctor’s examination. Even for the same treatment, responses and recovery time may vary by individual health status and constitution.',
      sec2: '2. Main precautions and side effects',
      sec2a: 'Bruising, swelling, or pain may occur at the injection site.',
      sec2b: 'Rarely, allergic reactions such as dizziness, nausea, hives, rash, or trouble breathing may occur.',
      sec2c: 'If any of these symptoms appear, please tell the medical staff immediately.',
      sec2d: 'After the treatment, drink plenty of fluids and avoid alcohol and strenuous exercise on the same day.',
      sec3: '3. Mixing caution and separate administration',
      sec3a: 'Cinderella (thioctic acid) and vitamin C are not mixed in the same IV; they are administered separately on their own.',
      sec3c: 'ATP and mineral ingredients (magnesium, Minerals 5, Minerals 9, etc.) are not mixed in the same IV; they are administered separately on a separate line.',
      sec3d: 'Glutathione (White Jade) and thioctic acid (Cinderella) are not mixed in the same IV; they are administered separately on a separate line.',
      sec3b: 'Before preparation, the doctor checks the patient’s health status and contraindications.',
      sec4: '4. Consent',
      agree1: 'I have been informed of and understand the treatment information and precautions above.',
      agree2: 'I consent to receiving this self-pay IV therapy.',
      agreed: 'Agreed',
      signLabel: 'Patient name (signature)',
      signDate: 'Date of signing',
      keepNote: '※ For clinic records, please print or save the completed consent form to a clinic device (or a hospital-only drive).',
      privacy: 'The name and signature you enter are not sent externally and are cleared from the form when “Next patient” is pressed.',
      footer: 'This consent form is for clinic records.'
    }
  };
  var FILE_SUFFIX = { ko: '동의서', en: 'Consent', ja: '同意書', zh: '同意书' };

  function langNorm(l) {
    var s = String(l || '').toLowerCase();
    if (s === 'en' || s === 'eng' || s === 'english' || s.indexOf('en-') === 0) return 'en';
    if (s.indexOf('ja') === 0 || s === 'jp') return 'ja';
    if (s.indexOf('zh') === 0 || s === 'cn') return 'zh';
    return 'ko';
  }
  function text(lang) { return TEXT[langNorm(lang)]; }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function todayStr(d) {
    d = d || new Date();
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  }
  function fileBase(dateStr, lang) { return (dateStr || todayStr()) + '_' + (FILE_SUFFIX[langNorm(lang)] || '동의서'); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }

  /* 입력값을 문서 모델로 정리 */
  function build(v) {
    v = v || {};
    var lang = langNorm(v.lang);
    return {
      lang: lang, text: TEXT[lang],
      clinicName: String(v.clinicName || '').trim(),
      dateStr: String(v.dateStr || todayStr()).trim(),
      patientName: String(v.patientName || '').trim(),
      courseName: String(v.courseName || '').trim(),
      components: Array.isArray(v.components) ? v.components.slice() : [],
      packageName: String(v.packageName || '').trim(),
      amount: String(v.amount || '').trim(),
      signatureDataUrl: v.signatureDataUrl || '',
      consented: !!v.consented,
      agree1: v.agree1 === undefined ? true : !!v.agree1,
      agree2: v.agree2 === undefined ? true : !!v.agree2
    };
  }

  /* ---------------- 인쇄/미리보기용 HTML ---------------- */
  var CSS = [
    '.csdoc{background:#fff;color:#111;max-width:176mm;margin:0 auto;padding:6mm 4mm 4mm;font-family:\'Pretendard\',\'Apple SD Gothic Neo\',\'Malgun Gothic\',\'Noto Sans KR\',\'Noto Sans CJK KR\',\'Noto Sans CJK JP\',\'Noto Sans CJK SC\',sans-serif;line-height:1.55;font-size:10.6pt;word-break:keep-all}',
    '.csdoc__clinic{text-align:center;font-size:11pt;font-weight:800;color:#333}',
    '.csdoc__title{margin:2mm 0 0;text-align:center;font-size:19pt;font-weight:800;letter-spacing:.02em}',
    '.csdoc__sub{margin:1.4mm 0 3mm;text-align:center;font-size:9.6pt;color:#555}',
    '.csdoc__rule{border:0;border-top:1.6pt solid #111;margin:0 0 3mm}',
    '.csdoc__meta{width:100%;border-collapse:collapse;margin:0 0 3mm;font-size:10pt}',
    '.csdoc__meta th{width:24mm;text-align:left;vertical-align:top;padding:1.4mm 2mm 1.4mm 0;font-weight:800;white-space:nowrap}',
    '.csdoc__meta td{padding:1.4mm 2mm 1.4mm 0;vertical-align:top;border-bottom:.6pt solid #bbb}',
    '.csdoc__sec{margin:2.6mm 0 0}',
    '.csdoc__h{margin:0 0 1.2mm;font-size:11.4pt;font-weight:800}',
    '.csdoc__p{margin:0 0 1.2mm}',
    '.csdoc__ul{margin:0 0 0;padding:0 0 0 5mm;list-style:none}',
    '.csdoc__ul li{position:relative;margin:0 0 .8mm}',
    '.csdoc__ul li::before{content:"•";position:absolute;left:-3.6mm}',
    '.csdoc__check{display:flex;gap:2mm;align-items:flex-start;margin:0 0 1.4mm;font-weight:700}',
    '.csdoc__box{flex:none;display:inline-grid;place-items:center;width:4.4mm;height:4.4mm;border:1.2pt solid #111;margin-top:1mm;font-size:9pt;line-height:1;font-weight:900}',
    '.csdoc__sign{display:flex;justify-content:space-between;align-items:flex-end;gap:6mm;margin:3mm 0 0}',
    '.csdoc__signl{font-size:9.6pt;font-weight:800;margin:0 0 1mm}',
    '.csdoc__sigbox{width:64mm;height:24mm;border:1pt solid #111;display:flex;align-items:center;justify-content:center;overflow:hidden;background:#fff}',
    '.csdoc__sigbox img{max-width:100%;max-height:100%;display:block}',
    '.csdoc__sigempty{font-size:9pt;color:#888}',
    '.csdoc__date{font-size:10pt;text-align:right;white-space:nowrap}',
    '.csdoc__keep{margin:4mm 0 0;font-size:8.8pt;color:#444}',
    '.csdoc__privacy{margin:.8mm 0 0;font-size:8.8pt;color:#444}',
    '.csdoc__foot{margin:2.4mm 0 0;padding-top:1.4mm;border-top:.6pt solid #999;text-align:center;font-size:8.6pt;color:#666}',
    '@media print{.csdoc{max-width:none;padding:0;font-size:10.4pt}}'
  ].join('\n');

  function injectStyle() {
    if (typeof document === 'undefined') return;
    if (document.getElementById('ivConsentCss')) return;
    var st = document.createElement('style');
    st.id = 'ivConsentCss';
    st.textContent = CSS;
    document.head.appendChild(st);
  }

  function html(v) {
    var d = build(v), t = d.text;
    var comps = d.components.length ? d.components.join(' · ') : t.none;
    var sig = d.signatureDataUrl
      ? '<img alt="signature" src="' + esc(d.signatureDataUrl) + '">'
      : '<span class="csdoc__sigempty">' + esc(t.signature) + '</span>';
    function check(on, label) {
      return '<div class="csdoc__check"><span class="csdoc__box">' + (on ? '✓' : '') + '</span><span>' + esc(label) + '</span></div>';
    }
    return '' +
      '<div class="csdoc" lang="' + (d.lang === 'zh' ? 'zh-CN' : d.lang) + '">' +
        '<div class="csdoc__clinic">' + esc(d.clinicName) + '</div>' +
        '<h1 class="csdoc__title">' + esc(t.title) + '</h1>' +
        '<p class="csdoc__sub">' + esc(t.sub) + '</p>' +
        '<hr class="csdoc__rule">' +
        '<table class="csdoc__meta"><tbody>' +
          '<tr><th>' + esc(t.patient) + '</th><td>' + esc(d.patientName || t.none) + '</td>' +
              '<th style="width:16mm;padding-left:4mm">' + esc(t.date) + '</th><td style="width:30mm;white-space:nowrap">' + esc(d.dateStr) + '</td></tr>' +
          '<tr><th>' + esc(t.course) + '</th><td colspan="3">' + esc(d.courseName || t.none) + '</td></tr>' +
          '<tr><th>' + esc(t.components) + '</th><td colspan="3">' + esc(comps) + '</td></tr>' +
          (d.packageName ? '<tr><th>' + esc(t.pkg) + '</th><td colspan="3">' + esc(d.packageName) + '</td></tr>' : '') +
          (d.amount ? '<tr><th>' + esc(t.amount) + '</th><td colspan="3">' + esc(d.amount) + '</td></tr>' : '') +
        '</tbody></table>' +
        '<section class="csdoc__sec"><h2 class="csdoc__h">' + esc(t.sec1) + '</h2><p class="csdoc__p">' + esc(t.sec1body) + '</p></section>' +
        '<section class="csdoc__sec"><h2 class="csdoc__h">' + esc(t.sec2) + '</h2><ul class="csdoc__ul">' +
          '<li>' + esc(t.sec2a) + '</li><li>' + esc(t.sec2b) + '</li><li>' + esc(t.sec2c) + '</li><li>' + esc(t.sec2d) + '</li></ul></section>' +
        '<section class="csdoc__sec"><h2 class="csdoc__h">' + esc(t.sec3) + '</h2><ul class="csdoc__ul">' +
          '<li>' + esc(t.sec3a) + '</li><li>' + esc(t.sec3c) + '</li><li>' + esc(t.sec3d) + '</li><li>' + esc(t.sec3b) + '</li></ul></section>' +
        '<section class="csdoc__sec"><h2 class="csdoc__h">' + esc(t.sec4) + '</h2>' +
          check(d.consented && d.agree1, t.agree1) + check(d.consented && d.agree2, t.agree2) +
          '<div class="csdoc__sign">' +
            '<div><p class="csdoc__signl">' + esc(t.signLabel) + '</p><div class="csdoc__sigbox">' + sig + '</div></div>' +
            '<div class="csdoc__date">' + esc(t.signDate) + ' ' + esc(d.dateStr) + '</div>' +
          '</div>' +
        '</section>' +
        '<p class="csdoc__keep">' + esc(t.keepNote) + '</p>' +
        '<p class="csdoc__privacy">' + esc(t.privacy) + '</p>' +
        '<p class="csdoc__foot">' + esc(t.footer) + '</p>' +
      '</div>';
  }

  /* ---------------- 인쇄 ---------------- */
  var PRINT_CSS = [
    '@media print{',
    '  @page{size:A4;margin:11mm}',
    '  body.iv-printing > *{display:none !important}',
    '  body.iv-printing > #ivConsentPrint{display:block !important;position:static !important;background:#fff !important;color:#000 !important;margin:0 !important;padding:0 !important;max-width:none !important;width:auto !important;height:auto !important;overflow:visible !important}',
    '  body.iv-printing > #ivConsentPrint .csdoc{background:#fff !important;color:#000 !important}',
    '  body.iv-printing > #ivConsentPrint .csdoc *{color:#000 !important;-webkit-text-fill-color:#000 !important;background:transparent !important;box-shadow:none !important;border-color:#000 !important;filter:none !important;text-shadow:none !important;forced-color-adjust:none}',
    '  body.iv-printing > #ivConsentPrint .csdoc__sigbox img{filter:grayscale(1) contrast(1.4) !important}',
    '}'
  ].join('\n');

  function ensurePrintHost() {
    var host = document.getElementById('ivConsentPrint');
    if (!host) {
      host = document.createElement('div');
      host.id = 'ivConsentPrint';
      host.setAttribute('aria-hidden', 'true');
      document.body.appendChild(host);
    }
    return host;
  }

  function printDoc(v) {
    if (typeof document === 'undefined') return;
    injectStyle();
    var st = document.getElementById('ivConsentPrintCss');
    if (!st) {
      st = document.createElement('style');
      st.id = 'ivConsentPrintCss';
      st.textContent = PRINT_CSS;
      document.head.appendChild(st);
    }
    var host = ensurePrintHost();
    host.innerHTML = html(v);
    document.body.classList.add('iv-printing');
    var cleanup = function () {
      document.body.classList.remove('iv-printing');
      window.removeEventListener('afterprint', cleanup);
    };
    window.addEventListener('afterprint', cleanup);
    try {
      window.print();
    } catch (e) {}
    setTimeout(cleanup, 1200);
  }

  /* ---------------- PNG 렌더 (A4 세로) ---------------- */
  var MEMO_FONT = "'Pretendard','Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR','Noto Sans CJK KR','Noto Sans CJK JP','Noto Sans CJK SC',sans-serif";

  function wrapText(ctx, text, maxW) {
    var out = [];
    String(text == null ? '' : text).split(/\n/).forEach(function (para) {
      var cur = '';
      for (var i = 0; i < para.length; i++) {
        var ch = para[i];
        if (cur && ctx.measureText(cur + ch).width > maxW) {
          /* 라틴 문자는 단어 중간에서 끊지 않고 마지막 공백에서 줄바꿈 */
          var sp = cur.lastIndexOf(' ');
          if (sp > 0 && /[A-Za-z0-9]/.test(ch)) {
            var head = cur.slice(0, sp);
            var tail = cur.slice(sp + 1) + ch;
            if (head && tail.length < 40) { out.push(head); cur = tail; continue; }
          }
          out.push(cur);
          cur = ch === ' ' ? '' : ch;
        } else cur += ch;
      }
      out.push(cur);
    });
    return out;
  }

  function loadImage(src) {
    return new Promise(function (resolve) {
      if (!src || typeof Image === 'undefined') { resolve(null); return; }
      var img = new Image();
      img.onload = function () { resolve(img); };
      img.onerror = function () { resolve(null); };
      img.src = src;
    });
  }

  function pngCanvas(v, sigImg) {
    var d = build(v), t = d.text;
    var W = 1240, H = 1754, M = 92, CW = W - M * 2;
    var cv = document.createElement('canvas');
    cv.width = W; cv.height = H;
    var ctx = cv.getContext('2d');
    ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H);
    var y = M + 8;

    function font(px, w) { ctx.font = (w || 400) + ' ' + px + 'px ' + MEMO_FONT; }
    function put(str, x, yy, o) {
      o = o || {};
      font(o.px || 22, o.w || 400);
      ctx.fillStyle = o.color || '#111';
      ctx.textAlign = o.align || 'left';
      ctx.textBaseline = 'alphabetic';
      ctx.fillText(str, x, yy);
    }
    function para(str, x, maxW, px, w, lh, color) {
      font(px, w);
      var ls = wrapText(ctx, str, maxW);
      for (var i = 0; i < ls.length; i++) { put(ls[i], x, y, { px: px, w: w, color: color }); y += lh; }
    }
    function rule(width, color) {
      ctx.fillStyle = color || '#111';
      ctx.fillRect(M, y, CW, width);
      y += width;
    }

    put(d.clinicName, W / 2, y, { px: 25, w: 800, align: 'center', color: '#333' });
    y += 46;
    put(t.title, W / 2, y, { px: 46, w: 800, align: 'center' });
    y += 46;
    put(t.sub, W / 2, y, { px: 22, w: 400, align: 'center', color: '#555' });
    y += 26;
    rule(3); y += 30;

    /* 기본 정보 표 */
    var labelW = (d.lang === 'en') ? 236 : 150, valX = M + labelW, valW = CW - labelW - 20;
    function row(label, value) {
      put(label, M, y, { px: 22, w: 800 });
      para(value || t.none, valX, valW, 22, 600, 32);
      ctx.fillStyle = '#bbb'; ctx.fillRect(valX, y - 8, valW, 1.5);
      y += 8;
    }
    row(t.patient, d.patientName);
    row(t.date, d.dateStr);
    row(t.course, d.courseName);
    row(t.components, d.components.join(' · '));
    if (d.packageName) row(t.pkg, d.packageName);
    if (d.amount) row(t.amount, d.amount);
    y += 18;

    function heading(str) { y += 14; put(str, M, y, { px: 26, w: 800 }); y += 34; }
    function bullet(str) {
      put('•', M + 4, y, { px: 22, w: 700 });
      para(str, M + 26, CW - 26, 22, 400, 33);
    }

    heading(t.sec1);
    para(t.sec1body, M, CW, 22, 400, 33);
    heading(t.sec2);
    bullet(t.sec2a); bullet(t.sec2b); bullet(t.sec2c); bullet(t.sec2d);
    heading(t.sec3);
    bullet(t.sec3a); bullet(t.sec3c); bullet(t.sec3d); bullet(t.sec3b);
    heading(t.sec4);

    function checkbox(on, label) {
      var bx = M, by = y - 4;
      ctx.strokeStyle = '#111'; ctx.lineWidth = 2.4; ctx.strokeRect(bx, by, 24, 24);
      if (on) { put('✓', bx + 4, by + 20, { px: 22, w: 900 }); }
      y = by + 22;
      para(label, M + 40, CW - 40, 22, 700, 32);
      y += 8;
    }
    checkbox(d.consented && d.agree1, t.agree1);
    checkbox(d.consented && d.agree2, t.agree2);

    /* 서명란 */
    y += 14;
    var boxW = 470, boxH = 150, boxX = W - M - boxW, boxY = y;
    put(t.signLabel, M, y + 28, { px: 22, w: 800 });
    put(t.signDate + '  ' + d.dateStr, M, y + 74, { px: 21, w: 500, color: '#333' });
    ctx.strokeStyle = '#111'; ctx.lineWidth = 2; ctx.strokeRect(boxX, boxY, boxW, boxH);
    if (sigImg) {
      var sc = Math.min((boxW - 24) / sigImg.width, (boxH - 18) / sigImg.height, 1);
      var dw = sigImg.width * sc, dh = sigImg.height * sc;
      ctx.drawImage(sigImg, boxX + (boxW - dw) / 2, boxY + (boxH - dh) / 2, dw, dh);
    } else {
      put('✍', boxX + boxW / 2 - 20, boxY + boxH / 2 + 14, { px: 40, w: 400, align: 'center', color: '#999' });
    }

    /* 하단 안내 */
    var fy = Math.max(boxY + boxH + 44, H - M - 96);
    y = fy;
    para(t.keepNote, M, CW, 19, 400, 29, '#444');
    para(t.privacy, M, CW, 19, 400, 29, '#444');
    y += 14;
    rule(1.5, '#999');
    y += 30;
    put(t.footer, W / 2, y, { px: 18, w: 400, align: 'center', color: '#666' });

    return cv;
  }

  function pngCanvasAsync(v) {
    var d = build(v);
    return loadImage(d.signatureDataUrl).then(function (img) { return pngCanvas(v, img); });
  }

  function canvasToBlob(cv) {
    return new Promise(function (resolve) {
      try {
        if (cv.toBlob) cv.toBlob(function (b) { resolve(b); }, 'image/png');
        else resolve(null);
      } catch (e) { resolve(null); }
    });
  }

  function pngBlob(v) {
    return pngCanvasAsync(v).then(canvasToBlob);
  }

  function download(blob, name) {
    if (!blob) return false;
    try {
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url; a.download = name; a.rel = 'noopener';
      a.style.display = 'none';
      document.body.appendChild(a);
      a.click();
      setTimeout(function () {
        if (a.parentNode) a.parentNode.removeChild(a);
        try { URL.revokeObjectURL(url); } catch (e) {}
      }, 4000);
      return true;
    } catch (e) { return false; }
  }

  root.IVCONSENT = {
    TEXT: TEXT, text: text, langNorm: langNorm, todayStr: todayStr, fileBase: fileBase,
    build: build, html: html, css: function () { return CSS; }, injectStyle: injectStyle,
    print: printDoc, pngCanvas: pngCanvasAsync, pngBlob: pngBlob, download: download
  };
})(typeof window !== 'undefined' ? window : globalThis);
