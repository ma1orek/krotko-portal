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
