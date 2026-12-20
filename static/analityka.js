/* Krótko: Google Analytics 4, usługa „krotko.co (Fakty, Historia, Nauka Krótko)” (konto merarobots, G-HW3M3WBVV0, od 20.12.2026).
   Działa tylko po zgodzie z paska na dole strony. Przed zgodą i po odmowie do Google nie idzie żadne żądanie.
   Bez reklam: sygnały reklamowe i personalizacja są wyłączone na stałe. Decyzja leży w localStorage (krotko.ga = granted | denied).
   Zmiana decyzji: window.krotkoZgoda() (przycisk na stronie „Prywatność”). */
(function () {
  'use strict'
  if (window.krotkoGA) return
  window.krotkoGA = true
  var ID = 'G-HW3M3WBVV0', KEY = 'krotko.ga', W = window, D = document
  var onSite = location.hostname.replace(/^www\./, '') === 'krotko.co'
  var local = /^(?:localhost|127\.0\.0\.1)$/.test(location.hostname)
  function skip() {
    try {
      if (!(onSite || local) || navigator.webdriver || /bot|crawl|spider|headless|lighthouse/i.test(navigator.userAgent)) return true
      return W.top !== W.self
    } catch (e) { return true }
  }
  function choice() { try { return localStorage.getItem(KEY) } catch (e) { return null } }
  function save(v) { try { localStorage.setItem(KEY, v) } catch (e) {} }
  var loaded = false, bar = null
  function load() {
    if (loaded || !onSite) return
    loaded = true
    if (W.gtag && W['ga-disable-' + ID]) {
      W['ga-disable-' + ID] = false
      W.gtag('consent', 'update', {analytics_storage: 'granted'})
      return
    }
    W['ga-disable-' + ID] = false
    W.dataLayer = W.dataLayer || []
    W.gtag = function () { W.dataLayer.push(arguments) }
    W.gtag('consent', 'default', {ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied', analytics_storage: 'granted'})
    W.gtag('js', new Date())
    W.gtag('config', ID, {allow_google_signals: false, allow_ad_personalization_signals: false})
    var s = D.createElement('script')
    s.async = true
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + ID
    s.referrerPolicy = 'origin'
    D.head.appendChild(s)
  }
  function stop() {
    loaded = false
    if (W.gtag) W.gtag('consent', 'update', {analytics_storage: 'denied'})
    W['ga-disable-' + ID] = true
    try {
      D.cookie.split(';').forEach(function (c) {
        var n = c.split('=')[0].trim()
        if (/^_ga/.test(n)) ['', '; domain=.krotko.co', '; domain=krotko.co'].forEach(function (d) { D.cookie = n + '=; Max-Age=0; path=/' + d })
      })
    } catch (e) {}
  }
  function dzial() { var m = /^\/(fakty|historia|nauka)\//.exec(location.pathname); return m ? m[1] : 'glowna' }
  function event(name, params) {
    if (!loaded || choice() !== 'granted' || W['ga-disable-' + ID] || !W.gtag) return
    params = params || {}
    params.dzial = dzial()
    W.gtag('event', name, params)
  }
  /* kliknięcia: film na YouTube, kanał, subskrypcja, odtwarzanie w portalu */
  D.addEventListener('click', function (e) {
    var el = e.target && e.target.closest && e.target.closest('a[href],button,[data-youtube]')
    if (!el) return
    var href = el.getAttribute('href') || ''
    if (/sub_confirmation=1/.test(href)) event('krotko_subskrypcja', {link_url: href.split('?')[0]})
    else if (/youtube\.com\/(watch|shorts\/)|youtu\.be\//.test(href)) event('krotko_film_youtube', {link_url: href.replace(/&.*$/, '')})
    else if (/youtube\.com\/@/.test(href)) event('krotko_kanal_youtube', {link_url: href.split('?')[0]})
    else if (/^Odtwórz|^Odtwarzaj|rozdzia/i.test(el.getAttribute('aria-label') || '') || el.hasAttribute('data-youtube')) event('krotko_odtworz')
  }, {capture: true, passive: true})
  W.addEventListener('storage', function (e) {
    if (e.key && e.key !== KEY) return
    if (choice() !== 'granted') { if (loaded) stop() }
    else if (!loaded && !skip()) { close(); load() }
  })
  function close() { if (bar) { bar.remove(); bar = null } }
  function button(label, primary, fn) {
    var b = D.createElement('button')
    b.type = 'button'
    b.textContent = label
    b.style.cssText = 'cursor:pointer;font:700 15px system-ui,sans-serif;border-radius:99px;padding:9px 16px;border:2px solid #101114;' +
      (primary ? 'background:#101114;color:#fff' : 'background:#fff;color:#101114')
    b.addEventListener('click', fn)
    return b
  }
  function show() {
    close()
    bar = D.createElement('div')
    bar.setAttribute('role', 'region')
    bar.setAttribute('aria-label', 'Google Analytics')
    bar.style.cssText = 'position:fixed;z-index:2147483000;left:12px;right:12px;bottom:12px;max-width:760px;margin:0 auto;box-sizing:border-box;' +
      'display:flex;flex-wrap:wrap;align-items:center;gap:10px 14px;padding:14px 16px;border-radius:18px;background:#fcfbf8;color:#101114;' +
      'border:2px solid #101114;box-shadow:0 6px 24px #0003;font:500 15px/1.4 system-ui,sans-serif'
    var p = D.createElement('p')
    p.style.cssText = 'margin:0;flex:1 1 300px'
    p.textContent = 'Czy możemy mierzyć w Google Analytics odwiedziny i kliknięcia w filmy? Bez reklam i bez ciasteczek reklamowych. '
    var a = D.createElement('a')
    a.href = '/prywatnosc/#analityka'
    a.textContent = 'Więcej'
    a.style.cssText = 'color:#e3342f'
    p.appendChild(a)
    var row = D.createElement('div')
    row.style.cssText = 'display:flex;flex-wrap:wrap;gap:8px'
    row.appendChild(button('Zgadzam się', true, function () { save('granted'); close(); load() }))
    row.appendChild(button('Nie zgadzam się', false, function () { save('denied'); close(); stop() }))
    bar.appendChild(p)
    bar.appendChild(row)
    D.body.appendChild(bar)
  }
  W.krotkoZgoda = function () { if (!skip()) show() }
  if (skip()) return
  function start() {
    var c = choice()
    if (c === 'granted') { load(); return }
    if (c === 'denied') return
    show()
  }
  if (D.body) start(); else D.addEventListener('DOMContentLoaded', start)
})()
