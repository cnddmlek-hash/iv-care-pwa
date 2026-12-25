/* 수액 AI 사전 상담 — 오프라인 경량 QR 코드 생성기 (외부 라이브러리·CDN 없음)
 * 표준 QR Code (ISO/IEC 18004) Byte 모드 · 오류정정 L/M/Q/H · 버전 1~20 · 마스크 자동 선택
 * window.QRMini = { matrix(text, ecl), svg(text, opts), draw(ctx, text, x, y, px, opts) }
 *
 * 사용 예)
 *   QRMini.svg('https://…/care.html?lang=ko&c=병원', { size: '22mm' })
 *   var q = QRMini.matrix(url, 'M');  // q.size, q.modules[y][x] (true=검정)
 */
(function (root) {
  'use strict';

  /* 버전 1~20 · 오류정정 레벨별 (블록당 ECC 코드워드 수) */
  var ECC_PER_BLOCK = {
    L: [-1, 7, 10, 15, 20, 26, 18, 20, 24, 30, 18, 20, 24, 26, 30, 22, 24, 28, 30, 28, 28],
    M: [-1, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26, 30, 22, 22, 24, 24, 28, 28, 26, 26, 26],
    Q: [-1, 13, 22, 18, 26, 18, 24, 18, 22, 20, 24, 28, 26, 24, 20, 30, 24, 28, 28, 26, 30],
    H: [-1, 17, 28, 22, 16, 22, 28, 26, 26, 24, 28, 24, 28, 22, 24, 24, 30, 28, 28, 26, 28]
  };
  /* 버전 1~20 · 오류정정 레벨별 오류정정 블록 수 */
  var NUM_BLOCKS = {
    L: [-1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6, 6, 6, 6, 7, 8],
    M: [-1, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5, 5, 8, 9, 9, 10, 10, 11, 13, 14, 16],
    Q: [-1, 1, 1, 2, 2, 4, 4, 6, 6, 8, 8, 8, 10, 12, 16, 12, 17, 16, 18, 21, 20],
    H: [-1, 1, 1, 2, 4, 4, 4, 5, 6, 8, 8, 11, 11, 16, 16, 18, 16, 19, 21, 25, 25]
  };
  var ECL_BITS = { L: 1, M: 0, Q: 3, H: 2 };   /* 포맷 정보 2비트 */
  var MAX_VERSION = 20;
  var ECL_FALLBACK = ['M', 'L', 'Q', 'H'];

  /* ---------------- GF(256) + Reed-Solomon ---------------- */
  function gfMul(x, y) {
    var z = 0;
    for (var i = 7; i >= 0; i--) {
      z = (z << 1) ^ ((z >>> 7) * 0x11D);
      z ^= ((y >>> i) & 1) * x;
    }
    return z & 0xFF;
  }
  function rsDivisor(degree) {
    var result = [];
    for (var i = 0; i < degree - 1; i++) result.push(0);
    result.push(1);
    var root = 1;
    for (var k = 0; k < degree; k++) {
      for (var j = 0; j < result.length; j++) {
        result[j] = gfMul(result[j], root);
        if (j + 1 < result.length) result[j] ^= result[j + 1];
      }
      root = gfMul(root, 0x02);
    }
    return result;
  }
  function rsRemainder(data, divisor) {
    var result = divisor.map(function () { return 0; });
    for (var i = 0; i < data.length; i++) {
      var factor = data[i] ^ result.shift();
      result.push(0);
      for (var j = 0; j < divisor.length; j++) result[j] ^= gfMul(divisor[j], factor);
    }
    return result;
  }

  /* ---------------- 용량 · 버전 ---------------- */
  function numRawDataModules(ver) {
    var result = (16 * ver + 128) * ver + 64;
    if (ver >= 2) {
      var numAlign = Math.floor(ver / 7) + 2;
      result -= (25 * numAlign - 10) * numAlign - 55;
      if (ver >= 7) result -= 36;
    }
    return result;
  }
  function numDataCodewords(ver, ecl) {
    return Math.floor(numRawDataModules(ver) / 8) - ECC_PER_BLOCK[ecl][ver] * NUM_BLOCKS[ecl][ver];
  }
  function toUtf8Bytes(text) {
    if (typeof TextEncoder !== 'undefined') return Array.prototype.slice.call(new TextEncoder().encode(text));
    var s = unescape(encodeURIComponent(text));
    var out = [];
    for (var i = 0; i < s.length; i++) out.push(s.charCodeAt(i));
    return out;
  }
  function chooseVersion(byteLen, ecl) {
    for (var v = 1; v <= MAX_VERSION; v++) {
      var capBits = numDataCodewords(v, ecl) * 8;
      var ccBits = v < 10 ? 8 : 16;
      if (4 + ccBits + byteLen * 8 <= capBits) return v;
    }
    return 0;
  }
  function alignmentPositions(ver) {
    if (ver === 1) return [];
    var size = ver * 4 + 17;
    var numAlign = Math.floor(ver / 7) + 2;
    var step = (ver === 32) ? 26 : Math.ceil((ver * 4 + 4) / (numAlign * 2 - 2)) * 2;
    var result = [6];
    for (var pos = size - 7; result.length < numAlign; pos -= step) result.splice(1, 0, pos);
    return result;
  }

  /* ---------------- 데이터 코드워드 ---------------- */
  function makeDataCodewords(bytes, ver, ecl) {
    var bits = [];
    function appendBits(val, len) { for (var i = len - 1; i >= 0; i--) bits.push((val >>> i) & 1); }
    appendBits(4, 4);                              /* Byte mode */
    appendBits(bytes.length, ver < 10 ? 8 : 16);   /* 문자 수 */
    for (var i = 0; i < bytes.length; i++) appendBits(bytes[i], 8);
    var capBits = numDataCodewords(ver, ecl) * 8;
    appendBits(0, Math.min(4, capBits - bits.length));          /* 종료자 */
    appendBits(0, (8 - (bits.length % 8)) % 8);                 /* 바이트 정렬 */
    for (var pad = 0xEC; bits.length < capBits; pad ^= 0xEC ^ 0x11) appendBits(pad, 8);
    var out = [];
    for (var k = 0; k < bits.length; k += 8) {
      var b = 0;
      for (var j = 0; j < 8; j++) b = (b << 1) | bits[k + j];
      out.push(b);
    }
    return out;
  }
  function addEccAndInterleave(data, ver, ecl) {
    var numBlocks = NUM_BLOCKS[ecl][ver];
    var blockEccLen = ECC_PER_BLOCK[ecl][ver];
    var rawCodewords = Math.floor(numRawDataModules(ver) / 8);
    var numShortBlocks = numBlocks - (rawCodewords % numBlocks);
    var shortBlockLen = Math.floor(rawCodewords / numBlocks);
    var blocks = [];
    var div = rsDivisor(blockEccLen);
    for (var i = 0, k = 0; i < numBlocks; i++) {
      var len = shortBlockLen - blockEccLen + (i < numShortBlocks ? 0 : 1);
      var dat = data.slice(k, k + len);
      k += len;
      var ecc = rsRemainder(dat, div);
      if (i < numShortBlocks) dat.push(0);          /* 인터리브 정렬용 자리 */
      blocks.push(dat.concat(ecc));
    }
    var result = [];
    for (var c = 0; c < blocks[0].length; c++) {
      for (var b = 0; b < blocks.length; b++) {
        if (c !== shortBlockLen - blockEccLen || b >= numShortBlocks) result.push(blocks[b][c]);
      }
    }
    return result;
  }

  /* ---------------- 행렬 ---------------- */
  function getBit(x, i) { return ((x >>> i) & 1) !== 0; }

  function buildMatrix(ver, ecl, codewords) {
    var size = ver * 4 + 17;
    var modules = [], isFunc = [];
    for (var y = 0; y < size; y++) {
      modules.push(new Array(size).fill(false));
      isFunc.push(new Array(size).fill(false));
    }
    function setFunc(x, y, dark) {
      if (x < 0 || x >= size || y < 0 || y >= size) return;
      modules[y][x] = !!dark; isFunc[y][x] = true;
    }
    function drawFinder(x, y) {
      for (var dy = -4; dy <= 4; dy++) for (var dx = -4; dx <= 4; dx++) {
        var dist = Math.max(Math.abs(dx), Math.abs(dy));
        setFunc(x + dx, y + dy, dist !== 2 && dist !== 4);
      }
    }
    function drawAlign(x, y) {
      for (var dy = -2; dy <= 2; dy++) for (var dx = -2; dx <= 2; dx++)
        setFunc(x + dx, y + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
    }
    function drawFormatBits(mask) {
      var data = (ECL_BITS[ecl] << 3) | mask;
      var rem = data;
      for (var i = 0; i < 10; i++) rem = (rem << 1) ^ ((rem >>> 9) * 0x537);
      var bits = ((data << 10) | rem) ^ 0x5412;
      for (var j = 0; j <= 5; j++) setFunc(8, j, getBit(bits, j));
      setFunc(8, 7, getBit(bits, 6));
      setFunc(8, 8, getBit(bits, 7));
      setFunc(7, 8, getBit(bits, 8));
      for (var k = 9; k < 15; k++) setFunc(14 - k, 8, getBit(bits, k));
      for (var m = 0; m < 8; m++) setFunc(size - 1 - m, 8, getBit(bits, m));
      for (var n = 8; n < 15; n++) setFunc(8, size - 15 + n, getBit(bits, n));
      setFunc(8, size - 8, true);   /* 항상 검정 */
    }
    function drawVersion() {
      if (ver < 7) return;
      var rem = ver;
      for (var i = 0; i < 12; i++) rem = (rem << 1) ^ ((rem >>> 11) * 0x1F25);
      var bits = (ver << 12) | rem;
      for (var j = 0; j < 18; j++) {
        var bit = getBit(bits, j);
        var a = size - 11 + (j % 3);
        var b = Math.floor(j / 3);
        setFunc(a, b, bit);
        setFunc(b, a, bit);
      }
    }

    /* 타이밍 패턴 */
    for (var i = 0; i < size; i++) {
      setFunc(6, i, i % 2 === 0);
      setFunc(i, 6, i % 2 === 0);
    }
    drawFinder(3, 3); drawFinder(size - 4, 3); drawFinder(3, size - 4);
    var align = alignmentPositions(ver);
    for (var ai = 0; ai < align.length; ai++) {
      for (var aj = 0; aj < align.length; aj++) {
        if ((ai === 0 && aj === 0) || (ai === 0 && aj === align.length - 1) || (ai === align.length - 1 && aj === 0)) continue;
        drawAlign(align[ai], align[aj]);
      }
    }
    drawFormatBits(0);
    drawVersion();

    /* 데이터 배치 (오른쪽 아래부터 지그재그) */
    var bitIdx = 0;
    for (var right = size - 1; right >= 1; right -= 2) {
      if (right === 6) right = 5;
      for (var vert = 0; vert < size; vert++) {
        for (var jj = 0; jj < 2; jj++) {
          var x = right - jj;
          var upward = ((right + 1) & 2) === 0;
          var yy = upward ? size - 1 - vert : vert;
          if (!isFunc[yy][x] && bitIdx < codewords.length * 8) {
            modules[yy][x] = getBit(codewords[bitIdx >>> 3], 7 - (bitIdx & 7));
            bitIdx++;
          }
        }
      }
    }
    return { modules: modules, isFunc: isFunc, size: size, drawFormat: drawFormatBits };
  }

  function maskBit(mask, x, y) {
    switch (mask) {
      case 0: return (x + y) % 2 === 0;
      case 1: return y % 2 === 0;
      case 2: return x % 3 === 0;
      case 3: return (x + y) % 3 === 0;
      case 4: return (Math.floor(x / 3) + Math.floor(y / 2)) % 2 === 0;
      case 5: return (x * y) % 2 + (x * y) % 3 === 0;
      case 6: return ((x * y) % 2 + (x * y) % 3) % 2 === 0;
      case 7: return ((x + y) % 2 + (x * y) % 3) % 2 === 0;
    }
    return false;
  }

  function applyMask(base, mask) {
    var size = base.size;
    var out = [];
    for (var y = 0; y < size; y++) {
      var row = new Array(size);
      for (var x = 0; x < size; x++) {
        row[x] = (!base.isFunc[y][x] && maskBit(mask, x, y)) ? !base.modules[y][x] : base.modules[y][x];
      }
      out.push(row);
    }
    return out;
  }

  /* 간단 표준 페널티(4규칙) — 마스크 선택용 */
  function penalty(m, size) {
    var score = 0, dark = 0, x, y, r;
    for (y = 0; y < size; y++) {
      var run = 1, prev = m[y][0];
      for (x = 1; x < size; x++) {
        if (m[y][x] === prev) run++;
        else { if (run >= 5) score += 3 + (run - 5); prev = m[y][x]; run = 1; }
      }
      if (run >= 5) score += 3 + (run - 5);
    }
    for (x = 0; x < size; x++) {
      var runV = 1, prevV = m[0][x];
      for (y = 1; y < size; y++) {
        if (m[y][x] === prevV) runV++;
        else { if (runV >= 5) score += 3 + (runV - 5); prevV = m[y][x]; runV = 1; }
      }
      if (runV >= 5) score += 3 + (runV - 5);
    }
    for (y = 0; y < size - 1; y++) for (x = 0; x < size - 1; x++) {
      var c = m[y][x];
      if (m[y][x + 1] === c && m[y + 1][x] === c && m[y + 1][x + 1] === c) score += 3;
    }
    var pat1 = [true, false, true, true, true, false, true, false, false, false, false];
    var pat2 = [false, false, false, false, true, false, true, true, true, false, true];
    function findPat(line) {
      for (var i = 0; i + 11 <= size; i++) {
        var a = true, b = true;
        for (var k = 0; k < 11; k++) { if (line[i + k] !== pat1[k]) a = false; if (line[i + k] !== pat2[k]) b = false; }
        if (a) score += 40; if (b) score += 40;
      }
    }
    for (y = 0; y < size; y++) findPat(m[y]);
    for (x = 0; x < size; x++) {
      var col = [];
      for (y = 0; y < size; y++) { col.push(m[y][x]); if (m[y][x]) dark++; }
      findPat(col);
    }
    var ratio = Math.abs(dark * 100 / (size * size) - 50) / 5;
    score += Math.floor(ratio) * 10;
    return score;
  }

  function matrix(text, ecl) {
    ecl = ECL_BITS[ecl] !== undefined ? ecl : 'M';
    var bytes = toUtf8Bytes(String(text == null ? '' : text));
    var useEcl = ecl, ver = chooseVersion(bytes.length, useEcl);
    if (!ver) {
      for (var i = 0; i < ECL_FALLBACK.length; i++) {
        ver = chooseVersion(bytes.length, ECL_FALLBACK[i]);
        if (ver) { useEcl = ECL_FALLBACK[i]; break; }
      }
    }
    if (!ver) throw new Error('QR data too long: ' + bytes.length + ' bytes');
    var dataCw = makeDataCodewords(bytes, ver, useEcl);
    var allCw = addEccAndInterleave(dataCw, ver, useEcl);
    var base = buildMatrix(ver, useEcl, allCw);
    var best = null, bestScore = Infinity, bestMask = 0;
    for (var mask = 0; mask < 8; mask++) {
      base.drawFormat(mask);
      var m = applyMask(base, mask);
      var sc = penalty(m, base.size);
      if (sc < bestScore) { bestScore = sc; best = m; bestMask = mask; }
    }
    return { size: base.size, modules: best, version: ver, ecl: useEcl, mask: bestMask, bytes: bytes.length };
  }

  /* ---------------- SVG / Canvas ---------------- */
  function svg(text, opts) {
    opts = opts || {};
    var q = matrix(text, opts.ecl || 'M');
    var border = opts.border === undefined ? 4 : Number(opts.border);
    var n = q.size + border * 2;
    var d = [];
    for (var y = 0; y < q.size; y++) for (var x = 0; x < q.size; x++) {
      if (q.modules[y][x]) d.push('M' + (x + border) + ' ' + (y + border) + 'h1v1h-1z');
    }
    var sizeAttr = opts.size ? ' width="' + opts.size + '" height="' + opts.size + '"' : '';
    var dark = opts.dark || '#000';
    var light = opts.light === undefined ? '#fff' : opts.light;
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + n + ' ' + n + '"' + sizeAttr +
      ' shape-rendering="crispEdges" role="img" aria-label="QR">' +
      (light && light !== 'none' ? '<rect width="' + n + '" height="' + n + '" fill="' + light + '"/>' : '') +
      '<path d="' + d.join('') + '" fill="' + dark + '"/></svg>';
  }

  /* ctx 위에 정수 배율로 그린다 — pxSize: 한 변(px). quiet: 조용 구역 모듈 수 */
  function draw(ctx, text, x, y, pxSize, opts) {
    opts = opts || {};
    var q = matrix(text, opts.ecl || 'M');
    var quiet = opts.quiet === undefined ? 2 : Number(opts.quiet);
    var total = q.size + quiet * 2;
    var mod = Math.max(1, Math.floor(pxSize / total));
    var real = mod * total;
    var ox = x + Math.floor((pxSize - real) / 2), oy = y + Math.floor((pxSize - real) / 2);
    if (opts.bg !== false) { ctx.fillStyle = opts.light || '#fff'; ctx.fillRect(ox, oy, real, real); }
    ctx.fillStyle = opts.dark || '#000';
    for (var r = 0; r < q.size; r++) for (var c = 0; c < q.size; c++) {
      if (q.modules[r][c]) ctx.fillRect(ox + (c + quiet) * mod, oy + (r + quiet) * mod, mod, mod);
    }
    return { x: ox, y: oy, size: real, module: mod, qr: q };
  }

  root.QRMini = { matrix: matrix, svg: svg, draw: draw, _internals: { gfMul: gfMul, rsDivisor: rsDivisor, rsRemainder: rsRemainder } };
})(typeof window !== 'undefined' ? window : globalThis);
