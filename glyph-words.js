/* Highlighted words (bold, underlined <em> in the homepage headings):
   hover a letter and it cycles through the Play Office glyphs, at the
   animated logo's pace (200ms a frame), until the pointer leaves it.
   The real word stays for screen readers in a visually hidden copy; the
   hoverable letters are aria-hidden. Thin characters and punctuation are
   left alone. With reduced motion a hovered letter shows one glyph, still. */
(function () {
  var words = document.querySelectorAll('.home main section:not(.h-ways) :is(h2, h3) em, .home main .h-statement-text em');
  if (!words.length) return;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var GLYPHS = ['play', 'blob', 'star', 'clover'];   // the logo's order
  var NARROW = /[^A-Za-z0-9]|[IiJj1]/;

  words.forEach(function (em) {
    var text = em.textContent;
    var sr = document.createElement('span');
    sr.className = 'sr-only'; sr.textContent = text;
    var vis = document.createElement('span');
    vis.setAttribute('aria-hidden', 'true');
    // keep each word together so a line never breaks inside it
    text.split(/(\s+)/).forEach(function (part) {
      if (!part) return;
      if (/^\s+$/.test(part)) { vis.appendChild(document.createTextNode(part)); return; }
      var w = document.createElement('span'); w.className = 'gw-word';
      part.split('').forEach(function (ch) {
        var s = document.createElement('span'); s.className = 'gw'; s.textContent = ch;
        if (!NARROW.test(ch)) bind(s);
        w.appendChild(s);
      });
      vis.appendChild(w);
    });
    em.textContent = ''; em.appendChild(sr); em.appendChild(vis);
  });

  function set(s, g) {
    s.classList.remove('gw-play', 'gw-blob', 'gw-star', 'gw-clover');
    if (g) s.classList.add('is-glyph', 'gw-' + g); else s.classList.remove('is-glyph');
  }
  function bind(s) {
    var timer = 0, i = 0;
    s.addEventListener('pointerenter', function (e) {
      if (e.pointerType === 'touch') return;
      i = Math.floor(Math.random() * GLYPHS.length);
      set(s, GLYPHS[i]);
      if (reduce) return;
      timer = setInterval(function () { i = (i + 1) % GLYPHS.length; set(s, GLYPHS[i]); }, 200);
    });
    s.addEventListener('pointerleave', function () { clearInterval(timer); set(s, null); });
  }
})();
