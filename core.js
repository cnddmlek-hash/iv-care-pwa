/* 수액 AI 사전 상담 — 공용 코어 (상담 로직 + 기본 시드 데이터, DOM 없음)
 * index.html(환자용)과 admin.html(관리자용)이 함께 씁니다.
 * window.IVCORE 로 노출됩니다. */
(function (root) {
  'use strict';

  /* ---------------- symptom conditions ---------------- */
  var CONDITIONS = [
    { id:'fatigue', emoji:'😴', chip:'피곤·무기력', label:'자도 자도 피곤하고 무기력해요', tag:'만성피로', weights:{1:3},
      kw:[['피곤',2],['피로',2],['무기력',2],['나른',2],['졸리',1],['졸려',1],['지쳐',2],['지침',2],['지친',2],
          ['힘들',1],['힘드',1],['체력',2],['번아웃',2],['의욕',1],['축처',2],['처지',1],['쓰러',1],['기운',1],['기력',2]] },
    { id:'cold', emoji:'🤧', chip:'감기 기운', label:'으슬으슬하고 감기 기운이 있어요', tag:'면역·회복', weights:{2:3},
      kw:[['감기',2],['으슬',2],['오한',2],['콧물',2],['코막',2],['칼칼',2],['목아파',2],['목이아파',2],['몸살',2],
          ['미열',2],['기침',2],['재채기',2],['열이',1],['환절기',1],['코감기',2]] },
    { id:'hangover', emoji:'🍷', chip:'숙취·두통', label:'어제 과음해서 속이 울렁이고 머리가 아파요', tag:'숙취·간해독', weights:{3:3},
      kw:[['술',2],['음주',2],['과음',2],['숙취',2],['해장',2],['울렁',2],['메스꺼',2],['두통',2],['머리아',2],['머리가아',2],
          ['지끈',2],['회식',1],['알코올',2],['폭음',2],['어제마셨',2],['한잔',1],['소주',2],['맥주',2],['술자리',2]] },
    { id:'skin', emoji:'✨', chip:'피부 칙칙', label:'피부 톤이 칙칙하고 푸석해요', tag:'미백·항산화', weights:{4:3},
      kw:[['피부',2],['칙칙',2],['탄력',2],['푸석',2],['건조',1],['잡티',2],['얼굴',1],['광채',2],['미백',2],['안색',2],
          ['주름',1],['모공',1],['칙칙해',2],['톤',1]] },
    { id:'muscle', emoji:'💪', chip:'근육 뻐근', label:'운동·야근 후 근육이 뻐근하고 기력이 떨어졌어요', tag:'에너지·활력', weights:{1:2,5:1},
      kw:[['근육',2],['뻐근',2],['결림',2],['결려',2],['운동',2],['야근',1],['어깨',2],['허리',1],['뭉치',2],['뭉침',2],
          ['뻣뻣',2],['담이',1],['헬스',2],['몸살근육',2],['저리',1]] },
    { id:'wellness', emoji:'🌿', chip:'특별한 증상 없음', label:'특별한 증상은 없지만 컨디션 관리를 받고 싶어요', tag:'기본 웰니스', weights:{5:3},
      kw:[['특별',1],['괜찮',1],['그냥',1],['관리',1],['컨디션',1],['건강',1],['예방',1],['보충',1],['없어요',1],['없습니다',1]] }
  ];

  /* ---------------- lifestyle patterns ---------------- */
  var PATTERNS = [
    { id:'sleep', emoji:'🌙', label:'수면 부족', weights:{1:2}, kw:[['잠을못',2],['못잤',2],['못자',2],['수면',2],['불면',2],['새벽',1],['잠이부족',2],['잠부족',2],['잠을',1]] },
    { id:'overwork', emoji:'💻', label:'잦은 야근·스트레스', weights:{1:2,2:1}, kw:[['야근',2],['스트레스',2],['회사',1],['업무',1],['일이많',2],['과로',2],['바빠',1],['마감',1]] },
    { id:'season', emoji:'🍂', label:'환절기 체력 저하', weights:{2:2}, kw:[['환절기',2],['날씨',1],['추워',1],['쌀쌀',2],['계절',1],['일교차',2]] },
    { id:'drink', emoji:'🍻', label:'잦은 회식·음주', weights:{3:2}, kw:[['회식',2],['음주',1],['술자리',2],['자주마',2],['매일마',2],['술을많',2]] },
    { id:'dry', emoji:'☀️', label:'피부 건조·자외선', weights:{4:2}, kw:[['자외선',2],['햇빛',2],['야외',1],['건조',1],['선크림',1],['피부가건',2]] },
    { id:'none', emoji:'🙂', label:'딱히 없어요', weights:{5:1}, kw:[['딱히',1],['없어요',1],['없습니다',1],['그냥',1]] }
  ];

  /* ---------------- safety flags ---------------- */
  var FLAGS = [
    { id:'diabetes', label:'당뇨·혈당 관리 중', short:'당뇨', kw:['당뇨','혈당','인슐린','혈당관리'] },
    { id:'pregnant', label:'임신 중 또는 수유 중', short:'임신·수유', kw:['임신','수유','임신중','출산','태아'] },
    { id:'heart', label:'신장·심장 질환', short:'신장·심장', kw:['신장','콩팥','심장','혈압','부정맥','심부전','투석'] },
    { id:'allergy', label:'약물 알레르기 있음', short:'알레르기', kw:['알레르기','알러지','두드러기','아나필락시','쇼크'] },
    { id:'none', label:'해당 사항 없음', short:'해당 없음', hint:'대부분의 경우', kw:['해당없','아무것도없','없어요','없습니다','없음','다없'] }
  ];

  /* ---------------- durations ---------------- */
  var DURATIONS = [
    { id:'today', emoji:'🌤', label:'오늘 아침부터', short:'오늘부터',
      say:'오늘부터 시작됐다면 오늘 한 번 컨디션을 챙기는 걸로 충분해요.',
      kw:[['오늘',2],['아침부터',2],['방금',2],['지금',1],['막시작',2]] },
    { id:'days', emoji:'📅', label:'2~3일 됐어요', short:'2~3일',
      say:'며칠 이어지셨으면 몸이 회복할 틈을 못 얻었다는 신호예요. 수분·전해질을 든든히 채우는 편이 좋아요.',
      kw:[['이틀',2],['사흘',2],['3일',2],['2일',2],['며칠',2],['어제부터',2],['그저께',2],['이삼일',2]] },
    { id:'week', emoji:'🗓', label:'일주일 넘었어요', short:'1주일 이상',
      say:'일주일 넘게 이어지고 있다면 짧은 휴식만으로는 부족할 수 있어요. 오늘 원장님 진찰과 함께 보시는 걸 권해요.',
      kw:[['일주일',2],['1주',2],['7일',2],['열흘',2],['보름',2],['2주',2],['몇주',2]] },
    { id:'month', emoji:'🌙', label:'한 달 넘게 계속', short:'한 달 이상',
      say:'한 달 넘게 이어지는 피로감은 원인을 한 번 짚어보시는 게 좋아요. 오늘 상담 때 원장님께 꼭 말씀해 보세요.',
      kw:[['한달',2],['1개월',2],['오래',2],['만성',2],['몇달',2],['석달',2],['두달',2]] },
    { id:'unknown', emoji:'🤔', label:'잘 모르겠어요', short:'기간 미확인',
      say:'기간이 기억나지 않으시면 오늘 컨디션 기준으로 정리할게요.',
      kw:[['모르',2],['글쎄',2],['기억',1],['얼마나',1]] }
  ];

  /* ---------------- 5 IV courses ---------------- */
  var COURSES = [
    { id:1, name:'활력·피로 회복 코스',
      components:['마이어스 칵테일','비타민 B·C','마그네슘'],
      base:'생리식염수 0.9% 기반', sugar:true, time:'약 40분',
      mood:'피로·기력 보충',
      blurb:'피로가 쌓였을 때 원내에서 가장 많이 찾는 기본 조합이에요.' },
    { id:2, name:'면역·감기 회복 코스',
      components:['고용량 비타민 C','아미노산'],
      base:'생리식염수 0.9% 기반', sugar:false, time:'약 35분',
      mood:'면역·회복',
      blurb:'으슬으슬한 시기에 자주 찾는 회복 조합이에요.' },
    { id:3, name:'숙취·간 기능 케어 코스',
      components:['글루타치온','타우린','수분·전해질'],
      base:'생리식염수 0.9% 기반', sugar:false, time:'약 40분',
      mood:'숙취·간 부담 케어',
      blurb:'음주 다음 날 수분과 전해질을 채우는 조합이에요.' },
    { id:4, name:'광채·항산화 케어 코스',
      components:['글루타치온 [백옥]','티옥트산 [신데렐라]','비타민 C'],
      base:'생리식염수 0.9% (티옥트산 단독 희석)', sugar:false, time:'약 45분',
      mood:'피부 톤·항산화',
      blurb:'피부 톤과 항산화를 함께 보는 조합이에요.' },
    { id:5, name:'데일리 웰니스 베이직 코스',
      components:['수분·전해질','비타민 B군'],
      base:'생리식염수 0.9% 기반', sugar:false, time:'약 30분',
      mood:'수분·기본 컨디션',
      blurb:'특별한 증상이 없어도 컨디션 관리로 가볍게 찾는 조합이에요.' }
  ];

  /* ---------------- 편집 가능한 데이터 (제품·코스) ---------------- */
  var PRODUCT_NAMES = ['마이어스 칵테일','비타민 B·C','마그네슘','고용량 비타민 C','아미노산','글루타치온','타우린','수분·전해질',
    '글루타치온 [백옥]','티옥트산 [신데렐라]','비타민 C','비타민 B군','비타민D','미네랄5','지질수액','은행엽추출물 외','ATP',
    '싸이모신알파1','더블 태반','미네랄9','셀레늄','비타민D(IM)','싸이모신알파1(SC)','더블 태반(SC)'];
  var PRODUCTS = PRODUCT_NAMES.map(function (n, i){
    return { id:'p' + (i+1), name:n, exclude:(n.indexOf('티옥트산') > -1 || n === '고용량 비타민 C') ? ['pregnant'] : [] };
  });
  function weightsFor(list, cid){
    var w = {};
    list.forEach(function (x){ if (x.weights[cid]) w[x.id] = x.weights[cid]; });
    return w;
  }
  COURSES.forEach(function (c){
    c.components = c.components.map(function (n){ return PRODUCTS[PRODUCT_NAMES.indexOf(n)].id; });
    c.cw = weightsFor(CONDITIONS, c.id);
    c.pw = weightsFor(PATTERNS, c.id);
    c.price = '별도 문의';
  });
  function productById(id){ return byId(PRODUCTS, id); }
  /* 병원별 테마 색 · 마크 */
  function applyTheme(d){
    if (typeof document === 'undefined') return;
    var root = document.documentElement.style;
    var vars = ['--coral','--coral-rgb','--coral-d','--coral-1','--peach','--bg','--bg-2','--line'];
    vars.forEach(function (v){ root.removeProperty(v); });
    var hex = d && d.themeColor;
    if (/^#[0-9a-f]{6}$/i.test(hex || '')){
      var c = [1,3,5].map(function (i){ return parseInt(hex.substr(i,2),16); });
      /* 흰 글씨가 읽히도록 너무 밝은 색은 어둡게 */
      while (.299*c[0] + .587*c[1] + .114*c[2] > 150) c = c.map(function (n){ return Math.round(n * .92); });
      var mix = function (to, t){ return 'rgb(' + c.map(function (n){ return Math.round(n + (to - n) * t); }).join(',') + ')'; };
      [mix(0,0), c.join(','), mix(0,.12), mix(255,.88), mix(255,.68), mix(255,.96), mix(255,.91), mix(255,.86)]
        .forEach(function (val, i){ root.setProperty(vars[i], val); });
    }
    var el = document.querySelector('.topbar .logo');
    if (!el) return;
    if (el.dataset.orig === undefined) el.dataset.orig = el.innerHTML;
    if (/^data:image\/(png|webp|jpeg);base64,[A-Za-z0-9+\/=]+$/.test((d && d.logo) || '')){
      el.innerHTML = '<img alt="" src="' + d.logo + '" style="width:100%;height:100%;object-fit:contain;border-radius:inherit;background:#fff">';
    } else el.innerHTML = el.dataset.orig;
  }
  function setData(d){
    PRODUCTS.splice.apply(PRODUCTS, [0, PRODUCTS.length].concat(d.products));
    COURSES.splice.apply(COURSES, [0, COURSES.length].concat(d.courses));
  }

  /* ---------------- 선택별 패키지 메뉴판 (기본값) ---------------- */
  /* 번호 01/02/03 정상화 · 02 번 가격 역전(30회 150→130만원) 수정 · 금액은 「코스 가격 표시」 설정과 연동(기본 숨김) */
  var PACKAGES = [
    { no:'01', name:'내맘대로 10', desc:'10회 중 원하는 수액을 골라 받아요',
      items:['글루타치온 [백옥]','티옥트산 [신데렐라]','비타민 B군','비타민 C','비타민D','미네랄5','지질수액','은행엽추출물 외','ATP'],
      plans:[{ label:'선택 10회', price:'30만원' }] },
    { no:'02', name:'프리미엄 내맘대로', desc:'프리미엄 성분으로 골라 받아요',
      items:['싸이모신알파1','마이어스 칵테일','더블 태반','미네랄9','셀레늄'],
      plans:[{ label:'15회', price:'70만원' }, { label:'30회', price:'130만원' }] },
    { no:'03', name:'안 아파요 10', desc:'수액 없이 빠른 IM·SC 주사로 가볍게',
      items:['비타민D(IM)','싸이모신알파1(SC)','더블 태반(SC)'],
      legend:'IM 근육주사 · SC 피하주사',
      plans:[{ label:'선택 10회', price:'40만원' }] }
  ];
  PACKAGES.forEach(function (k){
    k.items = k.items.map(function (n){
      var hit = PRODUCTS.filter(function (p){ return p.name === n; })[0];
      return hit ? hit.id : n;
    });
  });
  function usable(c, flags){
    return c.components.some(function (pid){
      var p = productById(pid);
      return p && !p.exclude.some(function (f){ return flags.indexOf(f) > -1; });
    });
  }

  var NOTES = {
    diabetes:{ level:'caution', title:'당뇨·혈당 관리 중',
      text:'고농도 포도당 수액은 피하고 생리식염수 기반으로 조제해요. 조제 전 원장님 확인이 필요해요.' },
    pregnant:{ level:'strong', title:'임신·수유 중',
      text:'티옥트산(신데렐라)·고용량 비타민 등 제한 성분은 빼고 조제하며, 원장님 상담 후 진행해요.' },
    heart:{ level:'strong', title:'신장·심장 질환',
      text:'주입 속도와 용량 조절이 필요해요. 원장님 확인 전에는 진행하지 않아요.' },
    allergy:{ level:'caution', title:'약물 알레르기',
      text:'조제 전 성분을 한 번 더 확인해요. 접수처·수액실 선생님께 꼭 알려 주세요.' }
  };

  var FLAG_SAY = {
    diabetes:'당뇨가 있으시면 포도당 수액은 빼고 조제해야 해요. 조제 전 원장님이 한 번 더 확인하십니다.',
    pregnant:'임신·수유 중이시면 티옥트산(신데렐라)은 빼고 조제해요. 이 부분은 원장님 확인 후에 진행합니다.',
    heart:'신장·심장 질환이 있으시면 주입 속도와 용량을 조절해야 해요. 원장님 확인 전에는 시작하지 않아요.',
    allergy:'약물 알레르기가 있으시면 조제 전에 성분을 한 번 더 확인해요. 접수처 선생님께도 꼭 말씀해 주세요.',
    none:'해당 사항 없음으로 확인했어요. 그럼 안전한 기본 조합으로 정리할게요.'
  };

  var TOP_SAY = {
    fatigue:'기운이 바닥난 날엔 수분과 비타민으로 기력을 채우는 조합을 원내에서 많이 찾으세요.',
    cold:'으슬으슬할 땐 면역과 회복을 먼저 챙기는 조합이 잘 맞아요.',
    hangover:'음주 다음 날엔 수분·전해질을 먼저 채우고 간 부담을 덜어 주는 조합이 좋아요.',
    skin:'피부 톤과 항산화를 함께 보는 조합이 잘 맞아요.',
    muscle:'근육이 뻐근할 땐 마그네슘과 비타민 B군을 함께 보는 조합이 좋아요.',
    wellness:'특별한 증상이 없어도 컨디션 관리로 가볍게 찾으시는 분이 많아요.'
  };

  var NEGATIONS = ['없','아니','않','아닙','금주','안마시','안마셔','안먹'];

  function compact(s){ return String(s == null ? '' : s).replace(/\s+/g,''); }

  function negatedAt(txt, idx, len){
    var tail = txt.slice(idx + len, idx + len + 9);
    for (var i=0;i<NEGATIONS.length;i++){
      if (tail.indexOf(NEGATIONS[i]) > -1) return true;
    }
    return false;
  }

  /* match keyword list -> hits with negation awareness */
  function matchWords(txt, list){
    var hits = [];
    for (var i=0;i<list.length;i++){
      var w = list[i];
      var from = 0;
      while (true){
        var idx = txt.indexOf(w, from);
        if (idx < 0) break;
        hits.push({ idx: idx, len: w.length, neg: negatedAt(txt, idx, w.length) });
        from = idx + w.length;
        if (hits.length > 40) break;
      }
    }
    return hits;
  }

  function uniq(arr){
    var out = [];
    for (var i=0;i<arr.length;i++){ if (out.indexOf(arr[i]) === -1) out.push(arr[i]); }
    return out;
  }

  function byId(list, id){
    for (var i=0;i<list.length;i++){ if (list[i].id === id) return list[i]; }
    return null;
  }
  function courseById(id){ return byId(COURSES, id); }
  function conditionById(id){ return byId(CONDITIONS, id); }
  function durationById(id){ return byId(DURATIONS, id); }
  function patternById(id){ return byId(PATTERNS, id); }
  function flagById(id){ return byId(FLAGS, id); }

  /* ---------------- free text understanding ---------------- */
  function parseInput(raw){
    var txt = compact(raw);
    var out = {
      conds: [], condHits: {}, duration: null, intensity: null,
      patterns: [], flags: [], negFlags: [], noneFlag: false, safetyAnswered: false
    };

    /* conditions */
    CONDITIONS.forEach(function (c){
      var strong = 0, soft = 0;
      (c.kw || []).forEach(function (pair){
        var hits = matchWords(txt, [pair[0]]);
        hits.forEach(function (h){ if (h.neg) return; if (pair[1] >= 2) strong += pair[1]; else soft += 1; });
      });
      var score = strong + soft;
      if (score >= 2){ out.conds.push(c.id); out.condHits[c.id] = score; }
    });

    /* intensity */
    if (/너무|심해|심한|극심|견디|죽겠|엄청|쓰러질|너무힘/.test(txt)) out.intensity = 'high';
    else if (/조금|약간|살짝|쪼끔|가끔/.test(txt)) out.intensity = 'low';

    /* durations — longer keywords first */
    var dOrder = ['month','week','days','today','unknown'];
    for (var i=0;i<dOrder.length;i++){
      var d = durationById(dOrder[i]);
      var hit = false;
      for (var k=0;k<d.kw.length;k++){
        var m = matchWords(txt, [d.kw[k][0]]);
        for (var j=0;j<m.length;j++){ if (!m[j].neg){ hit = true; break; } }
        if (hit) break;
      }
      if (hit){ out.duration = d.id; break; }
    }

    /* patterns */
    PATTERNS.forEach(function (p){
      if (p.id === 'none') return;
      for (var k=0;k<p.kw.length;k++){
        var m = matchWords(txt, [p.kw[k][0]]);
        for (var j=0;j<m.length;j++){ if (!m[j].neg){ out.patterns.push(p.id); return; } }
      }
    });

    /* flags */
    FLAGS.forEach(function (f){
      if (f.id === 'none') return;
      for (var k=0;k<f.kw.length;k++){
        var m = matchWords(txt, [f.kw[k]]);
        for (var j=0;j<m.length;j++){
          if (m[j].neg){ if (out.negFlags.indexOf(f.id) === -1) out.negFlags.push(f.id); }
          else if (out.flags.indexOf(f.id) === -1) out.flags.push(f.id);
        }
      }
    });
    var none = matchWords(txt, ['해당없','아무것도없','없어요','없습니다','없음','다없','특별히없','아무문제없']);
    for (var n=0;n<none.length;n++){ if (!none[n].neg){ out.noneFlag = true; break; } }
    if (out.flags.length) out.noneFlag = false;
    if (out.flags.length || out.noneFlag || out.negFlags.length) out.safetyAnswered = true;

    return out;
  }

  /* ---------------- scoring / ranking ---------------- */
  function scoreCourses(condIds, patternIds, durationId){
    var scores = {};
    COURSES.forEach(function (c){
      var n = 0;
      (condIds || []).forEach(function (id){ n += c.cw[id] || 0; });
      (patternIds || []).forEach(function (id){ n += c.pw[id] || 0; });
      if (durationId === 'month' && c.id === 1) n += 1;
      scores[c.id] = n;
    });
    return scores;
  }

  /* 점수가 같으면 설정 화면의 목록 순서가 우선 */
  function rank(condIds, patternIds, durationId){
    var scores = scoreCourses(condIds, patternIds, durationId);
    return COURSES.map(function (c, i){ return { id:c.id, score:scores[c.id], order:i }; })
      .sort(function (a,b){ return (b.score - a.score) || (a.order - b.order); });
  }

  function adaptCourse(id, flags){
    var c = courseById(id);
    var comps = [], removed = [], badges = [], base = c.base;
    var label = { pregnant:'임신·수유', diabetes:'당뇨', heart:'신장·심장', allergy:'알레르기' };
    c.components.forEach(function (pid){
      var p = productById(pid);
      if (!p) return;
      var why = p.exclude.filter(function (f){ return flags.indexOf(f) > -1; });
      if (why.length){
        removed.push(p.name);
        badges.push(why.map(function (f){ return label[f]; }).join('·') + ' — ' + p.name + ' 제외');
      } else comps.push(p.name);
    });
    if (removed.join().indexOf('티옥트산') > -1 && base.indexOf('티옥트산') > -1) base = '생리식염수 0.9% 기반';
    if (flags.indexOf('diabetes') > -1){
      base = '생리식염수 0.9% 기반 · 포도당 수액 제외';
      badges.push('당뇨 — 포도당 수액 제외');
    }
    if (flags.indexOf('heart') > -1) badges.push('주입 속도·용량 조절 (원장님 확인)');
    if (flags.indexOf('allergy') > -1) badges.push('성분 알레르기 확인 필요');

    return { id:c.id, name:c.name, price:c.price, components:comps, removed:removed, badges:badges,
      base:base, time:c.time, mood:c.mood, blurb:c.blurb };
  }

  function pad2(n){ return (n < 10 ? '0' : '') + n; }
  function hasBatchim(word){
    var s = String(word || '').replace(/[」』)\s]+$/, '');
    if (!s) return false;
    var c = s.charCodeAt(s.length - 1);
    if (c < 0xAC00 || c > 0xD7A3) return false;
    return (c - 0xAC00) % 28 !== 0;
  }
  function josa(word, withBatchim, without){
    return hasBatchim(word) ? withBatchim : without;
  }
  function eoyo(word){ return hasBatchim(word) ? '이에요' : '예요'; }
  function nowLabel(){
    var d = new Date();
    return pad2(d.getMonth()+1) + '.' + pad2(d.getDate()) + ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes());
  }

  /* ---------------- plan builder ---------------- */
  function buildPlan(sel, cfg){
    sel = sel || {};
    var condIds = uniq((sel.conds || []).slice());
    if (!condIds.length) condIds = ['wellness'];
    var patternIds = uniq((sel.patterns || []).slice());
    var flags = (sel.flags || []).filter(function (f){ return f !== 'none'; });
    var durationId = sel.duration || null;
    var ranked = rank(condIds, patternIds, durationId);
    /* 금기 제외 후 남는 성분이 있는 코스를 먼저 고른다 */
    var pool = ranked.filter(function (r){ return usable(courseById(r.id), flags); });
    if (!pool.length) pool = ranked;
    var basic = pool.filter(function (r){ return courseById(r.id).cw.wellness; })[0] || pool[0];
    var primaryId = pool[0].score > 0 ? pool[0].id : basic.id;
    var rest = pool.filter(function (r){ return r.id !== primaryId; });
    var second = rest.filter(function (r){ return r.score > 0; })[0]
      || rest.filter(function (r){ return r.id === basic.id; })[0] || rest[0] || pool[0];
    var secondaryId = second.id;

    var tags = [];
    condIds.forEach(function (cid){
      var c = conditionById(cid);
      if (c && tags.indexOf(c.tag) === -1) tags.push(c.tag);
    });

    var notes = flags.map(function (f){ return Object.assign({ id:f }, NOTES[f]); })
      .filter(function (n){ return !!n.title; });
    if (sel.intensity === 'high'){
      notes.push({ id:'intensity', level:'caution', title:'증상이 심하다고 하심',
        text:'증상 정도가 심하다고 하셨어요. 접수할 때 원장님께 먼저 알려 주세요.' });
    }
    if (sel.safetyUnknown){
      notes.push({ id:'unknown', level:'caution', title:'안전 확인 미응답',
        text:'건강 상태 확인에 답하지 않으셨어요. 조제 전 원장님이 직접 확인해 주세요.' });
    }

    var flagItems = flags.map(function (f){
      var row = flagById(f);
      var n = NOTES[f];
      return { id:f, label: row ? row.label : f, level: (n && n.level) ? n.level : 'caution' };
    });

    var duration = durationId ? durationById(durationId) : null;
    var patternLabels = patternIds.map(function (pid){
      var p = patternById(pid);
      return p ? p.label : pid;
    });

    var safetyLabel = flagItems.length
      ? flagItems.map(function (f){ return f.label; }).join(' · ')
      : (sel.safetyUnknown ? '확인 미응답' : '해당 사항 없음');

    var primary = adaptCourse(primaryId, flags);
    var secondary = adaptCourse(secondaryId, flags);

    var now = new Date();
    var WEEK = ['일','월','화','수','목','금','토'];
    var atFull = now.getFullYear() + '.' + pad2(now.getMonth()+1) + '.' + pad2(now.getDate())
      + ' (' + WEEK[now.getDay()] + ') ' + pad2(now.getHours()) + ':' + pad2(now.getMinutes());

    var opinion = '말씀하신 내용을 정리하면 「' + tags.join(' · ') + '」' + josa(tags[tags.length-1], '이', '가') + ' 오늘 가장 크게 겹쳐요.';
    if (duration && duration.id !== 'unknown') opinion += ' ' + duration.say;
    if (patternLabels.length){
      opinion += ' 생활 패턴으로는 「' + patternLabels.join(' · ') + '」' + josa(patternLabels[patternLabels.length-1], '을', '를') + ' 말씀하셨어요.';
    }
    if (flagItems.length){
      opinion += ' 안전 확인에서 「' + safetyLabel + '」 항목이 있어서, 조제 전에 원장님이 꼭 확인합니다.';
    } else if (!sel.safetyUnknown){
      opinion += ' 안전 확인에서는 특이사항이 없었어요.';
    }
    opinion += ' 이럴 때 원내에서 많이 찾는 조합이 「' + primary.name + '」' + eoyo(primary.name) + '.';

    return {
      conds: condIds,
      condLabels: condIds.map(function (cid){ var c = conditionById(cid); return c ? c.label : cid; }),
      patterns: patternIds,
      patternLabels: patternLabels,
      duration: durationId,
      durationLabel: duration ? duration.label : null,
      flags: flags,
      flagItems: flagItems,
      safetyLabel: safetyLabel,
      safetyUnknown: !!sel.safetyUnknown,
      intensity: sel.intensity || null,
      tags: tags,
      ranked: ranked,
      primary: primary,
      secondary: secondary,
      notes: notes,
      hasStrong: notes.some(function (n){ return n.level === 'strong'; }),
      opinion: opinion,
      at: nowLabel(),
      atFull: atFull
    };
  }

  root.IVCORE = {
    CONDITIONS: CONDITIONS,
    PATTERNS: PATTERNS,
    FLAGS: FLAGS,
    DURATIONS: DURATIONS,
    COURSES: COURSES,
    PRODUCTS: PRODUCTS,
    PACKAGES: PACKAGES,
    setData: setData,
    applyTheme: applyTheme,
    NOTES: NOTES,
    FLAG_SAY: FLAG_SAY,
    TOP_SAY: TOP_SAY,
    parseInput: parseInput,
    rank: rank,
    scoreCourses: scoreCourses,
    buildPlan: buildPlan,
    courseById: courseById,
    conditionById: conditionById,
    durationById: durationById,
    patternById: patternById,
    flagById: flagById,
    uniq: uniq,
    compact: compact,
    josa: josa,
    eoyo: eoyo,
    hasBatchim: hasBatchim
  };
})(typeof window !== 'undefined' ? window : globalThis);
