/* Floating Menu button: opens the full-screen menu as a modal dialog
   (focus stays inside it, Esc closes it); clicking a link closes it too. */
(function () {
  var btn = document.querySelector('.menu-btn'), menu = document.getElementById('site-menu');
  if (!btn || !menu || !menu.showModal) return;
  btn.addEventListener('click', function () { menu.showModal(); });
  menu.querySelector('.menu-close').addEventListener('click', function () { menu.close(); });
  menu.querySelectorAll('.site-menu-links a').forEach(function (a) { a.addEventListener('click', function () { menu.close(); }); });
  menu.addEventListener('close', function () { btn.focus(); });
})();
