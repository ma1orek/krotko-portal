// Krótko: odtwarzacz YouTube po kliknięciu, filtry i wyszukiwanie. Bez ciasteczek.
document.addEventListener('click', function (e) {
  var b = e.target.closest('.wlacz');
  if (!b) return;
  var id = b.getAttribute('data-yt');
  var f = document.createElement('iframe');
  f.src = 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&rel=0&modestbranding=1&playsinline=1';
  f.title = b.getAttribute('aria-label') || 'Film';
  f.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share';
  f.allowFullscreen = true;
  f.referrerPolicy = 'strict-origin-when-cross-origin';
  b.replaceWith(f);
  f.focus();
});

(function () {
  var filtr = 'wszystko', haslo = '';
  var przyciski = document.querySelectorAll('[data-filtr]');
  var pole = document.getElementById('szukaj');
  function odswiez() {
    document.querySelectorAll('[data-blok]').forEach(function (s) {
      var typ = s.getAttribute('data-blok');
      var widoczny = filtr === 'wszystko' || filtr === typ;
      var ile = 0;
      s.querySelectorAll('[data-szukaj]').forEach(function (k) {
        var ok = !haslo || k.getAttribute('data-szukaj').indexOf(haslo) > -1;
        k.classList.toggle('ukryj', !ok);
        if (ok) ile++;
      });
      s.classList.toggle('ukryj', !widoczny || (haslo && ile === 0));
    });
    var brak = document.getElementById('brak');
    if (brak) brak.hidden = !!document.querySelector('[data-blok]:not(.ukryj)');
  }
  przyciski.forEach(function (p) {
    p.addEventListener('click', function () {
      filtr = p.getAttribute('data-filtr');
      przyciski.forEach(function (q) { q.setAttribute('aria-pressed', q === p ? 'true' : 'false'); });
      odswiez();
    });
  });
  if (pole) pole.addEventListener('input', function () { haslo = pole.value.trim().toLowerCase(); odswiez(); });
})();

// Menu „Subskrybuj”: zamknij po kliknięciu obok albo klawiszem Esc.
(function () {
  var d = document.querySelector('details.sub');
  if (!d) return;
  document.addEventListener('click', function (e) { if (d.open && !d.contains(e.target)) d.open = false; });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') d.open = false; });
})();

// Pytania z najnowszych filmów w hero: zmieniają się co kilka sekund.
(function () {
  var okno = document.querySelector('.pytania-okno');
  if (!okno) return;
  var p = okno.querySelectorAll('a'), i = 0;
  if (p.length < 2 || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var stop = false;
  okno.addEventListener('mouseenter', function () { stop = true; });
  okno.addEventListener('mouseleave', function () { stop = false; });
  setInterval(function () {
    if (stop || document.hidden) return;
    p[i].classList.remove('jest'); p[i].classList.add('bylo');
    var stary = p[i];
    setTimeout(function () { stary.classList.remove('bylo'); }, 700);
    i = (i + 1) % p.length;
    p[i].classList.add('jest');
  }, 3600);
})();

// Taśma rolek: przewija się sama, zatrzymuje pod kursorem i przy dotyku.
(function () {
  var t = document.querySelector('.tasma-lista');
  if (!t || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  t.innerHTML += t.innerHTML.replace(/<a /g, '<a tabindex="-1" aria-hidden="true" ');
  t.classList.add('jedzie');
})();

// Duże kadry odsłaniają się raz, gdy wjeżdżają na ekran.
(function () {
  var el = document.querySelectorAll('.odslon');
  if (!el.length || !('IntersectionObserver' in window)) { el.forEach(function (e) { e.classList.add('widac'); }); return; }
  var io = new IntersectionObserver(function (w) {
    w.forEach(function (x) { if (x.isIntersecting) { x.target.classList.add('widac'); io.unobserve(x.target); } });
  }, { rootMargin: '0px 0px -12% 0px' });
  el.forEach(function (e) { io.observe(e); });
})();
