/* 관리자 글쓰기 화면 (시연판)
   - assets/config.js 에 Supabase 설정이 있으면: 로그인 → 글 저장·검토 요청·승인 발행·예약·고치기·휴지통, 사진·영상 올리기.
   - 설정이 없으면: 예전 시안처럼 화면 안에서만 동작하고 아무것도 저장하지 않는다.
   - 역할: 작성자(author)는 '검토 요청'까지, 승인자(approver, 변호사님)가 '승인·발행'해야 사이트에 실린다.
     실제 막는 곳은 데이터베이스(행 수준 보안 + 트리거, _build/supabase/migrations/002·003)다.
   - 발행된 글(예약 글 포함)은 승인자만 고치거나 내린다. 작성자는 자기가 쓴, 발행되지 않은 글만 휴지통에 넣고 지운다.
   - 로그인: 이메일 + 비밀번호 다음에 인증 앱(TOTP) 6자리 코드까지 확인해야 쓰기 권한이 생긴다(2단계 인증, 003).
     처음 로그인하면 인증 앱 등록 화면(QR 코드)이 나온다.
   - 상담 신청함: 승인자에게만 보인다(004_inquiries.sql). 개인정보라 화면에서만 보고 내려받지 않는다.
   - 시간: 예약 시간·이번 달 목표·알림 문구는 모두 LA 시간(America/Los_Angeles) 기준. 브라우저 시간대와 상관없다.
   - 쓰던 글은 이 브라우저(localStorage)에 자동 보관했다가, 다시 열면 불러올지 묻는다. */
