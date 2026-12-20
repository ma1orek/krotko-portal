/* Krótko. Opcjonalne ulepszenia serwisu, bez zależności i bez analityki. */
(() => {
  'use strict';
  const root = document.documentElement;
  const one = (selector, node = document) => node.querySelector(selector);
  const all = (selector, node = document) => [...node.querySelectorAll(selector)];
  const base = root.dataset.base;
  const channels = { nauka: 'Nauka Krótko', historia: 'Historia Krótko', fakty: 'Fakty Krótko' };
  const names = { film: 'Film', rolka: 'Rolka', tekst: 'Artykuł' };
  const avoidMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const motion = () => avoidMotion.matches ? 'instant' : 'smooth';
  const normalize = value => String(value || '').toLocaleLowerCase('pl').replace(/ł/g, 'l')
    .normalize('NFD').replace(/\p{M}/gu, '').replace(/[^a-z0-9]+/g, ' ').trim();
  const tokens = value => {
    const terms = [...new Set(normalize(value).split(' ').filter(Boolean))];
    const main = terms.filter(word => !['w', 'i', 'o', 'a', 'z', 'na', 'do'].includes(word));
    return main.length ? main : terms;
  };
  const includesWord = (text, word) => word.length <= 2 ? (' ' + text + ' ').includes(' ' + word + ' ') : text.includes(word);
  const matches = (text, words) => words.every(w => includesWord(text, w));
  const matchingChapter = (entry, words) => entry && words.length && !matches(entry.first, words)
    ? entry.chapters.find(ch => matches(ch.words, words)) : null;
  const countText = n => {
    const few = n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14);
    return n + (n === 1 ? ' wynik' : few ? ' wyniki' : ' wyników');
  };
  const timeLabel = sec => {
    const two = n => String(n).padStart(2, '0');
    const min = Math.floor(sec / 60) % 60;
    return (sec >= 3600 ? Math.floor(sec / 3600) + ':' + two(min) : min) + ':' + two(sec % 60);
  };
  const node = (tag, cls, value) => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (value !== undefined) el.textContent = value;
    return el;
  };
  const icon = key => {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    const use = document.createElementNS(ns, 'use');
    svg.setAttribute('class', 'ico ico-' + key);
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('width', 20);
    svg.setAttribute('height', 20);
    use.setAttribute('href', '#i-' + key);
    svg.append(use);
    return svg;
  };
  const by = dz => {
    const el = node('span', 'by dz-' + dz);
    el.append(node('i'), channels[dz]);
    return el;
  };
  const thumb = (p, cls) => {
    if (!p.pic) return node('span', 'fallback', 'Krótko');
    const im = node('img', cls);
    im.alt = '';
    im.width = p.typ === 'rolka' ? 405 : 640;
    im.height = p.typ === 'rolka' ? 720 : 360;
    im.loading = 'lazy';
    im.decoding = 'async';
    im.src = base + p.pic;
    return im;
  };
  let toastTimer;
  function notify(message) {
    const toast = one('.toast');
    toast.textContent = message;
    toast.classList.add('on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.classList.remove('on');
      toast.textContent = '';
    }, 3100);
  }

  // Wczytuj słownik dopiero po użyciu wyszukiwarki lub otwarciu niepustej listy zakładek.
  let corpus;
  let pending;
  async function getIndex() {
    if (corpus) return corpus;
    if (!pending) {
      pending = fetch(root.dataset.index, { credentials: 'omit', mode: 'same-origin' })
        .then(response => {
          if (!response.ok) throw new Error('Brak indeksu');
          return response.json();
        }).then(entries => {
          corpus = new Map();
          for (const p of entries) {
            if (!/^\/[-a-z0-9_]+\/[-a-z0-9_]+\/$/.test(p.url) ||
                !(p.typ in names) || !(p.dz in channels)) continue;
            const first = normalize(p.title);
            const details = normalize([channels[p.dz], names[p.typ], p.desc].join(' '));
            const chapters = (p.chapters || []).map(([start, title]) => ({ start, title, words: normalize(title) }));
            const txt = [first, details, ...chapters.map(c => c.words), p.text].join(' ');
            corpus.set(p.url, { ...p, first, details, chapters, txt });
          }
          return corpus;
        }).finally(() => { pending = null; });
    }
    return pending;
  }
  function rank(words, entry) {
    if (!words.length) return 1;
    if (!entry || !matches(entry.txt, words)) return 0;
    const phrase = words.join(' ');
    let score = entry.first === phrase ? 300 : entry.first.includes(phrase) ? 106 : 1;
    for (const word of words) {
      if (includesWord(entry.first, word)) score += 21;
      if (entry.first.split(' ').includes(word)) score += 12;
      if (includesWord(entry.details, word)) score += 6;
      if (entry.chapters.some(c => includesWord(c.words, word))) score += 8;
    }
    return score;
  }

  // Lista lokalna. Czytanie nie zakłada ani konta, ani nowego wpisu w localStorage.
  const key = 'krotko.zapisane.v1';
  function savedPaths() {
    try {
      const paths = JSON.parse(localStorage.getItem(key) || '[]');
      return Array.isArray(paths) ? [...new Set(paths.filter(v => typeof v === 'string'))] : [];
    } catch { return []; }
  }
  let saved = savedPaths();
  function markAll() {
    one('.saved-nav i').hidden = !saved.length;
    all('[data-save]').forEach(button => {
      const on = saved.includes(button.dataset.save);
      button.setAttribute('aria-pressed', String(on));
      button.title = on ? 'Usuń z zapisanych' : 'Zapisz na później';
      const label = one('span', button);
      const caption = on && label ? 'Zapisano' : 'Zapisz';
      if (label) label.textContent = caption;
      button.setAttribute('aria-label', caption + ', ' + button.dataset.label);
    });
  }
  let refreshSaved;
  function toggleSaved(button) {
    const path = button.dataset.save;
    const prev = savedPaths();
    const on = !prev.includes(path);
    const next = on ? [path, ...prev] : prev.filter(p => p !== path);
    try {
      if (next.length) localStorage.setItem(key, JSON.stringify(next));
      else localStorage.removeItem(key);
      saved = next;
    } catch {
      notify('Przeglądarka zablokowała zapis. Sprawdź ustawienia pamięci witryny.');
      return;
    }
    markAll();
    if (refreshSaved) refreshSaved(button);
    notify(on ? 'Dodano do zapisanych' : 'Usunięto z zapisanych');
  }
  function savedCard(p) {
    const card = node('article', 'card lista ' + p.typ);
    card.dataset.item = p.url;
    const cover = node('div', 'cover');
    if (p.typ === 'rolka') cover.append(thumb(p, 'echo'));
    cover.append(thumb(p, p.typ === 'rolka' ? 'still' : ''));
    if (p.duration) cover.append(node('span', 'length', p.duration));
    const body = node('div', 'card-body');
    const meta = node('div', 'meta');
    meta.append(by(p.dz), node('span', '', names[p.typ]), node('span', 'when', p.when));
    const heading = node('h2');
    const link = node('a', '', p.title);
    link.href = base + p.url;
    heading.append(link);
    body.append(meta, heading, node('p', '', p.desc));
    const save = node('button', 'save icon-btn');
    save.type = 'button';
    save.dataset.save = p.url;
    save.dataset.label = p.title;
    save.append(icon('zapisz'));
    card.append(cover, body, save);
    return card;
  }

  // Menu, obsługa klawiatury i wyszukiwanie z każdego widoku.
  const menus = all('.drop');
  function closeMenus(except) {
    menus.forEach(item => { if (!item.contains(except)) item.open = false; });
  }
  document.addEventListener('focusin', e => closeMenus(e.target));
  document.addEventListener('click', e => {
    closeMenus(e.target);
    const button = e.target.closest('[data-save]');
    if (button) toggleSaved(button);
  });
  const finder = one('#finder');
  const field = one('#fraza');
  const line = one('.find-state');
  const list = one('.find-list');
  const more = one('.find-all');
  let generation = 0;
  let returnTo;
  function result(p, words) {
    const row = node('li');
    const link = node('a');
    const chapter = matchingChapter(p, words);
    link.href = base + p.url + (chapter ? '?t=' + chapter.start : '');
    const image = node('div', 'result-img');
    image.append(thumb(p));
    const body = node('div');
    const meta = node('small');
    meta.append(by(p.dz), names[p.typ] + (p.duration ? ' · ' + p.duration : ''));
    body.append(meta, node('strong', '', p.title));
    if (chapter) body.append(node('span', 'excerpt', timeLabel(chapter.start) + ' · ' + chapter.title));
    link.append(image, body, icon('prawo'));
    row.append(link);
    return row;
  }
  async function suggest() {
    const seq = ++generation;
    const query = field.value.trim();
    const words = tokens(query);
    more.href = base + '/szukaj/' + (query ? '?q=' + encodeURIComponent(query) : '');
    more.replaceChildren(query ? 'Pokaż wszystkie wyniki' : 'Przeglądaj katalog', icon('dalej'));
    if (!corpus) line.textContent = 'Wczytuję katalog…';
    try {
      const allEntries = await getIndex();
      if (seq !== generation || !finder.open) return;
      const scored = [];
      for (const p of allEntries.values()) {
        const score = rank(words, p);
        if (score) scored.push({ p, score });
      }
      scored.sort((a, b) => b.score - a.score);
      // Ten sam tytuł może mieć rolka i artykuł. Każdy ma osobny adres i etykietę.
      const selected = scored.slice(0, 5);
      list.replaceChildren(...selected.map(({ p }) => result(p, words)));
      line.textContent = !words.length ? 'Najnowsze w Krótko' :
        (scored.length ? countText(scored.length) : 'Brak wyników. Spróbuj krótszego hasła.');
      if (!scored.length) {
        more.href = base + '/szukaj/';
        more.replaceChildren('Przeglądaj katalog', icon('dalej'));
      }
    } catch {
      if (seq === generation) {
        line.textContent = 'Nie udało się pobrać spisu. W katalogu możesz szukać po tytułach.';
        list.replaceChildren();
      }
    }
  }
  function openFinder(el) {
    if (finder.open) return;
    closeMenus();
    returnTo = el;
    field.value = one('#szukaj')?.value || '';
    finder.showModal();
    field.focus();
    field.select();
    suggest();
  }
  if (typeof finder.showModal === 'function') {
    all('[data-find]').forEach(el => el.addEventListener('click', e => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button) return;
      e.preventDefault();
      openFinder(el);
    }));
    one('[data-close]', finder).addEventListener('click', () => finder.close());
    finder.addEventListener('close', () => {
      generation++;
      list.replaceChildren();
      returnTo?.focus({ preventScroll: true });
    });
    finder.addEventListener('click', e => {
      if (e.target !== finder) return;
      const rect = finder.getBoundingClientRect();
      if (e.clientX < rect.left || e.clientX > rect.right || e.clientY < rect.top || e.clientY > rect.bottom) finder.close();
    });
    field.addEventListener('input', suggest);
    finder.addEventListener('keydown', e => {
      if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
      const steps = [field, ...all('.find-list a'), more];
      const i = steps.indexOf(document.activeElement);
      if (i < 0) return;
      e.preventDefault();
      steps[(i + (e.key === 'ArrowDown' ? 1 : -1) + steps.length) % steps.length].focus();
    });
    document.addEventListener('keydown', e => {
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || e.isComposing || finder.open) return;
      if (e.key === 'Escape') {
        const open = menus.find(m => m.open);
        if (open) one('summary', open).focus();
        closeMenus();
      }
      if (e.key === '/' && !e.target.closest('input,textarea,select,[contenteditable]')) {
        e.preventDefault();
        openFinder(document.activeElement === document.body ? one('[data-find]') : document.activeElement);
      }
    });
  }


  function catalog(view) {
    const form = one('.filters', view);
    const field = one('[name=q]', form);
    const sort = one('[name=sort]', form);
    const channel = one('[name=kanal]', form);
    const chips = all('[data-type]', view);
    const list = one('#wyniki', view);
    const count = one('.counter [role=status]', view);
    const clear = all('[data-reset]', view);
    const more = one('.more', view);
    const empty = one('.empty', view);
    const first = one('.start', view);
    const error = one('.err', view);
    const isSaved = view.dataset.view === 'saved';
    const pageSize = Number(view.dataset.page);
    const preferred = sort.value;
    let kind = '';
    let page = 1;
    let current = [];
    let ticket = 0;
    let previousOrder = '';
    const staticItems = all('[data-item]', list).map(el => ({
      url: el.dataset.item, typ: el.dataset.kind, dz: el.dataset.channel,
      stamp: +el.dataset.date, views: +el.dataset.views, sec: +el.dataset.duration,
      el, fallback: normalize(all('h2, p, .meta', el).map(n => n.textContent).join(' '))
    }));
    let items = staticItems;

    function sync(mode) {
      const url = new URL(location.href);
      const params = url.searchParams;
      const state = {
        q: field.value.trim(),
        kanal: channel?.value || '',
        typ: kind,
        sort: sort.value === preferred ? '' : sort.value,
        strona: page === 1 ? '' : page
      };
      for (const [k,v] of Object.entries(state)) {
        if (v) params.set(k, v);
        else params.delete(k);
      }
      url.hash = '';
      if (mode && url.href !== location.href) history[mode + 'State'](null, '', url);
    }
    function describeSort() {
      if (!isSaved) sort.options[0].textContent = tokens(field.value).length ? 'Najtrafniejsze' : 'Od najnowszych';
    }
    function readUrl() {
      const params = new URLSearchParams(location.search);
      field.value = (params.get('q') || '').slice(0, field.maxLength);
      const canChoose = (select, value) => [...select.options].some(opt => opt.value === value);
      sort.value = canChoose(sort, params.get('sort')) ? params.get('sort') : preferred;
      if (channel) channel.value = canChoose(channel, params.get('kanal')) ? params.get('kanal') : '';
      kind = chips.some(c => c.dataset.type === params.get('typ')) ? params.get('typ') : '';
      page = Math.max(1, Math.min(5000, parseInt(params.get('strona'), 10) || 1));
      describeSort();
    }
    function render(focusNew) {
      const start = (page - 1) * pageSize;
      const shown = current.slice(0, page * pageSize);
      const selected = new Set(shown.map(p => p.el));
      const order = shown.map(row => row.url).join(',');
      if (order !== previousOrder) {
        const keep = document.activeElement;
        for (const p of items) p.el.hidden = !selected.has(p.el);
        // Przesuwamy tylko elementy, których kolejność rzeczywiście się zmieniła.
        let ref = list.firstElementChild;
        for (const p of shown) {
          if (p.el === ref) ref = ref.nextElementSibling;
          else list.insertBefore(p.el, ref);
        }
        if (keep && keep !== document.body && document.activeElement !== keep && keep.isConnected) keep.focus({ preventScroll: true });
        previousOrder = order;
      } else if (!shown.length) {
        for (const p of items) p.el.hidden = true;
      }
      const noSaved = isSaved && !items.length;
      if (first) first.hidden = !noSaved;
      empty.hidden = noSaved || !!current.length;
      more.hidden = current.length <= shown.length;
      clear[0].hidden = !(field.value || channel?.value || kind || sort.value !== preferred);
      count.textContent = countText(current.length) + (more.hidden ? '' : ' · pokazano ' + shown.length);
      chips.forEach(chip => chip.setAttribute('aria-pressed', String(kind === chip.dataset.type)));
      if (focusNew) {
        const link = shown[start]?.el.querySelector('h2 a');
        if (link) {
          link.focus({ preventScroll: true });
          shown[start].el.scrollIntoView({ behavior: motion(), block: 'start' });
        }
      }
      view.classList.add('loaded');
    }
    async function filter(mode, resetPage = false) {
      const req = ++ticket;
      const words = tokens(field.value);
      let index;
      describeSort();
      error.hidden = true;
      if (words.length || (isSaved && saved.length)) {
        try {
          if (!corpus) count.textContent = 'Szukam…';
          index = corpus || await getIndex();
        } catch {
          if (req !== ticket) return;
          error.hidden = false;
          error.textContent = isSaved ? 'Nie udało się pobrać tytułów. Zakładki pozostają w tej przeglądarce. Odśwież stronę, aby spróbować ponownie.' :
            'Wyszukuję po tytule i opisie. Nie udało się wczytać pełnego spisu.';
          if (isSaved) return;
        }
      }
      if (req !== ticket) return;
      if (isSaved) {
        items = saved.map(url => index?.get(url)).filter(Boolean).map(p => ({ ...p, el: savedCard(p) }));
        list.replaceChildren(...items.map(p => p.el));
        previousOrder = '';
        markAll();
      }
      current = [];
      for (const p of items) {
        if (channel?.value && channel.value !== p.dz) continue;
        if (kind && kind !== p.typ) continue;
        const entry = index?.get(p.url);
        p.score = words.length && !index ? Number(matches(p.fallback, words)) : rank(words, entry);
        const chapter = matchingChapter(entry, words);
        if (chapter || p.chapter) {
          const link = one('h2 a', p.el);
          one('.clip-tag', p.el)?.remove();
          link.href = base + p.url + (chapter ? '?t=' + chapter.start : '');
          if (chapter) {
            const tag = node('span', 'clip-tag', timeLabel(chapter.start) + ' · ' + chapter.title);
            link.append(tag);
          }
          p.chapter = chapter;
        }
        if (p.score) current.push(p);
      }
      switch (sort.value) {
        case 'popularne': current.sort((a,b) => b.views - a.views || b.stamp - a.stamp); break;
        case 'stare': current.sort((a,b) => a.stamp - b.stamp); break;
        case 'krotkie': current.sort((a,b) => (a.sec || Infinity) - (b.sec || Infinity)); break;
        case 'nowe': current.sort((a,b) => b.score - a.score || b.stamp - a.stamp); break;
      }
      page = resetPage ? 1 : Math.max(1, Math.min(page, Math.ceil(current.length / pageSize)));
      sync(mode);
      render(false);
    }
    form.addEventListener('submit', e => {
      e.preventDefault();
      filter('replace', true);
    });
    let debounce;
    field.addEventListener('input', () => {
      clearTimeout(debounce);
      debounce = setTimeout(() => filter('replace', true), 105);
    });
    form.addEventListener('change', e => {
      if (e.target.tagName === 'SELECT') filter('push', true);
    });
    chips.forEach(chip => chip.addEventListener('click', () => {
      kind = chip.dataset.type;
      filter('push', true);
    }));
    clear.forEach(btn => btn.addEventListener('click', () => {
      field.value = '';
      kind = '';
      if (channel) channel.value = '';
      sort.value = preferred;
      filter('push', true);
      field.focus();
    }));
    one('[data-more]', more).addEventListener('click', () => {
      page++;
      sync('replace');
      render(true);
    });
    addEventListener('popstate', () => {
      clearTimeout(debounce);
      readUrl();
      filter();
    });
    if (isSaved) {
      refreshSaved = async button => {
        const i = current.findIndex(p => p.el.contains(button));
        await filter('replace');
        if (button) {
          const el = current[Math.min(i, current.length - 1)]?.el;
          if (el) one('[data-save]', el).focus({ preventScroll: true });
          else if (!first.hidden) one('a', first).focus();
          else field.focus();
        }
      };
    }
    readUrl();
    filter();
  }

  function syncSaved() {
    saved = savedPaths();
    markAll();
    if (refreshSaved) refreshSaved();
  }
  addEventListener('storage', e => { if (!e.key || e.key === key) syncSaved(); });
  addEventListener('pageshow', e => { if (e.persisted) syncSaved(); });

  function bindTheater(theater) {
    const slides = all('.slide', theater);
    const dots = all('.tick', theater);
    const meter = one('.meter b', theater);
    let at = 0;
    const show = dir => {
      at = (at + dir + slides.length) % slides.length;
      one('.slides', theater).classList.add('changed');
      slides.forEach((s,i) => { s.hidden = i !== at; });
      dots.forEach((dot,i) => dot.classList.toggle('on', i === at));
      meter.textContent = String(at + 1).padStart(2, '0');
      one('[role=status]', theater).textContent = (at + 1) + ' z ' + slides.length + '. ' + one('h2', slides[at]).textContent;
    };
    all('[data-slide]', theater).forEach(btn => btn.addEventListener('click', () => show(Number(btn.dataset.slide))));
    theater.addEventListener('keydown', e => {
      if (!['ArrowRight','ArrowLeft'].includes(e.key)) return;
      e.preventDefault();
      const direction = e.key === 'ArrowRight' ? 1 : -1;
      show(direction);
      if (!e.target.closest('.pager')) one('a', slides[at]).focus({ preventScroll: true });
    });
    let start;
    theater.addEventListener('touchstart', e => {
      start = e.touches.length === 1 ? e.touches[0] : null;
    }, { passive: true });
    theater.addEventListener('touchend', e => {
      if (!start || !e.changedTouches.length) return;
      const dx = e.changedTouches[0].clientX - start.clientX;
      const dy = e.changedTouches[0].clientY - start.clientY;
      if (Math.abs(dx) > 60 && Math.abs(dx) > 1.65 * Math.abs(dy)) show(dx > 0 ? -1 : 1);
      start = null;
    }, { passive: true });
  }
  function bindStrip(strip) {
    const buttons = all('[data-scroll]', strip.parentElement);
    const sync = () => {
      for (const el of buttons) {
        el.disabled = Number(el.dataset.scroll) < 0 ? strip.scrollLeft < 2 :
          strip.scrollLeft + strip.clientWidth >= strip.scrollWidth - 2;
      }
    };
    const step = dir => {
      const amount = (strip.firstElementChild?.getBoundingClientRect().width || 150) + parseFloat(getComputedStyle(strip).columnGap);
      strip.scrollBy({ left: Math.max(1, Math.floor((strip.clientWidth+10) / amount)) * amount * dir, behavior: motion() });
    };
    buttons.forEach(el => el.addEventListener('click', () => step(+el.dataset.scroll)));
    strip.addEventListener('scroll', sync, { passive: true });
    if ('ResizeObserver' in window) new ResizeObserver(sync).observe(strip);
    sync();
  }


  // Samo otwarcie adresu ?t=… ustawia plakat. Połączenie z YouTube wymaga gestu.
  function playback(frame) {
    const embed = frame.getAttribute('src');
    const yt = frame.dataset.youtube;
    const external = one('.external-yt');
    const chosen = one('.chosen-time');
    const privacy = one('.privacy > span');

    const duration = Number(frame.dataset.duration);
    const chapters = all('[data-clip]');
    const title = one('.movie-title h1').textContent;
    let active = false;
    const offset = () => {
      const t = new URL(location.href).searchParams.get('t');
      if (!/^\d{1,6}$/.test(t || '')) return 0;
      const sec = Number(t);
      return duration && sec >= duration ? 0 : sec;
    };
    function poster() {
      if (active) return;
      const link = frame.contentDocument?.getElementById('start');
      if (!link) return;
      const sec = offset();
      const label = sec ? 'Odtwórz od ' + timeLabel(sec) : 'Odtwórz film';
      frame.title = label + ', ' + title;
      link.setAttribute('aria-label', frame.title);
      link.href = external.href;
      one('b', link).hidden = !sec;
      one('b', link).textContent = sec ? timeLabel(sec) : '';
      link.onclick = e => {
        if (e.metaKey || e.ctrlKey || e.altKey || e.shiftKey || e.button) return;
        e.preventDefault();
        play(offset());
      };
    }
    function update() {
      const sec = offset();
      const url = new URL(yt);
      if (sec) url.searchParams.set('t', sec + 's');
      external.href = url.href;
      const label = sec ? 'Otwórz na YouTube od ' + timeLabel(sec) : 'Otwórz na YouTube';
      one('span', external).textContent = (active ? 'Brak obrazu? ' : '') + label;
      external.classList.toggle('alternate', active);
      // Nie ponawiaj połączenia automatycznie. Osadzony odtwarzacz może milczeć
      // nawet po odpowiedzi HTTP 200. Widz sam wybiera ponowny start lub inny odtwarzacz.
      if (active && privacy.querySelector('a')) privacy.textContent = 'Odtwarzacz YouTube w trybie zwiększonej prywatności.';
      let current;
      if (new URL(location.href).searchParams.has('t') || active) {
        current = chapters.filter(c => Number(c.dataset.clip) <= sec).at(-1);
      }
      for (const c of chapters) {
        if (c === current) c.setAttribute('aria-current', 'location');
        else c.removeAttribute('aria-current');
      }
      if (current) {
        const container = current.closest('ol');
        const rect = container.getBoundingClientRect();
        const item = current.getBoundingClientRect();
        if (item.bottom > rect.bottom || item.top < rect.top) container.scrollTop += item.top - rect.top - 10;
      }
      chosen.hidden = !sec;
      if (sec) {
        const part = current ? ' · ' + one('b', current).textContent : '';
        one('[role=status]', chosen).textContent = 'Wybrano ' + timeLabel(sec) + part;
      }
      poster();
    }
    function play(sec) {
      const src = new URL(embed);
      src.searchParams.set('autoplay', '1');
      src.searchParams.set('rel', '0');
      src.searchParams.set('playsinline', '1');
      if (sec) src.searchParams.set('start', sec);
      active = true;
      // Zmiana src działającej ramki dodałaby drugi wpis w historii obok ?t=.
      // Nowy odtwarzacz zaczyna własną historię pod adresem wybranym przez widza.
      const hadFocus = document.activeElement === frame;
      const next = frame.cloneNode(false);
      next.title = 'YouTube, ' + title;
      next.removeAttribute('srcdoc');
      next.src = src.href;
      frame.replaceWith(next);
      frame = next;
      if (hadFocus) frame.focus({ preventScroll: true });
      update();
    }
    frame.addEventListener('load', poster);
    update();
    const source = new URL(yt);
    for (const link of all('.movie-text a[href]')) {
      const target = new URL(link.href);
      const start = target.searchParams.get('t');
      if (target.origin !== source.origin || target.pathname !== '/watch' ||
          !source.searchParams.get('v') || target.searchParams.get('v') !== source.searchParams.get('v') ||
          !/^\d{1,6}s?$/.test(start || '')) continue;
      const sec = parseInt(start, 10);
      if (duration && sec >= duration) continue;
      link.dataset.jump = sec;
      link.dataset.local = location.pathname + '?t=' + sec;
    }
    const paragraphs = all('a[data-jump]');
    for (const link of paragraphs) link.href = link.dataset.local;
    [...chapters, ...paragraphs].forEach(el => el.addEventListener('click', e => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.shiftKey || e.button) return;
      e.preventDefault();
      if (location.href !== el.href) history.pushState(null, '', el.href);
      lastSearch = location.search;
      play(Number(el.dataset.clip ?? el.dataset.jump));
      const rect = frame.getBoundingClientRect();
      if (rect.top < one('.mast').offsetHeight || rect.bottom > innerHeight) {
        frame.scrollIntoView({ block: 'start', behavior: motion() });
      }
      if (!e.detail) frame.focus({ preventScroll: true });
    }));
    let lastSearch = location.search;
    one('[data-from-start]').addEventListener('click', () => {
      const url = new URL(location.href);
      url.searchParams.delete('t');
      url.hash = '';
      history.pushState(null, '', url);
      lastSearch = location.search;
      play(0);
      frame.focus({ preventScroll: true });
    });
    addEventListener('popstate', () => {
      if (active && location.search !== lastSearch) play(offset());
      else update();
      lastSearch = location.search;
    });
  }
  function findInFilm(box) {
    const field = one('input', box);
    const clear = one('button', box);
    const feedback = one('[role=status]', box);
    const nodes = all('.type > p > span', box.parentElement);
    const entries = nodes.map(node => {
      const raw = node.textContent;
      return { node, raw, simple: normalize(raw) };
    });
    let last = '';
    function render() {
      const value = field.value;
      clear.hidden = !value;
      if (value === last) return;
      last = value;
      const terms = tokens(value);
      let found = 0;
      for (const { node, raw, simple } of entries) {
        const match = terms.every(t => includesWord(simple, t));
        node.parentNode.hidden = !match;
        if (!match) continue;
        found++;
        if (!terms.length) {
          if (node.childElementCount) node.textContent = raw;
          continue;
        }
        // Zachowaj oryginalną interpunkcję, polskie znaki i znaczniki czasu.
        const part = document.createDocumentFragment();
        let pos = 0;
        for (const word of raw.matchAll(/[\p{Letter}\p{Number}\p{Mark}]+/gu)) {
          const lit = normalize(word[0]);
          if (!terms.some(t => includesWord(lit, t))) continue;
          const mark = document.createElement('mark');
          mark.textContent = word[0];
          part.append(raw.slice(pos, word.index), mark);
          pos = word.index + word[0].length;
        }
        part.append(raw.slice(pos));
        node.replaceChildren(part);
      }
      feedback.textContent = terms.length ? (found ? 'Pasujące akapity ' + found + ' z ' + entries.length : 'Brak wyników. Spróbuj krótszego słowa.') : '';
    }
    function reset() {
      field.value = '';
      render();
      field.focus();
    }
    clear.addEventListener('click', reset);
    field.addEventListener('input', render);
    field.addEventListener('keydown', e => {
      if (e.key === 'Escape' && field.value) {
        e.preventDefault();
        reset();
      }
    });
    box.hidden = false;
    render();
  }
  all('.search-text').forEach(findInFilm);
  function showTranscript() {
    const details = one('#zapis');
    if (location.hash === '#zapis' && details) details.open = true;
  }
  all('[data-transcript]').forEach(link => link.addEventListener('click', () => { one('#zapis').open = true; }));
  addEventListener('hashchange', showTranscript);
  showTranscript();
  all('[data-copy]').forEach(btn => btn.addEventListener('click', async () => {
    const url = new URL(location.href);
    const sec = url.searchParams.get('t');
    url.search = '';
    if (sec && /^\d{1,6}$/.test(sec)) url.searchParams.set('t', sec);
    url.hash = '';
    try {
      await navigator.clipboard.writeText(url.href);
      notify(sec ? 'Skopiowano link do rozdziału' : 'Skopiowano link');
    } catch {
      const group = btn.parentElement;
      const fallback = one('.copy-field', group) || node('input', 'copy-field');
      fallback.setAttribute('aria-label', 'Link do skopiowania');
      fallback.readOnly = true;
      fallback.value = url.href;
      group.append(fallback);
      fallback.focus();
      fallback.select();
      fallback.onblur = () => fallback.remove();
      notify('Zaznaczyliśmy adres. Skopiuj go ręcznie.');
    }
  }));

  // Obliczenia pokazują zależności występujące w tekstach. Treść działa również bez skryptów.
  const polish = new Intl.NumberFormat('pl-PL', { useGrouping: 'always', maximumFractionDigits: 4 });
  const fmt = n => polish.format(n);
  const twelfth = one('#dwunasty');
  if (twelfth) {
    const fig = twelfth.closest('figure');
    const presets = all('[data-start]', fig);
    const seconds = tenths => (tenths / 10).toFixed(1).replace('.', ',') + ' s';
    function flash() {
      const dt = +twelfth.value;
      const t = seconds(10 + dt);
      twelfth.setAttribute('aria-valuetext', t);
      one('output', fig).textContent = t;
      for (const button of presets) button.setAttribute('aria-pressed', String(dt === +button.dataset.start));
      one('.beam i', fig).style.left = (2 + dt) / 12 * 100 + '%';
      const msg = dt < 4
        ? 'Tak. Do przekroczenia horyzontu zostało ' + seconds(4 - dt) + '. Błysk może jeszcze dotrzeć do stacji.'
        : dt === 4 ? 'Nie. Na samym horyzoncie nawet światło wysłane prosto w stronę stacji już jej nie dosięgnie.'
          : 'Nie. Jabłko przekroczyło horyzont ' + seconds(dt - 4) + ' wcześniej. Światło nie wydostanie się na zewnątrz.';
      one('#kiedy strong', fig).textContent = seconds(120 + dt);
      one('#kiedy span', fig).textContent = msg;
    }
    twelfth.addEventListener('input', flash);
    for (const button of presets) button.addEventListener('click', () => {
      twelfth.value = button.dataset.start;
      flash();
    });
    flash();
  }
  const journey = one('#sekundy');
  if (journey) {
    const fig = journey.closest('figure');
    const change = () => {
      const sec = +journey.value;
      const value = Math.floor(sec / 60) + ' min ' + (sec % 60) + ' s';
      one('output', fig).textContent = value;
      one('.light-names strong', fig).textContent = fmt(sec * .3) + ' mln km';
      one('.voyage', fig).style.setProperty('--odl', (sec / 5) + '%');
      journey.setAttribute('aria-valuetext', value + ', ' + fmt(sec * .3) + ' mln km');
    };
    journey.addEventListener('input', change);
  }
  const salary = one('#pensja');
  if (salary) {
    const fig = salary.closest('figure');
    salary.addEventListener('input', () => {
      const last = +salary.value;
      const avg = (5 + 6 + 7 + 8 + last) / 5;
      const lastLabel = last + ' tys. zł';
      one('output', fig).textContent = lastLabel;
      one('[data-mean]', fig).textContent = fmt(avg) + ' tys. zł';
      salary.setAttribute('aria-valuetext', lastLabel + ', średnia ' + fmt(avg) + ' tys. zł');
      one('.plot span:last-of-type', fig).style.setProperty('--h', (last * 2.5) + '%');
      one('.plot span:last-of-type b', fig).textContent = last;
      one('.plot', fig).style.setProperty('--avg', (avg * 2.5) + '%');
    });
  }
  const old = one('#stare');
  if (old) {
    old.disabled = false;
    const change = () => {
      const num = old.value.replace(/\s+/g,'');
      const valid = /^\d{1,13}$/.test(num);
      const value = valid ? fmt(Number(num) / 10000) + ' zł' : 'Wpisz liczbę całkowitą';
      one('output[for=stare]').textContent = value;
      old.setAttribute('aria-invalid', String(!valid));
    };
    old.addEventListener('input', change);
    all('[data-plz]').forEach(btn => btn.addEventListener('click', () => {
      old.value = fmt(Number(btn.dataset.plz));
      change();
    }));
  }
  markAll();
  const screen = one('#odtwarzacz iframe');
  if (screen) playback(screen);
  const theater = one('.theater');
  if (theater) bindTheater(theater);
  const view = one('.catalog');
  if (view) catalog(view);
  all('.strip').forEach(bindStrip);
  root.classList.add('js');
})();
