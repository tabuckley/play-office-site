/* Glyph merge: drop Play Office glyphs into the box; two of the same kind
   touch and become one bigger glyph of the next kind. No libraries. */
(function () {
  var box = document.querySelector('.h-visit-game');
  if (!box) return;
  var canvas = box.querySelector('canvas');
  var soundBtn = box.querySelector('.mg-sound');
  var boardList = box.querySelector('.mg-board ol');
  var saveForm = box.querySelector('.mg-save');
  var saveInput = saveForm && saveForm.querySelector('input');
  var LOCAL_KEY = 'po-merge-board';

  /* ── leaderboard: top scores kept on this device ── */
  var BLOCK = ['ASS','FUK','FUC','FCK','FKU','SHT','CUM','TIT','DIK','DIC','COK','KKK','NIG','NGR','FAG','CNT','KNT','TWT','WNK','PIS','SEX','XXX','NAZ','HTL'];
  var mine = null;
  function localBoard() { try { return JSON.parse(localStorage.getItem(LOCAL_KEY)) || []; } catch (e) { return []; } }
  function fetchBoard() { return Promise.resolve(localBoard()); }
  function postScore(initials, sc) {
    var b = localBoard(); b.push({ initials: initials, score: sc });
    b.sort(function (x, y) { return y.score - x.score; });
    try { localStorage.setItem(LOCAL_KEY, JSON.stringify(b.slice(0, 10))); } catch (e) {}
    return Promise.resolve();
  }
  function renderBoard(rows) {
    if (!boardList) return;
    boardList.innerHTML = '';
    rows.slice(0, 5).forEach(function (r) {
      var li = document.createElement('li');
      var n = document.createElement('span'); n.textContent = r.initials;
      var v = document.createElement('span'); v.textContent = r.score;
      li.appendChild(n); li.appendChild(v);
      if (mine && r.initials === mine.initials && r.score === mine.score) li.className = 'is-mine';
      boardList.appendChild(li);
    });
    boardList.parentNode.hidden = rows.length === 0;
  }
  function refreshBoard() { fetchBoard().then(renderBoard); }
  function offerSave() {
    refreshBoard();
    if (!saveForm || score <= 0) return;
    saveForm.hidden = false;
    saveInput.value = '';
    saveInput.focus({ preventScroll: true });
  }
  if (saveForm) {
    saveInput.addEventListener('input', function () { saveInput.value = saveInput.value.toUpperCase().replace(/[^A-Z]/g, '').slice(0, 3); });
    saveForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var ini = saveInput.value;
      if (ini.length !== 3 || BLOCK.indexOf(ini) !== -1) { saveInput.select(); return; }
      mine = { initials: ini, score: score };
      saveForm.hidden = true;
      postScore(ini, score).then(refreshBoard);
      canvas.focus({ preventScroll: true });
    });
    saveForm.querySelector('.mg-skip').addEventListener('click', function () { saveForm.hidden = true; canvas.focus({ preventScroll: true }); });
  }
  refreshBoard();
  var ctx = canvas.getContext('2d');

  var NAVY = '#15073d', WHITE = '#f7f7f7', pxW = 1.8;
  var H = 1000, W = 2333;            // world units; W follows the box's shape
  var RADII = [34, 46, 60, 76, 96, 120, 150, 186];
  var SHAPES = ['star', 'clover', 'flower', 'play', 'blob', 'star', 'clover', 'flower'];
  var SRC = {
    star: 'images/brand/glyphs/star.png', clover: 'images/brand/glyphs/clover.png',
    flower: 'images/brand/glyphs/flower.png', play: 'images/brand/glyphs/play.png',
    blob: 'glyph-blob.png'
  };
  var DROP_ODDS = [0.4, 0.3, 0.2, 0.1];
  var G = 2600, DANGER = 170, HOLD_Y = 95;

  /* ── glyph sprites, tinted white (and navy for the big "inverted" tiers) ── */
  var sprites = { white: {}, navy: {} }, loaded = 0, names = Object.keys(SRC);
  function tint(img, colour) {
    var c = document.createElement('canvas');
    c.width = img.naturalWidth; c.height = img.naturalHeight;
    var x = c.getContext('2d');
    x.drawImage(img, 0, 0);
    x.globalCompositeOperation = 'source-in';
    x.fillStyle = colour; x.fillRect(0, 0, c.width, c.height);
    return c;
  }
  names.forEach(function (n) {
    var img = new Image();
    img.onload = function () {
      sprites.white[n] = tint(img, WHITE);
      sprites.navy[n] = tint(img, NAVY);
      loaded++;
    };
    img.src = SRC[n];
  });

  /* ── sound: tiny synth, started on the first click ── */
  var audio = null, master = null, muted = false, lastTick = 0;
  function initAudio() {
    if (audio) { if (audio.state === 'suspended') audio.resume(); return; }
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    audio = new AC();
    master = audio.createGain();
    master.gain.value = muted ? 0 : 1;
    master.connect(audio.destination);
  }
  function tone(freq, dur, type, vol, slideTo, delay) {
    if (!audio || muted) return;
    var t = audio.currentTime + (delay || 0);
    var o = audio.createOscillator(), g = audio.createGain();
    o.type = type; o.frequency.setValueAtTime(freq, t);
    if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t + dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + 0.008);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g); g.connect(master);
    o.start(t); o.stop(t + dur + 0.02);
  }
  var SCALE = [392, 440, 523, 587, 659, 784, 880, 1047, 1175];
  function sDrop() { tone(520, 0.16, 'sine', 0.13, 230); }
  function sTouch(speed, r) {
    var now = performance.now();
    if (now - lastTick < 40) return;
    lastTick = now;
    var f = 900 - r * 3;
    tone(f, 0.05, 'triangle', Math.min(0.09, speed / 9000), f * 0.8);
  }
  function sMerge(tier) {
    var f = SCALE[Math.min(tier, SCALE.length - 1)];
    tone(f * 0.75, 0.12, 'triangle', 0.12);
    tone(f, 0.22, 'triangle', 0.14, null, 0.07);
  }
  function sBig() { [0, 2, 4, 7].forEach(function (k, i) { tone(SCALE[k] * 2, 0.3, 'sine', 0.1, null, i * 0.08); }); }
  function sOver() { tone(330, 0.5, 'sine', 0.12, 110); }

  soundBtn.addEventListener('click', function () {
    muted = !muted;
    if (master) master.gain.value = muted ? 0 : 1;
    soundBtn.setAttribute('aria-pressed', String(!muted));
  });

  /* ── game state ── */
  var bodies, parts, held, next, aim, score, best, over, started, cooldown;
  try { best = +localStorage.getItem('po-merge-best') || 0; } catch (e) { best = 0; }
  function pick() { var r = Math.random(), a = 0; for (var i = 0; i < DROP_ODDS.length; i++) { a += DROP_ODDS[i]; if (r < a) return i; } return 0; }
  function reset() {
    bodies = []; parts = []; score = 0; over = false; cooldown = 0;
    held = pick(); next = pick(); aim = W / 2;
    if (saveForm) saveForm.hidden = true;
  }
  function body(tier, x, y, vx, vy) {
    return { tier: tier, r: RADII[tier], x: x, y: y, vx: vx || 0, vy: vy || 0, a: Math.random() * 6.28, w: 0, age: 0, pop: 0, dead: false };
  }
  function drop() {
    if (over) { reset(); return; }
    if (cooldown > 0) return;
    initAudio();
    started = true;
    var r = RADII[held];
    bodies.push(body(held, clamp(aim, r, W - r), HOLD_Y, 0, 120));
    held = next; next = pick(); cooldown = 0.45;
    sDrop();
  }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }

  /* ── physics ── */
  function step(dt) {
    var i, j, a, b;
    for (i = 0; i < bodies.length; i++) {
      a = bodies[i];
      a.vy += G * dt;
      a.vx *= 0.999; a.vy *= 0.999; a.w *= 0.97;
      if (a.vx * a.vx + a.vy * a.vy < 3600) a.w *= 0.8;   // resting glyphs stop turning
      a.w = clamp(a.w, -6, 6);
      a.x += a.vx * dt; a.y += a.vy * dt; a.a += a.w * dt;
      a.age += dt; if (a.pop < 1) a.pop = Math.min(1, a.pop + dt * 7);
    }
    var merges = [];
    for (var it = 0; it < 12; it++) {
      for (i = 0; i < bodies.length; i++) {
        a = bodies[i];
        for (j = i + 1; j < bodies.length; j++) {
          b = bodies[j];
          var dx = b.x - a.x, dy = b.y - a.y, md = a.r + b.r, d2 = dx * dx + dy * dy;
          if (d2 >= md * md) continue;
          var d = Math.sqrt(d2) || 0.01, nx = dx / d, ny = dy / d, ov = md - d;
          if (a.tier === b.tier && !a.dead && !b.dead && it === 0) { merges.push([a, b]); a.dead = b.dead = true; continue; }
          var ma = a.r * a.r, mb = b.r * b.r, s = ma + mb;
          a.x -= nx * ov * mb / s; a.y -= ny * ov * mb / s;
          b.x += nx * ov * ma / s; b.y += ny * ov * ma / s;
          var rv = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny;
          if (rv < 0) {
            if (it === 0 && rv < -220) sTouch(-rv, Math.min(a.r, b.r));
            var imp = -1.2 * rv / (1 / ma + 1 / mb);
            a.vx -= imp / ma * nx; a.vy -= imp / ma * ny;
            b.vx += imp / mb * nx; b.vy += imp / mb * ny;
            if (it === 0 && rv < -120) {
              var vt = (b.vx - a.vx) * -ny + (b.vy - a.vy) * nx;
              a.w -= vt / a.r * 0.15; b.w -= vt / b.r * 0.15;
            }
          }
        }
      }
      for (i = 0; i < bodies.length; i++) {
        a = bodies[i];
        if (a.y + a.r > H) { if (a.vy > 260 && it === 0) sTouch(a.vy, a.r); a.y = H - a.r; if (a.vy > 0) a.vy *= -0.15; a.vx *= 0.96; if (it === 0 && Math.abs(a.vx) > 60) a.w = a.vx / a.r; }
        if (a.x - a.r < 0) { a.x = a.r; if (a.vx < 0) a.vx *= -0.2; }
        if (a.x + a.r > W) { a.x = W - a.r; if (a.vx > 0) a.vx *= -0.2; }
      }
    }
    merges.forEach(function (m) {
      var a = m[0], b = m[1], x = (a.x + b.x) / 2, y = (a.y + b.y) / 2, t = a.tier;
      burst(x, y, a.r);
      if (t === RADII.length - 1) { score += 500; sBig(); return; }
      var nb = body(t + 1, x, y, (a.vx + b.vx) / 2, (a.vy + b.vy) / 2 - 150);
      nb.pop = 0.55; nb.age = 0.3;
      bodies.push(nb);
      score += (t + 1) * (t + 2) * 5;
      sMerge(t + 1);
    });
    bodies = bodies.filter(function (q) { return !q.dead; });
    for (i = 0; i < parts.length; i++) { var p = parts[i]; p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 900 * dt; p.life -= dt; }
    parts = parts.filter(function (p) { return p.life > 0; });
    if (cooldown > 0) cooldown -= dt;
    for (i = 0; i < bodies.length; i++) {
      a = bodies[i];
      if (a.age > 1.5 && a.y - a.r < DANGER && Math.abs(a.vy) < 60) { endGame(); break; }
    }
  }
  function burst(x, y, r) {
    for (var k = 0; k < 10; k++) {
      var an = Math.random() * 6.28, sp = 250 + Math.random() * 450;
      parts.push({ x: x + Math.cos(an) * r * 0.5, y: y + Math.sin(an) * r * 0.5, vx: Math.cos(an) * sp, vy: Math.sin(an) * sp - 200, life: 0.45, size: 5 + Math.random() * 6 });
    }
  }
  function endGame() {
    over = true;
    if (score > best) { best = score; try { localStorage.setItem('po-merge-best', best); } catch (e) {} }
    sOver();
    offerSave();
  }

  /* ── drawing ── */
  var font = getComputedStyle(document.body).fontFamily;
  function drawGlyph(tier, x, y, ang, scale) {
    var r = RADII[tier] * scale, shape = SHAPES[tier], inverted = tier >= 5;
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang);
    if (inverted) {
      ctx.fillStyle = WHITE; ctx.beginPath(); ctx.arc(0, 0, r, 0, 6.2832); ctx.fill();
      var sp = sprites.navy[shape]; if (sp) ctx.drawImage(sp, -r * 0.72, -r * 0.76, r * 1.44, r * 1.52);
    } else {
      var sw = sprites.white[shape]; if (sw) ctx.drawImage(sw, -r * 1.13, -r * 1.2, r * 2.26, r * 2.39);
    }
    ctx.restore();
  }
  function text(str, x, y, size, align, alpha) {
    ctx.globalAlpha = alpha == null ? 1 : alpha;
    ctx.fillStyle = WHITE; ctx.textAlign = align; ctx.textBaseline = 'middle';
    ctx.font = '800 ' + size + 'px ' + font;
    ctx.fillText(str, x, y);
    ctx.globalAlpha = 1;
  }
  function draw() {
    ctx.fillStyle = NAVY; ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = 'rgba(247,247,247,0.35)'; ctx.lineWidth = 3; ctx.setLineDash([18, 14]);
    ctx.beginPath(); ctx.moveTo(0, DANGER); ctx.lineTo(W, DANGER); ctx.stroke(); ctx.setLineDash([]);
    var sx = 72 * pxW + 12;   // clear of the sound button
    text('SCORE ' + score, sx, 50, 34, 'left');
    text('BEST ' + best, sx, 96, 24, 'left', 0.6);
    if (!over) {
      var r = RADII[held], x = clamp(aim, r, W - r);
      ctx.strokeStyle = 'rgba(247,247,247,0.18)'; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(x, HOLD_Y + r); ctx.lineTo(x, H); ctx.stroke();
      ctx.globalAlpha = cooldown > 0 ? 0.4 : 1; drawGlyph(held, x, HOLD_Y, 0, 1); ctx.globalAlpha = 1;
    }
    bodies.forEach(function (b) { drawGlyph(b.tier, b.x, b.y, b.a, b.pop < 1 ? 0.6 + 0.4 * b.pop : 1); });
    parts.forEach(function (p) { ctx.globalAlpha = Math.max(0, p.life / 0.45); ctx.fillStyle = WHITE; ctx.beginPath(); ctx.arc(p.x, p.y, p.size, 0, 6.2832); ctx.fill(); });
    ctx.globalAlpha = 1;
    if (!started && !over) { text('LET\u2019S PLAY', W / 2, H * 0.5, 64, 'center', 0.9);
      text('Drop the glyphs.', W / 2, H * 0.5 + 62, 30, 'center', 0.65);
      text('Match two to make something new.', W / 2, H * 0.5 + 102, 30, 'center', 0.65); }
    if (over) {
      ctx.fillStyle = 'rgba(21,7,61,0.8)'; ctx.fillRect(0, 0, W, H);
      text('GAME OVER', W / 2, H * 0.4, 110, 'center');
      text('Score ' + score, W / 2, H * 0.53, 44, 'center', 0.85);
      if (saveForm && saveForm.hidden) text('Click to play again.', W / 2, H * 0.62, 32, 'center', 0.7);
    }
  }

  /* ── sizing, input, loop ── */
  function resize() {
    var rect = canvas.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (!rect.width) return;
    canvas.width = Math.round(rect.width * dpr); canvas.height = Math.round(rect.height * dpr);
    W = H * rect.width / rect.height;
    pxW = H / rect.height;
    ctx.setTransform(canvas.height / H, 0, 0, canvas.height / H, 0, 0);
    if (bodies) bodies.forEach(function (b) { b.x = clamp(b.x, b.r, W - b.r); });
    aim = started ? clamp(aim, 0, W) : W / 2;
  }
  function toWorld(e) { var rect = canvas.getBoundingClientRect(); return (e.clientX - rect.left) / rect.width * W; }
  canvas.addEventListener('pointermove', function (e) { aim = toWorld(e); });
  canvas.addEventListener('pointerdown', function (e) { aim = toWorld(e); });
  canvas.addEventListener('pointerup', function (e) { aim = toWorld(e); drop(); });
  canvas.addEventListener('keydown', function (e) {
    var stepX = W / 30;
    if (e.key === 'ArrowLeft') { aim = clamp(aim - stepX, 0, W); e.preventDefault(); }
    else if (e.key === 'ArrowRight') { aim = clamp(aim + stepX, 0, W); e.preventDefault(); }
    else if (e.key === ' ' || e.key === 'Enter') { drop(); e.preventDefault(); }
  });

  var running = false, last = 0, acc = 0;
  function frame(t) {
    if (!running) return;
    var dt = Math.min(0.05, (t - last) / 1000 || 0); last = t; acc += dt;
    while (acc >= 1 / 120) { if (!over) step(1 / 120); acc -= 1 / 120; }
    draw();
    requestAnimationFrame(frame);
  }
  reset(); resize();
  if (window.ResizeObserver) new ResizeObserver(resize).observe(canvas); else window.addEventListener('resize', resize);
  new IntersectionObserver(function (es) {
    var vis = es[0].isIntersecting;
    if (vis && !running) { running = true; last = performance.now(); requestAnimationFrame(frame); }
    if (!vis) running = false;
  }).observe(canvas);
})();