(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var cfg = window.VK_CONFIG || {};
  var SITES = cfg.sites || {};
  var LIVE = !!(cfg.supabaseUrl && cfg.supabaseKey && window.supabase);
  /* 로그인 칸에는 이메일 전체를 넣는다. '@' 가 없으면 시연용 계정으로 보고 '아이디@loginDomain' 으로 바꾼다(config.js, 예: agency).
     실제 계정 이메일은 공개 파일(config.js)에 적지 않는다. */
  var LOGIN_DOMAIN = cfg.loginDomain || '';
  var BASE_URL = (cfg.supabaseUrl || '').replace(/\/$/, '');
  var STORAGE_PREFIX = BASE_URL + '/storage/v1/object/public/post-images/';
  var REF = '';
  try { REF = new URL(BASE_URL).hostname.split('.')[0]; } catch (e) { REF = ''; }
  var AUTH_KEY = 'sb-' + REF + '-auth-token';
  var KEEP_KEY = 'vk-keep-login', ACTIVE_KEY = 'vk-last-active', FAIL_KEY = 'vk-login-fail', AUTOSAVE_PREFIX = 'vk-autosave:';
  var IDLE_MS = 60 * 60000;
  var MIGRATION_MSG = '데이터베이스 업데이트(002_review_workflow.sql)가 아직 적용되지 않아 글쓰기 화면을 쓸 수 없습니다. 제작사에 알려 주세요. 사이트의 글은 그대로 보입니다.';
  var NO_RIGHT = '이 계정으로는 할 수 없는 일입니다. 사이트에 싣기(발행), 발행된 글 고치기·내리기, 다른 분이 쓴 글을 휴지통에 넣기·되살리기·영구 삭제는 승인 권한이 있는 분만 할 수 있습니다.';
  var NO_PURIFY = '글을 안전하게 정리하는 도구(DOMPurify)를 불러오지 못해 저장하지 않았습니다. 인터넷 연결을 확인하고 새로고침해 주세요. 쓰던 내용은 이 브라우저에 보관했습니다.';
  var DISCLAIMER = '일반 정보이며 법률 자문이 아닙니다.';

  /* ---------- 브라우저 저장소 (막혀 있어도 화면은 동작) ---------- */
  function ls() { try { return window.localStorage; } catch (e) { return null; } }
  function ss() { try { return window.sessionStorage; } catch (e) { return null; } }
  function sget(st, k) { try { return st ? st.getItem(k) : null; } catch (e) { return null; } }
  function sset(st, k, v) { try { if (st) st.setItem(k, v); } catch (e) { /* 저장 공간이 꽉 찬 경우 등 */ } }
  function sdel(st, k) { try { if (st) st.removeItem(k); } catch (e) { /* 무시 */ } }
  /* '이 컴퓨터에 로그인 유지'를 켰을 때만 localStorage, 아니면 이 창에서만(sessionStorage) 로그인 정보를 둔다 */
  function keepLogin() { return sget(ls(), KEEP_KEY) === '1'; }
  var authStorage = {
    getItem: function (k) { return sget(keepLogin() ? ls() : ss(), k); },
    setItem: function (k, v) { sset(keepLogin() ? ls() : ss(), k, v); },
    removeItem: function (k) { sdel(ls(), k); sdel(ss(), k); }
  };
  var sb = LIVE ? window.supabase.createClient(cfg.supabaseUrl, cfg.supabaseKey, {
    auth: { storage: authStorage, persistSession: true, autoRefreshToken: true, detectSessionInUrl: false }
  }) : null;

  /* 이 글쓰기 화면이 시안 사이트(A·B) 주소 안에 있으면 그 사이트를 '홈'으로 쓴다 (사이트 푸터의 '변호사 로그인'으로 들어온 경우) */
  var ON_SITE = ['a', 'b'].filter(function (k) {
    try { return SITES[k] && new URL(SITES[k]).origin === location.origin; } catch (e) { return false; }
  })[0] || '';
  var HOME = ON_SITE || 'a';

  var TYPES = {
    news: [['bulletin', '영주권 문호'], ['policy', '정책·규정'], ['court', '법원 판결'], ['notice', '이민국 공지']],
    column: [['guide', '실무 가이드'], ['qna', 'Q&A 해설'], ['case', '승인 사례'], ['view', '변호사의 시선']]
  };
  var TYPE_LABEL = {};
  Object.keys(TYPES).forEach(function (b) { TYPES[b].forEach(function (t) { TYPE_LABEL[t[0]] = t[1]; }); });
  var BOARD_LABEL = { news: '이민법 소식', column: '전문가 칼럼' };
  var AREA_HUB = {
    '가족이민': 'green', '취업이민': 'green', '간호사 이민': 'green', '영주권 일반': 'green',
    '취업·투자비자': 'nonimm', '학생·교환': 'nonimm', '방문·무비자': 'nonimm',
    '시민권': 'citizen', '추방재판': 'defense', '웨이버': 'defense'
  };
  var PLACEHOLDER = '<p class="ph">여기에 본문을 쓰세요. 카페에 쓴 글을 복사해 붙여 넣어도 됩니다.</p>';
  var CASE_DISCLAIMER = '개별 사건의 결과는 사실관계와 법적 상황에 따라 다르며, 과거의 결과가 향후 유사한 사건의 결과를 보장하지 않습니다. 사례는 의뢰인 동의를 받아 식별 정보를 지운 뒤 싣습니다.';

  var title = $('#w-title'), body = $('#w-body'), typeBox = $('[data-type-options]');
  var sums = $$('[data-sum]'), progress = $('[data-progress-text]');
  var ogBox = $('[data-og]'), ogTitle = $('[data-og-title]'), ogBoard = $('[data-og-board]');
  var caseBox = $('[data-case-only]'), whenInput = $('[data-when]'), whenLabel = $('[data-when-label]');
  var publishBtn = $('[data-publish]'), draftBtn = $('[data-save-draft]'), deleteBtn = $('[data-delete]'), previewBtn = $('[data-preview]');
  var reviewNote = $('[data-review-note]'), caseLast = $('[data-case-last]');
  var state = {
    editingId: null, editingStatus: null, editingFuture: false, editingAuthor: null, dirty: false, busy: false, me: null,
    loadedAt: null,       /* 불러온 글의 updated_at (다른 곳에서 먼저 고쳤는지 확인용) */
    loadedPaths: [],      /* 불러온 본문이 쓰는 저장소 파일 */
    sessionUploads: [],   /* 이번에 올렸지만 아직 저장하지 않은 파일 */
    clientKey: null, idleOut: false
  };

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function pad(n) { return String(n).padStart(2, '0'); }
  function site(key, path) {
    var base = SITES[key];
    if (base) return base.replace(/\/$/, '') + '/' + path.replace(/\.html/, '');
    return key + '/' + path;
  }
  function uuid() {
    if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
    var b = new Uint8Array(16);
    crypto.getRandomValues(b);
    b[6] = (b[6] & 15) | 64; b[8] = (b[8] & 63) | 128;
    var h = Array.prototype.map.call(b, function (x) { return (x + 256).toString(16).slice(1); }).join('');
    return h.slice(0, 8) + '-' + h.slice(8, 12) + '-' + h.slice(12, 16) + '-' + h.slice(16, 20) + '-' + h.slice(20);
  }

  /* ---------- LA 시간 (외부 라이브러리 없이 Intl로 계산) ---------- */
  var laFmt = new Intl.DateTimeFormat('en-US', { timeZone: 'America/Los_Angeles', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' });
  function laParts(ts) {
    var o = {};
    laFmt.formatToParts(new Date(ts)).forEach(function (p) { if (p.type !== 'literal') o[p.type] = parseInt(p.value, 10); });
    if (o.hour === 24) o.hour = 0;
    return o;
  }
  /* 그 순간 LA가 UTC보다 몇 ms 앞서는지 (보통 -8시간, 서머타임 -7시간) */
  function laOffset(ts) {
    var p = laParts(ts);
    return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) - Math.floor(ts / 1000) * 1000;
  }
  /* LA 벽시계 시각 → 실제 시각(ms). 서머타임 경계도 두 번 맞춰 본다 */
  function laToTs(y, mo, d, h, mi) {
    var guess = Date.UTC(y, mo - 1, d, h, mi);
    var t = guess - laOffset(guess);
    return guess - laOffset(t);
  }
  function laInputToTs(v) {
    var m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(v || '');
    return m ? laToTs(+m[1], +m[2], +m[3], +m[4], +m[5]) : NaN;
  }
  function tsToLaInput(ts) {
    var p = laParts(ts);
    return p.year + '-' + pad(p.month) + '-' + pad(p.day) + 'T' + pad(p.hour) + ':' + pad(p.minute);
  }
  function laLabel(ts) {
    var p = laParts(ts);
    return p.month + '월 ' + p.day + '일 ' + (p.hour < 12 ? '오전 ' : '오후 ') + ((p.hour % 12) || 12) + '시 ' + pad(p.minute) + '분 (LA 시간)';
  }
  function laMonthStart(ts) { var p = laParts(ts); return laToTs(p.year, p.month, 1, 0, 0); }
  function tomorrow8() {
    var p = laParts(Date.now()), d = new Date(Date.UTC(p.year, p.month - 1, p.day + 1));
    return tsToLaInput(laToTs(d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate(), 8, 0));
  }

  /* ---------- 토스트 · 오류 문구 ---------- */
  var toastBox = $('[data-toast-box]'), toastTimer;
  function toast(msg, ms) {
    toastBox.textContent = msg;
    toastBox.classList.add('is-show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastBox.classList.remove('is-show'); }, ms || 3400);
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-toast]');
    if (t) { e.preventDefault(); toast(t.getAttribute('data-toast')); }
  });
  function missingColumn(err) {
    var m = (err && err.message) || '', c = (err && err.code) || '';
    return c === '42703' || c === 'PGRST204' || /column .* does not exist|Could not find the .* column/i.test(m);
  }
  function errText(err) {
    var m = (err && err.message) || '', c = String((err && err.code) || ''), all = m + ' ' + ((err && err.details) || '');
    if (/JWT|session|not authenticated|refresh token|Unauthorized/i.test(m) || c === 'PGRST301') return { auth: true, text: '로그인이 끝났습니다. 다시 로그인하면 쓰던 내용 그대로 저장할 수 있습니다.' };
    if (missingColumn(err)) return { text: MIGRATION_MSG };
    if (/body_html_unsafe/.test(m)) return { text: '본문에 허용되지 않는 코드가 들어 있어 저장하지 않았습니다. 붙여 넣은 내용을 확인해 주세요.' };
    if (c === '23514' || /check constraint/i.test(m)) {
      if (/case_consent/.test(all)) return { text: '승인 사례는 ‘승인 사례 확인’ 세 가지를 모두 체크해야 검토 요청·발행할 수 있습니다.' };
      if (/https/.test(all)) return { text: '링크·사진 주소는 https:// 로 시작해야 합니다.' };
      return { text: '입력한 내용 중 저장 규칙에 맞지 않는 칸이 있습니다.' };
    }
    if (c === '42501' || /row-level security|permission|trash_not_allowed/i.test(m)) return { text: NO_RIGHT };
    if (/maximum allowed size|too large|413/i.test(m)) return { text: '파일이 너무 큽니다. 파일 하나에 50MB까지 올릴 수 있습니다.' };
    if (/mime type|not supported/i.test(m)) return { text: '이 형식의 파일은 올릴 수 없습니다.' };
    if (/Failed to fetch|NetworkError|Load failed|AbortError|timeout/i.test(m) || (err && err.status === 0)) return { text: '인터넷 연결을 확인해 주세요.' };
    return { text: m };
  }
  function fail(prefix, err) {
    var e = errText(err);
    toast(prefix + (e.text ? ' ' + e.text : ''), 7000);
    if (window.console) console.warn(prefix, err);
    if (e.auth && LIVE) {
      /* 쓰던 내용은 지우지 않고 보관한 뒤 로그인 창을 다시 연다 */
      autosaveNow();
      state.me = null;
      showLogin(e.text);
    }
  }

  /* ---------- 게시판 · 글 유형 ---------- */
  function board() { return ($('input[name="board"]:checked') || {}).value || 'news'; }
  function type() { return ($('input[name="type"]:checked') || {}).value || ''; }
  function whenVal() { return ($('input[name="when"]:checked') || {}).value || 'now'; }
  function renderTypes(selected) {
    var b = board();
    typeBox.innerHTML = TYPES[b].map(function (t) {
      return '<label><input type="radio" name="type" value="' + t[0] + '"' + (t[0] === selected ? ' checked' : '') + '><span>' + t[1] + '</span></label>';
    }).join('');
    $$('[data-pick-board]').forEach(function (btn) { btn.setAttribute('aria-pressed', !state.editingId && btn.getAttribute('data-pick-board') === b ? 'true' : 'false'); });
    ogBoard.textContent = BOARD_LABEL[b];
    ogBox.classList.toggle('is-news', b === 'news');
    update();
  }
  function setBoard(b, typ) {
    var r = $('input[name="board"][value="' + b + '"]');
    if (r) r.checked = true;
    renderTypes(typ || '');
  }
  $$('input[name="board"]').forEach(function (r) { r.addEventListener('change', function () { renderTypes(''); }); });

  /* ---------- 역할에 따른 버튼 ---------- */
  function isApprover() { return !LIVE || !!(state.me && state.me.role === 'approver'); }
  /* 작성자가 연 발행된 글(예약 글 포함): 읽기만 한다. 고치거나 내리는 것은 승인자만 (003) */
  function locked() { return LIVE && !!state.me && !isApprover() && state.editingStatus === 'published'; }
  var LOCKED_NOTE = '발행된 글은 승인 권한이 있는 분(변호사님)만 고치거나 사이트에서 내릴 수 있습니다. 고칠 점이 있으면 변호사님께 알려 주세요.';
  function refreshButtons() {
    var st = state.editingStatus, appr = isApprover(), lock = locked();
    if (!LIVE) publishBtn.textContent = st === 'published' ? '고친 내용 발행' : '발행하기';
    else if (appr) publishBtn.textContent = st === 'published' ? '고친 내용 발행' : '승인·발행';
    else publishBtn.textContent = st === 'published' ? '고친 내용 검토 요청' : (st === 'review' ? '검토 요청 다시 보내기' : '검토 요청');
    draftBtn.textContent = st === 'published' && !state.editingFuture ? '사이트에서 내리고 임시 저장' : '임시 저장';
    deleteBtn.hidden = !state.editingId || lock;
    [publishBtn, draftBtn].forEach(function (b) { b.disabled = state.busy || lock; });
    var note = '';
    if (lock) note = LOCKED_NOTE;
    else if (LIVE && state.me && !appr) note = '‘검토 요청’을 보내면 승인 권한이 있는 분(변호사님)이 확인한 뒤 사이트에 싣습니다.';
    else if (LIVE && appr && st === 'review') note = '검토 요청된 글입니다' + (state.editingAuthor ? ' (' + state.editingAuthor + ')' : '') + '. 내용을 확인한 뒤 ‘승인·발행’을 누르세요. 고칠 점이 있으면 ‘임시 저장’으로 돌려보내면 됩니다.';
    reviewNote.textContent = note;
    reviewNote.hidden = !note;
    var label = { draft: '임시 저장 글', review: '검토 대기 글', published: state.editingFuture ? '예약 글' : '발행된 글' }[st] || '';
    $('[data-mode-title]').textContent = state.editingId ? '글 고치기 · ' + label : '새 글 쓰기';
  }

  /* ---------- 새 글 · 고치기 ---------- */
  function okToLeave() {
    if (!state.dirty) return true;
    if (!window.confirm('쓰고 있던 내용이 저장되지 않았습니다. 그래도 넘어갈까요?\n(넘어가면 쓰던 내용과 이번에 올린 사진·영상은 지웁니다)')) return false;
    discardCurrent();
    return true;
  }
  /* 저장하지 않고 버리는 글: 보관본과, 저장한 본문에 없는 이번 업로드 파일을 지운다 (최선을 다하되 실패해도 넘어간다) */
  function discardCurrent() {
    clearAutosave(state.editingId);
    removePaths(state.sessionUploads.filter(function (p) { return state.loadedPaths.indexOf(p) < 0; }));
    state.sessionUploads = [];
    state.dirty = false;
  }
  function setCaseBoxes(on) { $$('[data-case-req]').forEach(function (c) { c.checked = !!on; }); }
  function resetForm(b) {
    state.editingId = null; state.editingStatus = null; state.editingFuture = false; state.editingAuthor = null;
    state.loadedAt = null; state.loadedPaths = []; state.sessionUploads = []; state.clientKey = uuid();
    setBoard(b || board());
    title.value = '';
    body.innerHTML = PLACEHOLDER;
    sums.forEach(function (s) { s.value = ''; });
    $$('input[name="area"]').forEach(function (c) { c.checked = false; });
    setCaseBoxes(false);
    caseLast.hidden = true;
    $('input[name="when"][value="now"]').checked = true;
    whenInput.value = '';
    syncWhen();
    $('[data-thumbs]').innerHTML = '';
    if (history.replaceState) history.replaceState(null, '', location.pathname);
    state.dirty = false;
    refreshButtons();
    update();
  }
  $$('[data-pick-board]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      if (!okToLeave()) return;
      resetForm(btn.getAttribute('data-pick-board'));
      title.focus();
      toast(BOARD_LABEL[board()] + '에 새 글을 씁니다. 글 유형을 골라 주세요.');
    });
  });
  var newBtn = $('[data-new-post]');
  if (newBtn) newBtn.addEventListener('click', function () { if (okToLeave()) { resetForm(); title.focus(); } });

  var EDIT_FIELDS = 'id,board,type,title,summary,body_html,hubs,tags,status,published_at,updated_at,deleted_at,author_name,reviewed_at,case_consent_at';
  function loadPost(id) {
    if (!LIVE) return;
    sb.from('posts').select(EDIT_FIELDS).eq('id', id).maybeSingle().then(function (res) {
      if (res.error) { fail('글을 불러오지 못했습니다.', res.error); return; }
      var p = res.data;
      if (!p) { toast('글을 찾을 수 없습니다.'); resetForm(); return; }
      if (p.deleted_at) {
        toast('휴지통에 있는 글입니다. 왼쪽 목록의 ‘휴지통’에서 되살린 뒤 고칠 수 있습니다.', 6000);
        resetForm(); setFilter('trash'); return;
      }
      state.editingId = p.id; state.editingStatus = p.status; state.editingAuthor = p.author_name || null;
      state.loadedAt = p.updated_at; state.loadedPaths = storagePaths(p.body_html); state.sessionUploads = []; state.clientKey = null;
      setBoard(p.board, p.type);
      title.value = p.title;
      setBody(p.body_html);
      sums.forEach(function (s, i) { s.value = (p.summary || [])[i] || ''; });
      $$('input[name="area"]').forEach(function (c) { c.checked = (p.tags || []).indexOf(c.value) >= 0; });
      /* 승인 사례 확인은 열 때마다 다시 체크한다 (저장할 때마다 확인한 시각이 남는다) */
      setCaseBoxes(false);
      caseLast.hidden = !p.case_consent_at;
      caseLast.textContent = p.case_consent_at ? '지난 확인: ' + laLabel(p.case_consent_at) + '. 이번에도 확인한 뒤 체크해 주세요.' : '';
      var future = new Date(p.published_at).getTime() > Date.now();
      state.editingFuture = future;
      $('input[name="when"][value="' + (future ? 'later' : 'now') + '"]').checked = true;
      whenInput.value = future ? tsToLaInput(p.published_at) : '';
      syncWhen();
      $('[data-thumbs]').innerHTML = '';
      if (history.replaceState) history.replaceState(null, '', location.pathname + '?id=' + p.id);
      state.dirty = false;
      refreshButtons();
      update();
      window.scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' });
      offerRestore(p);
    }, function (err) { fail('글을 불러오지 못했습니다.', err); });
  }

  /* ---------- 글 템플릿 ---------- */
  function rows(labels, cols) {
    return labels.map(function (l) {
      var tds = ''; for (var i = 0; i < cols; i++) tds += '<td></td>';
      return '<tr><th scope="row">' + l + '</th>' + tds + '</tr>';
    }).join('');
  }
  function sec(h, hint) { return '<h2>' + h + '</h2><p class="ph">' + hint + '</p>'; }
  function nextMonthTitle() {
    var p = laParts(Date.now()), y = p.year, m = p.month + 1;
    if (m > 12) { m = 1; y += 1; }
    return y + '년 ' + m + '월 영주권 문호';
  }
  var TEMPLATES = {
    bulletin: {
      board: 'news', type: 'bulletin', title: nextMonthTitle, areas: ['가족이민', '취업이민'],
      html: '<p class="ph">[한 줄 요약] 이번 달 가장 큰 변화를 한 문장으로 적어 주세요.</p>' +
        '<h2>가족이민 문호 (Final Action Date)</h2><table><thead><tr><th scope="col">순위</th><th scope="col">이번 달</th><th scope="col">지난달</th><th scope="col">변동</th></tr></thead><tbody>' + rows(['F1', 'F2A', 'F2B', 'F3', 'F4'], 3) + '</tbody></table>' +
        '<h2>취업이민 문호 (Final Action Date)</h2><table><thead><tr><th scope="col">순위</th><th scope="col">이번 달</th><th scope="col">지난달</th><th scope="col">변동</th></tr></thead><tbody>' + rows(['EB-1', 'EB-2', 'EB-3', 'EB-5'], 3) + '</tbody></table>' +
        sec('이번 달 USCIS 접수 기준', '가족이민·취업이민 각각 Final Action Date와 Dates for Filing 중 어느 표를 쓰는지 적어 주세요.') +
        '<h2>변호사 코멘트</h2><ul><li class="ph">코멘트 1</li><li class="ph">코멘트 2</li><li class="ph">코멘트 3</li></ul>' +
        '<p><a href="https://travel.state.gov/content/travel/en/legal/visa-law0/visa-bulletin.html">출처: 미 국무부 Visa Bulletin</a></p>'
    },
    news: {
      board: 'news', type: 'policy', title: '', areas: [],
      html: sec('한 줄 요약', '무엇이 바뀌었는지 한 문장으로') + sec('무엇이 바뀌었나', '바뀐 내용') + sec('누구에게 영향이 있나', '해당하는 분') +
        sec('시행일', '언제부터 적용되는지') + sec('지금 해야 할 일', '독자가 할 일 2~3가지') + sec('출처', '공식 발표 링크')
    },
    qna: {
      board: 'column', type: 'qna', title: '', areas: [],
      html: sec('질문', '카페 질문을 알아볼 수 없게 다듬어 적어 주세요') + sec('결론부터', '한두 문장으로') + sec('자세한 설명', '근거와 함께') +
        sec('근거', '법령·USCIS 정책 매뉴얼 링크') + sec('주의할 점', '예외나 위험') + sec('관련 글', '함께 읽으면 좋은 글')
    },
    'case': {
      board: 'column', type: 'case', title: '', areas: [],
      html: sec('사건 유형', '예: 시민권자 배우자 초청, I-601 웨이버') + sec('진행 기간', '접수부터 승인까지') + sec('핵심 쟁점', '어려웠던 점') +
        sec('진행 전략', '어떻게 풀었는지') + sec('결과', '승인 날짜') + sec('시사점', '비슷한 상황의 분께') +
        '<p class="disclaim">' + CASE_DISCLAIMER + '</p>'
    }
  };
  $$('[data-template]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      if (!okToLeave()) return;
      var t = TEMPLATES[btn.getAttribute('data-template')];
      resetForm(t.board);
      setBoard(t.board, t.type);
      title.value = typeof t.title === 'function' ? t.title() : t.title;
      body.innerHTML = t.html;
      $$('input[name="area"]').forEach(function (c) { c.checked = t.areas.indexOf(c.value) >= 0; });
      state.dirty = false;
      update();
      (title.value ? body : title).focus();
      toast('‘' + btn.textContent.trim() + '’ 틀을 불러왔습니다. 회색 글씨 자리만 채우시면 됩니다.');
    });
  });

  /* ---------- 글자 모양 ---------- */
  function exec(cmd, val) { try { return document.execCommand(cmd, false, val); } catch (e) { return false; } }
  $$('[data-cmd]').forEach(function (b) {
    b.addEventListener('mousedown', function (e) { e.preventDefault(); });
    b.addEventListener('click', function () {
      body.focus();
      var c = b.getAttribute('data-cmd');
      if (c === 'bold' || c === 'italic') exec(c);
      else if (c === 'h2') exec('formatBlock', 'h2');
      else if (c === 'p') exec('formatBlock', 'p');
      else if (c === 'ul') exec('insertUnorderedList');
      else if (c === 'quote') exec('formatBlock', 'blockquote');
      else if (c === 'link') {
        var url = window.prompt('연결할 주소를 붙여 넣으세요 (https://로 시작)', 'https://');
        if (url && /^https?:\/\/\S+$/i.test(url)) exec('createLink', url);
        else if (url) toast('https:// 로 시작하는 주소를 넣어 주세요.');
      }
      markDirty();
    });
  });
  body.addEventListener('focusin', function (e) {
    var ph = e.target.closest && e.target.closest('.ph');
    if (ph) ph.classList.remove('ph');
  });
  body.addEventListener('click', function (e) {
    var ph = e.target.closest('.ph, .cap-ph');
    if (ph) { ph.classList.remove('ph', 'cap-ph'); ph.textContent = ''; }
  });
  /* 붙여넣기·끌어다 놓기: 글자 모양은 버리고 문단만 살린다 (다른 사이트의 HTML은 넣지 않는다) */
  function insertPlain(text) {
    if (/^\s*https?:\/\/\S+\s*$/.test(text) && ytInfo(text.trim())) { addYoutube(text.trim()); return; }
    var html = text.replace(/\r/g, '').split(/\n{2,}/).map(function (p) {
      var t = esc(p.trim()).replace(/\n/g, '<br>');
      return t ? '<p>' + t + '</p>' : '';
    }).join('');
    $$('.ph', body).forEach(function (el) { el.remove(); });
    exec('insertHTML', html);
    markDirty();
    toast('붙여 넣은 글의 글자 모양을 정리했습니다.');
  }
  body.addEventListener('paste', function (e) {
    var cd = e.clipboardData || window.clipboardData;
    if (cd && cd.files && cd.files.length) { e.preventDefault(); addFiles(cd.files); return; }
    var text = cd ? cd.getData('text/plain') : '';
    if (!text) return;
    e.preventDefault();
    insertPlain(text);
  });
  var dragInside = false;
  body.addEventListener('dragstart', function () { dragInside = true; });
  document.addEventListener('dragend', function () { dragInside = false; });
  function caretAt(e) {
    var r = null;
    if (document.caretRangeFromPoint) r = document.caretRangeFromPoint(e.clientX, e.clientY);
    else if (document.caretPositionFromPoint) {
      var pos = document.caretPositionFromPoint(e.clientX, e.clientY);
      if (pos) { r = document.createRange(); r.setStart(pos.offsetNode, pos.offset); r.collapse(true); }
    }
    if (r && body.contains(r.startContainer)) {
      var sel = window.getSelection();
      sel.removeAllRanges(); sel.addRange(r);
      lastRange = r.cloneRange();
    }
  }
  body.addEventListener('dragover', function (e) { if (!dragInside) e.preventDefault(); });
  body.addEventListener('drop', function (e) {
    if (dragInside) { dragInside = false; return; }  /* 본문 안에서 옮기기는 브라우저에 맡긴다 */
    var dt = e.dataTransfer;
    if (!dt) return;
    e.preventDefault();
    e.stopPropagation();
    caretAt(e);
    if (dt.files && dt.files.length) { addFiles(dt.files); return; }
    var text = dt.getData('text/plain') || dt.getData('text/uri-list');
    if (!text && dt.getData('text/html')) {
      var t = document.createElement('template');
      t.innerHTML = dt.getData('text/html');
      text = t.content.textContent || '';
    }
    if (text) { body.focus(); insertPlain(text); }
  });
  /* 편집기 밖에 파일을 잘못 떨어뜨려도 브라우저가 그 파일로 넘어가지 않게 */
  ['dragover', 'drop'].forEach(function (ev) {
    window.addEventListener(ev, function (e) {
      if (e.dataTransfer && Array.prototype.indexOf.call(e.dataTransfer.types || [], 'Files') >= 0) e.preventDefault();
    });
  });

  /* ---------- 안전한 HTML (DOMPurify) ---------- */
  /* 사이트 글 화면의 모양을 내는 class 만 남긴다 (seed 의 ADIT 글·post.html 이 쓰는 것) */
  var SAVE_CLASSES = { steps: 1, callout: 1, official: 1, official__title: 1, 'table-wrap': 1, disclaim: 1 };
  var EDIT_CLASSES = { steps: 1, callout: 1, official: 1, official__title: 1, 'table-wrap': 1, disclaim: 1, ph: 1, 'cap-ph': 1 };
  var classOk = SAVE_CLASSES;
  var PURIFY = {
    FORBID_TAGS: ['style', 'form', 'input', 'button', 'script', 'iframe', 'object', 'embed', 'textarea', 'select', 'link', 'meta', 'base'],
    ALLOWED_ATTR: ['href', 'src', 'alt', 'scope', 'colspan', 'rowspan', 'title', 'class'],
    ALLOW_DATA_ATTR: true
  };
  if (window.DOMPurify && window.DOMPurify.addHook) {
    window.DOMPurify.addHook('uponSanitizeAttribute', function (node, data) {
      if (data.attrName === 'class') {
        var keep = String(data.attrValue || '').split(/\s+/).filter(function (c) { return classOk[c]; }).join(' ');
        if (keep) data.attrValue = keep; else data.keepAttr = false;
      } else if ((data.attrName === 'src' || data.attrName === 'href') && /^\s*(data|blob|javascript|vbscript):/i.test(data.attrValue || '')) {
        data.keepAttr = false;
      }
    });
  }
  function purify(html, classes) {
    classOk = classes;
    try { return window.DOMPurify.sanitize(html, PURIFY); } finally { classOk = SAVE_CLASSES; }
  }
  /* 저장된 본문(영상은 링크로 저장돼 있다)을 편집 화면용으로 바꾼다. 화면에 붙이기 전에 정리하고, 붙이지 않은 template 안에서 다룬다 */
  function toEditor(html) {
    if (!window.DOMPurify) return null;
    var tpl = document.createElement('template');
    tpl.innerHTML = purify(html, EDIT_CLASSES);
    $$('figure[data-media]', tpl.content).forEach(function (f) {
      var cap = f.querySelector('figcaption'), text = cap ? cap.textContent.trim() : '';
      var kind = f.getAttribute('data-media'), id = f.getAttribute('data-id') || '', el = null;
      if (kind === 'youtube' && /^[A-Za-z0-9_-]{11}$/.test(id)) el = youtubeFigure(id, f.getAttribute('data-shape') === 'short' ? 'short' : 'wide', text);
      else if (kind === 'video' && /^https:\/\//.test(f.getAttribute('data-src') || '')) el = videoFigure(f.getAttribute('data-src'), text);
      if (el) f.replaceWith(el);
    });
    return tpl.content;
  }
  function setBody(html) {
    body.innerHTML = '';
    if (!html) { body.innerHTML = PLACEHOLDER; return; }
    var frag = toEditor(html);
    if (!frag) {
      /* DOMPurify 가 없으면 글자만 보여 준다 (저장은 막는다) */
      var t = document.createElement('template');
      t.innerHTML = html;
      var p = document.createElement('p');
      p.textContent = t.content.textContent || '';
      body.appendChild(p);
      toast(NO_PURIFY, 8000);
      return;
    }
    if (frag.childNodes.length) body.appendChild(frag); else body.innerHTML = PLACEHOLDER;
  }

  /* ---------- 사진 · 영상 ---------- */
  var drop = $('[data-drop]'), fileInput = $('[data-file]'), thumbs = $('[data-thumbs]'), uplBox = $('[data-upload-status]');
  var MAX_VIDEO = 50 * 1024 * 1024, MAX_GIF = 10 * 1024 * 1024;
  var YT_RE = /(?:youtube\.com\/(?:watch\?(?:\S*?&)?v=|shorts\/|embed\/|live\/)|youtu\.be\/)([A-Za-z0-9_-]{11})/;
  var CAP_IMG = '사진 설명을 적어 주세요', CAP_VID = '영상 설명을 적어 주세요';
  var VIDEO_TYPES = { mp4: 'video/mp4', m4v: 'video/mp4', webm: 'video/webm' };
  var MOV_MSG = '아이폰 .mov 영상은 브라우저마다 재생이 달라 올리지 않습니다. 유튜브에 ‘일부 공개’로 올린 뒤 그 주소를 본문에 붙여 넣거나, mp4로 바꿔 올려 주세요.';

  /* 커서가 있던 자리를 기억해 두었다가 사진·영상을 그 문단 아래에 넣는다 */
  var lastRange = null;
  document.addEventListener('selectionchange', function () {
    var sel = window.getSelection();
    if (sel && sel.rangeCount && body.contains(sel.getRangeAt(0).startContainer)) lastRange = sel.getRangeAt(0).cloneRange();
  });
  function insertBlock(node) {
    $$('.ph', body).forEach(function (el) { el.remove(); });
    var at = null;
    if (lastRange && body.contains(lastRange.startContainer)) {
      if (lastRange.startContainer === body) at = body.childNodes[lastRange.startOffset - 1] || null;
      else { at = lastRange.startContainer; while (at && at.parentNode !== body) at = at.parentNode; }
    }
    if (at) body.insertBefore(node, at.nextSibling); else body.appendChild(node);
    if (!node.nextSibling) { var p = document.createElement('p'); p.innerHTML = '<br>'; body.appendChild(p); }
    var r = document.createRange(); r.setStartAfter(node); r.collapse(true); lastRange = r;
    markDirty();
    update();
  }
  function caption(text, ph) {
    var c = document.createElement('figcaption');
    c.setAttribute('contenteditable', 'true');
    c.textContent = text || ph;
    if (!text) c.className = 'cap-ph';
    return c;
  }
  function imageFigure(src, cap) {
    var fig = document.createElement('figure'), im = document.createElement('img');
    im.alt = ''; im.src = src;
    fig.appendChild(im); fig.appendChild(caption(cap, CAP_IMG));
    return fig;
  }
  function youtubeFigure(id, shape, cap) {
    var fig = document.createElement('figure');
    fig.setAttribute('data-media', 'youtube'); fig.setAttribute('data-id', id); fig.setAttribute('data-shape', shape);
    fig.setAttribute('contenteditable', 'false');
    fig.className = 'adm-media adm-media--' + shape;
    fig.innerHTML = '<span class="adm-media__frame"><img alt="" src="https://i.ytimg.com/vi/' + id + '/hqdefault.jpg">' +
      '<span class="adm-media__badge">▶ YouTube' + (shape === 'short' ? ' Shorts' : '') + '</span></span>';
    fig.appendChild(caption(cap, CAP_VID));
    return fig;
  }
  function videoFigure(src, cap) {
    var fig = document.createElement('figure');
    fig.setAttribute('data-media', 'video'); fig.setAttribute('data-src', src);
    fig.setAttribute('contenteditable', 'false');
    fig.className = 'adm-media adm-media--file';
    var frame = document.createElement('span'), v = document.createElement('video');
    frame.className = 'adm-media__frame';
    v.controls = true; v.preload = 'metadata'; v.setAttribute('playsinline', ''); v.src = src;
    frame.appendChild(v);
    fig.appendChild(frame); fig.appendChild(caption(cap, CAP_VID));
    return fig;
  }
  function ytInfo(url) {
    var m = YT_RE.exec(url || '');
    return m ? { id: m[1], shape: /\/shorts\//.test(url) ? 'short' : 'wide' } : null;
  }
  function addYoutube(url) {
    var v = ytInfo(url);
    if (!v) { toast('유튜브 주소를 확인해 주세요. 예: https://youtube.com/shorts/… 또는 https://youtu.be/…', 6000); return false; }
    insertBlock(youtubeFigure(v.id, v.shape));
    toast(v.shape === 'short' ? '유튜브 숏츠를 넣었습니다. 사이트에서는 세로 화면으로 재생됩니다.' : '유튜브 영상을 넣었습니다.');
    return true;
  }
  function shrink(file) {
    return new Promise(function (resolve, reject) {
      var url = URL.createObjectURL(file), img = new Image();
      img.onload = function () {
        var s = Math.min(1, 1600 / Math.max(img.naturalWidth, img.naturalHeight));
        var c = document.createElement('canvas');
        c.width = Math.round(img.naturalWidth * s); c.height = Math.round(img.naturalHeight * s);
        c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
        URL.revokeObjectURL(url);
        c.toBlob(function (b) {
          if (b && b.type === 'image/webp') return resolve(b);
          c.toBlob(function (j) { j ? resolve(j) : reject(new Error('사진을 바꾸지 못했습니다.')); }, 'image/jpeg', 0.85);
        }, 'image/webp', 0.85);
      };
      img.onerror = function () { URL.revokeObjectURL(url); reject(new Error('이 형식의 사진은 읽을 수 없습니다(HEIC 등). JPG나 PNG로 올려 주세요.')); };
      img.src = url;
    });
  }
  /* 이 브라우저가 실제로 재생할 수 있는 영상인지 미리 열어 본다 (HEVC 등 재생 안 되는 mp4 거르기) */
  function probeVideo(f) {
    return new Promise(function (resolve) {
      var v = document.createElement('video'), url = URL.createObjectURL(f), finished = false;
      var timer = setTimeout(function () { finish(true); }, 8000);  /* 판단이 늦으면 막지 않는다 */
      function finish(ok) {
        if (finished) return;
        finished = true; clearTimeout(timer);
        v.removeAttribute('src'); try { v.load(); } catch (e) { /* 무시 */ }
        URL.revokeObjectURL(url);
        resolve(ok);
      }
      v.preload = 'metadata'; v.muted = true;
      v.onloadedmetadata = function () { finish(v.videoWidth > 0); };
      v.onerror = function () { finish(false); };
      v.src = url;
    });
  }
  function rid() { return Date.now().toString(36) + Math.random().toString(36).slice(2, 8); }
  function newPath(ext) { var p = laParts(Date.now()); return 'uploads/' + p.year + '/' + pad(p.month) + '/' + rid() + '.' + ext; }
  function publicUrl(path) { return sb.storage.from('post-images').getPublicUrl(path).data.publicUrl; }
  /* 진행률을 보려고 저장소 API에 XHR로 직접 올린다 (supabase-js 업로드는 진행률을 알려 주지 않는다) */
  function xhrUpload(path, blob, onProgress) {
    return sb.auth.getSession().then(function (r) {
      var token = r.data && r.data.session && r.data.session.access_token;
      if (!token) throw new Error('JWT session missing');
      return new Promise(function (resolve, reject) {
        var x = new XMLHttpRequest();
        x.open('POST', BASE_URL + '/storage/v1/object/post-images/' + path);
        x.setRequestHeader('Authorization', 'Bearer ' + token);
        x.setRequestHeader('apikey', cfg.supabaseKey);
        x.setRequestHeader('x-upsert', 'false');
        x.setRequestHeader('cache-control', 'max-age=31536000');
        x.setRequestHeader('Content-Type', blob.type || 'application/octet-stream');
        x.timeout = 15 * 60000;
        if (x.upload) x.upload.onprogress = function (e) { if (e.lengthComputable && onProgress) onProgress(e.loaded / e.total); };
        x.onload = function () {
          if (x.status >= 200 && x.status < 300) { resolve(path); return; }
          var msg = '';
          try { var j = JSON.parse(x.responseText); msg = j.message || j.error || ''; } catch (e) { msg = ''; }
          var err = new Error(msg || ('upload ' + x.status));
          err.status = x.status;
          reject(err);
        };
        x.onerror = function () { reject(new Error('Failed to fetch')); };
        x.ontimeout = function () { reject(new Error('timeout')); };
        x.send(blob);
      });
    });
  }
  /* 우리 저장소(post-images)에 올린 파일 경로만 골라낸다 */
  function storagePaths(html) {
    var out = [];
    if (!LIVE || !html) return out;
    var re = new RegExp(STORAGE_PREFIX.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&') + '(uploads/[A-Za-z0-9/_.\\-]+)', 'g'), m;
    while ((m = re.exec(html))) if (out.indexOf(m[1]) < 0) out.push(m[1]);
    return out;
  }
  function removePaths(paths) {
    var list = (paths || []).filter(function (p, i, a) { return p && a.indexOf(p) === i; });
    if (!LIVE || !state.me || !list.length) return Promise.resolve();
    return sb.storage.from('post-images').remove(list).then(function (res) {
      if (res.error && window.console) console.warn('[시연판] 파일을 지우지 못했습니다.', res.error);
    }, function (err) { if (window.console) console.warn('[시연판] 파일을 지우지 못했습니다.', err); });
  }
  function thumb(src, label, isVideo) {
    var t = document.createElement('figure');
    t.innerHTML = (isVideo ? '<video muted preload="metadata"></video>' : '<img alt="">') + '<figcaption>' + esc(label) + '</figcaption>';
    t.firstChild.src = src;
    thumbs.appendChild(t);
  }
  function uploadRow(name) {
    var li = document.createElement('li');
    li.innerHTML = '<span class="adm-upl__name"></span><span class="adm-upl__st">기다리는 중</span><span class="adm-upl__bar"><span></span></span>';
    li.firstChild.textContent = name;
    uplBox.appendChild(li);
    return {
      set: function (t) { li.children[1].textContent = t; },
      progress: function (r) { var n = Math.round(r * 100); li.children[1].textContent = '올리는 중 ' + n + '%'; li.children[2].firstChild.style.width = n + '%'; },
      ok: function () { li.className = 'is-ok'; li.children[1].textContent = '완료'; li.children[2].firstChild.style.width = '100%'; },
      err: function (t) { li.className = 'is-err'; li.children[1].textContent = t || '실패'; li.children[2].firstChild.style.width = '100%'; }
    };
  }
  function extOf(f) { return ((/\.([a-z0-9]+)$/i.exec(f.name || '') || [])[1] || '').toLowerCase(); }
  function isMov(f) { return f.type === 'video/quicktime' || extOf(f) === 'mov' || extOf(f) === 'qt'; }
  function videoBlob(f) {
    var t = VIDEO_TYPES[extOf(f)] || ({ 'video/mp4': 'video/mp4', 'video/webm': 'video/webm' })[f.type];
    if (!t) return null;
    return { blob: f.type === t ? f : new Blob([f], { type: t }), ext: t === 'video/webm' ? 'webm' : 'mp4' };
  }
  function addFiles(files) {
    var list = Array.prototype.slice.call(files || []);
    var movs = list.filter(isMov);
    list = list.filter(function (f) { return !isMov(f); });
    if (movs.length) toast(MOV_MSG, 9000);
    var imgs = list.filter(function (f) { return /^image\//.test(f.type) || /\.(heic|heif)$/i.test(f.name); });
    var vids = list.filter(function (f) { return !!videoBlob(f); });
    if (!imgs.length && !vids.length) {
      if (!movs.length) toast(list.some(function (f) { return /^video\//.test(f.type); }) ? '영상은 mp4(H.264)·webm만 올릴 수 있습니다.' : '사진이나 영상 파일만 올릴 수 있습니다.');
      return;
    }
    if (vids.some(function (f) { return f.size > MAX_VIDEO; })) {
      toast('영상 파일은 50MB까지 올릴 수 있습니다. 긴 영상은 유튜브에 ‘일부 공개’로 올린 뒤 주소를 넣어 주세요.', 7000);
      vids = vids.filter(function (f) { return f.size <= MAX_VIDEO; });
      if (!imgs.length && !vids.length) return;
    }
    if (!LIVE) {
      imgs.forEach(function (f) { insertBlock(imageFigure(URL.createObjectURL(f))); });
      vids.forEach(function (f) { insertBlock(videoFigure(URL.createObjectURL(f))); });
      toast('시안 화면이라 사진·영상은 저장되지 않습니다.');
      return;
    }
    if (!state.me) { toast('로그인한 뒤에 사진·영상을 올릴 수 있습니다.'); return; }
    if (state.busy) { toast('앞의 저장·올리기가 끝난 뒤에 다시 해 주세요.'); return; }
    var jobs = imgs.map(function (f) { return ['img', f]; }).concat(vids.map(function (f) { return ['vid', f]; }));
    uplBox.innerHTML = '';
    uplBox.hidden = false;
    var ui = jobs.map(function (j) { return uploadRow((j[0] === 'vid' ? '영상 · ' : '사진 · ') + j[1].name); });
    var done = [], current = 0;
    toast('올리는 중입니다… 아래에서 진행 상황을 볼 수 있습니다.', 4000);
    setBusy(true);
    function prepare(j) {
      var f = j[1];
      if (j[0] === 'vid') {
        return probeVideo(f).then(function (ok) {
          if (!ok) throw new Error('이 영상은 브라우저에서 재생할 수 없는 형식입니다(아이폰 HEVC 등). mp4(H.264)로 바꾸거나 유튜브에 ‘일부 공개’로 올린 뒤 주소를 넣어 주세요.');
          var v = videoBlob(f);
          return { blob: v.blob, ext: v.ext, video: true, label: (Math.round(f.size / 104857.6) / 10) + 'MB · 영상' };
        });
      }
      if (f.type === 'image/gif') {
        if (f.size > MAX_GIF) return Promise.reject(new Error('GIF는 10MB까지 올릴 수 있습니다.'));
        return Promise.resolve({ blob: f, ext: 'gif', label: Math.round(f.size / 1024) + 'KB · GIF' });
      }
      return shrink(f).then(function (blob) {
        var webp = blob.type === 'image/webp';
        return { blob: blob, ext: webp ? 'webp' : 'jpg', label: Math.round(blob.size / 1024) + 'KB · ' + (webp ? 'WebP' : 'JPG') };
      });
    }
    jobs.reduce(function (chain, j, i) {
      return chain.then(function () {
        current = i;
        ui[i].set('준비 중');
        return prepare(j).then(function (prep) {
          var path = newPath(prep.ext);
          ui[i].progress(0);
          return xhrUpload(path, prep.blob, ui[i].progress).then(function () {
            done.push({ path: path, url: publicUrl(path), video: !!prep.video, label: prep.label });
            ui[i].ok();
          });
        });
      });
    }, Promise.resolve()).then(function () {
      setBusy(false);
      /* 모두 올라간 뒤에 한꺼번에 본문에 넣는다 */
      done.forEach(function (d) {
        state.sessionUploads.push(d.path);
        insertBlock(d.video ? videoFigure(d.url) : imageFigure(d.url));
        thumb(d.url, d.label, d.video);
      });
      autosaveNow();
      toast('커서가 있던 자리에 넣었습니다. 아래 설명 칸을 눌러 설명을 적어 주세요.');
      setTimeout(function () { if (!state.busy) uplBox.hidden = true; }, 6000);
    }, function (err) {
      setBusy(false);
      ui[current].err('실패');
      for (var k = current + 1; k < ui.length; k++) ui[k].err('취소');
      /* 이번에 함께 올린 파일은 본문에 넣지 않고 지운다 */
      removePaths(done.map(function (d) { return d.path; }));
      fail('올리지 못했습니다' + (done.length ? '(함께 올린 ' + done.length + '개도 취소했습니다)' : '') + '.', err);
    });
  }
  ['dragenter', 'dragover'].forEach(function (ev) { drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add('is-over'); }); });
  ['dragleave', 'drop'].forEach(function (ev) { drop.addEventListener(ev, function () { drop.classList.remove('is-over'); }); });
  drop.addEventListener('drop', function (e) { e.preventDefault(); addFiles(e.dataTransfer.files); });
  fileInput.addEventListener('change', function () { addFiles(fileInput.files); fileInput.value = ''; });
  $('[data-pick-image]').addEventListener('click', function () { fileInput.click(); });
  var ytBtn = $('[data-pick-youtube]');
  if (ytBtn) {
    ytBtn.addEventListener('mousedown', function (e) { e.preventDefault(); });
    ytBtn.addEventListener('click', function () {
      var u = window.prompt('유튜브 영상 주소를 붙여 넣으세요 (숏츠 주소도 됩니다)', 'https://');
      if (u && u.trim() !== 'https://') addYoutube(u.trim());
    });
  }

  /* ---------- 발행 전 확인 ---------- */
  /* 저장할 HTML. DOMPurify 가 없으면 null (저장하지 않는다) */
  function cleanBody() {
    if (!window.DOMPurify) return null;
    var tpl = document.createElement('template');
    tpl.innerHTML = body.innerHTML;
    var box = tpl.content;
    $$('.ph', box).forEach(function (el) { el.remove(); });
    $$('figcaption', box).forEach(function (fc) {
      var t = fc.textContent.trim();
      if (fc.classList.contains('cap-ph') || !t || t === CAP_IMG || t === CAP_VID) fc.remove();
    });
    /* 영상은 안전한 표시(링크 + data-*)로 저장하고, 사이트에서 live.js 가 재생기로 바꾼다 */
    $$('figure[data-media]', box).forEach(function (f) {
      var kind = f.getAttribute('data-media'), cap = f.querySelector('figcaption'), out = document.createElement('figure');
      out.setAttribute('data-media', kind);
      if (kind === 'youtube') {
        var id = f.getAttribute('data-id') || '';
        if (!/^[A-Za-z0-9_-]{11}$/.test(id)) { f.remove(); return; }
        out.setAttribute('data-id', id);
        out.setAttribute('data-shape', f.getAttribute('data-shape') === 'short' ? 'short' : 'wide');
        out.innerHTML = '<a href="https://www.youtube.com/watch?v=' + id + '">YouTube 영상 보기</a>';
      } else {
        var src = f.getAttribute('data-src') || '';
        if (!/^https:\/\//.test(src)) { f.remove(); return; }
        out.setAttribute('data-src', src);
        var a = document.createElement('a'); a.href = src; a.textContent = '영상 보기';
        out.appendChild(a);
      }
      if (cap) { var c = document.createElement('figcaption'); c.textContent = cap.textContent.trim(); out.appendChild(c); }
      f.replaceWith(out);
    });
    $$('[contenteditable]', box).forEach(function (el) { el.removeAttribute('contenteditable'); });
    $$('[style]', box).forEach(function (el) { el.removeAttribute('style'); });
    $$('p, h2, h3, li', box).forEach(function (el) { if (!el.textContent.trim() && !el.querySelector('img')) el.remove(); });
    return purify(tpl.innerHTML.trim(), SAVE_CLASSES);
  }
  function bodyText() {
    var html = cleanBody(), t = document.createElement('template');
    t.innerHTML = html === null ? body.innerHTML : html;
    if (html === null) $$('.ph', t.content).forEach(function (el) { el.remove(); });
    return (t.content.textContent || '').trim();
  }
  function caseChecked() { return $$('[data-case-req]').every(function (c) { return c.checked; }); }
  function checks() {
    return {
      title: title.value.trim().length > 0,
      type: !!type(),
      area: $$('input[name="area"]:checked').length > 0,
      summary: sums.every(function (s) { return s.value.trim().length > 0; }),
      caseOk: type() !== 'case' || caseChecked()
    };
  }
  function update() {
    var c = checks();
    var n = [c.title, c.type, c.area, c.summary].filter(Boolean).length;
    progress.textContent = n + ' / 4';
    progress.classList.toggle('is-done', n === 4 && c.caseOk);
    $('[data-check="type"]').classList.toggle('is-done', c.type);
    $('[data-check="area"]').classList.toggle('is-done', c.area);
    $('[data-check="summary"]').classList.toggle('is-done', c.summary);
    $('[data-check="image"]').classList.add('is-done');
    caseBox.hidden = type() !== 'case';
    caseBox.classList.toggle('is-done', c.caseOk);
    ogTitle.textContent = title.value.trim() || '제목을 입력하면 여기에 표시됩니다';
    $$('.chk.is-missing').forEach(function (el) {
      var k = el.getAttribute('data-check');
      if ((k && c[k]) || (el === caseBox && c.caseOk)) el.classList.remove('is-missing');
    });
  }
  function inForm(t) { return t && t.closest && t.closest('.adm-main, .adm-panel'); }
  document.addEventListener('input', function (e) {
    if (inForm(e.target)) markDirty();
    update();
  });
  /* 예약: 비어 있거나 이미 지난 시간이면 내일 오전 8시(LA)로 채운다 */
  function syncWhen() {
    var later = whenVal() === 'later';
    whenInput.hidden = !later;
    if (whenLabel) whenLabel.hidden = !later;
    if (!later) return;
    whenInput.min = tsToLaInput(Date.now());
    var ts = laInputToTs(whenInput.value);
    if (!whenInput.value || !isFinite(ts) || ts <= Date.now()) whenInput.value = tomorrow8();
  }
  function checkWhen() {
    if (whenVal() !== 'later') return true;
    var ts = laInputToTs(whenInput.value);
    if (!isFinite(ts)) { toast('예약 날짜와 시간(LA 시간)을 넣어 주세요.'); whenInput.focus(); return false; }
    if (ts <= Date.now() + 60000) {
      toast('예약 시간이 이미 지났습니다. 앞으로의 시간(LA 시간)으로 바꾸거나 ‘지금’을 골라 주세요.', 6000);
      whenInput.focus();
      return false;
    }
    return true;
  }
  document.addEventListener('change', function (e) {
    if (e.target.name === 'when') syncWhen();
    if (inForm(e.target)) markDirty();
    update();
  });

  /* ---------- SNS 공유 키트 ---------- */
  var kit = $('#kit'), kitText = $('#kit-text'), kitTabs = $$('[data-kit]');
  var kitData = {};
  function tag(s) { return '#' + s.replace(/[\s·()]/g, ''); }
  function buildKit(id) {
    var b = board(), t = title.value.trim(), s = sums.map(function (x) { return x.value.trim(); });
    var areas = $$('input[name="area"]:checked').map(function (c) { return c.value; });
    var base = id ? site(HOME, 'post.html') + '?id=' + id : 'https://vincentkimlaw.com/' + b + '/1236?';
    var url = function (src) { return base + (id ? '&' : '') + 'utm_source=' + src + '&utm_medium=social&utm_campaign=' + b; };
    kitData = {
      kakao: '[' + BOARD_LABEL[b] + '] ' + t + '\n\n• ' + s[0] + '\n• ' + s[1] + '\n• ' + s[2] + '\n\n👉 ' + url('kakao') + '\n\n' + DISCLAIMER,
      naver: t + '\n\n' + s.join('\n') + '\n\n▶ 홈페이지에서 전문 보기\n' + url('naver') +
        '\n\n────────\n김형걸 이민법 변호사 (Vincent Kim)\n전화 (213) 703-6828 · 카카오톡 hkimlaw16\n' + DISCLAIMER,
      threads: s[0] + '\n\n' + s[1] + ' ' + s[2] + '\n\n자세히: ' + url('threads') + '\n\n' + DISCLAIMER + '\n\n#미국이민 #이민법 ' + areas.map(tag).join(' '),
      insta: '[1장 · 표지] ' + t + '\n[2장] ' + s[0] + '\n[3장] ' + s[1] + '\n[4장] ' + s[2] +
        '\n[5장 · 마무리] 내 상황이 궁금하다면 프로필 링크에서 상담 신청 (' + DISCLAIMER + ')\n\n캡션: ' + s[0] + ' 자세한 내용은 프로필 링크에서. ' + DISCLAIMER + ' #미국이민 ' + areas.map(tag).join(' '),
      shorts: '(0~5초) 질문으로 시작: “' + t + '”\n\n(5~45초) 핵심 세 가지\n1. ' + s[0] + '\n2. ' + s[1] + '\n3. ' + s[2] +
        '\n\n(45~55초) 마무리: 자세한 내용은 프로필 링크의 홈페이지 글에서 확인하세요. 김형걸 변호사였습니다.\n(화면 아래 자막) ' + DISCLAIMER
    };
    var va = $('[data-kit-view="a"]'), vb = $('[data-kit-view="b"]'), vboard = $('[data-kit-board]');
    if (id) {
      va.href = site('a', 'post.html') + '?id=' + id; vb.href = site('b', 'post.html') + '?id=' + id;
      vboard.href = site(HOME, b === 'news' ? 'news.html' : 'column.html');
    }
    va.hidden = vb.hidden = vboard.hidden = !id;
  }
  function showKit(key) {
    kitTabs.forEach(function (b) {
      var on = b.getAttribute('data-kit') === key;
      b.setAttribute('aria-selected', on ? 'true' : 'false');
      b.tabIndex = on ? 0 : -1;
      if (on) $('#kit-panel').setAttribute('aria-labelledby', b.id);
    });
    kitText.value = kitData[key];
  }
  kitTabs.forEach(function (b, i) {
    b.id = 'kit-tab-' + i;
    b.addEventListener('click', function () { showKit(b.getAttribute('data-kit')); });
    b.addEventListener('keydown', function (e) {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      e.preventDefault();
      var n = kitTabs[(i + (e.key === 'ArrowRight' ? 1 : -1) + kitTabs.length) % kitTabs.length];
      n.focus(); showKit(n.getAttribute('data-kit'));
    });
  });
  $('[data-kit-copy]').addEventListener('click', function () {
    var done = function () { toast('문구를 복사했습니다. 붙여 넣기만 하시면 됩니다.'); };
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(kitText.value).then(done, function () { kitText.select(); toast('문구를 선택했습니다. 복사(⌘C 또는 Ctrl+C)해 주세요.'); });
    } else {
      kitText.focus(); kitText.select();
      var ok = false; try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      if (ok) done(); else toast('문구를 선택했습니다. 복사(⌘C 또는 Ctrl+C)해 주세요.');
    }
  });
  function openKit(id, statusText) {
    buildKit(id);
    $('[data-kit-status]').textContent = statusText;
    showKit('kakao');
    kit.classList.add('is-open');
    kit.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
    setTimeout(function () { kitTabs[0].focus(); }, reduce ? 0 : 60);
  }
  function closeKit() {
    if (!kit.classList.contains('is-open')) return;
    kit.classList.remove('is-open');
    kit.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
    publishBtn.focus();
  }
  $('[data-kit-close]').addEventListener('click', closeKit);
  kit.addEventListener('click', function (e) { if (e.target === kit) closeKit(); });
  function trapTab(e, box) {
    var f = $$('button, a[href], textarea, iframe', box).filter(function (el) { return el.offsetWidth || el.offsetHeight; });
    var first = f[0], last = f[f.length - 1];
    if (!first) return;
    if (!box.contains(document.activeElement)) { e.preventDefault(); first.focus(); }
    else if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  }
  document.addEventListener('keydown', function (e) {
    if (!pvBox.hidden) {
      if (e.key === 'Escape') closePreview();
      else if (e.key === 'Tab') trapTab(e, pvBox);
      return;
    }
    if (!kit.classList.contains('is-open')) return;
    if (e.key === 'Escape') { closeKit(); return; }
    if (e.key === 'Tab') trapTab(e, kit);
  });

  /* ---------- 미리보기 (사이트의 글 화면 모양) ----------
     post.html?preview=1 을 창 안에 띄우고, 쓰고 있는 글(저장 전이라도)을 postMessage로 넘긴다.
     글 화면(live.js)은 이 글쓰기 화면에서 온 메시지만 받아 같은 정리(DOMPurify)를 거쳐 그린다. */
  var pvBox = $('[data-preview-box]'), pvFrame = $('[data-preview-frame]'), pvData = null, pvSite = HOME;
  function siteOrigins() {
    return Object.keys(SITES).map(function (k) { try { return new URL(SITES[k]).origin; } catch (e) { return ''; } }).filter(Boolean);
  }
  function loadPreview(key) {
    pvSite = key;
    $$('[data-preview-site]').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-preview-site') === key ? 'true' : 'false'); });
    pvFrame.src = site(key, 'post.html') + '?preview=1';
  }
  function openPreview() {
    var html = cleanBody();
    if (html === null) { toast(NO_PURIFY, 8000); return; }
    var rec = record(state.editingStatus || 'draft', html);
    pvData = {
      id: state.editingId || 0, board: rec.board, type: rec.type || TYPES[rec.board][0][0], title: rec.title || '(제목 없음)',
      summary: rec.summary, body_html: html, has_body: !!html, hubs: rec.hubs, tags: rec.tags, cover_url: rec.cover_url,
      video_id: rec.video_id, video_shape: rec.video_shape, source: 'site', external_url: null,
      published_at: rec.published_at || new Date().toISOString(), updated_at: new Date().toISOString(), reviewed_at: null,
      author_name: state.me ? state.me.name : null
    };
    pvBox.hidden = false;
    document.body.classList.add('is-locked');
    loadPreview(pvSite);
    setTimeout(function () { $('[data-preview-close]').focus(); }, 30);
  }
  function closePreview() {
    pvBox.hidden = true;
    pvData = null;
    pvFrame.src = 'about:blank';
    document.body.classList.remove('is-locked');
    previewBtn.focus();
  }
  window.addEventListener('message', function (e) {
    if (!pvData || e.source !== pvFrame.contentWindow || !e.data || e.data.type !== 'vk-preview-ready') return;
    var ok = e.origin === 'null' || e.origin === location.origin || siteOrigins().indexOf(e.origin) >= 0;
    if (!ok) return;
    pvFrame.contentWindow.postMessage({ type: 'vk-preview', post: pvData }, e.origin === 'null' ? '*' : e.origin);
  });
  previewBtn.addEventListener('click', openPreview);
  $('[data-preview-close]').addEventListener('click', closePreview);
  pvBox.addEventListener('click', function (e) { if (e.target === pvBox) closePreview(); });
  $$('[data-preview-site]').forEach(function (b) { b.addEventListener('click', function () { loadPreview(b.getAttribute('data-preview-site')); }); });

  /* ---------- 저장 · 검토 요청 · 발행 ---------- */
  function validate(forPublish) {
    var c = checks(), missing = [];
    if (!c.title) missing.push(['제목', title, null]);
    if (forPublish) {
      if (!c.type) missing.push(['글 유형', $('input[name="type"]'), $('[data-check="type"]')]);
      if (!c.area) missing.push(['업무분야', $('input[name="area"]'), $('[data-check="area"]')]);
      if (!c.summary) missing.push(['3줄 요약', sums.filter(function (s) { return !s.value.trim(); })[0], $('[data-check="summary"]')]);
      if (!c.caseOk) missing.push(['승인 사례 확인', $('[data-case-req]'), caseBox]);
      if (!bodyText()) missing.push(['본문', body, null]);
    }
    if (!type() && !forPublish) missing.push(['글 유형', $('input[name="type"]'), $('[data-check="type"]')]);
    if (!missing.length) return true;
    missing.forEach(function (m) { if (m[2]) m[2].classList.add('is-missing'); });
    if (missing[0][1]) missing[0][1].focus();
    toast(missing.map(function (m) { return m[0]; }).join(', ') + '을(를) 채워 주세요.');
    return false;
  }
  function record(status, html) {
    var tags = $$('input[name="area"]:checked').map(function (c) { return c.value; });
    var hubs = [];
    tags.forEach(function (t) { var h = AREA_HUB[t]; if (h && hubs.indexOf(h) < 0) hubs.push(h); });
    var tmp = document.createElement('template');
    tmp.innerHTML = html;
    var img = tmp.content.querySelector('img[src^="https://"]'), yt = tmp.content.querySelector('figure[data-media="youtube"]');
    var ytId = yt ? yt.getAttribute('data-id') : null;
    var rec = {
      board: board(), type: type(), title: title.value.trim(),
      summary: sums.map(function (s) { return s.value.trim(); }).filter(Boolean),
      body_html: html, hubs: hubs, tags: tags, status: status,
      cover_url: img ? img.getAttribute('src') : (ytId ? 'https://i.ytimg.com/vi/' + ytId + '/hqdefault.jpg' : null),
      video_id: ytId, video_shape: yt ? yt.getAttribute('data-shape') : null
    };
    if (whenVal() === 'later' && isFinite(laInputToTs(whenInput.value))) rec.published_at = new Date(laInputToTs(whenInput.value)).toISOString();
    else if (status === 'published' && (state.editingStatus !== 'published' || state.editingFuture)) rec.published_at = new Date().toISOString();
    else if (status === 'review' && state.editingFuture) rec.published_at = new Date().toISOString();
    /* 승인 사례: 세 가지를 모두 체크했을 때만 확인 시각을 남긴다 (실제 시각·계정은 데이터베이스가 채운다) */
    if (LIVE) rec.case_consent_at = rec.type === 'case' && caseChecked() ? new Date().toISOString() : null;
    return rec;
  }
  function setBusy(on) {
    state.busy = on;
    [publishBtn, draftBtn, deleteBtn, previewBtn].forEach(function (b) { b.disabled = on; });
    if (!on && locked()) [publishBtn, draftBtn].forEach(function (b) { b.disabled = true; });
  }
  var SAVE_FIELDS = 'id,status,published_at,updated_at,body_html,author_name';
  function save(status) {
    if (state.busy) return;
    if (locked()) { toast(LOCKED_NOTE, 6000); return; }
    if (status === 'draft' && state.editingStatus === 'published' && !window.confirm(state.editingFuture
      ? '이 글은 발행 예약이 되어 있습니다. 임시 저장하면 예약이 취소됩니다. 계속할까요?'
      : '이 글은 지금 사이트에 보이고 있습니다.\n임시 저장하면 사이트에서 내립니다. 계속할까요?')) return;
    if (status === 'review' && state.editingStatus === 'published' && !window.confirm('검토 요청을 보내면 승인될 때까지 이 글이 사이트에서 내려갑니다. 계속할까요?')) return;
    var publishing = status !== 'draft';
    if (!validate(publishing)) return;
    if (publishing && !checkWhen()) return;
    var html = cleanBody();
    if (html === null) { autosaveNow(); toast(NO_PURIFY, 9000); return; }
    if (!LIVE) { openKit(null, '시안 화면이라 저장되지 않았습니다'); return; }
    if (!state.me) { autosaveNow(); showLogin('로그인한 뒤 다시 저장해 주세요. 쓰던 내용은 그대로 있습니다.'); return; }
    var rec = record(status, html);
    setBusy(true);
    var onErr = function (err) { setBusy(false); fail(status === 'published' ? '발행하지 못했습니다.' : '저장하지 못했습니다.', err); };
    if (state.editingId) { doUpdate(rec, status, html, onErr); return; }
    if (!state.clientKey) state.clientKey = uuid();
    rec.client_key = state.clientKey;
    sb.from('posts').insert(rec).select(SAVE_FIELDS).then(function (res) {
      if (res.error && res.error.code === '23505' && /client_key/.test((res.error.message || '') + (res.error.details || ''))) {
        /* 앞서 누른 저장이 이미 들어갔다(응답만 못 받은 경우). 그 글을 찾아 이번 내용으로 고친다 */
        findByClientKey(state.clientKey).then(function (r2) {
          if (r2.error || !r2.data) { onErr(r2.error || res.error); return; }
          state.editingId = r2.data.id; state.editingStatus = r2.data.status; state.loadedAt = r2.data.updated_at;
          delete rec.client_key;
          doUpdate(rec, status, html, onErr);
        }, onErr);
        return;
      }
      if (res.error) { onErr(res.error); return; }
      saved((res.data || [])[0], status, html);
    }, onErr);
  }
  /* client_key 로 글 찾기: 003 부터는 숨긴 칸이라 함수로 묻는다. 003 전 DB 에서는 예전처럼 칸을 직접 읽는다 */
  function findByClientKey(k) {
    return sb.rpc('find_post_by_client_key', { k: k }).then(function (r) {
      if (r.error && (r.error.code === 'PGRST202' || r.error.code === '42883')) {
        return sb.from('posts').select('id,status,updated_at,published_at').eq('client_key', k).maybeSingle();
      }
      return { error: r.error, data: r.error ? null : (r.data || [])[0] || null };
    });
  }
  /* 불러온 뒤 다른 곳에서 고쳤으면(updated_at 이 달라졌으면) 0줄이 바뀐다 → 덮어쓰지 않는다 */
  function doUpdate(rec, status, html, onErr) {
    var q = sb.from('posts').update(rec).eq('id', state.editingId);
    if (state.loadedAt) q = q.eq('updated_at', state.loadedAt);
    q.select(SAVE_FIELDS).then(function (res) {
      if (res.error) { onErr(res.error); return; }
      if (!res.data || !res.data.length) { conflict(); return; }
      saved(res.data[0], status, html);
    }, onErr);
  }
  function conflict() {
    setBusy(false);
    autosaveNow();
    var id = state.editingId;
    sb.from('posts').select('id,updated_at,deleted_at').eq('id', id).maybeSingle().then(function (r) {
      var gone = !r.error && (!r.data || r.data.deleted_at);
      if (gone) {
        toast('이 글은 그사이 휴지통으로 옮겨졌거나 지워져 저장하지 않았습니다. 지금 쓴 내용은 이 브라우저에 보관했습니다.', 10000);
        return;
      }
      if (window.confirm('다른 곳(다른 창이나 다른 분)에서 이 글을 먼저 고쳤습니다. 덮어쓰지 않았습니다.\n\n최신 내용을 불러올까요? 지금 쓴 내용은 보관해 두었으니, 불러온 뒤 ‘보관한 내용 불러오기’에서 다시 고를 수 있습니다.')) {
        state.dirty = false;
        loadPost(id);
      } else {
        toast('저장하지 않았습니다. 지금 쓴 내용은 이 브라우저에 보관했습니다.', 6000);
      }
    });
  }
  function saved(p, status, html) {
    setBusy(false);
    if (!p) { toast('저장 결과를 확인하지 못했습니다. 목록에서 확인해 주세요.'); loadMine(); return; }
    /* 본문에서 빠진 사진·영상 파일과, 올렸다가 지운 파일을 저장소에서 지운다 */
    var keep = storagePaths(p.body_html || html);
    removePaths(state.loadedPaths.concat(state.sessionUploads).filter(function (x) { return keep.indexOf(x) < 0; }));
    clearAutosave(state.editingId);
    clearAutosave(null);
    var scheduled = new Date(p.published_at).getTime() > Date.now() + 30000;
    state.editingId = p.id; state.editingStatus = p.status; state.editingFuture = scheduled; state.loadedAt = p.updated_at;
    state.loadedPaths = keep; state.sessionUploads = []; state.clientKey = null; state.dirty = false;
    if (p.author_name) state.editingAuthor = p.author_name;
    refreshButtons();
    if (history.replaceState) history.replaceState(null, '', location.pathname + '?id=' + p.id);
    loadMine();
    loadGoal();
    if (p.status === 'draft') { toast('임시 저장했습니다. 아직 사이트에는 보이지 않습니다.'); return; }
    if (p.status === 'review') {
      toast('검토를 요청했습니다. 승인 권한이 있는 분이 확인하면 ' + (scheduled ? laLabel(p.published_at) + '에' : '바로') + ' 사이트에 실립니다.', 7000);
      return;
    }
    openKit(p.id, scheduled
      ? laLabel(p.published_at) + '에 발행되도록 예약했습니다'
      : BOARD_LABEL[board()] + '에 발행했습니다. 사이트에 바로 보입니다');
  }
  publishBtn.addEventListener('click', function () { save(isApprover() ? 'published' : 'review'); });
  draftBtn.addEventListener('click', function () { save('draft'); });

  /* ---------- 휴지통 · 되살리기 · 영구 삭제 ---------- */
  function trashPost(id, label) {
    if (!LIVE || !state.me || state.busy) return;
    if (state.editingId === id && !okToLeave()) return;
    if (!window.confirm('“' + label + '” 글을 휴지통으로 옮길까요?\n사이트에서는 바로 사라지고, 휴지통에서 되살릴 수 있습니다.')) return;
    setBusy(true);
    sb.from('posts').update({ deleted_at: new Date().toISOString() }).eq('id', id).select('id').then(function (res) {
      setBusy(false);
      if (res.error) { fail('휴지통으로 옮기지 못했습니다.', res.error); return; }
      if (!res.data || !res.data.length) { toast('휴지통으로 옮기지 못했습니다. 발행된 글은 승인 권한이 있는 분만 내릴 수 있습니다. 아니라면 글을 다시 불러와 주세요.', 7000); return; }
      toast('휴지통으로 옮겼습니다. 왼쪽 목록의 ‘휴지통’에서 되살릴 수 있습니다.', 5000);
      if (state.editingId === id) { state.dirty = false; resetForm(); }
      loadMine(); loadGoal();
    }, function (err) { setBusy(false); fail('휴지통으로 옮기지 못했습니다.', err); });
  }
  function restorePost(id) {
    if (!LIVE || !state.me || state.busy) return;
    setBusy(true);
    sb.from('posts').update({ deleted_at: null }).eq('id', id).select('id,status').then(function (res) {
      setBusy(false);
      if (res.error) { fail('되살리지 못했습니다.', res.error); return; }
      var p = (res.data || [])[0];
      if (!p) { toast('되살리지 못했습니다. ' + NO_RIGHT, 7000); return; }
      toast(p && p.status === 'published' ? '되살렸습니다. 사이트에 다시 보입니다.' : '되살렸습니다.');
      loadMine(); loadGoal();
    }, function (err) { setBusy(false); fail('되살리지 못했습니다.', err); });
  }
  function purgePost(id, label) {
    if (!LIVE || !state.me || state.busy) return;
    if (!window.confirm('“' + label + '” 글을 영구 삭제할까요?\n글과 함께 올린 사진·영상 파일도 지워지고, 되돌릴 수 없습니다.')) return;
    setBusy(true);
    sb.from('posts').select('id,body_html').eq('id', id).maybeSingle().then(function (r) {
      if (r.error) throw r.error;
      var paths = storagePaths(r.data ? r.data.body_html : '');
      return sb.from('posts').delete().eq('id', id).select('id').then(function (res) {
        setBusy(false);
        if (res.error) { fail('지우지 못했습니다.', res.error); return; }
        if (!res.data || !res.data.length) { toast('지우지 못했습니다. 휴지통에 있는 글만 영구 삭제할 수 있고, 발행 상태로 휴지통에 들어간 글은 승인 권한이 있는 분만 지울 수 있습니다.', 7000); return; }
        removePaths(paths);
        toast('영구 삭제했습니다.' + (paths.length ? ' 사진·영상 ' + paths.length + '개도 지웠습니다.' : ''));
        loadMine(); loadGoal();
      });
    }).catch(function (err) { setBusy(false); fail('지우지 못했습니다.', err); });
  }
  deleteBtn.addEventListener('click', function () { if (state.editingId) trashPost(state.editingId, title.value.trim() || '이'); });

  /* ---------- 여기서 쓴 글 (전체 · 검토 대기 · 휴지통) · 이번 달 목표 ---------- */
  var dayFmt = new Intl.DateTimeFormat('ko-KR', { timeZone: 'America/Los_Angeles', month: 'numeric', day: 'numeric' });
  var mineFilter = 'all';
  function setFilter(f) {
    mineFilter = f;
    $$('[data-mine-filter]').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-mine-filter') === f ? 'true' : 'false'); });
    loadMine();
  }
  $$('[data-mine-filter]').forEach(function (b) { b.addEventListener('click', function () { setFilter(b.getAttribute('data-mine-filter')); }); });
  function loadMine() {
    var box = $('[data-mine]'), list = $('[data-mine-list]');
    if (!LIVE || !state.me) { box.hidden = true; return; }
    var q = sb.from('posts').select('id,board,type,title,status,published_at,updated_at,author_name,deleted_at').eq('source', 'site');
    if (mineFilter === 'trash') q = q.not('deleted_at', 'is', null).order('deleted_at', { ascending: false });
    else {
      q = q.is('deleted_at', null);
      if (mineFilter === 'review') q = q.eq('status', 'review');
      q = q.order('updated_at', { ascending: false });
    }
    q.limit(50).then(function (res) {
      if (res.error) { fail('글 목록을 불러오지 못했습니다.', res.error); return; }
      box.hidden = false;
      var items = res.data || [];
      if (!items.length) {
        list.innerHTML = '<li class="adm-mine__empty">' + ({ all: '아직 없습니다. 첫 글을 써 보세요.', review: '검토를 기다리는 글이 없습니다.', trash: '휴지통이 비어 있습니다.' })[mineFilter] + '</li>';
        return;
      }
      list.innerHTML = items.map(function (p) {
        var future = new Date(p.published_at).getTime() > Date.now();
        var badge = p.deleted_at ? '<span class="st st--trash">휴지통</span>'
          : p.status === 'draft' ? '<span class="st st--draft">임시</span>'
          : p.status === 'review' ? '<span class="st st--review">검토 대기</span>'
          : future ? '<span class="st st--later">예약</span>' : '<span class="st st--live">발행</span>';
        /* 발행된 글(예약 포함)은 승인자만 고치고 내린다. 작성자에게는 읽기만 열어 준다 (다른 분 글인지는 데이터베이스가 확인) */
        var canTouch = isApprover() || p.status !== 'published';
        var actions = p.deleted_at
          ? (canTouch ? '<button type="button" data-restore="' + p.id + '">되살리기</button><button type="button" data-purge="' + p.id + '" data-title="' + esc(p.title) + '">영구 삭제</button>' : '<span>승인자만 되살릴 수 있음</span>')
          : (p.status === 'published' && !future ? '<a href="' + site(HOME, 'post.html') + '?id=' + p.id + '" target="_blank" rel="noopener">보기</a>' : '') +
            '<button type="button" data-edit="' + p.id + '">' + (p.status === 'review' && isApprover() ? '검토하기' : (canTouch ? '고치기' : '열어 보기')) + '</button>' +
            (canTouch ? '<button type="button" data-del="' + p.id + '" data-title="' + esc(p.title) + '">휴지통</button>' : '');
        return '<li><div class="adm-mine__t">' + badge + '<span>' + esc(p.title) + '</span></div>' +
          '<div class="adm-mine__m"><span>' + BOARD_LABEL[p.board] + ' · ' + dayFmt.format(new Date(p.published_at)) +
          (p.author_name ? ' · <span class="adm-mine__by">' + esc(p.author_name) + '</span>' : '') + '</span>' + actions + '</div></li>';
      }).join('');
    }, function (err) { fail('글 목록을 불러오지 못했습니다.', err); });
    sb.from('posts').select('id', { count: 'exact', head: true }).eq('status', 'review').is('deleted_at', null).then(function (r) {
      var el = $('[data-review-count]'), n = (r && r.count) || 0;
      el.hidden = !n;
      el.textContent = n;
    }, function () { /* 숫자는 못 보여도 괜찮다 */ });
  }
  $('[data-mine-list]').addEventListener('click', function (e) {
    var ed = e.target.closest('[data-edit]'), del = e.target.closest('[data-del]');
    var rs = e.target.closest('[data-restore]'), pg = e.target.closest('[data-purge]');
    if (ed && okToLeave()) loadPost(parseInt(ed.getAttribute('data-edit'), 10));
    if (del) trashPost(parseInt(del.getAttribute('data-del'), 10), del.getAttribute('data-title'));
    if (rs) restorePost(parseInt(rs.getAttribute('data-restore'), 10));
    if (pg) purgePost(parseInt(pg.getAttribute('data-purge'), 10), pg.getAttribute('data-title'));
  });
  /* 이번 달 = LA 시간 기준 1일 0시부터 */
  function loadGoal() {
    if (!LIVE || !state.me) return;
    var now = Date.now();
    sb.from('posts').select('id', { count: 'exact', head: true }).eq('status', 'published').is('deleted_at', null)
      .gte('published_at', new Date(laMonthStart(now)).toISOString()).lte('published_at', new Date(now).toISOString())
      .then(function (res) {
        if (res.error) return;
        var n = res.count || 0;
        $('[data-goal-count]').textContent = n;
        var bar = $('[data-goal-bar]');
        bar.setAttribute('aria-valuenow', String(Math.min(n, 8)));
        $('span', bar).style.width = Math.min(100, n / 8 * 100) + '%';
      });
  }

  /* ---------- 자동 보관 (localStorage, 글마다 따로) ---------- */
  var autosaveTimer = null;
  function draftKey(id) { return AUTOSAVE_PREFIX + (REF || 'local') + ':' + (id || 'new'); }
  function markDirty() {
    state.dirty = true;
    clearTimeout(autosaveTimer);
    autosaveTimer = setTimeout(autosaveNow, 1500);
  }
  function snapshot() {
    return {
      v: 1, t: Date.now(), id: state.editingId, base: state.loadedAt, clientKey: state.clientKey,
      board: board(), type: type(), title: title.value, body: body.innerHTML,
      sums: sums.map(function (s) { return s.value; }),
      areas: $$('input[name="area"]:checked').map(function (c) { return c.value; }),
      when: whenVal(), whenAt: whenInput.value, uploads: state.sessionUploads.slice()
    };
  }
  function autosaveNow() {
    clearTimeout(autosaveTimer);
    if (!state.dirty) return;
    sset(ls(), draftKey(state.editingId), JSON.stringify(snapshot()));
  }
  function readAutosave(id) {
    try { var s = JSON.parse(sget(ls(), draftKey(id)) || 'null'); return s && s.v === 1 ? s : null; } catch (e) { return null; }
  }
  function clearAutosave(id) { sdel(ls(), draftKey(id)); }
  function applySnapshot(s) {
    setBoard(s.board || 'news', s.type || '');
    title.value = s.title || '';
    setBody(s.body || '');
    sums.forEach(function (x, i) { x.value = (s.sums || [])[i] || ''; });
    $$('input[name="area"]').forEach(function (c) { c.checked = (s.areas || []).indexOf(c.value) >= 0; });
    var w = $('input[name="when"][value="' + (s.when === 'later' ? 'later' : 'now') + '"]');
    if (w) w.checked = true;
    whenInput.value = s.whenAt || '';
    syncWhen();
    if (!state.editingId && s.clientKey) state.clientKey = s.clientKey;
    state.sessionUploads = (s.uploads || []).filter(function (p) { return typeof p === 'string'; });
    markDirty();
    update();
    toast('보관해 둔 내용을 불러왔습니다. 저장하면 반영됩니다.', 5000);
  }
  function offerRestore(p) {
    var s = readAutosave(p ? p.id : null);
    if (!s) return;
    var changed = p && s.base && p.updated_at !== s.base;
    var msg = (p ? '이 글에' : '새 글 쓰기에') + ' 저장하지 않은 내용이 남아 있습니다 (' + laLabel(s.t) + ' 보관).\n불러올까요?' +
      (changed ? '\n\n주의: 보관한 뒤에 이 글이 다른 곳에서 고쳐졌습니다. 불러와서 저장하면 그 내용을 덮어씁니다.' : '') +
      '\n\n[취소]를 누르면 보관한 내용을 지웁니다.';
    if (window.confirm(msg)) applySnapshot(s);
    else {
      removePaths((s.uploads || []).filter(function (x) { return state.loadedPaths.indexOf(x) < 0; }));
      clearAutosave(p ? p.id : null);
    }
  }
  window.addEventListener('beforeunload', function (e) {
    if (state.dirty) { autosaveNow(); e.preventDefault(); e.returnValue = ''; }
  });

  /* ---------- 상담 신청함 (승인자만, 004_inquiries.sql) ----------
     개인정보라 이 창 안에서만 보여 주고, 창을 닫거나 로그아웃하면 화면에서 지운다. 내려받기 기능은 두지 않는다. */
  var inqBox = $('[data-inq-box]'), inqList = $('[data-inq-list]'), inqOpenBtn = $('[data-inq-open]'), inqFilter = 'new';
  var INQ_AREA = { green: '이민비자·영주권', nonimm: '비이민비자', citizen: '시민권', defense: '추방재판·이민구제', etc: '기타' };
  var INQ_CONTACT = { phone: '전화', kakao: '카카오톡', email: '이메일' };
  var INQ_FIELDS = 'id,created_at,name,phone_cc,phone,email,contact_pref,kakao_id,country,area,mode,preferred_time,message,status,handled_at';
  function inqMissing(err) {
    var m = (err && err.message) || '', c = (err && err.code) || '';
    return c === '42P01' || c === 'PGRST205' || /relation .* does not exist|Could not find the table/i.test(m);
  }
  function refreshInqButton() {
    if (!inqOpenBtn) return;
    /* 시안(설정 없음)에서는 안내 문구만, 실제 연결에서는 승인자에게만 보인다 */
    inqOpenBtn.hidden = LIVE && !(state.me && state.me.role === 'approver');
    if (LIVE && !inqOpenBtn.hidden) loadInqCount();
  }
  function loadInqCount() {
    var el = $('[data-inq-badge]');
    sb.from('inquiries').select('id', { count: 'exact', head: true }).eq('status', 'new').then(function (r) {
      var n = (r && !r.error && r.count) || 0;
      if (el) { el.hidden = !n; el.textContent = n; }
      var c = $('[data-inq-count]');
      if (c) { c.hidden = !n; c.textContent = n; }
    }, function () { /* 숫자는 못 보여도 괜찮다 */ });
  }
  function openInq() {
    if (!LIVE) { toast('시연판에서는 상담 신청서가 전송되지 않습니다. 실제 사이트에서는 여기서 새 문의를 확인합니다.'); return; }
    if (!state.me || state.me.role !== 'approver') { toast('상담 신청함은 승인 권한이 있는 분만 볼 수 있습니다.'); return; }
    inqBox.hidden = false;
    document.body.classList.add('is-locked');
    loadInq();
    setTimeout(function () { $('[data-inq-close]').focus(); }, 30);
  }
  function closeInq() {
    if (!inqBox || inqBox.hidden) return;
    inqBox.hidden = true;
    inqList.innerHTML = '';
    if (loginBox.hidden && pvBox.hidden) document.body.classList.remove('is-locked');
    if (inqOpenBtn && !inqOpenBtn.hidden) inqOpenBtn.focus();
  }
  function setInqFilter(f) {
    inqFilter = f;
    $$('[data-inq-filter]').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-inq-filter') === f ? 'true' : 'false'); });
    loadInq();
  }
  function inqRow(q) {
    var reach = q.contact_pref === 'kakao' ? '카카오톡 ' + (q.kakao_id || '')
      : q.contact_pref === 'email' ? '이메일 ' + (q.email || '')
      : '전화 ' + (q.phone_cc || '') + ' ' + (q.phone || '');
    var meta = [
      ['분야', INQ_AREA[q.area] || q.area],
      ['연락 방법', reach],
      ['전화', (q.phone_cc || '') + ' ' + (q.phone || '')],
      ['이메일', q.email], ['카카오톡', q.kakao_id], ['사는 곳', q.country], ['상담 방식', q.mode], ['연락 받을 시간', q.preferred_time]
    ].filter(function (m) { return m[1] && String(m[1]).trim() && m[0] !== INQ_CONTACT[q.contact_pref]; });
    var msg = q.message || '', short = msg.length > 80 ? msg.slice(0, 80) + '…' : msg;
    var done = q.status === 'handled';
    return '<li class="inq__item' + (done ? ' is-done' : '') + '">' +
      '<div class="inq__head"><b>' + esc(q.name) + '</b>' +
      (done ? '<span class="st st--live">처리함</span>' : '<span class="st st--review">새 신청</span>') +
      '<span class="inq__time">' + esc(laLabel(q.created_at)) + '</span></div>' +
      '<dl class="inq__meta">' + meta.map(function (m) { return '<div><dt>' + m[0] + '</dt><dd>' + esc(m[1]) + '</dd></div>'; }).join('') + '</dl>' +
      '<details class="inq__msg"><summary>' + esc(short) + '</summary><p>' + esc(msg) + '</p></details>' +
      '<div class="inq__act">' + (done
        ? '<span>' + (q.handled_at ? esc(laLabel(q.handled_at)) + ' 처리' : '') + '</span><button type="button" class="adm-link" data-inq-undo="' + esc(q.id) + '">새 신청으로 되돌리기</button>'
        : '<button type="button" class="adm-btn" data-inq-done="' + esc(q.id) + '">처리함으로 표시</button>') + '</div></li>';
  }
  function loadInq() {
    if (!LIVE || !state.me || inqBox.hidden) return;
    inqList.innerHTML = '<li class="inq__empty">불러오는 중…</li>';
    var q = sb.from('inquiries').select(INQ_FIELDS).order('created_at', { ascending: false }).limit(100);
    if (inqFilter === 'new') q = q.eq('status', 'new');
    q.then(function (res) {
      if (res.error) {
        inqList.innerHTML = '<li class="inq__empty">' + esc(inqMissing(res.error)
          ? '상담 신청함 데이터베이스(004_inquiries.sql)가 아직 적용되지 않았습니다. 제작사에 알려 주세요.'
          : '상담 신청을 불러오지 못했습니다. ' + errText(res.error).text) + '</li>';
        return;
      }
      var items = res.data || [];
      inqList.innerHTML = items.length ? items.map(inqRow).join('')
        : '<li class="inq__empty">' + (inqFilter === 'new' ? '새 상담 신청이 없습니다.' : '상담 신청이 없습니다.') + '</li>';
      loadInqCount();
    }, function (err) { inqList.innerHTML = '<li class="inq__empty">' + esc(errText(err).text) + '</li>'; });
  }
  function markInq(id, status) {
    sb.from('inquiries').update({ status: status }).eq('id', id).select('id').then(function (res) {
      if (res.error) { fail('바꾸지 못했습니다.', res.error); return; }
      if (!res.data || !res.data.length) { toast('바꾸지 못했습니다. 다시 열어 주세요.'); return; }
      toast(status === 'handled' ? '처리함으로 표시했습니다.' : '새 신청으로 되돌렸습니다.');
      loadInq();
    }, function (err) { fail('바꾸지 못했습니다.', err); });
  }
  if (inqBox) {
    if (inqOpenBtn) inqOpenBtn.addEventListener('click', openInq);
    $('[data-inq-close]').addEventListener('click', closeInq);
    inqBox.addEventListener('click', function (e) { if (e.target === inqBox) closeInq(); });
    $$('[data-inq-filter]').forEach(function (b) { b.addEventListener('click', function () { setInqFilter(b.getAttribute('data-inq-filter')); }); });
    inqList.addEventListener('click', function (e) {
      var d = e.target.closest('[data-inq-done]'), u = e.target.closest('[data-inq-undo]');
      if (d) markInq(d.getAttribute('data-inq-done'), 'handled');
      if (u) markInq(u.getAttribute('data-inq-undo'), 'new');
    });
    document.addEventListener('keydown', function (e) {
      if (inqBox.hidden) return;
      if (e.key === 'Escape') closeInq();
      else if (e.key === 'Tab') trapTab(e, inqBox);
    });
  }

  /* ---------- 로그인 (이메일 + 비밀번호 → 인증 앱 6자리) ---------- */
  var loginBox = $('[data-login]'), loginForm = $('[data-login-form]'), loginErr = $('[data-login-err]'), keepBox = $('[data-login-keep]');
  var mfaForm = $('[data-mfa-form]'), mfaErr = $('[data-mfa-err]');
  var mfa = { factorId: null, user: null, row: null };
  function showLogin(msg) {
    closeInq();
    loginBox.hidden = false;
    loginForm.hidden = false;
    mfaForm.hidden = true;
    mfa.factorId = null;
    document.body.classList.add('is-locked');
    loginErr.textContent = msg || '';
    if (keepBox) keepBox.checked = keepLogin();
    setTimeout(function () { loginForm.elements.id.focus(); }, 30);
  }
  function hideLogin() { loginBox.hidden = true; if (pvBox.hidden) document.body.classList.remove('is-locked'); }
  /* 로그인 실패가 이어지면 이 브라우저에서 잠시 막는다. 이 브라우저에서만 막는 것이고,
     실제 횟수 제한은 Supabase 인증 서버가 한다(대시보드 설정, _build/supabase/README.md) */
  var FAIL_LIMIT = 5, LOCK_MS = 5 * 60000;
  function failState() { try { return JSON.parse(sget(ls(), FAIL_KEY) || '{}') || {}; } catch (e) { return {}; } }
  function lockedFor() { var f = failState(); return f.until && f.until > Date.now() ? f.until - Date.now() : 0; }
  function noteFail() {
    var f = failState();
    f.n = (f.n || 0) + 1;
    if (f.n >= FAIL_LIMIT) { f.until = Date.now() + LOCK_MS * Math.pow(2, Math.min(3, f.locks || 0)); f.locks = (f.locks || 0) + 1; f.n = 0; }
    sset(ls(), FAIL_KEY, JSON.stringify(f));
    return f;
  }
  /* 1) 편집자 목록에 있는지(비밀번호만 확인한 로그인으로도 자기 정보는 읽힌다) → 2) 2단계 인증 → 3) 글쓰기 화면 */
  function enter(user) {
    return sb.from('editors').select('display_name,role').eq('user_id', user.id).maybeSingle().then(function (res) {
      if (res.error && missingColumn(res.error)) { state.me = null; showLogin(MIGRATION_MSG); return; }
      if (res.error) { state.me = null; showLogin('계정 정보를 확인하지 못했습니다. ' + errText(res.error).text); return; }
      if (!res.data) {
        sb.auth.signOut({ scope: 'local' });
        state.me = null;
        showLogin('글쓰기 권한이 없는 계정입니다.');
        return;
      }
      return requireMfa(user, res.data);
    }, function () { showLogin('인터넷 연결을 확인해 주세요.'); });
  }
  function mfaErrText(err) {
    var m = (err && err.message) || '', st = err && err.status;
    if (/JWT|refresh token|not authenticated/i.test(m)) return '로그인이 끝났습니다. 처음부터 다시 로그인해 주세요.';
    if (st === 429 || /rate limit|too many requests/i.test(m)) return '시도가 너무 많습니다. 잠시 뒤 다시 시도해 주세요.';
    if (/invalid.*(code|totp)|code.*(invalid|expired)|expired/i.test(m)) return '코드가 맞지 않거나 시간이 지났습니다. 앱에 새로 나온 6자리 숫자를 넣어 주세요.';
    if (/not enabled|disabled/i.test(m)) return '2단계 인증(TOTP)이 꺼져 있습니다. 제작사에 알려 주세요(대시보드 → Authentication → Multi-Factor).';
    if (/maximum|too many.*factor/i.test(m)) return '등록된 인증 기기가 너무 많습니다. 제작사에 알려 주세요.';
    if (/AAL2 required|aal2/i.test(m)) return '이미 등록된 인증 앱이 있습니다. 그 앱의 6자리 숫자를 넣어 주세요.';
    return errText(err).text || '다시 시도해 주세요.';
  }
  function requireMfa(user, row) {
    return sb.auth.mfa.getAuthenticatorAssuranceLevel().then(function (r) {
      if (r.error) throw r.error;
      if (r.data && r.data.currentLevel === 'aal2') { finishEnter(user, row); return; }
      return sb.auth.mfa.listFactors().then(function (f) {
        if (f.error) throw f.error;
        var all = ((f.data && f.data.all) || []).filter(function (x) { return x.factor_type === 'totp'; });
        var ok = all.filter(function (x) { return x.status === 'verified'; })[0];
        if (ok) { showMfa(user, row, ok.id, null); return; }
        /* 등록하다 만 인증 기기(확인 코드를 넣지 않은 것)는 지우고 새로 만든다 */
        return Promise.all(all.map(function (x) { return sb.auth.mfa.unenroll({ factorId: x.id }); })).then(function () {
          return sb.auth.mfa.enroll({ factorType: 'totp', friendlyName: '글쓰기 화면 ' + rid() });
        }).then(function (en) {
          if (en.error) throw en.error;
          showMfa(user, row, en.data.id, en.data.totp || {});
        });
      });
    }).catch(function (err) {
      state.me = null;
      showLogin('2단계 인증을 준비하지 못했습니다. ' + mfaErrText(err));
    });
  }
  /* totp 가 있으면 처음 등록(QR 코드), 없으면 이미 등록한 앱의 코드만 묻는다 */
  function showMfa(user, row, factorId, totp) {
    mfa.user = user; mfa.row = row; mfa.factorId = factorId;
    loginBox.hidden = false;
    loginForm.hidden = true;
    mfaForm.hidden = false;
    document.body.classList.add('is-locked');
    var enroll = !!totp;
    $('[data-mfa-title]').textContent = enroll ? '인증 앱 등록' : '2단계 인증';
    $('[data-mfa-enroll]').hidden = !enroll;
    $('[data-mfa-help]').textContent = enroll
      ? '등록한 뒤 앱에 나온 6자리 숫자를 넣으면 등록이 끝납니다. 다음부터는 로그인할 때마다 이 숫자를 넣습니다.'
      : '휴대폰 인증 앱(Google Authenticator 등)에 나온 6자리 숫자를 넣어 주세요.';
    var qr = $('[data-mfa-qr]');
    if (enroll) {
      var src = totp.qr_code || '';
      /* 2.45 는 'data:image/svg+xml;utf-8,<svg…>' 처럼 SVG 글자를 그대로 붙여 준다('#' 등이 있으면 그림이 깨질 수 있다).
         SVG 글자 부분만 골라 다시 인코딩한다. 예전 버전처럼 SVG 글자만 오는 경우도 받는다 */
      var raw = src.indexOf('data:') === 0 ? src.slice(src.indexOf(',') + 1) : src;
      if (raw.charAt(0) === '<') src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(raw);
      qr.hidden = !src;
      if (src) qr.src = src;
      $('[data-mfa-secret]').textContent = totp.secret || '';
    } else {
      qr.removeAttribute('src');
      $('[data-mfa-secret]').textContent = '';
    }
    mfaErr.textContent = '';
    mfaForm.elements.code.value = '';
    setTimeout(function () { mfaForm.elements.code.focus(); }, 30);
  }
  mfaForm.addEventListener('submit', function (e) {
    e.preventDefault();
    var code = (mfaForm.elements.code.value || '').replace(/\D/g, '');
    if (code.length !== 6) { mfaErr.textContent = '인증 앱에 나온 6자리 숫자를 넣어 주세요.'; return; }
    if (!mfa.factorId) { showLogin('처음부터 다시 로그인해 주세요.'); return; }
    var btn = $('[data-mfa-btn]');
    btn.disabled = true; btn.textContent = '확인 중…';
    sb.auth.mfa.challengeAndVerify({ factorId: mfa.factorId, code: code }).then(function (r) {
      btn.disabled = false; btn.textContent = '확인';
      if (r.error) { mfaErr.textContent = mfaErrText(r.error); mfaForm.elements.code.select(); return; }
      mfaForm.elements.code.value = '';
      sdel(ls(), FAIL_KEY);
      finishEnter(mfa.user, mfa.row);
    }, function () { btn.disabled = false; btn.textContent = '확인'; mfaErr.textContent = '인터넷 연결을 확인해 주세요.'; });
  });
  $('[data-mfa-cancel]').addEventListener('click', function () {
    sb.auth.signOut({ scope: 'local' }).then(function () { showLogin('로그아웃했습니다. 다른 계정으로 로그인할 수 있습니다.'); });
  });
  function finishEnter(user, row) {
    state.me = { id: user.id, name: row.display_name || user.email, role: row.role === 'approver' ? 'approver' : 'author' };
    state.idleOut = false;
    mfa.user = null; mfa.row = null; mfa.factorId = null;
    $('[data-me-name]').textContent = state.me.name + (state.me.role === 'approver' ? ' · 승인' : ' · 작성');
    $('[data-logout]').hidden = false;
    touch(true);
    hideLogin();
    refreshButtons();
    refreshInqButton();
    loadMine();
    loadGoal();
    /* 다시 로그인한 경우: 쓰던 내용을 서버 내용으로 덮지 않는다 */
    if (state.dirty || state.editingId) { if (state.dirty) toast('다시 로그인했습니다. 쓰던 내용 그대로 저장할 수 있습니다.', 5000); return; }
    var id = parseInt(new URLSearchParams(location.search).get('id') || '', 10);
    if (id) loadPost(id); else offerRestore(null);
  }
  loginForm.addEventListener('submit', function (e) {
    e.preventDefault();
    var wait = lockedFor();
    if (wait) { loginErr.textContent = '로그인을 여러 번 실패해 잠시 막았습니다. ' + Math.ceil(wait / 60000) + '분 뒤에 다시 시도해 주세요.'; return; }
    var id = loginForm.elements.id.value.trim(), pw = loginForm.elements.pw.value;
    if (!id || !pw) { loginErr.textContent = '이메일과 비밀번호를 입력해 주세요.'; return; }
    var email = id.indexOf('@') >= 0 ? id : (LOGIN_DOMAIN ? id + '@' + LOGIN_DOMAIN : '');
    if (!email) { loginErr.textContent = '이메일 주소를 @ 까지 모두 넣어 주세요.'; return; }
    /* 로그인 유지 여부를 먼저 정하고, 반대쪽 저장소에 남은 로그인 정보는 지운다 */
    var keep = !!(keepBox && keepBox.checked);
    sset(ls(), KEEP_KEY, keep ? '1' : '0');
    sdel(keep ? ss() : ls(), AUTH_KEY);
    var btn = $('[data-login-btn]');
    btn.disabled = true; btn.textContent = '확인 중…';
    sb.auth.signInWithPassword({ email: email, password: pw }).then(function (res) {
      btn.disabled = false; btn.textContent = '로그인';
      if (res.error) {
        if (res.error.status === 429) { loginErr.textContent = '시도가 너무 많습니다. 잠시 뒤 다시 시도해 주세요.'; return; }
        if (/Invalid login/i.test(res.error.message)) {
          var f = noteFail();
          loginErr.textContent = f.until && f.until > Date.now()
            ? '로그인을 여러 번 실패해 ' + Math.ceil((f.until - Date.now()) / 60000) + '분 동안 막았습니다.'
            : '이메일 또는 비밀번호가 맞지 않습니다.' + (FAIL_LIMIT - f.n <= 2 ? ' (' + (FAIL_LIMIT - f.n) + '번 더 틀리면 잠시 로그인할 수 없습니다)' : '');
          return;
        }
        loginErr.textContent = '로그인하지 못했습니다. ' + res.error.message;
        return;
      }
      loginForm.elements.pw.value = '';
      enter(res.data.user);
    }, function () { btn.disabled = false; btn.textContent = '로그인'; loginErr.textContent = '인터넷 연결을 확인해 주세요.'; });
  });

  /* ---------- 로그아웃 ----------
     로그아웃 버튼: 이 계정의 모든 기기 로그인을 끊는다(scope 'global'). 다른 기기도 다시 로그인해야 한다.
       (이미 받아 둔 접속 토큰은 길게는 1시간 동안 남을 수 있다. Supabase 구조상 그렇다)
     자동 로그아웃(60분)·권한 없는 계정·2단계 인증 취소: 'local'. 이 브라우저의 로그인만 서버에서 끊고 다른 기기는 그대로 둔다.
       자리를 비운 것만으로 휴대폰 등 다른 기기까지 끊으면 불편하고, 이 브라우저의 로그인은 서버에서도 끊기므로 충분하다.
     자동 보관한 쓰던 글: 로그아웃 버튼을 누르면 지울지 묻는다(기본: 지우기. 여럿이 쓰는 컴퓨터에 글이 남지 않게). */
  function autosaveKeys() {
    var st = ls(), out = [];
    try { for (var i = 0; st && i < st.length; i++) { var k = st.key(i); if (k && k.indexOf(AUTOSAVE_PREFIX) === 0) out.push(k); } } catch (e) { /* 무시 */ }
    return out;
  }
  $('[data-logout]').addEventListener('click', function () {
    if (!okToLeave()) return;
    var keys = autosaveKeys();
    if (keys.length && window.confirm('이 컴퓨터에 저장하지 않은 쓰던 글이 ' + keys.length + '개 보관되어 있습니다. 지울까요?\n\n[확인] 지우기 (여럿이 쓰는 컴퓨터라면 이쪽)\n[취소] 남겨 두기 (다음에 이 컴퓨터에서 로그인하면 불러올 수 있습니다)')) {
      keys.forEach(function (k) { sdel(ls(), k); });
    }
    state.me = null;
    closeInq();
    var done = function () {
      state.dirty = false;
      $('[data-logout]').hidden = true;
      $('[data-me-name]').textContent = '로그아웃됨';
      refreshInqButton();
      resetForm();
      showLogin('로그아웃했습니다. 이 계정으로 로그인한 다른 기기도 로그아웃됩니다.');
    };
    sb.auth.signOut({ scope: 'global' }).then(function (r) {
      /* 서버에 닿지 못했으면 이 브라우저에서라도 로그인 정보를 지운다 */
      return r && r.error ? sb.auth.signOut({ scope: 'local' }) : r;
    }).then(done, function () { authStorage.removeItem(AUTH_KEY); done(); });
  });

  /* ---------- 오래 쓰지 않으면 자동 로그아웃 (60분) ---------- */
  var lastActive = Date.now(), lastWrite = 0;
  function touch(force) {
    lastActive = Date.now();
    if (force || lastActive - lastWrite > 30000) { lastWrite = lastActive; sset(ls(), ACTIVE_KEY, String(lastActive)); }
  }
  ['pointerdown', 'keydown', 'input', 'scroll'].forEach(function (ev) { document.addEventListener(ev, function () { touch(false); }, true); });
  function idleLogout() {
    autosaveNow();
    state.idleOut = true;
    state.me = null;
    $('[data-logout]').hidden = true;
    $('[data-me-name]').textContent = '로그아웃됨';
    refreshInqButton();
    showLogin('60분 동안 사용하지 않아 로그아웃했습니다. 쓰던 내용은 그대로 있으니 다시 로그인한 뒤 저장하세요.');
    sb.auth.signOut({ scope: 'local' });  /* 이 브라우저의 로그인만 서버에서 끊는다 (위 '로그아웃' 설명) */
  }

  /* ---------- 시작 ---------- */
  $$('[data-site-link]').forEach(function (a) { var k = a.getAttribute('data-site-link'); if (SITES[k]) a.href = SITES[k]; });
  var back = $('[data-back-link]');
  if (back && ON_SITE) { back.href = SITES[ON_SITE].replace(/\/$/, '') + '/'; back.textContent = '홈페이지로 돌아가기'; }
  state.clientKey = uuid();
  renderTypes('');
  var startBoard = new URLSearchParams(location.search).get('board');
  if (BOARD_LABEL[startBoard]) setBoard(startBoard);
  body.innerHTML = PLACEHOLDER;
  syncWhen();
  refreshButtons();
  update();
  if (!window.DOMPurify) toast(NO_PURIFY.replace('저장하지 않았습니다', '저장할 수 없습니다').replace(' 쓰던 내용은 이 브라우저에 보관했습니다.', ''), 9000);
  refreshInqButton();
  if (!LIVE) { offerRestore(null); return; }
  $('[data-banner-text]').innerHTML = '<b>시연판입니다.</b> 여기서 발행한 글은 시안 사이트 A·B의 게시판·업무분야 페이지에 실제로 실립니다. 시연이 끝나면 지울 수 있습니다.';
  /* 로그인 유지를 끈 경우: 예전 방식으로 남은 로그인 정보를 지우고, 60분 넘게 쓰지 않았으면 로그아웃 */
  if (!keepLogin()) sdel(ls(), AUTH_KEY);
  var prevActive = parseInt(sget(ls(), ACTIVE_KEY) || '0', 10);
  var stale = !keepLogin() && prevActive && Date.now() - prevActive > IDLE_MS;
  (stale ? sb.auth.signOut({ scope: 'local' }) : Promise.resolve()).then(function () { return sb.auth.getSession(); }).then(function (res) {
    var user = res && res.data && res.data.session && res.data.session.user;
    if (user) enter(user); else showLogin(stale ? '60분 넘게 사용하지 않아 로그아웃했습니다.' : '');
  }, function () { showLogin('인터넷 연결을 확인해 주세요.'); });
  sb.auth.onAuthStateChange(function (event) {
    if (event !== 'SIGNED_OUT' || !state.me) return;
    /* 다른 창에서 로그아웃했거나 로그인이 끝남: 쓰던 내용은 그대로 두고 로그인 창만 연다 */
    autosaveNow();
    state.me = null;
    $('[data-logout]').hidden = true;
    $('[data-me-name]').textContent = '로그아웃됨';
    refreshInqButton();
    setTimeout(function () { showLogin('로그아웃되었습니다(다른 창에서 로그아웃했거나 로그인이 끝났습니다). 쓰던 내용은 그대로 있으니 다시 로그인해 주세요.'); }, 0);
  });
  setInterval(function () { if (state.me && Date.now() - lastActive > IDLE_MS) idleLogout(); }, 60000);
})();
