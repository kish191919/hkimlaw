/* 김형걸 이민법 변호사 홈페이지 시안 · 공통 인터랙션 (외부 라이브러리 없음) */
(function () {
  'use strict';

  var root = document.documentElement;
  root.classList.add('js');
  if (/(^|[?&])embed/.test(location.search)) root.classList.add('is-embed');
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var clamp = function (v, a, b) { return Math.min(b, Math.max(a, v)); };
  var params = new URLSearchParams(location.search);
  var HUB = {
    green: 'practice-green-card.html', nonimm: 'practice-nonimmigrant-visa.html',
    citizen: 'practice-citizenship.html', defense: 'practice-removal-defense.html'
  };

  /* ---------- 토스트 ---------- */
  var toastEl, toastTimer;
  function toast(msg) {
    if (!toastEl) {
      toastEl = document.createElement('div');
      toastEl.className = 'toast';
      toastEl.setAttribute('role', 'status');
      toastEl.setAttribute('aria-live', 'polite');
      document.body.appendChild(toastEl);
    }
    toastEl.textContent = msg;
    toastEl.classList.add('is-show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('is-show'); }, 3200);
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-toast]');
    if (!t) return;
    e.preventDefault();
    toast(t.getAttribute('data-toast'));
  });

  /* ---------- 업무분야 링크를 누르면 간단 문의 폼의 상담 분야를 골라 둔다 (B 영문 홈: href="#reach" data-pick-area="green") ---------- */
  document.addEventListener('click', function (e) {
    var a = e.target.closest('a[data-pick-area]');
    if (!a) return;
    var box = document.getElementById((a.getAttribute('href') || '').slice(1));
    var sel = box && box.querySelector('select[name="area"]');
    if (sel) sel.value = a.getAttribute('data-pick-area');
  });

  /* ---------- 방송 영상: 포스터를 누르면 그 자리에서 유튜브 재생 (data-yt="영상 ID", data-start·data-end 초) ----------
     youtube-nocookie 주소를 쓰고, 누르기 전에는 유튜브를 전혀 불러오지 않는다.
     유튜브는 주소창이 file:// 이면 재생을 막으므로(오류 153) 로컬에서는 웹 서버로 열어야 한다. */
  var YT_ID = /^[A-Za-z0-9_-]{11}$/;
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-yt]');
    if (!b) return;
    var id = b.getAttribute('data-yt');
    if (!YT_ID.test(id)) return;
    e.preventDefault();
    var q = ['autoplay=1', 'rel=0', 'playsinline=1'];
    var s = parseInt(b.getAttribute('data-start') || '', 10), en = parseInt(b.getAttribute('data-end') || '', 10);
    if (location.protocol === 'file:') {  /* 파일로 연 시안: 유튜브 새 창으로 */
      window.open('https://www.youtube.com/watch?v=' + id + (s > 0 ? '&t=' + s + 's' : ''), '_blank', 'noopener');
      return;
    }
    if (s > 0) q.push('start=' + s);
    if (en > 0) q.push('end=' + en);
    var box = document.createElement('div');
    box.className = 'video-card__player';
    var f = document.createElement('iframe');
    f.src = 'https://www.youtube-nocookie.com/embed/' + id + '?' + q.join('&');
    f.title = b.getAttribute('data-yt-title') || 'YouTube 영상';
    f.setAttribute('allow', 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share');
    f.setAttribute('allowfullscreen', '');
    f.setAttribute('referrerpolicy', 'strict-origin-when-cross-origin');
    box.appendChild(f);
    b.replaceWith(box);
    f.focus();
  });

  /* ---------- 포커스 가두기 (모바일 메뉴 · 비자 진단 창) ---------- */
  var FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
  function focusables(box) {
    return $$(FOCUSABLE, box).filter(function (el) { return el.offsetWidth || el.offsetHeight || el.getClientRects().length; });
  }
  function trap(box, e) {
    var f = focusables(box);
    if (!f.length) return;
    var first = f[0], last = f[f.length - 1];
    if (!box.contains(document.activeElement) || document.activeElement === box) { e.preventDefault(); first.focus(); return; }
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  }

  /* ---------- 헤더 · 맨 위로 ---------- */
  var header = $('[data-header]');
  /* 휴대폰: 아래로 읽어 내려가면 헤더를 접고, 조금이라도 위로 올리면 다시 보인다(html.hdr-hidden, CSS는 mobile.css 시안 B).
     메뉴가 열려 있거나 맨 위 근처에서는 접지 않는다. */
  var lastY = window.scrollY || 0;
  function onScroll() {
    var y = window.scrollY || window.pageYOffset;
    if (header) header.classList.toggle('is-scrolled', y > 10);
    var dy = y - lastY;
    if (Math.abs(dy) > 6) {
      var hide = dy > 0 && y > 240 && !document.body.classList.contains('nav-open');
      document.documentElement.classList.toggle('hdr-hidden', hide);
      lastY = y;
    }
    updateProcess();
    updateProgress();
  }
  $$('[data-top]').forEach(function (b) {
    b.addEventListener('click', function (e) {
      e.preventDefault();
      window.scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' });
    });
  });

  /* ---------- 모바일 메뉴 ---------- */
  var navBtn = $('[data-nav-toggle]');
  var mnav = $('#mnav');
  function navOpen() { return document.body.classList.contains('nav-open'); }
  function setNav(open) {
    if (open === navOpen()) return;
    document.body.classList.toggle('nav-open', open);
    if (navBtn) navBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open && mnav) setTimeout(function () { var c = $('[data-nav-close]', mnav); if (c) c.focus(); }, 40);
    if (!open && navBtn && mnav && mnav.contains(document.activeElement)) navBtn.focus();
  }
  if (navBtn) navBtn.addEventListener('click', function () { setNav(!navOpen()); });
  // 메뉴 바깥(어둡게 가린 화면)을 누르면 닫힌다
  if (mnav) {
    var scrim = document.createElement('div');
    scrim.className = 'mnav-scrim';
    scrim.setAttribute('aria-hidden', 'true');
    mnav.parentNode.insertBefore(scrim, mnav);
    scrim.addEventListener('click', function () { setNav(false); });
  }
  $$('[data-nav-close], .mnav a').forEach(function (el) { el.addEventListener('click', function () { setNav(false); }); });

  /* ---------- 헤더 드롭다운 (B): 열림 상태 알리기, Esc로 닫기 ----------
     여는 것은 CSS(:hover, :focus-within)가 한다. 여기서는 aria-expanded 를 맞추고, Esc를 누르면 위 메뉴 링크로 초점을 돌리며 접는다. */
  $$('.has-drop').forEach(function (li) {
    var top = li.querySelector(':scope > a');
    if (!top) return;
    function sync() { top.setAttribute('aria-expanded', String(!li.classList.contains('is-shut') && (li.matches(':hover') || li.contains(document.activeElement)))); }
    top.setAttribute('aria-haspopup', 'true');
    top.setAttribute('aria-expanded', 'false');
    li.addEventListener('mouseenter', function () { li.classList.remove('is-shut'); sync(); });
    li.addEventListener('mouseleave', function () { li.classList.remove('is-shut'); setTimeout(sync, 0); });
    li.addEventListener('focusin', sync);
    li.addEventListener('focusout', function () { setTimeout(function () { if (!li.contains(document.activeElement)) li.classList.remove('is-shut'); sync(); }, 0); });
    li.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      li.classList.add('is-shut');
      top.focus();
      sync();
    });
  });

  /* ---------- 최신 소식 띠 ---------- */
  $$('[data-ticker]').forEach(function (t) {
    var items = $$('.ticker__item', t);
    if (!items.length) return;
    var i = 0, hover = false;
    items[0].classList.add('is-active');
    if (items.length < 2) return;
    t.addEventListener('mouseenter', function () { hover = true; });
    t.addEventListener('mouseleave', function () { hover = false; });
    /* Tab으로 들어오면 초점을 받은 항목을 보이게 바꾼다 (투명한 항목에 초점이 가서 화면에 아무것도 안 보이던 문제) */
    t.addEventListener('focusin', function (e) {
      hover = true;
      var k = items.indexOf(e.target.closest('.ticker__item'));
      if (k < 0 || k === i) return;
      items.forEach(function (it) { it.classList.remove('is-active', 'is-leaving'); });
      i = k;
      items[i].classList.add('is-active');
    });
    t.addEventListener('focusout', function () { hover = false; });
    setInterval(function () {
      if (hover || document.body.classList.contains('motion-paused')) return;
      var cur = items[i];
      i = (i + 1) % items.length;
      cur.classList.remove('is-active');
      cur.classList.add('is-leaving');
      setTimeout(function () { cur.classList.remove('is-leaving'); }, 650);
      items[i].classList.add('is-active');
    }, 4200);
  });

  /* ---------- 스크롤 등장 ---------- */
  var hasIO = 'IntersectionObserver' in window;
  var revealIO = hasIO ? new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (en.isIntersecting) { en.target.classList.add('is-in'); revealIO.unobserve(en.target); }
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.06 }) : null;
  $$('[data-reveal]').forEach(function (el) { revealIO ? revealIO.observe(el) : el.classList.add('is-in'); });

  /* ---------- 히어로 상담 버튼이 보이는 동안은 하단 상담 바를 내려 둔다 (html.hero-cta-in, CSS는 b/style.css) ----------
     같은 버튼이 한 화면에 두 번 보이지 않게. 스크립트가 없으면 클래스가 붙지 않아 하단 바는 늘 보인다. */
  var heroCta = $('[data-hero-cta]');
  if (heroCta && hasIO) {
    new IntersectionObserver(function (entries) {
      document.documentElement.classList.toggle('hero-cta-in', entries[0].isIntersecting);
    }).observe(heroCta);
  }

  /* ---------- 숫자 카운터 ---------- */
  function fmt(n) { return n.toLocaleString('en-US'); }
  function runCount(el) {
    var target = parseFloat(el.getAttribute('data-count'));
    var suffix = el.getAttribute('data-suffix') || '';
    if (reduce) { el.textContent = fmt(target) + suffix; return; }
    var t0 = performance.now(), dur = 1700;
    (function step(now) {
      var p = clamp((now - t0) / dur, 0, 1);
      el.textContent = fmt(Math.round(target * (1 - Math.pow(1 - p, 3)))) + suffix;
      if (p < 1) requestAnimationFrame(step);
    })(t0);
  }
  var counters = $$('[data-count]');
  if (hasIO && !reduce && !root.classList.contains('is-embed')) {
    counters.forEach(function (el) { el.textContent = '0' + (el.getAttribute('data-suffix') || ''); });
    var countIO = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { runCount(en.target); countIO.unobserve(en.target); }
      });
    }, { threshold: 0.6 });
    counters.forEach(function (el) { countIO.observe(el); });
  }

  /* ---------- 움직임 멈춤(히어로 영상 대체 모션) ---------- */
  var motionBtns = $$('[data-motion-toggle]');
  function setMotion(paused) {
    document.body.classList.toggle('motion-paused', paused);
    motionBtns.forEach(function (b) {
      b.setAttribute('aria-pressed', paused ? 'true' : 'false');
      var label = $('[data-label]', b);
      if (label) label.textContent = paused ? '움직임 재생' : '움직임 멈춤';
      var use = $('use', b);
      if (use) use.setAttribute('href', paused ? '#i-play' : '#i-pause');
    });
  }
  motionBtns.forEach(function (b) {
    b.addEventListener('click', function () { setMotion(!document.body.classList.contains('motion-paused')); });
  });
  if (reduce) setMotion(true);

  /* ---------- 상담 절차 경로 (스크롤에 따라 그려짐) ---------- */
  var processes = $$('[data-process]').map(function (sec) {
    return { sec: sec, svg: $('.process__svg', sec), track: $('.process__track', sec), line: $('.process__line', sec), dots: $$('.step__dot', sec), len: 0, stops: [] };
  }).filter(function (p) { return p.svg && p.line && p.dots.length > 1; });

  function layoutProcess(p) {
    var r = p.sec.getBoundingClientRect();
    p.svg.setAttribute('viewBox', '0 0 ' + r.width + ' ' + r.height);
    var pts = p.dots.map(function (d) {
      var b = d.getBoundingClientRect();
      return [b.left - r.left + b.width / 2, b.top - r.top + b.height / 2];
    });
    var d = 'M ' + pts[0][0] + ' ' + pts[0][1];
    for (var i = 0; i < pts.length - 1; i++) {
      var p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2;
      var c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
      var c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
      d += ' C ' + c1[0] + ' ' + c1[1] + ', ' + c2[0] + ' ' + c2[1] + ', ' + p2[0] + ' ' + p2[1];
    }
    p.line.setAttribute('d', d);
    if (p.track) p.track.setAttribute('d', d);
    p.len = p.line.getTotalLength();
    p.line.style.strokeDasharray = p.len + ' ' + p.len;
    var samples = 160, best = pts.map(function () { return { dist: Infinity, at: 0 }; });
    for (var s = 0; s <= samples; s++) {
      var at = (s / samples) * p.len, pt = p.line.getPointAtLength(at);
      pts.forEach(function (q, k) {
        var dd = (pt.x - q[0]) * (pt.x - q[0]) + (pt.y - q[1]) * (pt.y - q[1]);
        if (dd < best[k].dist) best[k] = { dist: dd, at: at };
      });
    }
    p.stops = best.map(function (b) { return b.at / p.len; });
  }
  function updateProcess() {
    var vh = window.innerHeight;
    processes.forEach(function (p) {
      if (!p.len) return;
      var r = p.sec.getBoundingClientRect();
      var prog = reduce ? 1 : clamp((vh * 0.78 - r.top) / (r.height * 0.8), 0, 1);
      p.line.style.strokeDashoffset = p.len * (1 - prog);
      p.dots.forEach(function (dot, k) {
        var step = dot.closest('.step');
        if (step) step.classList.toggle('is-lit', prog > 0.01 && prog >= p.stops[k] - 0.005);
      });
    });
  }
  /* ---------- 휴대폰: 업무분야 세부 유형 설명은 세 줄만 보이고 '더 보기'로 펼침 (mobile.css) ---------- */
  var narrow = window.matchMedia('(max-width: 640px)');
  var moreBtns = $$('.type > p').map(function (p) {
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'more-toggle';
    btn.textContent = '더 보기';
    btn.setAttribute('aria-expanded', 'false');
    p.classList.add('is-clamp');
    p.insertAdjacentElement('afterend', btn);
    btn.addEventListener('click', function () {
      var open = p.classList.toggle('is-open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      btn.textContent = open ? '접기' : '더 보기';
    });
    return btn;
  });
  // 세 줄 안에 다 들어가는 설명에는 버튼을 숨긴다
  function syncMore() {
    moreBtns.forEach(function (btn) {
      var p = btn.previousElementSibling;
      btn.hidden = !narrow.matches || (!p.classList.contains('is-open') && p.scrollHeight <= p.clientHeight + 2);
    });
  }
  window.addEventListener('hashchange', syncMore); // 비자 칩으로 들어와 펼쳐졌던 유형이 다시 접힐 때

  /* ---------- 휴대폰: 옆으로 넘기는 카드 줄 아래 점 (mobile.css '1-1. 옆으로 넘기는 카드 줄') ----------
     카드가 화면 밖으로 넘칠 때만 보이고, 지금 보고 있는 자리의 점이 길어진다. 점 하나 = 손가락으로 한 번 넘겨 멈추는 자리
     (세 줄로 쌓인 번호 타일은 한 칸, 끝에 다 보이는 카드 몇 장은 마지막 점 하나). 점은 보조 표시라 화면 낭독기에는 숨긴다.
     시연판(live.js)이 카드를 새로 채우면 다시 센다. 목록을 바꾸면 mobile.css 1-1도 같이 바꾼다. */
  var SWIPE = '.situ-grid, .pillars__grid, .principles, .channel-grid, .hub-cards, .how, .types, .flow, .methods, .related, .codes, ' +
              '.case-grid, .media-mini, .col-track, .stories__track, .nlist';
  var swipes = $$(SWIPE).map(function (box) {
    var dots = document.createElement('div');
    dots.className = 'swipe-dots';
    dots.setAttribute('aria-hidden', 'true');
    dots.hidden = true;
    box.insertAdjacentElement('afterend', dots);
    var s = { box: box, dots: dots, pos: [], raf: 0 };
    box.addEventListener('scroll', function () {
      if (!s.raf) s.raf = requestAnimationFrame(function () { s.raf = 0; markSwipe(s); });
    }, { passive: true });
    if ('MutationObserver' in window) new MutationObserver(function () { measureSwipe(s); }).observe(box, { childList: true });
    return s;
  });
  function measureSwipe(s) {
    var box = s.box, max = box.scrollWidth - box.clientWidth, cols = [];
    if (narrow.matches && max > 4) {
      var origin = box.getBoundingClientRect().left - box.scrollLeft;
      Array.prototype.forEach.call(box.children, function (el) {
        if (el.hidden || !el.getClientRects().length) return;
        var x = Math.round(el.getBoundingClientRect().left - origin);
        if (cols.every(function (c) { return Math.abs(c - x) > 4; })) cols.push(x);
      });
      cols.sort(function (a, b) { return a - b; });
    }
    // 첫 칸에서 얼마나 넘겨야 그 칸이 맨 앞에 오는지. 끝까지 넘겨도 맨 앞에 못 오는 칸들은 '끝' 한 자리로 합친다
    s.pos = cols.map(function (c) { return c - cols[0]; }).filter(function (p) { return p < max - 8; });
    if (s.pos.length) s.pos.push(max);
    var n = s.pos.length;
    s.dots.hidden = n < 2;
    if (s.dots.childElementCount !== n) s.dots.innerHTML = new Array(n + 1).join('<i></i>');
    markSwipe(s);
  }
  function markSwipe(s) {
    if (s.dots.hidden) return;
    var x = s.box.scrollLeft, k = 0, best = Infinity;
    s.pos.forEach(function (p, i) { var d = Math.abs(p - x); if (d < best) { best = d; k = i; } });
    Array.prototype.forEach.call(s.dots.children, function (d, i) { d.classList.toggle('is-on', i === k); });
  }

  /* ---------- 휴대폰: 비자·서류 칩 묶음 → '바로 찾기' 버튼 하나 + 아래에서 올라오는 목록 ----------
     칩이 6개 이상인 묶음(A 홈 비자·서류로 바로 찾기, A 업무분야 비자·서류 이름으로 찾기, B 두 갈래 트랙)을 접는다.
     칩과 그 위 이름표는 휴대폰에서만 숨기고(mobile.css .chips-folded) 데스크톱은 칩 그대로다.
     목록은 원래 칩 링크를 복제해 업무분야별로 묶는다(주소의 허브 페이지, B 영문은 data-pick-area). 검색 칸으로 좁힐 수 있다. */
  var EN = /^en/i.test(root.getAttribute('lang') || '');
  var AREA_ORDER = ['green', 'nonimm', 'citizen', 'defense', 'etc'];
  var AREA_NAME = EN
    ? { green: 'Green cards & immigrant visas', nonimm: 'Nonimmigrant visas', citizen: 'Citizenship', defense: 'Removal defense & relief', etc: 'More' }
    : { green: '이민비자·영주권', nonimm: '비이민비자', citizen: '시민권', defense: '추방재판·이민구제', etc: '그 밖의 항목' };
  var FT = EN
    ? { open: 'Find a visa or form', more: function (names, n) { return names.join(', ') + ' and ' + (n - names.length) + ' more'; },
        search: 'Search, e.g. H-1B or I-751', close: 'Close', none: 'No match. Tell us about your case in the form below.' }
    : { open: '비자·서류 고르기', more: function (names, n) { return names.join(' · ') + ' 등 ' + n + '개'; },
        search: '이름이나 서류 번호 (예: I-751)', close: '닫기', none: '찾는 항목이 없습니다. 다른 이름이나 번호로 찾아보세요.' };
  function areaOf(a) {
    var k = a.getAttribute('data-pick-area');
    if (k) return AREA_NAME[k] ? k : 'etc';
    var href = a.getAttribute('href') || '';
    for (var key in HUB) if (href.indexOf(HUB[key]) >= 0) return key;
    return 'etc';
  }
  function findKey(s) { return String(s).toLowerCase().replace(/[\s·.,\/()&-]+/g, ''); }

  var sheet = null, sheetPanel, sheetBody, sheetInput, sheetEmpty, sheetOpener = null;
  function buildSheet() {
    sheet = document.createElement('div');
    sheet.className = 'sheet';
    sheet.setAttribute('aria-hidden', 'true');
    sheet.innerHTML = '<div class="sheet__scrim" data-sheet-close></div>' +
      '<div class="sheet__panel" role="dialog" aria-modal="true" aria-labelledby="sheet-title" tabindex="-1">' +
      '<div class="sheet__head"><h2 class="sheet__title" id="sheet-title"></h2>' +
      '<button class="sheet__close" type="button" data-sheet-close><svg class="ic" aria-hidden="true"><use href="#i-close"/></svg></button></div>' +
      '<label class="sheet__search"><svg class="ic" aria-hidden="true"><use href="#i-search"/></svg><input type="search" autocomplete="off" enterkeyhint="search"></label>' +
      '<div class="sheet__body"></div></div>';
    document.body.appendChild(sheet);
    sheetPanel = $('.sheet__panel', sheet);
    sheetBody = $('.sheet__body', sheet);
    sheetInput = $('input', sheet);
    sheetInput.placeholder = FT.search;
    sheetInput.setAttribute('aria-label', FT.search);
    $('.sheet__close', sheet).setAttribute('aria-label', FT.close);
    sheet.addEventListener('click', function (e) {
      if (e.target.closest('[data-sheet-close]')) closeSheet();
      else if (e.target.closest('.sheet__list a')) closeSheet(true); // 고른 곳으로 이동(같은 화면의 #reach도 스크롤 잠금을 푼 뒤 이동)
    });
    sheetInput.addEventListener('input', function () {
      var q = findKey(sheetInput.value), any = false;
      $$('.sheet__group', sheetBody).forEach(function (g) {
        var shown = 0;
        $$('li', g).forEach(function (li) {
          var ok = !q || li.getAttribute('data-key').indexOf(q) >= 0;
          li.hidden = !ok;
          if (ok) shown++;
        });
        g.hidden = !shown;
        $('h3 small', g).textContent = shown;
        if (shown) any = true;
      });
      sheetEmpty.hidden = any;
    });
    // 머리(손잡이·제목)를 아래로 끌어 내리면 닫힌다
    var head = $('.sheet__head', sheet), y0 = null, dy = 0;
    head.addEventListener('pointerdown', function (e) {
      if (e.target.closest('button')) return;
      y0 = e.clientY; dy = 0;
      sheet.classList.add('is-dragging');
      if (head.setPointerCapture) head.setPointerCapture(e.pointerId);
    });
    head.addEventListener('pointermove', function (e) {
      if (y0 === null) return;
      dy = Math.max(0, e.clientY - y0);
      sheetPanel.style.transform = 'translateY(' + dy + 'px)';
    });
    function endDrag() {
      if (y0 === null) return;
      y0 = null;
      sheet.classList.remove('is-dragging');
      if (dy > 80) closeSheet(); else sheetPanel.style.transform = '';
    }
    head.addEventListener('pointerup', endDrag);
    head.addEventListener('pointercancel', endDrag);
  }
  function fillSheet(f) {
    $('.sheet__title', sheet).textContent = f.title;
    sheetBody.innerHTML = '';
    AREA_ORDER.forEach(function (k) {
      var links = f.links.filter(function (a) { return areaOf(a) === k; });
      if (!links.length) return;
      var g = document.createElement('section');
      g.className = 'sheet__group';
      g.setAttribute('aria-label', AREA_NAME[k]);
      var h = document.createElement('h3');
      h.textContent = AREA_NAME[k] + ' ';
      var cnt = document.createElement('small');
      cnt.textContent = links.length;
      h.appendChild(cnt);
      var ul = document.createElement('ul');
      ul.className = 'sheet__list';
      links.forEach(function (a) {
        var label = a.textContent.trim();
        var c = a.cloneNode(false);
        ['class', 'data-reveal', 'data-delay'].forEach(function (n) { c.removeAttribute(n); });
        c.innerHTML = '<span></span><svg class="ic" aria-hidden="true"><use href="#i-arrow"/></svg>';
        c.firstChild.textContent = label;
        var li = document.createElement('li');
        li.setAttribute('data-key', findKey(label + ' ' + AREA_NAME[k]));
        li.appendChild(c);
        ul.appendChild(li);
      });
      g.appendChild(h);
      g.appendChild(ul);
      sheetBody.appendChild(g);
    });
    sheetEmpty = document.createElement('p');
    sheetEmpty.className = 'sheet__empty';
    sheetEmpty.textContent = FT.none;
    sheetEmpty.hidden = true;
    sheetBody.appendChild(sheetEmpty);
    sheetInput.value = '';
    sheetBody.scrollTop = 0;
  }
  function sheetOpen() { return !!sheet && sheet.classList.contains('is-open'); }
  function openSheet(f, opener) {
    if (!sheet) buildSheet();
    fillSheet(f);
    sheetOpener = opener;
    opener.setAttribute('aria-expanded', 'true');
    sheet.classList.add('is-open');
    sheet.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
    // 검색 칸이 아니라 목록 상자에 초점을 둔다(휴대폰 자판이 바로 올라와 목록을 가리지 않게)
    setTimeout(function () { sheetPanel.focus({ preventScroll: true }); }, 40);
  }
  function closeSheet(keepFocus) {
    if (!sheetOpen()) return;
    sheet.classList.remove('is-open');
    sheet.setAttribute('aria-hidden', 'true');
    sheetPanel.style.transform = '';
    document.body.style.overflow = '';
    if (sheetOpener) {
      sheetOpener.setAttribute('aria-expanded', 'false');
      if (!keepFocus) sheetOpener.focus({ preventScroll: true });
    }
  }
  $$('.visa-finder__chips, .track__chips, .chips-cloud').forEach(function (box) {
    var links = $$('a[href]', box);
    if (links.length < 6) return; // 몇 개뿐이면 칩 그대로(줄바꿈해 다 보인다)
    var label = box.previousElementSibling;
    if (!label || !/(^|\s)(visa-finder__label|track__label)(\s|$)/.test(label.className)) label = null;
    var sec = box.closest('section'), h2 = sec && $('h2', sec);
    // 버튼 아래 예시: 가장 짧은 이름 세 개를 원래 순서대로 (예: NIW · H-1B · I-751 등 16개)
    var names = links.map(function (a) { return a.textContent.trim(); });
    var picks = names.map(function (n, i) { return [n.length, i]; })
      .sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; }).slice(0, 3)
      .sort(function (a, b) { return a[1] - b[1]; }).map(function (p) { return names[p[1]]; });
    var hint = FT.more(picks, names.length);
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'finder-btn';
    btn.setAttribute('aria-haspopup', 'dialog');
    btn.setAttribute('aria-expanded', 'false');
    btn.innerHTML = '<span class="finder-btn__ic" aria-hidden="true"><svg class="ic"><use href="#i-search"/></svg></span>' +
      '<span class="finder-btn__txt"><b></b><small></small></span><span class="finder-btn__go" aria-hidden="true"></span>';
    $('b', btn).textContent = label ? label.textContent.trim() : FT.open;
    $('small', btn).textContent = hint;
    (label || box).insertAdjacentElement('beforebegin', btn);
    box.classList.add('chips-folded');
    if (label) label.classList.add('chips-folded');
    var f = { title: label ? label.textContent.trim() : (h2 ? h2.textContent.trim() : FT.open), links: links };
    btn.addEventListener('click', function () { openSheet(f, btn); });
  });

  function layoutAll() { processes.forEach(layoutProcess); updateProcess(); syncMore(); swipes.forEach(measureSwipe); }

  /* ---------- 탭 ---------- */
  $$('[data-tabs]').forEach(function (w) {
    var tabs = $$('[role="tab"]', w);
    function select(tab, focus) {
      tabs.forEach(function (t) {
        var on = t === tab;
        t.setAttribute('aria-selected', on ? 'true' : 'false');
        t.tabIndex = on ? 0 : -1;
        var panel = document.getElementById(t.getAttribute('aria-controls'));
        if (panel) panel.hidden = !on;
      });
      if (focus) tab.focus();
    }
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { select(t); });
      t.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
          e.preventDefault();
          var n = (i + (e.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
          select(tabs[n], true);
        }
      });
    });
  });

  /* ---------- 캐러셀 버튼 ---------- */
  $$('[data-carousel]').forEach(function (c) {
    var track = $('[data-carousel-track]', c);
    if (!track) return;
    /* 한 번에 카드 한 장씩 넘긴다(카드 폭 + 간격). 처음·끝에서는 그쪽 버튼을 끈다 */
    var go = function (dir) {
      var card = track.firstElementChild;
      var gap = parseFloat(getComputedStyle(track).columnGap) || 0;
      var step = card ? card.getBoundingClientRect().width + gap : track.clientWidth * 0.8;
      track.scrollBy({ left: dir * step, behavior: reduce ? 'auto' : 'smooth' });
    };
    var prev = $('[data-carousel-prev]', c), next = $('[data-carousel-next]', c);
    function edge() {
      var max = track.scrollWidth - track.clientWidth - 2;
      if (prev) prev.disabled = track.scrollLeft <= 2;
      if (next) next.disabled = track.scrollLeft >= max;
    }
    if (prev) prev.addEventListener('click', function () { go(-1); });
    if (next) next.addEventListener('click', function () { go(1); });
    track.addEventListener('scroll', function () { window.requestAnimationFrame(edge); }, { passive: true });
    window.addEventListener('resize', edge);
    edge();
  });

  /* ---------- 게시판: 분류 · 업무분야 · 검색 · 페이지 ---------- */
  function initBoard(board) {
    var items = $$('[data-item]', board);
    var filters = $$('[data-filter]', board);
    var area = $('[data-filter-area]', board);
    var q = $('[data-filter-q]', board);
    var count = $('[data-board-count]', board);
    var empty = $('[data-board-empty]', board);
    var pager = $('[data-pager]', board);
    var per = parseInt(board.getAttribute('data-per') || '10', 10);
    var listTop = $('.board-tools', board) || board;
    var state = { cat: params.get('cat') || 'all', area: params.get('area') || 'all', q: (params.get('q') || '').trim().toLowerCase(), page: 1 };
    if (q && state.q) q.value = params.get('q').trim();
    if (!filters.some(function (b) { return b.getAttribute('data-filter') === state.cat; })) state.cat = 'all';
    if (area) {
      area.value = state.area;
      if (area.value !== state.area) { state.area = 'all'; area.value = 'all'; }
    }
    function match(el) {
      if (state.cat !== 'all' && el.getAttribute('data-cat') !== state.cat) return false;
      if (state.area !== 'all' && (' ' + el.getAttribute('data-area') + ' ').indexOf(' ' + state.area + ' ') < 0) return false;
      if (state.q && el.getAttribute('data-text').indexOf(state.q) < 0) return false;
      return true;
    }
    function button(label, page, opts) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = label;
      if (opts && opts.aria) b.setAttribute('aria-label', opts.aria);
      if (opts && opts.current) b.setAttribute('aria-current', 'page');
      if (opts && opts.disabled) b.disabled = true;
      b.addEventListener('click', function () { state.page = page; render(true); });
      return b;
    }
    function render(scroll) {
      var list = items.filter(match);
      var pages = Math.max(1, Math.ceil(list.length / per));
      state.page = clamp(state.page, 1, pages);
      items.forEach(function (el) { el.hidden = true; });
      list.slice((state.page - 1) * per, state.page * per).forEach(function (el) { el.hidden = false; });
      filters.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-filter') === state.cat ? 'true' : 'false'); });
      if (count) count.innerHTML = '총 <b>' + list.length + '</b>개 글' + (pages > 1 ? ' · ' + state.page + ' / ' + pages + '쪽' : '');
      if (empty) empty.hidden = list.length > 0;
      if (pager) {
        pager.innerHTML = '';
        if (pages > 1) {
          pager.appendChild(button('‹', state.page - 1, { aria: '이전 쪽', disabled: state.page === 1 }));
          for (var i = 1; i <= pages; i++) pager.appendChild(button(String(i), i, { aria: i + '쪽', current: i === state.page }));
          pager.appendChild(button('›', state.page + 1, { aria: '다음 쪽', disabled: state.page === pages }));
        }
      }
      if (scroll) listTop.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
    }
    filters.forEach(function (b) {
      b.addEventListener('click', function () { state.cat = b.getAttribute('data-filter'); state.page = 1; render(); });
    });
    $$('[data-set-filter]', board).forEach(function (b) {
      b.addEventListener('click', function () { state.cat = b.getAttribute('data-set-filter'); state.page = 1; render(true); });
    });
    if (area) area.addEventListener('change', function () { state.area = area.value; state.page = 1; render(); });
    if (q) q.addEventListener('input', function () { state.q = q.value.trim().toLowerCase(); state.page = 1; render(); });
    /* 시연판(live.js)이 글을 새로 채운 뒤 다시 계산한다 */
    board._vkRefresh = function () {
      items = $$('[data-item]', board);
      filters.forEach(function (b) {
        var c = b.getAttribute('data-filter');
        var n = c === 'all' ? items.length : items.filter(function (el) { return el.getAttribute('data-cat') === c; }).length;
        var small = $('small', b);
        if (small) small.textContent = n;
      });
      render(false);
    };
    render(false);
  }
  $$('[data-board]').forEach(initBoard);

  /* ---------- 페이지 안 메뉴(서브 내비) 현재 위치 ---------- */
  var subnav = $('[data-subnav]');
  if (subnav && hasIO) {
    var sLinks = $$('a[href^="#"]', subnav);
    var sMap = {};
    sLinks.forEach(function (a) { sMap[a.getAttribute('href').slice(1)] = a; });
    var row = $('.container', subnav);
    var sIO = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        var a = sMap[en.target.id];
        if (!a) return;
        sLinks.forEach(function (l) { l.classList.remove('is-active'); l.removeAttribute('aria-current'); });
        a.classList.add('is-active');
        a.setAttribute('aria-current', 'location');
        if (row && row.scrollWidth > row.clientWidth) row.scrollTo({ left: a.offsetLeft - row.clientWidth / 2 + a.offsetWidth / 2, behavior: reduce ? 'auto' : 'smooth' });
      });
    }, { rootMargin: '-35% 0px -55% 0px' });
    Object.keys(sMap).forEach(function (id) { var s = document.getElementById(id); if (s) sIO.observe(s); });
  }

  /* ---------- 상담 폼(시안: 전송하지 않음) ----------
     novalidate라 브라우저 검사를 쓰지 않으므로 빈칸·이메일 형식·전화번호 자릿수를 여기서 본다.
     data-req-if-shown: 조건부 칸(예: 카카오톡 ID)이 보일 때만 필수. 알림 문구는 페이지 언어(lang)를 따른다. */
  var FORM_EN = (document.documentElement.lang || '').slice(0, 2) === 'en';
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  function telOk(v) { var d = v.replace(/\D/g, ''); return /^[\d\s()+.\-]+$/.test(v) && d.length >= 7 && d.length <= 15; }
  /* 한국에서 신청하는지: '현재 계신 곳'이 한국이거나, 국가 번호가 +82이거나, 전화번호가 +82·010으로 시작.
     이때만 개인정보 국외 이전 동의(한국 개인정보 보호법)를 따로 받는다. 서버(submit_inquiry)도 같은 규칙으로 확인한다. */
  function fromKorea(f) {
    var c = f.querySelector('[name="country"]'), cc = f.querySelector('[name="cc"]'), ph = f.querySelector('[name="phone"]');
    var country = c ? String(c.value) : '';
    var digits = ph ? String(ph.value).replace(/[^\d+]/g, '') : '';
    return country === '한국' || country === 'Korea' || (cc && cc.value === '+82') || /^(\+?82|010)/.test(digits);
  }
  function syncConditional(f) {
    $$('[data-show-if]', f).forEach(function (box) {
      var rule = box.getAttribute('data-show-if').split('=');
      if (rule[0] === 'korea') { box.hidden = !fromKorea(f); }
      else { var picked = f.querySelector('[name="' + rule[0] + '"]:checked'); box.hidden = !(picked && picked.value === rule[1]); }
      $$('[data-req-if-shown]', box).forEach(function (inp) { inp.required = !box.hidden; });
      if (box.hidden) box.classList.remove('is-invalid');
    });
  }
  function syncCounter(f) {
    $$('[data-counter-for]', f).forEach(function (c) {
      var ta = document.getElementById(c.getAttribute('data-counter-for'));
      if (ta) c.textContent = fmt(ta.value.length) + ' / ' + fmt(parseInt(ta.getAttribute('maxlength') || '1000', 10));
    });
  }
  /* ---------- 상담 신청 보내기 ----------
     Supabase 함수 submit_inquiry 로 보낸다(_build/supabase/migrations/004_inquiries.sql). 표에 직접 쓰지 않는다.
     서버가 칸 검사·스팸 방지(숨은 칸 website)·횟수 제한을 다시 한다. 실패하면 쓴 내용을 지우지 않고 전화·이메일을 안내한다.
     CONSENT_VERSION: 동의 문구를 고치면 날짜를 바꾼다(서버에 동의 기록과 함께 남는다). */
  var CONSENT_VERSION = '2026-11-28';
  var FAIL_MSG = FORM_EN
    ? 'We could not send your request. Please call (213) 703-6828 or email vinkimlaw@gmail.com. Your text is still in the form.'
    : '신청서를 보내지 못했습니다. 쓰신 내용은 그대로 있습니다. 전화 (213) 703-6828 또는 이메일 vinkimlaw@gmail.com으로 연락해 주세요.';
  var ERR_MSG = {
    rate_limited: FORM_EN ? 'Too many requests from this connection. Please try again later or call us.' : '짧은 시간에 신청이 많아 잠시 막았습니다. 조금 뒤에 다시 보내시거나 전화 주세요.',
    consent_required: FORM_EN ? 'Please check the required consent.' : '필수 동의 항목을 확인해 주세요.',
    overseas_consent_required: FORM_EN ? 'Please agree to the overseas transfer of your information, or call us instead.' : '한국에서 신청하시면 개인정보 국외 이전 동의가 필요합니다. 동의하지 않으시면 전화로 신청해 주세요.'
  };
  function fieldVal(f, name) {
    var el = f.querySelector('[name="' + name + '"]');
    if (!el) return '';
    if (el.type === 'radio') { var c = f.querySelector('[name="' + name + '"]:checked'); return c ? c.value : ''; }
    if (el.type === 'checkbox') return el.checked;
    return String(el.value).trim();
  }
  function setStatus(f, msg, kind) {
    var s = f.querySelector('[data-form-status]');
    if (!s) return;
    s.textContent = msg;
    s.hidden = !msg;
    s.className = 'form-status full' + (kind ? ' is-' + kind : '');
  }
  function sendInquiry(f, mark) {
    var btn = f.querySelector('[type="submit"]');
    var sb = window.VK_SB;
    if (!sb) { setStatus(f, FAIL_MSG, 'error'); toast(FAIL_MSG); return; }
    var korea = fromKorea(f);
    var phone = fieldVal(f, 'phone');
    var p = {
      name: fieldVal(f, 'name'), phone_cc: fieldVal(f, 'cc') || (/^(\+?82|010)/.test(phone.replace(/[^\d+]/g, '')) ? '+82' : '+1'),
      phone: phone, email: fieldVal(f, 'email'), contact: fieldVal(f, 'contact') || 'phone', kakao: fieldVal(f, 'kakao'),
      country: fieldVal(f, 'country'), area: fieldVal(f, 'area') || 'etc', mode: fieldVal(f, 'mode'), when: fieldVal(f, 'when'),
      message: fieldVal(f, 'message'), from: fieldVal(f, 'from'),
      agree_privacy: !!(fieldVal(f, 'agree1') || fieldVal(f, 'agree')), agree_overseas: korea ? !!fieldVal(f, 'agree_overseas') : false,
      agree_sms: !!fieldVal(f, 'agree_sms'), consent_version: CONSENT_VERSION,
      page: location.pathname, lang: FORM_EN ? 'en' : 'ko', website: fieldVal(f, 'website')
    };
    var label = btn ? btn.innerHTML : '';
    if (btn) { btn.disabled = true; btn.textContent = FORM_EN ? 'Sending…' : '보내는 중…'; }
    setStatus(f, '', '');
    sb.rpc('submit_inquiry', { p: p }).then(function (res) {
      if (btn) { btn.disabled = false; btn.innerHTML = label; }
      if (res.error) {
        var code = String(res.error.message || '');
        var m = /^invalid:(\w+)/.exec(code);
        var inp = m && f.querySelector('[name="' + (m[1] === 'privacy' ? 'agree1' : m[1]) + '"]');
        if (inp) { mark(inp, true, ''); inp.focus(); }
        var msg = ERR_MSG[code] || (m ? (FORM_EN ? 'Please check the highlighted field.' : '표시한 칸을 확인해 주세요.') : FAIL_MSG);
        setStatus(f, msg, 'error');
        toast(msg);
        return;
      }
      f.reset();
      setTimeout(function () { syncConditional(f); syncCounter(f); }, 0);
      var ok = f.getAttribute('data-msg-ok') || (FORM_EN ? 'Thank you. We received your request and will contact you soon.' : '상담 신청을 받았습니다. 확인한 뒤 남기신 연락처로 연락드리겠습니다.');
      setStatus(f, ok, 'ok');
      toast(ok);
    }, function () {
      if (btn) { btn.disabled = false; btn.innerHTML = label; }
      setStatus(f, FAIL_MSG, 'error');
      toast(FAIL_MSG);
    });
  }

  $$('form[data-mock-form]').forEach(function (f) {
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      syncConditional(f);
      var firstBad = null, badMsg = '';
      function mark(inp, bad, msg) {
        var wrap = inp.closest('.field, .check');
        if (wrap) wrap.classList.toggle('is-invalid', bad);
        if (inp.type !== 'checkbox' && inp.type !== 'radio') { if (bad) inp.setAttribute('aria-invalid', 'true'); else inp.removeAttribute('aria-invalid'); }
        if (bad && !firstBad) { firstBad = inp; badMsg = msg; }
      }
      var reqMsg = f.getAttribute('data-msg-bad') || (FORM_EN ? 'Please check the required fields.' : '필수 항목을 확인해 주세요.');
      $$('input, select, textarea', f).forEach(function (inp) {
        if (inp.closest('[hidden]')) return;
        var v = String(inp.value).trim(), bad = false, msg = reqMsg;
        if (inp.required) {
          if (inp.type === 'checkbox') bad = !inp.checked;
          else if (inp.type === 'radio') bad = !f.querySelector('input[name="' + inp.name + '"]:checked');
          else bad = !v;
        }
        if (!bad && v && inp.type === 'email' && !EMAIL_RE.test(v)) { bad = true; msg = FORM_EN ? 'Please check the email address.' : '이메일 주소 형식을 확인해 주세요.'; }
        if (!bad && v && inp.type === 'tel' && !telOk(v)) { bad = true; msg = FORM_EN ? 'Please check the phone number.' : '전화번호를 확인해 주세요.'; }
        if (inp.type === 'radio' && inp !== f.querySelector('input[name="' + inp.name + '"]')) return;
        mark(inp, bad, msg);
      });
      if (firstBad) { firstBad.focus(); toast(badMsg); return; }
      sendInquiry(f, mark);
    });
    function clear(e) {
      var wrap = e.target.closest('.field, .check');
      if (wrap) wrap.classList.remove('is-invalid');
      if (e.target.removeAttribute) e.target.removeAttribute('aria-invalid');
      syncConditional(f);
      syncCounter(f);
    }
    f.addEventListener('input', clear);
    f.addEventListener('change', clear);
    syncConditional(f);
    syncCounter(f);
  });

  /* 비자 진단 결과에서 넘어온 경우 상담 신청서 채우기 */
  (function prefill() {
    var f = $('form[data-mock-form][data-prefill]');
    if (!f) return;
    var areaVal = params.get('area'), note = params.get('note');
    var sel = f.querySelector('[name="area"]');
    if (areaVal && sel) { sel.value = areaVal; if (sel.value !== areaVal) sel.value = ''; }
    var msg = f.querySelector('[name="message"]');
    if (note && msg) msg.value = note + '\n';
    syncCounter(f);
    if (note) toast('1분 비자 진단 결과로 상담 신청서를 채워 두었습니다.');
  })();

  /* ---------- 링크 복사 ---------- */
  function copyLink(msg) {
    var url = location.href;
    var done = function () { toast(msg || '링크를 복사했습니다.'); };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(url).then(done, function () { toast(url); });
    else toast('링크: ' + url);
  }
  $$('[data-copy-link]').forEach(function (b) {
    b.addEventListener('click', function () { copyLink(); });
  });

  /* ---------- 오시는 길 지도: 누를 때만 Google 지도를 불러온다 ----------
     개인정보처리방침에 '지도 보기를 누를 때만'이라고 적었으므로, 페이지를 열기만 해서는 Google로 아무것도 가지 않게 한다. */
  $$('[data-map-load]').forEach(function (b) {
    b.addEventListener('click', function () {
      var box = b.closest('.visit__map');
      if (!box || box.querySelector('iframe')) return;
      var fr = document.createElement('iframe');
      fr.title = b.getAttribute('data-title') || '';
      fr.referrerPolicy = 'no-referrer-when-downgrade';
      fr.src = b.getAttribute('data-src');
      box.appendChild(fr);
      fr.focus();
    });
  });

  /* ---------- 글 공유 (게시글 상세) ----------
     페이스북·스레드는 각 서비스의 공유 주소를 새 창으로 연다.
     카카오톡 공유 창은 카카오 앱 키(JavaScript SDK)가 있어야 하므로, 휴대폰 기본 공유 창(Web Share)을 열고
     없으면 링크를 복사해 붙여 넣게 한다. 카카오 앱 키가 생기면 여기서 Kakao.Share.sendDefault 로 바꾼다. */
  $$('[data-share]').forEach(function (b) {
    b.addEventListener('click', function () {
      var url = location.href, title = document.title;
      var kind = b.getAttribute('data-share');
      if (kind === 'facebook') { window.open('https://www.facebook.com/sharer/sharer.php?u=' + encodeURIComponent(url), '_blank', 'noopener'); return; }
      if (kind === 'threads') { window.open('https://www.threads.net/intent/post?text=' + encodeURIComponent(title + '\n' + url), '_blank', 'noopener'); return; }
      if (navigator.share) { navigator.share({ title: title, url: url }).catch(function () { /* 취소 */ }); return; }
      copyLink('링크를 복사했습니다. 카카오톡 대화창에 붙여 넣어 주세요.');
    });
  });

  /* ---------- 읽기 진행 막대 · 목차 ---------- */
  var progressEl = $('[data-progress]');
  var articleEl = $('[data-article]');
  function updateProgress() {
    if (!progressEl || !articleEl) return;
    var r = articleEl.getBoundingClientRect();
    var total = r.height - window.innerHeight * 0.6;
    progressEl.style.transform = 'scaleX(' + clamp(-r.top / Math.max(total, 1), 0, 1) + ')';
  }
  var tocIO = null;
  function initToc() {
    var toc = $('[data-toc]');
    if (!toc || !hasIO) return;
    if (tocIO) tocIO.disconnect();
    var links = $$('a[href^="#"]', toc).filter(function (a) {
      return (a.parentNode === toc || a.parentNode.hasAttribute('data-post-toc-links')) && a.getAttribute('href').length > 1;
    });
    var map = {};
    links.forEach(function (a) { map[a.getAttribute('href').slice(1)] = a; });
    tocIO = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        links.forEach(function (l) { l.classList.remove('is-active'); });
        if (map[en.target.id]) map[en.target.id].classList.add('is-active');
      });
    }, { rootMargin: '-25% 0px -65% 0px' });
    Object.keys(map).forEach(function (id) { var h = document.getElementById(id); if (h) tocIO.observe(h); });
  }
  initToc();

  /* ---------- LA 스카이라인 (A안 히어로) ---------- */
  $$('[data-skyline]').forEach(function (svg) {
    var NS = 'http://www.w3.org/2000/svg', W = 1600, H = 440;
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    svg.setAttribute('preserveAspectRatio', 'xMidYMax slice');
    var seed = 17;
    var rnd = function () { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; };
    var mk = function (tag, attrs, parent) {
      var el = document.createElementNS(NS, tag);
      for (var k in attrs) el.setAttribute(k, attrs[k]);
      (parent || svg).appendChild(el);
      return el;
    };
    var stars = mk('g', { 'class': 'sky-stars' });
    for (var s = 0; s < 46; s++) mk('circle', { cx: rnd() * W, cy: rnd() * H * 0.45, r: (rnd() * 1.1 + 0.35).toFixed(2), 'class': 'star s' + Math.floor(rnd() * 4) }, stars);
    var far = mk('g', { 'class': 'sky-far' });
    var x = 0;
    while (x < W) { var fw = 26 + rnd() * 64, fh = 70 + rnd() * 150; mk('rect', { x: x, y: H - fh, width: fw, height: fh }, far); x += fw + rnd() * 5; }
    var near = mk('g', { 'class': 'sky-near' });
    var lights = mk('g', { 'class': 'sky-lights' });
    x = -12; var n = 0;
    while (x < W) {
      var w = 48 + rnd() * 86, h = 100 + rnd() * 170, top;
      n++;
      if (n === 8) { /* 왕관형 고층 타워 */
        h = 372; top = H - h;
        mk('rect', { x: x, y: top, width: w, height: h }, near);
        mk('rect', { x: x + w * 0.12, y: top - 16, width: w * 0.76, height: 16 }, near);
        mk('rect', { x: x + w * 0.3, y: top - 28, width: w * 0.4, height: 12 }, near);
        mk('rect', { x: x + w * 0.48, y: top - 54, width: 3, height: 26 }, near);
      } else if (n === 13) { /* 첨탑형 타워 */
        h = 342; top = H - h + 46;
        mk('path', { d: 'M' + x + ' ' + H + ' V' + top + ' L' + (x + w * 0.5) + ' ' + (top - 76) + ' L' + (x + w) + ' ' + top + ' V' + H + ' Z' }, near);
        mk('rect', { x: x + w * 0.5 - 1, y: top - 118, width: 2, height: 44, 'class': 'spire' }, near);
      } else {
        top = H - h;
        mk('rect', { x: x, y: top, width: w, height: h }, near);
      }
      var cols = Math.max(2, Math.floor(w / 15)), rows = Math.floor((H - top - 24) / 17);
      for (var r = 0; r < rows; r++) {
        for (var c = 0; c < cols; c++) {
          if (rnd() > 0.2) continue;
          mk('rect', { x: (x + 7 + c * ((w - 14) / cols)).toFixed(1), y: (top + 16 + r * 17).toFixed(1), width: 4, height: 6, 'class': 'win w' + Math.floor(rnd() * 5) }, lights);
        }
      }
      x += w + 2 + rnd() * 9;
    }
  });

  /* ---------- 1분 비자 진단 ---------- */
  var quiz = $('#quiz');
  var lastOpener = null;
  var Q = [
    { key: 'where', q: '지금 어디에 계신가요?', opts: [['us', '미국에 있어요'], ['kr', '한국에 있어요'], ['etc', '그 외 국가에 있어요']] },
    { key: 'goal', q: '가장 가까운 목표는 무엇인가요?', opts: [
      ['family', '가족과 함께 미국에서 살고 싶어요'],
      ['work', '미국에서 일하고 싶어요 (취업·NIW·간호사)'],
      ['study', '유학하거나 사업·투자를 하고 싶어요'],
      ['citizen', '영주권자인데 시민권을 받고 싶어요'],
      ['defense', '이민법원 통지나 과거 기록 문제가 있어요']] },
    { key: 'stage', q: '지금 상황에 가장 가까운 것은?', opts: [['new', '처음 알아보는 중이에요'], ['filed', '이미 서류를 냈어요 (진행 중)'], ['issue', '거절·지연·추가 서류 요청(RFE)을 받았어요']] }
  ];
  var R = {
    family: { area: 'green', anchor: 't-family', title: '이민비자·영주권 › 가족초청', text: '시민권자·영주권자 가족 초청, 배우자 초청, 신분조정(I-485) 또는 영사수속이 해당될 수 있습니다.', reads: ['시민권자 배우자 초청 - 반드시 같이 살아야 하나요?', 'ESTA(무비자) 입국 후 시민권자와 결혼 - 영주권 승인'] },
    work: { area: 'green', anchor: 't-employment', title: '이민비자·영주권 › 취업이민', text: '취업이민(EB-2·EB-3), 국가이익면제(NIW), 간호사(RN) 취업이민, 취업비자(H-1B) 등이 해당될 수 있습니다.', reads: ['화학공학 석사학위 소지자 NIW 승인', '취업이민 영주권을 진행하려고 하는데요'] },
    study: { area: 'nonimm', anchor: 't-student', title: '비이민비자 › 유학·투자', text: '학생비자(F-1)와 OPT, 소액투자비자(E-2), 주재원비자(L-1) 등이 해당될 수 있습니다.', reads: ['유학생비자 최대 4년, D/S제도 폐지', '유학생들의 취업이민 진행 시 유의사항'] },
    citizen: { area: 'citizen', anchor: 't-n400', title: '시민권 › 귀화 신청', text: '귀화 신청(N-400) 자격, 체류 기간, 인터뷰와 시험 준비가 해당될 수 있습니다.', reads: ['영구영주권(정식영주권) 승인 없이 시민권 신청?', '비시민권자의 유권자 등록과 투표권 행사'] },
    defense: { area: 'defense', anchor: 't-court', title: '추방재판·이민구제', text: '추방재판 대응, 웨이버(I-601·I-601A), 과거 기록 문제 검토가 필요할 수 있습니다. 기한이 있는 경우가 많아 빠른 상담을 권합니다.', reads: ['601 waiver 승인 케이스 공유', '20년 동안 가족을 돌본 아들, I-601 Waiver 승인 사례'] }
  };
  var AREA_LABEL = { green: '이민비자·영주권', nonimm: '비이민비자', citizen: '시민권', defense: '추방재판·이민구제' };
  var answers = {}, step = 0;

  function renderQuiz() {
    var body = $('[data-quiz-body]', quiz);
    var bar = $('.quiz__progress span', quiz);
    if (step < Q.length) {
      var item = Q[step];
      bar.style.width = ((step) / Q.length * 100) + '%';
      var html = '<p class="quiz__step">STEP ' + (step + 1) + ' / ' + Q.length + '</p>' +
        '<h2 class="quiz__q" id="quiz-title">' + item.q + '</h2><div class="quiz__options">';
      item.opts.forEach(function (o) {
        html += '<button type="button" class="quiz__opt" data-val="' + o[0] + '"><span>' + o[1] + '</span><svg class="ic" aria-hidden="true"><use href="#i-arrow"/></svg></button>';
      });
      html += '</div>';
      if (step > 0) html += '<button type="button" class="quiz__back" data-quiz-back><svg class="ic" aria-hidden="true"><use href="#i-arrow-left"/></svg>이전 질문</button>';
      body.innerHTML = html;
      $$('.quiz__opt', body).forEach(function (b) {
        b.addEventListener('click', function () { answers[item.key] = b.getAttribute('data-val'); step++; renderQuiz(); });
      });
      var back = $('[data-quiz-back]', body);
      if (back) back.addEventListener('click', function () { step--; renderQuiz(); });
      var first = $('.quiz__opt', body);
      if (first) first.focus();
    } else {
      bar.style.width = '100%';
      var res = R[answers.goal] || R.family;
      var hub = HUB[res.area];
      var urgent = answers.stage === 'issue' || answers.goal === 'defense';
      var where = answers.where === 'kr' ? '한국에 계셔도 전화·화상·카카오톡으로 상담할 수 있습니다.' : (answers.where === 'etc' ? '해외에 계셔도 전화·화상 상담이 가능합니다.' : '로스앤젤레스 윌셔 사무실 방문 상담도 가능합니다.');
      var html2 = '<div class="quiz__result"><p class="quiz__step">진단 결과</p><h2 id="quiz-title">' + res.title + '</h2><p>' + res.text + ' ' + where + '</p>' +
        (urgent ? '<p class="quiz__badge"><svg class="ic" aria-hidden="true"><use href="#i-clock"/></svg>기한이 중요한 상황일 수 있어요. 빠른 상담을 권합니다.</p>' : '') +
        '<div class="quiz__reads"><a href="' + hub + '#' + res.anchor + '"><svg class="ic" aria-hidden="true"><use href="#i-compass"/></svg>' + AREA_LABEL[res.area] + ' 안내 페이지 보기</a>' +
        res.reads.map(function (t) { return '<a href="' + hub + '#related"><svg class="ic" aria-hidden="true"><use href="#i-doc"/></svg>' + t + '</a>'; }).join('') + '</div>' +
        '<div class="quiz__actions"><button type="button" class="btn btn--primary" data-quiz-apply>이 결과로 상담 신청</button><button type="button" class="btn btn--ghost" data-quiz-restart>다시 하기</button></div>' +
        '<p class="quiz__fine">간단한 안내이며 법률 자문이 아닙니다. 정확한 판단은 상담에서 사실관계를 확인한 뒤 드립니다.</p></div>';
      body.innerHTML = html2;
      $('[data-quiz-restart]', body).addEventListener('click', function () { answers = {}; step = 0; renderQuiz(); });
      $('[data-quiz-apply]', body).addEventListener('click', function () {
        var stage = (Q[2].opts.filter(function (o) { return o[0] === answers.stage; })[0] || ['', ''])[1];
        var note = '[1분 비자 진단] ' + res.title + ' / ' + stage;
        var form = $('form[data-mock-form]');
        var sel = form && form.querySelector('[name="area"]');
        if (!sel) {
          location.href = 'contact.html?area=' + res.area + '&note=' + encodeURIComponent(note) + '#form';
          return;
        }
        sel.value = res.area;
        var msg = form.querySelector('[name="message"]');
        if (msg) msg.value = note + '\n';
        syncCounter(form);
        closeQuiz(true);
        (form.closest('section') || form).scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });
        toast(AREA_LABEL[res.area] + ' 상담으로 신청서를 채워 두었습니다.');
        setTimeout(function () { var n = form.querySelector('[name="name"]'); if (n) n.focus({ preventScroll: true }); }, reduce ? 0 : 600);
      });
      $('[data-quiz-apply]', body).focus();
    }
  }
  function quizOpen() { return quiz && quiz.classList.contains('is-open'); }
  function openQuiz(opener) {
    if (!quiz) return;
    lastOpener = opener || null;
    answers = {}; step = 0;
    quiz.classList.add('is-open');
    quiz.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
    renderQuiz();
  }
  function closeQuiz(keepFocus) {
    if (!quizOpen()) return;
    quiz.classList.remove('is-open');
    quiz.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
    if (lastOpener && !keepFocus) lastOpener.focus();
  }
  $$('[data-quiz-open]').forEach(function (b) { b.addEventListener('click', function (e) { e.preventDefault(); setNav(false); openQuiz(b); }); });
  if (quiz) {
    quiz.addEventListener('click', function (e) { if (e.target === quiz || e.target.closest('[data-quiz-dismiss]')) closeQuiz(); });
  }

  /* ---------- 키보드: Esc 닫기 · Tab 가두기 ---------- */
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      if (sheetOpen()) closeSheet();
      else if (quizOpen()) closeQuiz();
      else setNav(false);
      return;
    }
    if (e.key !== 'Tab') return;
    if (sheetOpen()) trap(sheetPanel, e);
    else if (quizOpen()) trap($('.modal__panel', quiz), e);
    else if (navOpen() && mnav) trap(mnav, e);
  });

  /* ---------- 시연판(live.js)에 넘기는 기능 ---------- */
  window.VKMockup = {
    toast: toast,
    initToc: initToc,
    refreshBoard: function (board) { if (board && board._vkRefresh) board._vkRefresh(); },
    layout: layoutAll
  };

  /* ---------- 연도 ---------- */
  $$('[data-year]').forEach(function (el) { el.textContent = new Date().getFullYear(); });

  /* ---------- 시작 ---------- */
  window.addEventListener('scroll', onScroll, { passive: true });
  var rt;
  window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(layoutAll, 150); });
  window.addEventListener('load', layoutAll);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(layoutAll);
  layoutAll();
  onScroll();
})();
