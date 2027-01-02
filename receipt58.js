/* 수액 AI 사전 상담 — 58mm 미니 감열(384도트 · 1비트) 사전 문진표 캔버스 렌더러 · v43
 * 환자 화면(index.html)의 큰 출력·재출력 버튼과 관리자 화면(admin.html)의 「다시 출력」 탭이
 * 같은 렌더러를 함께 쓴다(중복 없음). X6 블루투스 전송은 x6-ble.js(X6BLE) 담당.
 *   spec: { clinic, title, when, rows[[k,v]], safety{k,flags[{t,strong}],unknown,ok}, warnBox{h,b},
 *           notes[{h,b,strong}], sections[{k,name,comps,body,extra[],meta,price}], foot, foot2, care,
 *           qr(QR에 담을 주소), labels{price,unknown} }
 * window.IVR58 = { WIDTH, BASE, FONT, wrapText(text, maxW), canvas(spec), fileName() }
 */
(function (root) {
  'use strict';

  var WIDTH = 384;                 /* 58mm 실인쇄폭 48mm × 203dpi ≈ 384도트 */
  var BASE = 'iv-receipt-58mm';
  var FONT = "'Pretendard','Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR','Noto Sans CJK KR','Noto Sans CJK JP','Noto Sans CJK SC',sans-serif";

  function wrapText(ctx, text, maxW){
    var words = String(text == null ? '' : text).split(/\s+/).filter(function (w){ return !!w; });
    if (!words.length) return [''];
    var lines = [], cur = '';
    words.forEach(function (w){
      var next = cur ? cur + ' ' + w : w;
      if (cur && ctx.measureText(next).width > maxW){ lines.push(cur); cur = w; }
      else { cur = next; }
      while (cur.length > 1 && ctx.measureText(cur).width > maxW){
        var cut = cur.length - 1;
        while (cut > 1 && ctx.measureText(cur.slice(0, cut)).width > maxW) cut--;
        lines.push(cur.slice(0, cut));
        cur = cur.slice(cut);
      }
    });
    if (cur) lines.push(cur);
    return lines;
  }

  function canvas(spec){
    if (!spec) return null;
    var labelPrice = (spec.labels && spec.labels.price) || '비용';
    var labelUnknown = (spec.labels && spec.labels.unknown) || '확인 미응답';
    var W = WIDTH, SS = 2, PAD = 14, CW = W - PAD * 2;
    var work = document.createElement('canvas');
    var mctx = document.createElement('canvas').getContext('2d');

    function layout(ctx, draw){
      var y = PAD;
      function setLS(v){ try { ctx.letterSpacing = v; } catch (e) {} }
      function put(text, o){
        o = o || {};
        var px = o.px || 15;
        var lh = Math.round(px * (o.lh || 1.36));
        var maxW = o.maxW || CW;
        var x0 = (o.x != null) ? o.x : PAD;
        ctx.font = (o.weight || 600) + ' ' + px + 'px ' + FONT;
        setLS(o.ls ? (o.ls + 'px') : '0px');
        var lines = wrapText(ctx, String(text == null ? '' : text), maxW);
        for (var i = 0; i < lines.length; i++){
          if (draw){
            ctx.fillStyle = '#000';
            ctx.textAlign = (o.align === 'center') ? 'center' : 'left';
            ctx.textBaseline = 'alphabetic';
            ctx.fillText(lines[i], (o.align === 'center') ? Math.round(W / 2) : x0, Math.round(y + px * 0.9));
          }
          y += lh;
        }
        setLS('0px');
        y += (o.gap || 0);
      }
      function rule(w, before, after){
        y += (before || 0);
        if (draw){ ctx.fillStyle = '#000'; ctx.fillRect(PAD, Math.round(y), CW, w || 1); }
        y += (w || 1) + (after || 0);
      }
      function box(bw, render){
        var padX = 9, padY = 7, top = Math.round(y);
        y = top + padY;
        render(padX);
        y += padY;
        if (draw){
          ctx.strokeStyle = '#000';
          ctx.lineWidth = bw;
          ctx.strokeRect(PAD + bw / 2, top + bw / 2, CW - bw, Math.round(y) - top - bw);
        }
        y = Math.round(y) + 10;
      }

      put(spec.clinic, { px: 18, weight: 800, align: 'center', gap: 2 });
      put(spec.title, { px: 23, weight: 800, align: 'center', ls: 0.6, gap: 2 });
      put(spec.when, { px: 12.5, weight: 500, align: 'center', gap: 8 });
      rule(2, 0, 9);

      (spec.rows || []).forEach(function (r, i, arr){
        put(r[0], { px: 12, weight: 800, ls: 1, gap: 0 });
        put(r[1] || '-', { px: 15.5, weight: 600, gap: 0 });
        if (i < arr.length - 1) rule(1, 6, 6); else rule(2, 6, 9);
      });

      if (spec.safety){
        put(spec.safety.k, { px: 12, weight: 800, ls: 2, gap: 3 });
        if (spec.safety.flags.length){
          var strongF = spec.safety.flags.some(function (f){ return f.strong; });
          box(strongF ? 2 : 1, function (pad){
            put(spec.safety.flags.map(function (f){ return f.t; }).join(' · '),
              { px: 15, weight: 800, x: PAD + pad, maxW: CW - pad * 2 });
          });
        } else if (spec.safety.unknown){
          box(2, function (pad){
            put(labelUnknown, { px: 15, weight: 800, x: PAD + pad, maxW: CW - pad * 2 });
          });
        } else {
          put(spec.safety.ok, { px: 15.5, weight: 700, gap: 8 });
        }
      }

      if (spec.warnBox){
        box(2, function (pad){
          put(spec.warnBox.h, { px: 14.5, weight: 800, x: PAD + pad, maxW: CW - pad * 2, gap: 1 });
          put(spec.warnBox.b, { px: 14, weight: 700, x: PAD + pad, maxW: CW - pad * 2 });
        });
      }

      (spec.notes || []).forEach(function (n){
        box(n.strong ? 2 : 1, function (pad){
          put(n.h, { px: 14.5, weight: 800, x: PAD + pad, maxW: CW - pad * 2, gap: 1 });
          if (n.b) put(n.b, { px: 14, weight: 600, x: PAD + pad, maxW: CW - pad * 2 });
        });
      });

      (spec.sections || []).forEach(function (sec){
        put(sec.k, { px: 12, weight: 800, ls: 2, gap: 3 });
        if (sec.name) put(sec.name, { px: 20, weight: 800, gap: 3 });
        if (sec.comps) put(sec.comps, { px: 15, weight: 600, gap: 2 });
        if (sec.body) put(sec.body, { px: 15, weight: 600, gap: 2 });
        (sec.extra || []).forEach(function (x){ put(x, { px: 14, weight: 700, gap: 1 }); });
        if (sec.meta) put(sec.meta, { px: 12.5, weight: 500, gap: 2 });
        if (sec.price) put(labelPrice + ' ' + sec.price, { px: 15.5, weight: 800, gap: 2 });
        y += 8;
      });

      rule(2, 2, 7);
      put(spec.foot, { px: 14, weight: 800, align: 'center', gap: 2 });
      put(spec.foot2, { px: 11.5, weight: 500, align: 'center', gap: 5 });

      if (spec.care && spec.qr && root.QRMini){
        try {
          var qm = root.QRMini.matrix(spec.qr, 'M');
          var total = qm.size + 8;                 /* 좌우 4모듈 여백(조용한 영역) 포함 */
          var mod = Math.max(3, Math.floor(Math.min(CW, 190) / total));   /* QR은 190px(≈24mm) 안쪽으로 — 감열지에서 스캔되는 최소선 유지 */
          var qw = mod * total;
          var qx = Math.round((W - qw) / 2);
          var qy = Math.round(y + 6);
          if (draw){
            ctx.fillStyle = '#000';
            for (var r = 0; r < qm.size; r++) for (var c = 0; c < qm.size; c++){
              if (qm.modules[r][c]) ctx.fillRect(qx + (c + 4) * mod, qy + (r + 4) * mod, mod, mod);
            }
          }
          y = qy + qw + 7;
          put(spec.care, { px: 12, weight: 800, align: 'center' });
        } catch (e) {}
      }
      return y + PAD;
    }

    var H = Math.ceil(layout(mctx, false));
    if (H < 60) H = 60;
    work.width = W * SS; work.height = H * SS;
    var ctx = work.getContext('2d');
    ctx.fillStyle = '#fff';
    ctx.fillRect(0, 0, work.width, work.height);
    ctx.setTransform(SS, 0, 0, SS, 0, 0);
    layout(ctx, true);
    ctx.setTransform(1, 0, 0, 1, 0, 0);

    /* 2×2 평균 휘도 < 128 → 순흑, 그 외 순백 (회색·안티앨리어싱 제거 · 1비트) */
    var src = ctx.getImageData(0, 0, work.width, work.height).data;
    var out = document.createElement('canvas');
    out.width = W; out.height = H;
    var octx = out.getContext('2d');
    var img = octx.createImageData(W, H);
    var dst = img.data;
    for (var yy = 0; yy < H; yy++){
      for (var xx = 0; xx < W; xx++){
        var sum = 0;
        for (var dy = 0; dy < SS; dy++){
          var row = (yy * SS + dy) * work.width * 4;
          for (var dx = 0; dx < SS; dx++){
            var idx = row + (xx * SS + dx) * 4;
            sum += src[idx] * 0.299 + src[idx + 1] * 0.587 + src[idx + 2] * 0.114;
          }
        }
        var v = (sum / (SS * SS)) < 128 ? 0 : 255;
        var o = (yy * W + xx) * 4;
        dst[o] = dst[o + 1] = dst[o + 2] = v; dst[o + 3] = 255;
      }
    }
    octx.putImageData(img, 0, 0);
    return out;
  }

  function fileName(){
    var d = new Date();
    function p2(n){ return (n < 10 ? '0' : '') + n; }
    return BASE + '-' + p2(d.getHours()) + p2(d.getMinutes()) + p2(d.getSeconds()) + '.png';
  }

  root.IVR58 = { WIDTH: WIDTH, BASE: BASE, FONT: FONT, wrapText: wrapText, canvas: canvas, fileName: fileName };
})(typeof window !== 'undefined' ? window : globalThis);
