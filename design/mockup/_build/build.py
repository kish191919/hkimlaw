# -*- coding: utf-8 -*-
"""시안 서브 페이지 생성기 (외부 라이브러리 없음, Python 3.9+).

실행: python3 design/mockup/_build/build.py

a/, b/ 두 시안에 아래 페이지를 같은 구조로 만든다. 색·글꼴·모양은 각 시안의 style.css가 정한다.
  about.html, practice.html, practice-*.html(허브 4개), news.html, column.html,
  contact.html, post.html(게시글 상세), en.html
B는 홈(b/index.html)도 page_home_b()로 만든다. A 홈(a/index.html)만 손으로 관리한다.
B는 구성 자체가 A와 다르다(about_b, practice_b, header_b, footer_b 등 '시안 B 전용' 구역 참고).
B 영문(b/en.html)은 한국어 홈과 같은 구성의 page_en_b()로 만든다(A 영문은 page_en()).
"""
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from content import (BLOG, CAFE, COLUMN_ART, COLUMN_TYPES, HUB_ORDER, HUBS, KBS, KBS_POST,  # noqa: E402
                     KBS_RANGE, LA_CONSULATE, NEWS_TYPES, POSTS, SITUATIONS, TYPE_LABEL, VB_URL,
                     VISA_CHIPS, WORKINGUS_COLUMN)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REVIEWED = "2026.11.19"

PHONE, TEL, EMAIL = "(213) 703-6828", "tel:+12137036828", "vinkimlaw@gmail.com"
ADDR1, ADDR2 = "3600 Wilshire Blvd. Suite 412", "Los Angeles, CA 90010"
MAP_Q = "3600+Wilshire+Blvd+Suite+412,+Los+Angeles,+CA+90010"
KAKAO = 'data-toast="카카오톡 ID: hkimlaw16 (실제 사이트에서는 카카오톡 채팅이 열립니다)"'

THEMES = {
    "a": dict(key="a", label="시안 A · Wilshire Editorial", color="#0B1B33",
              font="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@300;400;500;600&display=swap",
              header="site-header site-header--solid", cta="상담 신청", book=False, aside_btn="btn--dark"),
    "b": dict(key="b", label="시안 B · Personal Counsel", color="#F5EFE6",
              font="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@300;400;500;600&display=swap",
              header="site-header site-header--b", cta="상담 신청", book=True, aside_btn="btn--primary"),
}

NAV = [("index.html", "홈", "home"), ("about.html", "변호사 소개", "about"),
       ("practice.html", "업무분야", "practice"), ("news.html", "이민법소식", "news"),
       ("column.html", "전문가칼럼", "column"), ("contact.html", "상담안내", "contact")]


def E(s):
    return html.escape(s, quote=True)


# 서식·비자 번호(I-864, A-Number, H-1B)가 하이픈에서 두 줄로 갈리지 않게 하이픈 뒤에 단어 잇기 문자(U+2060)를 넣는다.
# 화면에는 보이지 않는다. 검색용 data-text(search_text)에는 쓰지 않는다. live.js의 nobr()와 같은 규칙.
NOBR_HYPHEN = re.compile(r"(?<=[A-Za-z0-9])-(?=[A-Za-z0-9])")


def nobr(s):
    return NOBR_HYPHEN.sub("-\u2060", s)


# 페이지 본문 글자 전체에 같은 규칙을 한 번 더 건다(2026-11-28). 업무분야 원고·영문 페이지처럼 nobr()를 거치지 않은
# 글에서도 I-140, E-2, O-1B 가 하이픈에서 갈렸다. 태그 속성(주소·data-text)과 <script>/<style>/<textarea>, <head>는 건드리지 않는다.
# 전화번호(703-6828)처럼 숫자-숫자는 그대로 둔다(복사해 전화 앱에 붙일 때 보이지 않는 글자가 섞이지 않게).
NOBR_TEXT = re.compile(r"(?<=[A-Za-z])-(?=[A-Za-z0-9])|(?<=[0-9])-(?=[A-Za-z])")
RAW_BLOCK = re.compile(r"(<(script|style|textarea)\b.*?</\2>|<[^>]+>)", re.S | re.I)


# 한국어 페이지의 영어 소제목(eyebrow: "Practice areas", "WHO IT'S FOR" 등)에 lang="en"을 붙인다(2026-11-28).
# 화면 낭독기가 영어로 읽고, 휴대폰에서는 mobile.css가 숨긴다(한국어 독자에게 정보 없이 읽을 거리만 늘리므로).
EN_EYEBROW = re.compile(r'<(\w+)(\s[^>]*class="(?:[^"]*\s)?(?:eyebrow|bhead__eyebrow)(?:\s[^"]*)?"[^>]*)>(.*?)</\1>', re.S)


def mark_en_eyebrows(doc):
    if '<html lang="ko"' not in doc:
        return doc

    def one(m):
        tag, attrs, inner = m.group(1), m.group(2), m.group(3)
        if " lang=" in attrs or re.search("[가-힣]", re.sub(r"<[^>]+>", "", inner)):
            return m.group(0)
        return '<%s%s lang="en">%s</%s>' % (tag, attrs, inner, tag)
    return EN_EYEBROW.sub(one, doc)


def nobr_html(doc):
    i = doc.find("<body")
    if i < 0:
        return doc
    head, body = doc[:i], doc[i:]
    parts = RAW_BLOCK.split(body)
    out, k = [], 0
    while k < len(parts):
        piece = parts[k]
        if k % 3 == 0:            # 태그 사이의 글자
            out.append(NOBR_TEXT.sub("-\u2060", piece))
            k += 1
        else:                     # 태그 또는 script·style·textarea 덩어리 (뒤따르는 그룹 이름은 건너뛴다)
            out.append(piece)
            k += 2
    return head + "".join(out)


def ic(name):
    return '<svg class="ic" aria-hidden="true"><use href="#i-%s"/></svg>' % name


def iso(d):
    return d.replace(".", "-")


def hub_url(key, anchor=""):
    return HUBS[key]["slug"] + ("#" + anchor if anchor else "")


def post_link(p):
    """게시글 링크. 블로그 원문은 새 창, 카페 글은 카페 첫 화면(새 창, 글마다 주소가 없다), 사이트 글은 post.html?id=."""
    src = p["src"]
    if src == "post":
        return "post.html?id=%d" % SITE_POST_ID, ""
    if src.startswith("blog:"):
        return BLOG + src[5:], ' target="_blank" rel="noopener"'
    return CAFE, ' target="_blank" rel="noopener"'


def new_win(p):
    return '<span class="sr-only"> (새 창)</span>' if p["src"] != "post" else ""


# 사이트 안 게시글(ADIT 예시 글)의 데이터베이스 번호. seed.sql 로 넣은 글 중 source='site' 인 글(2026-11-28 확인: 4번).
SITE_POST_ID = 4


def search_text(p):
    words = [p["title"], p["sum"], TYPE_LABEL[p["type"]]] + p["tags"] + [HUBS[h]["name"] for h in p["hubs"]]
    return E(" ".join(words).lower())


def posts(board=None, hub=None, typ=None):
    out = POSTS
    if board:
        out = [p for p in out if p["board"] == board]
    if hub:
        out = [p for p in out if hub in p["hubs"]]
    if typ:
        out = [p for p in out if p["type"] == typ]
    return out


# ---------------------------------------------------------------------------
# 공통 조각
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# 검색·공유 미리보기 (canonical, hreflang, Open Graph, 구조화 데이터)
# SITE_BASE는 발표용 Vercel 주소다. 실제 도메인이 정해지면 여기만 바꾼다. 주소에서 .html은 뺀다(export.py cleanUrls).
# 지금은 모든 페이지가 noindex라 검색에는 나오지 않고, 카카오톡·SNS 미리보기만 이 값을 쓴다.
# ---------------------------------------------------------------------------
SITE_BASE = {"a": "https://vk-proposal-a.vercel.app", "b": "https://vk-proposal-b.vercel.app"}
CURRENT = {"name": None, "theme": None}   # main()이 지금 만드는 파일 이름과 시안을 넣는다


def page_url(t, name):
    path = "/" if name == "index.html" else "/" + name[:-5] if name.endswith(".html") else "/" + name
    return SITE_BASE[t["key"]] + path


def alt_pairs(t):
    """한국어 ↔ 영문 짝. 짝이 있는 페이지만 hreflang을 단다."""
    pairs = {"index.html": "en.html"}
    pairs.update({f: "en-" + f for f in ("privacy.html", "disclaimer.html", "accessibility.html")})
    if t["key"] == "b":
        pairs.update({"about.html": "en-about.html", "practice.html": "en-practice.html", "contact.html": "en-contact.html"})
        pairs.update({HUBS[k]["slug"]: "en-" + HUBS[k]["slug"] for k in HUB_ORDER})
    return pairs


def seo_tags(t, title, desc, lang, site, og_type):
    name = CURRENT["name"]
    if not name:
        return ""
    url = page_url(t, name)
    out = ['<link rel="canonical" href="%s">' % url]
    pairs = alt_pairs(t)
    rev = {v: k for k, v in pairs.items()}
    ko, en = (name, pairs.get(name)) if name in pairs else (rev.get(name), name if name in rev else None)
    if ko and en:
        out += ['<link rel="alternate" hreflang="ko" href="%s">' % page_url(t, ko),
                '<link rel="alternate" hreflang="en" href="%s">' % page_url(t, en),
                '<link rel="alternate" hreflang="x-default" href="%s">' % page_url(t, ko)]
    og = [("og:type", og_type), ("og:site_name", site), ("og:title", "%s | %s" % (title, site)), ("og:description", desc),
          ("og:url", url), ("og:image", SITE_BASE[t["key"]] + "/assets/attorney.jpg"), ("og:image:width", "1230"),
          ("og:image:height", "1121"), ("og:locale", "en_US" if lang == "en" else "ko_KR")]
    out += ['<meta property="%s" content="%s">' % (k, E(v)) for k, v in og]
    out.append('<meta name="twitter:card" content="summary_large_image">')
    if name in ("index.html", "en.html"):
        out.append(legal_service_jsonld(t, url, lang))
    return "\n".join(out) + "\n"


def legal_service_jsonld(t, url, lang):
    """구조화 데이터(schema.org LegalService + Attorney). 확인된 사실만 넣는다(경력 연수·수치·평점은 넣지 않음)."""
    data = {
        "@context": "https://schema.org",
        "@type": "LegalService",
        "name": "Law Offices of Vincent Kim",
        "alternateName": "김형걸 이민법 변호사",
        "url": url,
        "image": SITE_BASE[t["key"]] + "/assets/attorney.jpg",
        "telephone": "+1-213-703-6828",
        "email": EMAIL,
        "address": {"@type": "PostalAddress", "streetAddress": "3600 Wilshire Blvd. Suite 412",
                    "addressLocality": "Los Angeles", "addressRegion": "CA", "postalCode": "90010", "addressCountry": "US"},
        "areaServed": "US",
        "knowsLanguage": ["ko", "en"],
        "knowsAbout": ["Immigration law", "Green cards", "Nonimmigrant visas", "Naturalization", "Removal defense"],
        "employee": {"@type": "Attorney", "name": "Vincent Kim", "alternateName": "김형걸"},
        "sameAs": [CAFE, "https://blog.naver.com/hkimlaw"],
        "inLanguage": lang,
    }
    return '<script type="application/ld+json">%s</script>' % json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def head(t, title, desc, html_cls="", lang="ko", site="김형걸 이민법 변호사", og_type="website"):
    cls = ' class="%s"' % html_cls if html_cls else ""
    cls += ' data-theme="%s"' % t["key"]
    return """<!doctype html>
<html lang="{lang}"{cls}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title} | {site}</title>
<meta name="description" content="{desc}">
<meta name="robots" content="noindex, nofollow">
{seo}<meta name="theme-color" content="{color}">
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{font}">
<link rel="stylesheet" href="../assets/base.css">
<link rel="stylesheet" href="../assets/pages.css">
<link rel="stylesheet" href="style.css">
<link rel="stylesheet" href="../assets/mobile.css">
</head>
<body>
<script src="../assets/icons.js"></script>
""".format(lang=lang, cls=cls, title=E(title), label=t["label"], site=site, desc=E(desc),
           color=t["color"], font=t["font"], seo=seo_tags(t, title, desc, lang, site, og_type))


def skip(label="본문으로 건너뛰기"):
    return '<a class="skip-link" href="#main">%s</a>\n' % label


def ticker():
    """맨 위 최신 소식 띠. 누르면 목록이 아니라 그 글로 간다(블로그 글은 새 창). live.js fillTicker가 같은 규칙으로 바꿔 채운다."""
    items = ""
    for p in posts(board="news")[:3]:
        href, attrs = post_link(p)
        items += ('<a class="ticker__item" href="%s"%s><span class="ticker__date">%s</span><span class="ticker__title">%s%s</span></a>'
                  % (href, attrs, p["date"], E(p["title"]), new_win(p)))
    return """<div class="ticker" data-ticker>
  <div class="container">
    <span class="ticker__label">NEW</span>
    <div class="ticker__viewport">{items}</div>
    <a class="ticker__more" href="news.html">이민법 소식 전체 {arrow}</a>
  </div>
</div>
""".format(items=items, arrow=ic("arrow"))


def lang_ko():
    """한국어 페이지의 KO·EN 전환. EN은 지금 페이지의 영문 짝(alt_pairs, hreflang과 같은 표)으로 가고, 짝이 없으면 영문 홈.
    KO는 지금 페이지라 본문으로만 옮긴다(게시글 화면에서 ?id= 를 잃지 않도록 같은 페이지 주소를 쓰지 않는다)."""
    t, name = CURRENT.get("theme"), CURRENT["name"] or "index.html"
    en = alt_pairs(t).get(name, "en.html") if t else "en.html"
    return ('<div class="lang" role="group" aria-label="언어 선택"><a href="#main" aria-current="true">KO</a>'
            '<a href="%s" lang="en" hreflang="en">EN</a></div>' % en)
LANG_EN = ('<div class="lang" role="group" aria-label="Language"><a href="index.html" lang="ko" hreflang="ko">KO</a>'
           '<a href="en.html" aria-current="true">EN</a></div>')


def logo(ko="김형걸 이민법 변호사", en="Law Offices of Vincent Kim", label="김형걸 이민법 변호사 홈", href="index.html"):
    return ('<a class="logo" href="%s" aria-label="%s"><span class="logo__mark">VK</span>'
            '<span class="logo__text"><span class="logo__ko">%s</span><span class="logo__en">%s</span></span></a>'
            % (href, label, ko, en))


# 영문 페이지 로고. 작은 휴대폰(360px 이하)에서는 아랫줄의 ' · Los Angeles'를 숨긴다(base.css .logo__city).
EN_LOGO = logo("Law Offices of Vincent Kim", 'Immigration Attorney<span class="logo__city"> · Los Angeles</span>',
               "Law Offices of Vincent Kim home", "en.html")


def current(key, active, section):
    if key == active:
        return ' aria-current="page"'
    if key == section:
        return ' aria-current="true"'
    return ""


# 모바일 메뉴를 시안 B 모양으로 그릴지. header()가 정하고 바로 뒤에 불리는 mnav()가 읽는다.
MNAV_B = [False]


def header(t, active, section=None):
    MNAV_B[0] = t["key"] == "b"
    if t["key"] == "b":
        return header_b(t, active, section)
    items ="".join('<li><a href="%s"%s>%s</a></li>' % (h, current(k, active, section), l) for h, l, k in NAV)
    book = '<a class="btn btn--sm btn--primary" href="contact.html#form">상담 예약</a>' if t["book"] else ""
    return """<header class="{cls}" data-header>
  <div class="container">
    {logo}
    <nav class="gnav" aria-label="주 메뉴"><ul>{items}</ul></nav>
    <div class="h-actions">
      {lang}
      <a class="btn btn--sm btn--ghost btn--call" href="{tel}">{phone_ic}{phone}</a>
      {book}
      <button class="nav-toggle" type="button" aria-label="메뉴 열기" aria-expanded="false" aria-controls="mnav" data-nav-toggle>{menu}</button>
    </div>
  </div>
</header>
""".format(cls=t["header"], logo=logo(), items=items, lang=lang_ko(), tel=TEL, phone_ic=ic("phone"), phone=PHONE,
           book=book, menu=ic("menu"))


def mnav(active, section=None):
    """모바일 메뉴 서랍. 시안 B는 업무분야 4개를 '업무분야' 아래에 펼쳐 두어 한 번에 가게 하고,
    비어 있던 아래쪽에 1분 비자 진단·상담 신청서 버튼을 둔다."""
    links = ""
    for h, l, k in NAV:
        links += '<a class="mnav__link" href="%s"%s>%s %s</a>' % (h, current(k, active, section), l, ic("arrow"))
        if k == "practice" and MNAV_B[0]:
            links += '<div class="mnav__sub">%s</div>' % "".join(
                '<a href="%s">%s</a>' % (HUBS[x]["slug"], HUBS[x]["name"]) for x in HUB_ORDER)
    extra = ""
    if MNAV_B[0]:
        extra = ('<div class="mnav__more"><button class="btn btn--ghost" type="button" data-quiz-open>%s1분 비자 진단</button>'
                 '<a class="btn btn--ghost" href="contact.html#form">%s상담 신청서</a></div>\n    ' % (ic("compass"), ic("pen")))
    return """<div class="mnav" id="mnav" role="dialog" aria-modal="true" aria-label="모바일 메뉴">
  <button class="mnav__close" type="button" aria-label="메뉴 닫기" data-nav-close>{close}</button>
  {links}
  {lang}
  <div class="mnav__cta">
    {extra}<a class="btn btn--kakao btn--lg" href="#" {kakao}>{chat}카카오톡 상담</a>
    <a class="btn btn--primary btn--lg" href="{tel}">{phone_ic}{phone}</a>
  </div>
</div>
""".format(close=ic("close"), links=links, lang=lang_ko(), extra=extra, kakao=KAKAO, chat=ic("chat"), tel=TEL,
           phone_ic=ic("phone"), phone=PHONE)


# 변호사님 글쓰기 화면으로 가는 길: 푸터 맨 아래 링크. 로그인해 두면 assets/editbar.js 가 글쓰기 버튼을 띄운다.
ADMIN_LINK = '<a class="footer-admin" href="../write.html" data-admin-link>변호사 로그인</a>'
ADMIN_LINK_EN = '<a class="footer-admin" href="../write.html" data-admin-link>Attorney login</a>'


def footer_legal(page_note, en=False):
    """푸터 맨 아래 공통: 저작권·책임 변호사와 정책 링크 한 줄, 면책 고지 한 줄, 시안 메모.
    사무소 주소는 바로 위 연락처에 있으므로 다시 적지 않는다(Rule 7.2(c)는 이름과 주소가 함께 보이면 된다).
    게시글의 '작성일 기준' 고지는 게시글 본문 아래에 따로 있다."""
    if en:
        return """<div class="footer-legal">
      <div class="footer-legal__row">
        <p>© <span data-year>2026</span> Law Offices of Vincent Kim · <span>Attorney responsible: Vincent Kim</span></p>
        <nav aria-label="Policies"><a href="en-privacy.html">Privacy Policy</a><a href="en-disclaimer.html">Disclaimer</a><a href="en-accessibility.html">Accessibility</a>{admin}</nav>
      </div>
      <p class="footer-legal__disc">This website provides general information and is not legal advice. Contacting the firm through this website does not create an attorney-client relationship.</p>
    </div>""".format(admin=ADMIN_LINK_EN)
    return """<div class="footer-legal">
      <div class="footer-legal__row">
        <p>© <span data-year>2026</span> Law Offices of Vincent Kim · <span>책임 변호사 Vincent Kim</span></p>
        <nav aria-label="정책">
          <a href="privacy.html">개인정보처리방침</a>
          <a href="disclaimer.html">면책 고지</a>
          <a href="accessibility.html">접근성 안내</a>
          {admin}
        </nav>
      </div>
      <p class="footer-legal__disc">본 웹사이트의 정보는 일반적인 법률 정보이며 법률 자문이 아닙니다. 웹사이트 이용이나 문의만으로 변호사-의뢰인 관계가 성립하지 않습니다.</p>
    </div>""".format(admin=ADMIN_LINK)


def footer(t, page_note):
    """시안 A 푸터: 소개 / 연락처 / 이민 필수 링크 세 칸. 메뉴는 헤더와 같아서 넣지 않는다(영문은 헤더 KO·EN)."""
    if t["key"] == "b":
        return footer_b(page_note)
    return """<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div class="footer-brand">
        {logo}
        <p>로스앤젤레스 윌셔에서 20년 동안 이민법 한길. 영주권·비자·시민권·추방재판을 직접 상담합니다.</p>
        <div class="socials">
          <a href="https://cafe.naver.com/hkimlaw" target="_blank" rel="noopener" aria-label="네이버 카페 (새 창)">{naver}</a>
          <a href="#" aria-label="유튜브" data-toast="유튜브 채널은 개설 예정입니다.">{yt}</a>
          <a href="#" aria-label="인스타그램" data-toast="인스타그램은 개설 예정입니다.">{ig}</a>
          <a href="#" aria-label="스레드" data-toast="스레드는 개설 예정입니다.">{th}</a>
          <a href="#" aria-label="페이스북" data-toast="페이스북 페이지는 개설 예정입니다.">{fb}</a>
        </div>
      </div>
      <div>
        <p class="footer-title">CONTACT</p>
        <ul class="footer-contact">
          <li>{phone_ic}<a href="{tel}">{phone}</a></li>
          <li>{chat}<span>카카오톡 ID hkimlaw16</span></li>
          <li>{mail}<a href="mailto:{email}">{email}</a></li>
          <li>{pin}<span>{a1}<br>{a2}</span></li>
        </ul>
      </div>
      <div>
        <p class="footer-title">이민 필수 링크</p>
        <ul class="footer-links">
          <li><a href="https://egov.uscis.gov/casestatus/landing.do" target="_blank" rel="noopener">USCIS 케이스 조회</a></li>
          <li><a href="https://egov.uscis.gov/processing-times/" target="_blank" rel="noopener">USCIS 처리 기간</a></li>
          <li><a href="{vb}" target="_blank" rel="noopener">국무부 Visa Bulletin</a></li>
          <li><a href="{la}" target="_blank" rel="noopener">주LA 대한민국 총영사관</a></li>
        </ul>
      </div>
    </div>
    {legal}
  </div>
</footer>
""".format(logo=logo(), naver=ic("naver"), yt=ic("youtube"), ig=ic("instagram"), th=ic("threads"),
           fb=ic("facebook"), vb=VB_URL, la=LA_CONSULATE, phone_ic=ic("phone"), tel=TEL, phone=PHONE,
           chat=ic("chat"), mail=ic("mail"), email=EMAIL, pin=ic("pin"), a1=ADDR1, a2=ADDR2,
           legal=footer_legal(page_note))


def floating(t, form_href="contact.html#form"):
    return """<nav class="quick" aria-label="빠른 상담">
  <a class="is-kakao" href="#" {kakao}>{chat}카톡 상담</a>
  <a href="{form}">{pen}{cta}</a>
  <a href="{tel}">{phone}전화</a>
  <button type="button" data-quiz-open>{compass}비자 진단</button>
  <button type="button" data-top>{up}TOP</button>
</nav>
<nav class="mbar" aria-label="모바일 빠른 상담">
  <a class="is-kakao" href="#" {kakao}>{chat}카톡 상담</a>
  <a class="is-main" href="{form}">{pen}{mcta}</a>
  <a class="is-call" href="{tel}">{phone}전화</a>
</nav>
<div class="modal" id="quiz" aria-hidden="true" role="dialog" aria-modal="true" aria-labelledby="quiz-title">
  <div class="modal__panel">
    <button class="modal__close" type="button" aria-label="닫기" data-quiz-dismiss>{close}</button>
    <div class="quiz__progress"><span></span></div>
    <div data-quiz-body></div>
  </div>
</div>
""".format(kakao=KAKAO, chat=ic("chat"), form=form_href, pen=ic("pen"), cta=t["cta"], mcta=(t["cta"] if t["key"] == "b" else "빠른 상담"), tel=TEL, phone=ic("phone"),
           compass=ic("compass"), up=ic("up"), close=ic("close"))


LIVE_SCRIPTS = """<script src="../assets/mockup.js"></script>
<script src="../assets/vendor/supabase-2.45.4.min.js" integrity="sha384-GFr3yTh5lJznCbZfpTtXnwboFsxqtTQoeTZCRHhE0579KrRmlCzen5AA8ohaB5ug"></script>
<script src="../assets/vendor/purify-3.1.6.min.js" integrity="sha384-+VfUPEb0PdtChMwmBcBmykRMDd+v6D/oFmB3rZM/puCMDYcIvF968OimRh4KQY9a"></script>
<script src="../assets/config.js"></script>
<script src="../assets/covers.js"></script>
<script src="../assets/live.js"></script>
<script src="../assets/editbar.js"></script>
"""


def end(t, page_label):
    return """{scripts}</body>
</html>
""".format(scripts=LIVE_SCRIPTS)


def page_hero(crumbs, eyebrow, title, lead, actions="", side="", meta="", hid="ph-title"):
    trail = '<a href="index.html">홈</a>'
    for href, label in crumbs[:-1]:
        trail += '<span class="sep" aria-hidden="true">›</span><a href="%s">%s</a>' % (href, label)
    trail += '<span class="sep" aria-hidden="true">›</span><span aria-current="page">%s</span>' % crumbs[-1][1]
    inner_cls = "page-hero__inner" if side else "page-hero__inner page-hero__inner--single"
    acts = '<div class="page-hero__actions">%s</div>' % actions if actions else ""
    return """<section class="page-hero" aria-labelledby="{hid}">
  <div class="container {inner_cls}">
    <div>
      <nav class="crumbs" aria-label="현재 위치">{trail}</nav>
      <p class="eyebrow">{eyebrow}</p>
      <h1 class="page-hero__title" id="{hid}">{title}</h1>
      <p class="page-hero__lead">{lead}</p>
      {acts}
      {meta}
    </div>
    {side}
  </div>
</section>
""".format(hid=hid, inner_cls=inner_cls, trail=trail, eyebrow=eyebrow, title=title, lead=lead, acts=acts,
           meta=meta, side=side)


def subnav(items, label="페이지 내 메뉴"):
    links = "".join('<a href="#%s">%s</a>' % (i, l) for i, l in items)
    return '<nav class="subnav" aria-label="%s" data-subnav><div class="container">%s</div></nav>\n' % (label, links)


def sec_head(eyebrow, title, hid, desc="", right=""):
    extra = right or ('<p class="sec-head__desc">%s</p>' % desc if desc else "")
    return ('<div class="sec-head"><div><p class="eyebrow">%s</p><h2 class="sec-head__title" id="%s">%s</h2></div>%s</div>'
            % (eyebrow, hid, title, extra))


def mini_head(eyebrow, title, hid, right=""):
    return ('<div class="mini-head"><div><p class="eyebrow">%s</p><h2 class="sec-title" id="%s">%s</h2></div>%s</div>'
            % (eyebrow, hid, title, right))


def memo(text):
    # 시안 메모는 운영 사이트에 내보내지 않는다(2026-11-28). 호출부는 그대로 두고 빈 문자열을 돌려준다.
    return ""


def memo_ko(text):
    """영문 페이지 안의 한국어 시안 메모."""
    return memo(text).replace('class="mock-memo"', 'class="mock-memo" lang="ko"', 1)


def tbd(label="확인 필요"):
    return '<span class="tbd-chip">%s</span>' % label


def cta_strip(t, title="내 상황에 맞는 길이 궁금하다면", text="사실관계를 들어 보고 가능한 방법과 위험을 정직하게 말씀드립니다. 한국에 계셔도 전화·화상·카카오톡으로 상담할 수 있습니다.",
              href="contact.html#form"):
    if t["key"] == "b":
        return callband_b(title, text, href)
    return """<section class="cta-strip" aria-labelledby="cta-title">
  <div class="container">
    <div class="cta-strip__card">
      <div>
        <h2 id="cta-title">{title}</h2>
        <p>{text}</p>
      </div>
      <div class="btns">
        <a class="btn btn--primary btn--lg" href="{href}">{cta}하기 {arrow}</a>
        <a class="btn btn--kakao btn--lg" href="#" {kakao}>{chat}카톡 상담</a>
        <a class="btn btn--ghost btn--lg" href="{tel}">{phone_ic}{phone}</a>
      </div>
    </div>
  </div>
</section>
""".format(title=title, text=text, href=href, cta=t["cta"], arrow=ic("arrow"), kakao=KAKAO, chat=ic("chat"),
           tel=TEL, phone_ic=ic("phone"), phone=PHONE)


def ph_card(title, items, extra=""):
    lis = "".join("<li>%s<span>%s</span></li>" % (ic(i), txt) for i, txt in items)
    return '<aside class="ph-card"><p class="ph-card__title">%s</p><ul>%s</ul>%s</aside>' % (title, lis, extra)


# ---------------------------------------------------------------------------
# 게시글 표시 조각
# ---------------------------------------------------------------------------
def col_card(t, p, data=False):
    art, icon, kicker = COLUMN_ART[p["type"]]
    href, attrs = post_link(p)
    flag = ""
    attrs += (' data-item data-cat="%s" data-area="%s" data-text="%s"' % (p["type"], " ".join(p["hubs"]), search_text(p))
              if data else "")
    chip = '<span class="chip">%s</span>' % TYPE_LABEL[p["type"]]
    h3 = "<h3>%s%s</h3>" % (E(p["title"]), new_win(p))
    summ = '<p class="col-card__sum">%s</p>' % E(p["sum"])
    when = '<time datetime="%s">%s</time>' % (iso(p["date"]), p["date"])
    if p.get("cover"):
        # 표지 사진이 있으면 아이콘 대신 사진 (live.js colCard 와 같은 마크업)
        inner = ('<div class="col-card__art %s has-cover">%s%s<span class="col-card__kicker">%s</span></div>'
                 % (art, flag, cover_img(p["cover"]), kicker))
        inner += ('<div class="col-card__body">%s%s%s%s</div>' if t["key"] == "a" else "%s%s%s%s") % (chip, h3, summ, when)
    elif t["key"] == "a":
        inner = ('<div class="col-card__art %s">%s%s<span class="col-card__kicker">%s</span></div>'
                 '<div class="col-card__body">%s%s%s%s</div>' % (art, flag, ic(icon), kicker, chip, h3, summ, when))
    else:
        inner = ('<div class="col-card__art %s">%s<span class="col-card__kicker">%s</span>%s</div>%s%s%s%s'
                 % (art, flag, kicker, ic(icon), chip, h3, summ, when))
    return '<a class="col-card" href="%s"%s>%s</a>' % (href, attrs, inner)


def cover_img(name, lazy=True):
    return '<img src="../assets/covers/%s.webp" alt="" width="1000" height="625"%s>' % (name, ' loading="lazy"' if lazy else "")


def write_covers_js():
    """시연판(live.js)용 표지 대응표. 데이터베이스에 표지(cover_url)가 없는 기존 글은 이 표의 사진을 쓴다.
    블로그 글은 원문 주소로, 나머지는 제목으로 찾는다."""
    m = {}
    for p in POSTS:
        if not p.get("cover"):
            continue
        f = "covers/%s.webp" % p["cover"]
        m[p["title"]] = f
        if p["src"].startswith("blog:"):
            m[BLOG + p["src"][5:]] = f
    path = os.path.join(ROOT, "assets", "covers.js")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("/* 생성 파일: _build/build.py (content.py 의 COVERS). 직접 고치지 마세요.\n"
                 "   기존 글의 표지 사진. live.js 가 데이터베이스에 표지가 없는 글에 쓴다. */\n"
                 "window.VK_COVERS = " + json.dumps(m, ensure_ascii=False, indent=1) + ";\n")
    return os.path.relpath(path, ROOT)


def board_row(p, n):
    href, attrs = post_link(p)
    hubs = "".join('<span class="chip chip--line">%s</span>' % HUBS[h]["name"] for h in p["hubs"][:2])
    arrow = ic("arrow-ur") if p["src"].startswith("blog:") else ic("arrow")
    return """<li class="brow" data-item data-cat="{cat}" data-area="{area}" data-text="{text}">
  <a href="{href}"{attrs}>
    <span class="brow__no">{n}</span>
    <time datetime="{iso}">{date}</time>
    <div class="brow__body">
      <div class="brow__head"><span class="chip">{label}</span>{hubs}</div>
      <h3>{title}{nw}</h3>
      <p>{sum}</p>
    </div>
    {arrow}
  </a>
</li>""".format(cat=p["type"], area=" ".join(p["hubs"]), text=search_text(p), href=href, attrs=attrs, n=n,
                iso=iso(p["date"]), date=p["date"], label=TYPE_LABEL[p["type"]], hubs=hubs, title=E(p["title"]),
                nw=new_win(p), sum=E(p["sum"]), arrow=arrow)


def case_card(p):
    href, attrs = post_link(p)
    return ('<a class="case" href="%s"%s><div class="case__top"><span class="chip">%s</span>'
            '<span class="case__approved">%sAPPROVED</span></div><h3>%s%s</h3><p>%s</p><time datetime="%s">%s</time></a>'
            % (href, attrs, p["tags"][0], ic("check"), E(p["title"]), new_win(p), E(p["sum"]), iso(p["date"]), p["date"]))


def post_row(p):
    href, attrs = post_link(p)
    return ('<li><a href="%s"%s><time datetime="%s">%s</time><span class="chip">%s</span><strong>%s%s</strong>%s</a></li>'
            % (href, attrs, iso(p["date"]), p["date"], TYPE_LABEL[p["type"]], E(p["title"]), new_win(p), ic("arrow")))


CASE_DISCLAIMER = ('<p class="disclaim">%s개별 사건의 결과는 사실관계와 법적 상황에 따라 다르며, 과거의 결과가 향후 유사한 사건의 결과를 보장하지 않습니다. '
                   '사례는 의뢰인 동의를 받아 식별 정보를 지운 뒤 싣습니다.</p>' % ic("shield"))


# ---------------------------------------------------------------------------
# 방송 출연 (KBS America News): 누르면 그 자리에서 유튜브 영상이 재생된다 (mockup.js 의 data-yt)
# ---------------------------------------------------------------------------
def yt_watch(v):
    return "https://www.youtube.com/watch?v=%s%s" % (v["yt"], "&amp;t=%ds" % v["start"] if v.get("start") else "")


def kbs_player(v, en=False):
    data = ' data-yt="%s"' % v["yt"]
    data += ' data-start="%d"' % v["start"] if v.get("start") else ""
    data += ' data-end="%d"' % v["end"] if v.get("end") else ""
    name = "KBS America News %s · %s" % (v["date"], E(v["en"] if en else v["title"]))
    return ('<button type="button" class="video-card__thumb has-poster"%s data-yt-title="%s">'
            '<img src="../assets/media/%s.webp" alt="" width="960" height="540" loading="lazy">'
            '<span class="video-card__label">KBS AMERICA NEWS</span><span class="video-card__play">%s</span>'
            '<span class="video-card__date">%s</span><span class="sr-only">%s: %s</span></button>'
            % (data, name, v["poster"], ic("play"), v["date"], "Play video (in Korean)" if en else "영상 재생", name))


def kbs_links(v):
    return ('<a href="%s" target="_blank" rel="noopener">YouTube에서 보기<span class="sr-only"> (새 창)</span></a>'
            ' · <a href="%s%s" target="_blank" rel="noopener">블로그 글<span class="sr-only"> (새 창)</span></a>'
            % (yt_watch(v), BLOG, v["blog"]))


def media_section():
    feat = [v for v in KBS if v.get("featured")]
    rest = [v for v in KBS if not v.get("featured")]
    big = "".join("""<article class="video-card">
        {player}
        <p class="video-card__when">KBS America News · <time datetime="{iso}">{date}</time> 방송</p>
        <h3>{title}</h3>
        {quote}<p>{note}</p>
        <p class="video-card__links">{links}</p>
      </article>""".format(player=kbs_player(v), iso=iso(v["date"]), date=v["date"], title=E(v["title"]),
                           quote=('<blockquote class="video-card__quote">“%s”<cite>김형걸 변호사 인터뷰 중</cite></blockquote>' % E(v["quote"])
                                  if v.get("quote") else ""),
                           note=E(v.get("note", "")), links=kbs_links(v)) for v in feat)
    small = "".join("""<article class="video-card video-card--mini">
          {player}
          <p class="video-card__when"><time datetime="{iso}">{date}</time></p>
          <h3>{title}</h3>
        </article>""".format(player=kbs_player(v), iso=iso(v["date"]), date=v["date"], title=E(v["title"])) for v in rest)
    return """<section class="section" id="media" aria-labelledby="media-title">
  <div class="container">
    {head}
    <div class="media-grid">
      {big}
    </div>
    <div class="media-more">
      <h3 class="media-more__title">그 밖의 KBS America 출연 <span>{n}편</span></h3>
      <div class="media-mini">
        {small}
      </div>
    </div>
    <ul class="press-list">
      <li><b>방송</b><span>KBS America News 이민법 인터뷰·해설</span><em>{range} · {total}회</em></li>
      <li><b>칼럼 연재</b><span><a href="{wus}" target="_blank" rel="noopener">workingUS ‘김형걸의 이민법칼럼’<span class="sr-only"> (새 창)</span></a></span><em>2008년부터</em></li>
      <li><b>질문 답변</b><span><a href="{cafe}" target="_blank" rel="noopener">네이버 카페 ‘김형걸 변호사의 미국 비자 미국 이민’<span class="sr-only"> (새 창)</span></a></span><em>2015년부터</em></li>
    </ul>
    {memo}
  </div>
</section>
""".format(head=sec_head("Media", "미디어 출연·기고", "media-title",
                         "KBS America 뉴스에서, 2008년부터 이어 온 칼럼에서, 그리고 매주 카페와 블로그에서 이민법 소식을 전해 왔습니다."),
           big=big, small=small, n=len(rest), range=KBS_RANGE, total=len(KBS), wus=WORKINGUS_COLUMN, cafe=CAFE,
           memo=memo("방송 영상은 KBS America 유튜브 채널의 공개 영상을 이 자리에서 재생합니다. 블로그에 올린 방송 화면 캡처와 맞춰 %d편을 확인했습니다. 신문 기고 이력이 더 있으면 이 목록에 더합니다." % len(KBS)))


# ---------------------------------------------------------------------------
# 변호사 소개
# ---------------------------------------------------------------------------
def page_about(t):
    photo = """<figure class="ph-photo">
      <div class="ph-photo__img"><img src="../assets/attorney.jpg" alt="사무실에서 업무 중인 김형걸 변호사" width="1230" height="1121">
        <figcaption><strong>김형걸 · Vincent Kim</strong><span>ATTORNEY AT LAW</span></figcaption></div>
    </figure>"""
    actions = ('<a class="btn btn--primary btn--lg" href="contact.html#form">%s하기 %s</a>'
               '<a class="btn btn--ghost btn--lg" href="#media">%s방송 출연 보기</a>' % (t["cta"], ic("arrow"), ic("tv")))
    meta = ('<p class="page-hero__meta"><span>%s이민법 20년</span><span>%s한국어·영어 상담</span><span>%s로스앤젤레스 윌셔</span></p>'
            % (ic("check"), ic("check"), ic("check")))
    hero = page_hero([("about.html", "변호사 소개")], "About the attorney", "김형걸 변호사<br><em>Vincent Kim</em>",
                     "로스앤젤레스 윌셔에서 20년 동안 이민법 한 분야만 다뤄 왔습니다. 첫 상담부터 결과까지 변호사가 직접 챙깁니다.",
                     actions, photo, meta)
    sub = subnav([("greeting", "인사말"), ("career", "약력"), ("principles", "일하는 방식"),
                  ("media", "미디어·기고"), ("community", "커뮤니티")])

    greeting = """<section class="section" id="greeting" aria-labelledby="greet-title">
  <div class="container greet">
    <div>
      <p class="eyebrow">Greeting</p>
      <h2 class="sr-only" id="greet-title">인사말</h2>
      <blockquote class="greet__quote">{quote}이민 서류 한 장에는<br>한 가족의 몇 년이<br>걸려 있습니다.</blockquote>
    </div>
    <div class="greet__body">
      <p>안녕하세요, 이민법 변호사 김형걸입니다.</p>
      <p>이민 서류 한 장에는 한 가족의 몇 년이 걸려 있습니다. 그래서 저는 20년 동안 로스앤젤레스 윌셔의 한 자리에서, 상담부터 결과까지 제가 직접 챙기는 방식을 지켜 왔습니다.</p>
      <p>이민법은 자주 바뀝니다. 2015년부터 네이버 카페와 블로그에 새 소식을 정리해 온 것도 그 때문입니다. 바뀐 규정이 내 상황에 어떤 의미인지 정확히 아는 것이 좋은 결정의 시작이라고 믿습니다.</p>
      <p>가능한 길과 위험을 정직하게 말씀드리겠습니다. 처음 연락하시는 순간부터 끝까지 함께하겠습니다.</p>
      <div class="greet__sign"><img src="../assets/attorney-face.jpg" alt="" width="64" height="64" loading="lazy"><div><strong>김형걸 Vincent Kim</strong><span>ATTORNEY AT LAW</span></div></div>
      {memo}
    </div>
  </div>
</section>
""".format(quote=ic("quote"), memo=memo("인사말은 예시 문안입니다. 킥오프 인터뷰에서 변호사님께 직접 들은 이야기로 다시 씁니다."))

    cred = [("이름", "김형걸 (Vincent Kim)"), ("직함", "Attorney at Law · 이민법"),
            ("변호사 자격", "등록 주·연도 " + tbd()), ("학력", "학교·학위 " + tbd()),
            ("소속 단체", "예: 미국이민변호사협회(AILA) " + tbd()), ("상담 언어", "한국어 · 영어"),
            ("사무실", ADDR1 + ", Los Angeles")]
    cred_html = "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (a, b) for a, b in cred)
    timeline = [
        ("시작 연도 " + tbd(), "로스앤젤레스에서 이민법 실무 시작", "그 뒤 20년 동안 이민법 한 분야만 다뤄 왔습니다.", ""),
        ("2008", "workingUS ‘김형걸의 이민법칼럼’ 연재 시작", "미국 생활 커뮤니티 workingUS에 이민법 칼럼을 쓰고 질문에 답해 왔습니다.", ""),
        ("2015.03", "KBS America News 첫 출연", "유학원 단속 사건을 해설했고, 2019년까지 이민 정책 변화를 여러 차례 설명했습니다.", ""),
        ("2015", "네이버 카페 ‘김형걸 변호사의 미국 비자 미국 이민’ 개설", "질문답변, 이민법 소식, 비자 유형별 게시판에서 질문에 직접 답해 왔습니다.", ""),
        ("2026.05", "KBS America News 출연", "유학생 OPT 축소 전망을 해설했습니다. 지금까지 %d번 출연했습니다." % len(KBS), ""),
        ("2027 (예정)", "홈페이지 오픈 · 유튜브 ‘1분 이민법’ 시작", "카페·블로그에 쓰던 글을 홈페이지에 먼저 싣습니다.", " is-future"),
    ]
    tl_html = "".join('<li class="tl%s"><time>%s</time><strong>%s</strong><p>%s</p></li>' % (c, a, b, d)
                      for a, b, d, c in timeline)
    career = """<section class="section sec-alt" id="career" aria-labelledby="career-title">
  <div class="container">
    {head}
    <div class="career">
      <dl class="cred">{cred}</dl>
      <ol class="timeline">{tl}</ol>
    </div>
    {memo}
  </div>
</section>
""".format(head=sec_head("Profile", "약력", "career-title", "학력과 자격 사항은 변호사님께 받은 뒤 채웁니다. 구조화 데이터(검색엔진용 변호사 정보)에도 같은 내용이 들어갑니다."),
           cred=cred_html, tl=tl_html, memo=memo("‘확인 필요’ 표시는 변호사님께 여쭤볼 항목입니다. 표시는 실제 사이트에서 빠집니다."))

    principles = [
        ("01", "변호사가 직접 상담합니다", "첫 상담부터 인터뷰 준비까지 김형걸 변호사가 직접 듣고 설명합니다."),
        ("02", "가능성과 위험을 정직하게 말씀드립니다", "될 일과 어려운 일을 처음부터 구분해 말씀드립니다. 결과를 장담하지 않고, 근거를 보여 드립니다."),
        ("03", "끝까지 소통합니다", "진행 상황을 먼저 알려 드리고, 규정이 바뀌면 내 케이스에 어떤 영향이 있는지 바로 설명합니다."),
    ]
    pr_html = "".join('<article class="principle"><span class="principle__no">%s</span><h3>%s</h3><p>%s</p></article>' % p
                      for p in principles)
    principles_sec = """<section class="section sec-band" id="principles" aria-labelledby="pr-title">
  <div class="container">
    {head}
    <div class="principles">{items}</div>
    {memo}
  </div>
</section>
""".format(head=sec_head("How I work", "이렇게 일합니다", "pr-title", "20년 동안 지켜 온 원칙을 세 가지로 정리했습니다."),
           items=pr_html, memo=memo("세 가지 원칙은 예시입니다. 인터뷰에서 변호사님 표현으로 확정합니다."))

    media = media_section()

    channels = [
        ("users", "네이버 카페", "2,100+", "회원", "2015년부터 운영합니다. 질문답변, 이민법 소식, 비자 유형별 게시판에서 질문에 직접 답합니다.",
         '<a class="link-arrow" href="https://cafe.naver.com/hkimlaw" target="_blank" rel="noopener">카페 가기<span class="sr-only"> (새 창)</span> %s</a>' % ic("arrow-ur")),
        ("pen", "네이버 블로그", "1,500+", "편", "미국 이민 소식, 김형걸 이민법 칼럼, 미국생활 이야기를 꾸준히 씁니다.",
         '<a class="link-arrow" href="https://blog.naver.com/hkimlaw" target="_blank" rel="noopener">블로그 가기<span class="sr-only"> (새 창)</span> %s</a>' % ic("arrow-ur")),
        ("chat", "오픈 카카오톡", "새 글", "알림", "새 글이 올라오면 제목과 링크를 바로 알려 드립니다.",
         '<a class="link-arrow" href="#" data-toast="오픈채팅 링크는 확인 후 연결합니다.">참여하기 %s</a>' % ic("arrow")),
        ("youtube", "유튜브 · 인스타그램", "1분", "이민법", "이민법 소식을 1분 영상과 카드뉴스로 전합니다. 개설 예정입니다.",
         '<a class="link-arrow" href="#" data-toast="유튜브 채널은 개설 예정입니다.">알림 받기 %s</a>' % ic("arrow")),
    ]
    ch_html = "".join('<article class="channel"><span class="channel__icon">%s</span><h3>%s</h3><p class="channel__stat">%s<small>%s</small></p><p>%s</p>%s</article>'
                      % (ic(i), n, s, u, d, l) for i, n, s, u, d, l in channels)
    community = """<section class="section sec-alt" id="community" aria-labelledby="com-title">
  <div class="container">
    {head}
    <div class="channel-grid">{items}</div>
  </div>
</section>
""".format(head=sec_head("Community", "카페·블로그에서도 만나요", "com-title", "홈페이지에 먼저 올린 글은 카페·블로그·오픈카톡에도 요약과 링크로 함께 올라갑니다."),
           items=ch_html)

    if t["key"] == "b":
        return about_b(t, tl_html, media, community)

    body = (head(t, "변호사 소개","김형걸(Vincent Kim) 변호사 소개. 인사말, 약력, 일하는 방식, 방송 출연, 커뮤니티.", "has-subnav")
            + skip() + ticker() + header(t, "about") + mnav("about")
            + '<main id="main">\n' + hero + sub + greeting + career + principles_sec + media + community
            + cta_strip(t, "궁금한 점이 있다면 편하게 물어보세요") + "</main>\n"
            + footer(t, "디자인 시안입니다. 약력·인사말·원칙은 예시이며 확인 후 반영합니다.") + floating(t) + end(t, "변호사 소개"))
    return body


# ---------------------------------------------------------------------------
# 업무분야 개요
# ---------------------------------------------------------------------------
def page_practice(t):
    side_links = "".join('<li><a href="%s"><span><b>%s</b> %s</span>%s</a></li>' % (h["slug"], h["no"], h["name"], ic("arrow"))
                         for h in (HUBS[k] for k in HUB_ORDER))
    side = ('<aside class="ph-card"><p class="ph-card__title">네 개의 분야</p><ul class="ph-card__links">%s</ul></aside>'
            % side_links)
    actions = ('<button class="btn btn--primary btn--lg" type="button" data-quiz-open>%s1분 비자 진단</button>'
               '<a class="btn btn--ghost btn--lg" href="contact.html#form">%s하기</a>' % (ic("compass"), t["cta"]))
    hero = page_hero([("practice.html", "업무분야")], "Practice Areas", "업무분야",
                     "영주권, 비이민비자, 시민권, 추방재판·이민구제. 네 개 분야로 정리했습니다. 비자 이름을 몰라도 지금 상황에서 시작하세요.",
                     actions, side)

    sit = "".join('<li><a href="%s"><strong>%s</strong><span>%s › %s</span>%s</a></li>'
                  % (hub_url(k, a), q, HUBS[k]["name"], lab, ic("arrow")) for q, k, a, lab in SITUATIONS)
    situations = """<section class="section" aria-labelledby="sit-title">
  <div class="container">
    {head}
    <ul class="sit-list">{items}</ul>
  </div>
</section>
""".format(head=sec_head("Where to start", "어떤 상황이신가요?", "sit-title", "가장 가까운 상황을 고르면 해당 업무분야의 안내로 바로 이동합니다. 잘 모르겠다면 1분 비자 진단을 해 보세요."),
           items=sit)

    cards = ""
    for k in HUB_ORDER:
        h = HUBS[k]
        chips = "".join("<li>%s</li>" % ty[1] for ty in h["types"][:6])
        n = len(posts(hub=k))
        cards += """<a class="hub-card" href="{slug}">
  <div class="hub-card__top"><span class="hub-card__icon">{icon}</span><span class="hub-card__no">{no}</span></div>
  <h3>{name}</h3>
  <p>{card}</p>
  <ul>{chips}</ul>
  <div class="hub-card__foot"><span class="hub-card__count">관련 소식·칼럼 <b data-live-hub-count="{key}">{n}</b>편</span><span class="link-arrow">자세히 보기 {arrow}</span></div>
</a>""".format(slug=h["slug"], icon=ic(h["icon"]), no=h["no"], name=h["name"], card=h["card"], chips=chips, n=n,
               arrow=ic("arrow"), key=k)
    hubs = """<section class="section sec-alt" aria-labelledby="hubs-title">
  <div class="container">
    {head}
    <div class="hub-cards">{cards}</div>
  </div>
</section>
""".format(head=sec_head("Four practice areas", "네 개의 분야", "hubs-title", "각 분야 페이지에는 대상, 세부 유형, 절차, 준비 서류, 자주 묻는 질문, 관련 글이 정리돼 있습니다."),
           cards=cards)

    how = """<section class="section sec-band" aria-labelledby="how-title">
  <div class="container">
    {head}
    <ol class="how">
      <li><b>STEP 1</b><h3>지금처럼 글을 씁니다</h3><p>이민법 소식이나 칼럼을 카페에 쓰시던 것처럼 홈페이지에 씁니다.</p></li>
      <li><b>STEP 2</b><h3>업무분야를 체크합니다</h3><p>글쓰기 화면 오른쪽에서 ‘가족이민’, ‘시민권’처럼 해당 분야를 고릅니다.</p></li>
      <li><b>STEP 3</b><h3>분야 페이지에 자동으로 쌓입니다</h3><p>해당 업무분야 페이지의 ‘관련 소식·칼럼’에 바로 실립니다. 따로 고칠 필요가 없습니다.</p></li>
    </ol>
    {memo}
  </div>
</section>
""".format(head=sec_head("How it works", "업무분야 페이지는<br>이렇게 채워집니다", "how-title", "고정 페이지로 구조를 잡고, 변호사님이 쓰시는 글로 깊이를 더합니다. 1년이면 분야마다 관련 글이 수십 편 쌓입니다."),
           memo="")

    chips = "".join('<a href="%s">%s</a>' % (hub_url(k, a), lab) for lab, k, a in VISA_CHIPS)
    finder = """<section class="section" aria-labelledby="finder-title">
  <div class="container">
    {head}
    <div class="chips-cloud">{chips}</div>
  </div>
</section>
""".format(head=sec_head("Quick find", "비자·서류 이름으로 찾기", "finder-title"), chips=chips)

    if t["key"] == "b":
        return practice_b(t, hero, situations, how)

    return (head(t, "업무분야","영주권·비이민비자·시민권·추방재판 등 김형걸 변호사의 업무분야 안내.")
            + skip() + ticker() + header(t, "practice") + mnav("practice")
            + '<main id="main">\n' + hero + situations + hubs + how + finder + cta_strip(t) + "</main>\n"
            + footer(t, "디자인 시안입니다. 업무분야 범위는 변호사님 확인 후 확정합니다.") + floating(t) + end(t, "업무분야"))


# ---------------------------------------------------------------------------
# 업무분야 허브
# ---------------------------------------------------------------------------
def page_hub(t, key):
    h = HUBS[key]
    related = posts(hub=key)
    cases = [p for p in related if p["type"] == "case"]
    rel = [p for p in related if p["type"] != "case"][:6]
    forms = "".join('<span class="chip">%s</span>' % f for f in h["forms"])
    side = ph_card("한눈에 보기", [
        ("doc", "대표 서식 <span class=\"ph-chips\">%s</span>" % forms),
        ("pen", "관련 소식·칼럼 <b data-live-hub-count=\"%s\">%d</b>편" % (key, len(related))),
        ("calendar", "최종 검토 %s · 김형걸 변호사" % REVIEWED),
    ])
    actions = ('<a class="btn btn--primary btn--lg" href="contact.html?area=%s#form">이 분야 %s %s</a>'
               '<a class="btn btn--ghost btn--lg" href="%s">%s%s</a>' % (key, t["cta"], ic("arrow"), TEL, ic("phone"), PHONE))
    hero = page_hero([("practice.html", "업무분야"), (h["slug"], h["name"])], "Practice Area %s · %s" % (h["no"], h["en"]),
                     h["name"], h["lead"], actions, side)
    nav_items = [("who", "대상"), ("types", "세부 유형"), ("process", "진행 절차"), ("docs", "준비 서류"), ("faq", "자주 묻는 질문")]
    if cases:
        nav_items.append(("cases", "승인 사례"))
    nav_items += [("related", "관련 글"), ("links", "공식 링크")]
    sub = subnav(nav_items)

    urgent = ""
    if h["urgent"]:
        urgent = ('<div class="urgent" role="note">%s<div><strong>%s</strong><p>%s</p></div>'
                  '<a class="btn btn--primary" href="%s">%s지금 전화하기</a></div>' % (ic("clock"), h["urgent"][0], h["urgent"][1], TEL, ic("phone")))
    who = "".join("<li>%s<span>%s</span></li>" % (ic("check"), w) for w in h["who"])
    types = ""
    for tid, title, body, tforms in h["types"]:
        fchips = "".join('<span class="chip chip--line">%s</span>' % f for f in tforms)
        fhtml = '<div class="type__forms">%s</div>' % fchips if fchips else ""
        types += ('<article class="type" id="%s"><h3>%s</h3><p>%s</p>%s<a class="link-arrow" href="contact.html?area=%s#form">이 유형 상담하기 %s</a></article>'
                  % (tid, title, body, fhtml, key, ic("arrow")))
    flow = "".join("<li><strong>%s</strong><span>%s</span></li>" % f for f in h["flow"])
    docs = "".join("<li>%s</li>" % d for d in h["docs"])
    faq = "".join("<details%s><summary>%s</summary><p>%s</p></details>" % ("", q, a)
                  for i, (q, a) in enumerate(h["faq"]))
    links = "".join('<li><a href="%s" target="_blank" rel="noopener">%s<span class="sr-only"> (새 창)</span> %s</a></li>'
                    % (u, l, ic("arrow-ur")) for l, u in h["links"])
    # 승인 사례 칸은 늘 넣어 두고, 사례가 없으면 숨긴다(시연판에서 새 사례가 생기면 live.js 가 보여 준다).
    cases_html = """<section id="cases" aria-labelledby="cases-title"{hidden}>
      {head}
      <div class="case-grid" data-live-hub-cases="{key}">{cards}</div>
      {disc}
    </section>""".format(hidden="" if cases else " hidden", key=key,
                         head=mini_head("Case results", "관련 승인 사례", "cases-title"),
                         cards="".join(case_card(p) for p in cases[:4]), disc=CASE_DISCLAIMER)
    area_nav = "".join('<a href="%s"%s>%s<span>%s</span></a>' % (HUBS[k]["slug"], ' aria-current="page"' if k == key else "",
                                                               HUBS[k]["name"], HUBS[k]["no"]) for k in HUB_ORDER)

    main = """<section class="section hub-sec">
  <div class="container hub-layout">
    <div class="hub-main">
      {urgent}
      <section id="who" aria-labelledby="who-title">
        {who_head}
        <ul class="who">{who}</ul>
      </section>
      <section id="types" aria-labelledby="types-title">
        {types_head}
        <div class="types">{types}</div>
      </section>{inline}
      <section id="process" aria-labelledby="process-title">
        {process_head}
        <ol class="flow">{flow}</ol>
        <p class="note-line">{clock}대표적인 흐름입니다. 사안에 따라 순서와 기간이 달라집니다. 처리 기간은 USCIS 공식 페이지에서 확인하세요.</p>
      </section>
      <section id="docs" aria-labelledby="docs-title">
        {docs_head}
        <ul class="docs">{docs}</ul>
        <p class="note-line">{doc}사안에 따라 필요한 서류가 다릅니다. 정확한 목록은 상담 후 안내해 드립니다.</p>
      </section>
      <section id="faq" aria-labelledby="faq-title">
        {faq_head}
        <div class="faq">{faq}</div>
      </section>
      {cases}
      <section id="related" aria-labelledby="related-title">
        {related_head}
        <ul class="post-rows" data-live-hub-related="{key}">{rows}</ul>
        <div class="more-links"><a class="link-arrow" href="news.html?area={key}">이 분야 이민법 소식 전체 {arrow}</a><a class="link-arrow" href="column.html?area={key}">이 분야 칼럼 전체 {arrow}</a></div>
      </section>
      <section id="links" aria-labelledby="links-title">
        {links_head}
        <aside class="official" aria-label="공식 정보 링크"><ul>{links}</ul></aside>
        <p class="review-line">{cal}최종 검토 {reviewed} · 김형걸 변호사. 수수료나 처리 기간처럼 자주 바뀌는 숫자는 적지 않고 공식 페이지로 연결합니다.</p>
        <p class="disclaimer">이 페이지는 일반적인 정보이며 법률 자문이 아닙니다. 개별 사안은 사실관계에 따라 달라질 수 있으니 상담으로 확인하세요.</p>
      </section>
    </div>
    <aside class="hub-aside" aria-label="업무분야 메뉴와 상담">
      <nav class="area-nav" aria-label="업무분야"><p class="area-nav__title">업무분야</p>{area_nav}</nav>
      <div class="help-card">
        <h3>이 분야 상담</h3>
        <p>상황을 들어 보고 가능한 길을 정리해 드립니다.</p>
        <a class="btn btn--primary" href="contact.html?area={key}#form">{cta}하기</a>
        <a class="btn btn--kakao" href="#" {kakao}>{chat}카톡 상담</a>
        <a class="btn btn--ghost" href="{tel}">{phone_ic}{phone}</a>
      </div>
      <button class="aside-quiz" type="button" data-quiz-open>{compass}<span><b>내 상황에 맞는 분야가 맞을까?</b>1분 비자 진단 해 보기</span></button>
    </aside>
  </div>
</section>
""".format(urgent=urgent, inline=inline_call_b(h["name"]) if t["key"] == "b" else "",
           who_head=mini_head("Who it's for", "이런 분께 해당합니다", "who-title"), who=who,
           types_head=mini_head("Services", "세부 유형", "types-title"), types=types,
           process_head=mini_head("Process", "진행 절차", "process-title"), flow=flow, clock=ic("clock"),
           docs_head=mini_head("Documents", "대표 준비 서류", "docs-title"), docs=docs, doc=ic("doc"),
           faq_head=mini_head("FAQ", "자주 묻는 질문", "faq-title"), faq=faq, cases=cases_html,
           related_head=mini_head("Latest", "관련 소식·칼럼", "related-title"),
           rows="".join(post_row(p) for p in rel), key=key, arrow=ic("arrow"),
           links_head=mini_head("Official", "공식 정보 확인", "links-title"), links=links, cal=ic("calendar"),
           reviewed=REVIEWED, area_nav=area_nav, cta=t["cta"], kakao=KAKAO, chat=ic("chat"), tel=TEL,
           phone_ic=ic("phone"), phone=PHONE, compass=ic("compass"))

    return (head(t, h["name"], h["lead"], "has-subnav") + skip() + ticker() + header(t, None, "practice") + mnav(None, "practice")
            + '<main id="main">\n' + hero + sub + main + "</main>\n"
            + footer(t, "디자인 시안입니다. 업무분야 원고는 초안이며 변호사님 검수 후 게시합니다.") + floating(t, "contact.html?area=%s#form" % key)
            + end(t, h["name"]))


# ---------------------------------------------------------------------------
# 게시판 (이민법 소식 / 전문가 칼럼)
# ---------------------------------------------------------------------------
def board_tools(types, items, label):
    counts = {ty: len([p for p in items if p["type"] == ty]) for ty in types}
    btns = '<button type="button" class="filter" data-filter="all" aria-pressed="true">전체 <small>%d</small></button>' % len(items)
    btns += "".join('<button type="button" class="filter" data-filter="%s" aria-pressed="false">%s <small>%d</small></button>'
                    % (ty, TYPE_LABEL[ty], counts[ty]) for ty in types)
    opts = '<option value="all">전체 업무분야</option>' + "".join('<option value="%s">%s</option>' % (k, HUBS[k]["name"]) for k in HUB_ORDER)
    return """<div class="board-tools">
  <div class="filters" role="group" aria-label="{label} 분류">{btns}</div>
  <div class="board-search">
    <label class="sr-only" for="f-area-filter">업무분야</label>
    <select id="f-area-filter" data-filter-area>{opts}</select>
    <label class="sr-only" for="f-q">글 검색</label>
    <input id="f-q" type="search" placeholder="제목·내용 검색 (예: I-751)" data-filter-q>
  </div>
</div>
<p class="board-count"><span aria-live="polite" data-board-count>총 <b>{n}</b>개 글</span><span>최신순</span></p>""".format(
        label=label, btns=btns, opts=opts, n=len(items))


def page_news(t):
    items = posts(board="news")
    this_month = len([p for p in items if p["date"].startswith("2026.11")])
    side = ph_card("이민법 소식 한눈에", [
        ("calendar", "이번 달 새 글 <b>%d</b>편 · 마지막 업데이트 %s" % (this_month, items[0]["date"])),
        ("doc", "매달 국무부 발표 직후 ‘영주권 문호’ 정리"),
        ("check", "모든 글에 작성일과 최종 업데이트일 표시"),
    ])
    hero = page_hero([("news.html", "이민법 소식")], "Immigration News", "이민법 소식",
                     "정책·판결·이민국 공지를 발표 직후 정리합니다. 바뀐 규정이 누구에게 어떤 영향을 주는지, 지금 무엇을 해야 하는지까지 짚습니다.",
                     "", side)
    vb = posts(board="news", typ="bulletin")[0]
    vb_href, vb_attrs = post_link(vb)
    rows = "".join(board_row(p, len(items) - i) for i, p in enumerate(items))
    board = """<section class="section board-sec" aria-label="이민법 소식 목록">
  <div class="container" data-board data-per="10" data-live-board="news">
    <div class="board-pin" data-live-pin>
      <p class="board-pin__month">11<span>월</span></p>
      <div>
        <p class="eyebrow">고정 · 이달의 영주권 문호</p>
        <h2>{vb_title}</h2>
        <p data-live-vb-desc>{vb_sum}</p>
      </div>
      <div class="btns">
        <a class="btn btn--primary" href="{vb_href}"{vb_attrs}>이번 달 문호 보기<span class="sr-only"> (새 창)</span> {arrow}</a>
        <button class="btn btn--ghost" type="button" data-set-filter="bulletin">지난 문호 모아 보기</button>
      </div>
    </div>
    {tools}
    <ol class="brows">{rows}</ol>
    <p class="board-empty" data-board-empty hidden>조건에 맞는 글이 없습니다. 검색어나 분류를 바꿔 보세요.</p>
    <nav class="pager" aria-label="페이지" data-pager></nav>
    {memo}
  </div>
</section>
""".format(vb_title=E(vb["title"]), vb_sum=E(vb["sum"]), vb_href=vb_href, vb_attrs=vb_attrs, arrow=ic("arrow-ur"),
           tools=board_tools(NEWS_TYPES, items, "이민법 소식"), rows=rows,
           memo=memo("목록은 네이버 블로그(2026년 3~11월)와 카페에 올리신 실제 글입니다. 제목을 누르면 블로그 원문이 새 창으로 열립니다. 실제 홈페이지에서는 <a href=\"post.html\">게시글 화면</a>처럼 이 사이트 안에서 열립니다."))
    follow = """<section class="section sec-alt follow-sec" aria-labelledby="follow-title">
  <div class="container follow">
    <div>
      <p class="eyebrow">Stay updated</p>
      <h2 class="sec-title" id="follow-title">새 소식을 가장 먼저 받아 보세요</h2>
      <p>새 글이 올라오면 오픈 카카오톡과 네이버 카페에 제목과 링크를 바로 올립니다.</p>
    </div>
    <div class="btns">
      <a class="btn btn--kakao btn--lg" href="#" data-toast="오픈채팅 링크는 확인 후 연결합니다.">{chat}오픈채팅 참여</a>
      <a class="btn btn--dark btn--lg" href="https://cafe.naver.com/hkimlaw" target="_blank" rel="noopener">{naver}네이버 카페<span class="sr-only"> (새 창)</span></a>
    </div>
  </div>
</section>
""".format(chat=ic("chat"), naver=ic("naver"))
    return (head(t, "이민법 소식", "영주권 문호, 정책·규정, 법원 판결, 이민국 공지. 김형걸 변호사가 직접 정리하는 이민법 소식.")
            + skip() + ticker() + header(t, "news") + mnav("news") + '<main id="main">\n' + hero + board + follow
            + cta_strip(t, "이 변화가 내 케이스에 어떤 영향이 있을까요?", "바뀐 규정이 내 상황에 어떤 의미인지 상담에서 확인하세요. 한국에 계셔도 상담할 수 있습니다.")
            + "</main>\n" + footer(t, "디자인 시안입니다. 목록의 요약은 원문 첫 문단을 바탕으로 줄였습니다.") + floating(t) + end(t, "이민법 소식"))


def page_column(t):
    items = posts(board="column")
    counts = [(ty, len([p for p in items if p["type"] == ty])) for ty in COLUMN_TYPES]
    side = ph_card("칼럼 분류", [(COLUMN_ART[ty][1], "%s <b>%d</b>편" % (TYPE_LABEL[ty], n)) for ty, n in counts])
    hero = page_hero([("column.html", "전문가 칼럼")], "Expert Column", "전문가 칼럼",
                     "실무 가이드, Q&amp;A 해설, 승인 사례, 변호사의 시선. 6개월 뒤에도 도움이 되는 글을 모읍니다.", "", side)
    feat = [p for p in items if p["src"] == "post"][0]
    art, icon, kicker = COLUMN_ART[feat["type"]]
    if feat.get("cover"):
        art, icon = art + " has-cover", cover_img(feat["cover"], lazy=False)
    else:
        icon = ic(icon)
    feature = """<article class="col-feature" data-live-feature>
      <a class="col-feature__art {art}" href="post.html?id={pid}" tabindex="-1" aria-hidden="true">{icon}<span class="col-card__kicker">{kicker}</span></a>
      <div>
        <p class="eyebrow">추천 칼럼</p>
        <div class="post-tags"><span class="chip">{label}</span><span class="chip chip--line">이민비자·영주권</span></div>
        <h2><a href="post.html?id={pid}">{title}</a></h2>
        <p data-live-feature-sum>{sum}</p>
        <p class="col-feature__meta"><img src="../assets/attorney-face.jpg" alt="" width="36" height="36" loading="lazy"><span>김형걸 변호사 · {date} · 읽는 시간 4분</span></p>
        <a class="btn btn--dark" href="post.html?id={pid}">글 읽기 {arrow}</a>
      </div>
    </article>""".format(pid=SITE_POST_ID, art=art, icon=icon, kicker=kicker, label=TYPE_LABEL[feat["type"]], title=E(feat["title"]),
                         sum=E(feat["sum"]), date=feat["date"], arrow=ic("arrow"))
    cards = "".join(col_card(t, p, data=True) for p in items)
    board = """<section class="section board-sec" aria-label="전문가 칼럼 목록">
  <div class="container" data-board data-per="9" data-live-board="column">
    {feature}
    {tools}
    <div class="col-board">{cards}</div>
    <p class="board-empty" data-board-empty hidden>조건에 맞는 글이 없습니다. 검색어나 분류를 바꿔 보세요.</p>
    <nav class="pager" aria-label="페이지" data-pager></nav>
    {disc}
    {memo}
  </div>
</section>
""".format(feature=feature, tools=board_tools(COLUMN_TYPES, items, "전문가 칼럼"), cards=cards, disc=CASE_DISCLAIMER,
           memo=memo("블로그에서 ‘미국 이민 소식’에 있던 승인 사례도 여기 ‘승인 사례’로 모았습니다. 분류 규칙은 하나입니다. 6개월 뒤에도 유효한 글이면 칼럼, 아니면 소식."))
    return (head(t, "전문가 칼럼", "실무 가이드, Q&A 해설, 승인 사례, 변호사의 시선. 김형걸 변호사의 이민법 칼럼.")
            + skip() + ticker() + header(t, "column") + mnav("column") + '<main id="main">\n' + hero + board
            + cta_strip(t) + "</main>\n" + footer(t, "디자인 시안입니다. 목록은 블로그·카페의 실제 글이며 요약은 시안용으로 줄였습니다.")
            + floating(t) + end(t, "전문가 칼럼"))


# ---------------------------------------------------------------------------
# 상담 안내
# ---------------------------------------------------------------------------
# 상담 신청서 공통 동의·전송 조각 (2026-11-28). 보내기는 mockup.js sendInquiry → Supabase submit_inquiry.
# 필수 동의(수집·이용)와 선택 동의(문자·카카오톡 안내)를 나눈다(TCPA: 문자 수신은 따로 고르게).
# 국외 이전 동의는 한국에서 신청할 때만 보이고 필수가 된다(한국 개인정보 보호법 제28조의8). 서버도 같은 규칙으로 확인한다.
# website 칸은 사람에게 보이지 않는 스팸 함정이다. 채워져 오면 서버가 저장하지 않는다.
def form_consent(lang="ko", privacy="privacy.html", short=False):
    if lang == "en":
        req = ('<label class="check full"><input type="checkbox" name="agree1" required><span>(Required) I agree to the collection and use of my name, '
               'contact details and message under the <a href="%s">Privacy Policy</a> so the office can contact me about a consultation and check for '
               'conflicts of interest. You may decline, but then please request a consultation by phone instead.</span></label>' % privacy)
        if short:
            req = req.replace("You may decline", "I also understand that contacting the firm does not create an attorney-client relationship. You may decline")
        oversea = ('<label class="check full" data-show-if="korea" hidden><input type="checkbox" name="agree_overseas" data-req-if-shown><span>(Required when applying from Korea) '
                   'I agree that my information will be transferred to and stored on servers in the United States (Supabase Inc., Vercel Inc.) and used by the '
                   'Los Angeles office to contact me. Items: everything in this form. When: on submission. Retention: as stated in the Privacy Policy. '
                   'If you decline, please contact us by phone or email instead.</span></label>')
        sms = '<label class="check full"><input type="checkbox" name="agree_sms"><span>(Optional) Send me scheduling updates by text message or KakaoTalk.</span></label>'
        status = '<p class="form-status full" data-form-status role="status" aria-live="polite" hidden></p>'
        hp = '<div class="hp" aria-hidden="true"><label>Website<input name="website" tabindex="-1" autocomplete="off"></label></div>'
    else:
        # 휴대폰에서 읽기 편하도록 체크 줄은 한 문장으로 줄이고, 목적·항목·보유 기간·거부 권리는 consent_more()로 접어 둔다(2026-11-28).
        req = '<label class="check full"><input type="checkbox" name="agree1" required><span>(필수) 상담 연락을 위한 개인정보 수집·이용에 동의합니다.</span></label>'
        if short:
            req = req.replace("동의합니다.", "동의하고, 문의만으로 변호사-의뢰인 관계가 생기지 않는다는 점을 확인합니다.")
        oversea = ('<label class="check full" data-show-if="korea" hidden><input type="checkbox" name="agree_overseas" data-req-if-shown><span>(필수, 한국에서 신청하시는 경우) '
                   '개인정보 국외 이전에 동의합니다. 이전받는 곳: 미국에 있는 서버(Supabase Inc., Vercel Inc.)와 로스앤젤레스 사무소 · 항목: 이 신청서에 적은 내용 전부 · '
                   '시기: 신청서를 보낼 때 · 보유 기간: 개인정보처리방침에 따름. 동의하지 않으시면 온라인 신청 대신 전화·이메일로 문의해 주세요.</span></label>')
        sms = '<label class="check full"><input type="checkbox" name="agree_sms"><span>(선택) 상담 일정 안내를 문자나 카카오톡으로 받겠습니다.</span></label>'
        status = '<p class="form-status full" data-form-status role="status" aria-live="polite" hidden></p>'
        hp = '<div class="hp" aria-hidden="true"><label>웹사이트<input name="website" tabindex="-1" autocomplete="off"></label></div>'
    return req + "\n    " + oversea + "\n    " + sms + "\n    " + hp + "\n    " + status


def consent_more(privacy="privacy.html", full=False):
    """한국어 신청서 동의의 자세한 내용(접어 둠). 체크 줄에서 뺀 문장을 빠짐없이 여기에 둔다."""
    items = [
        "수집·이용 목적: 상담 연락과 이해충돌 확인",
        "수집 항목: 이름·연락처·상담 내용 등 이 신청서에 적은 내용",
        "보유 기간: 상담 신청 내용은 12개월 뒤 삭제합니다. 이해충돌 확인에 필요한 최소 정보(이름·연락처·상담 분야·문의 날짜)는 "
        "변호사 윤리 규정에 따라 더 오래 보관할 수 있습니다. " + tbd(),
        "동의하지 않으실 수 있으며, 그 경우 전화로 상담을 신청해 주세요.",
    ]
    if full:
        items.append("상담 일정이 잡히기 전에는 기밀 정보나 상대방(배우자·고용주 등)의 이름을 적지 마세요.")
    items.append('전체 내용: <a href="%s">개인정보처리방침</a>' % privacy)
    return ('<details class="consent-more full"><summary>동의 내용 자세히 보기</summary><ul>%s</ul></details>'
            % "".join("<li>%s</li>" % i for i in items))


def consult_form(t):
    areas = "".join('<option value="%s">%s</option>' % (k, HUBS[k]["name"]) for k in HUB_ORDER)
    return """<form data-mock-form data-prefill novalidate>
  <div class="form-grid">
    <div class="field"><label for="c-name">이름 <span class="req">*</span></label><input id="c-name" name="name" autocomplete="name" required></div>
    <div class="field"><label for="c-phone">전화번호 <span class="req">*</span></label>
      <div class="phone-row"><label class="sr-only" for="c-cc">국가 번호</label><select id="c-cc" name="cc"><option value="+1">미국 +1</option><option value="+82">한국 +82</option></select><input id="c-phone" name="phone" type="tel" autocomplete="tel-national" placeholder="(213) 000-0000" required></div></div>
    <div class="field"><label for="c-email">이메일 <span class="req">*</span></label><input id="c-email" name="email" type="email" autocomplete="email" required><span class="hint">이메일로 답변을 받으실 때 씁니다.</span></div>
    <fieldset class="field"><legend>선호 연락 방법 <span class="req">*</span></legend>
      <div class="seg"><label><input type="radio" name="contact" value="phone" required><span>전화</span></label><label><input type="radio" name="contact" value="kakao" required><span>카카오톡</span></label><label><input type="radio" name="contact" value="email" required><span>이메일</span></label></div></fieldset>
    <div class="field full" data-show-if="contact=kakao" hidden><label for="c-kakao">카카오톡 ID <span class="req">*</span></label><input id="c-kakao" name="kakao" autocomplete="off" placeholder="카카오톡으로 연락드릴 ID" data-req-if-shown></div>
    <div class="field"><label for="c-country">현재 계신 곳 <span class="req">*</span></label><select id="c-country" name="country" required><option value="">선택해 주세요</option><option>미국</option><option>한국</option><option>기타</option></select></div>
    <div class="field"><label for="c-area">상담 분야 <span class="req">*</span></label><select id="c-area" name="area" required><option value="">선택해 주세요</option>{areas}<option value="etc">기타·잘 모르겠어요</option></select></div>
    <fieldset class="field"><legend>희망 상담 방식</legend>
      <div class="seg"><label><input type="radio" name="mode" value="visit"><span>방문</span></label><label><input type="radio" name="mode" value="phone"><span>전화</span></label><label><input type="radio" name="mode" value="video"><span>화상</span></label></div></fieldset>
    <div class="field"><label for="c-when">희망 일시</label><input id="c-when" name="when" placeholder="예: 다음 주 화요일 오후 / 한국 시간 오전"></div>
    <div class="field full"><label for="c-msg">상담 내용 <span class="req">*</span></label><textarea id="c-msg" name="message" maxlength="1000" placeholder="현재 상황을 간단히 적어 주세요." required data-maxcount></textarea>
      <span class="hint hint--row"><span>여권번호·A-Number·SSN 같은 민감한 정보는 적지 마세요.</span><span class="counter" data-counter-for="c-msg">0 / 1,000</span></span></div>
    <div class="field full"><label for="c-from">알게 된 경로</label><select id="c-from" name="from"><option value="">선택해 주세요</option><option>네이버 카페</option><option>네이버 블로그</option><option>구글 검색</option><option>지인 소개</option><option>SNS·유튜브</option><option>업소록</option><option>기타</option></select></div>
    {consent}
    <label class="check full"><input type="checkbox" name="agree2" required><span>(필수) 문의만으로 변호사-의뢰인 관계가 생기지 않으며, 상담 전에는 기밀 정보를 적지 않겠습니다.</span></label>
    {more}
    <button class="btn btn--primary btn--lg btn--block full" type="submit">상담 신청 보내기 {arrow}</button>
    <p class="form-note full">보내 주신 내용은 변호사 사무실만 봅니다. 급한 일은 전화가 가장 빠릅니다.</p>
  </div>
</form>""".format(areas=areas, arrow=ic("arrow"), consent=form_consent(), more=consent_more(full=True))


def contact_list():
    return """<ul class="contact-list">
  <li><a href="{tel}"><span class="ic-wrap">{phone_ic}</span><span><small>전화</small><strong>{phone}</strong></span></a></li>
  <li><a href="#" {kakao}><span class="ic-wrap">{chat}</span><span><small>카카오톡</small><strong>ID hkimlaw16</strong></span></a></li>
  <li><a href="mailto:{email}"><span class="ic-wrap">{mail}</span><span><small>이메일</small><strong>{email}</strong></span></a></li>
  <li><div class="row"><span class="ic-wrap">{pin}</span><span><small>사무실</small><strong>{a1}<br>{a2}</strong></span></div></li>
  <li><div class="row"><span class="ic-wrap">{clock}</span><span><small>운영 시간</small><strong>월–금 오전 9시 – 오후 6시<em class="tbd">확인 필요</em></strong></span></div></li>
</ul>""".format(tel=TEL, phone_ic=ic("phone"), phone=PHONE, kakao=KAKAO, chat=ic("chat"), email=EMAIL, mail=ic("mail"),
                pin=ic("pin"), a1=ADDR1, a2=ADDR2, clock=ic("clock"))


def page_contact(t):
    if t["key"] == "b":
        side = call_card_b()
    else:
        side = ph_card("운영 시간", [
            ("clock", "월–금 오전 9시 – 오후 6시 " + tbd()),
            ("calendar", "토·일·공휴일 휴무 " + tbd()),
            ("chat", "문의는 영업일 기준 1일 안에 연락드립니다 " + tbd()),
        ], '<a class="btn btn--primary" href="%s">%s%s</a>' % (TEL, ic("phone"), PHONE))
    actions = ('<a class="btn btn--primary btn--lg" href="#form">%s상담 신청서 쓰기</a>'
               '<a class="btn btn--kakao btn--lg" href="#" %s>%s카톡 상담</a>' % (ic("pen"), KAKAO, ic("chat")))
    hero = page_hero([("contact.html", "상담 안내")], "Consultation", "첫 상담,<br><em>편하게</em> 시작하세요",
                     "방문·전화·화상·카카오톡 중 편한 방법을 고르세요. 한국에 계셔도 상담할 수 있습니다.", actions, side)
    sub = subnav([("methods", "상담 방법"), ("steps", "진행 절차"), ("prepare", "상담료·준비물"), ("form", "상담 신청"),
                  ("visit", "오시는 길"), ("faq", "자주 묻는 질문"), ("links", "이민 필수 링크")])
    methods = [
        ("", "pin", "방문 상담", "윌셔 사무실에서 서류를 함께 보며 이야기합니다. 예약 후 방문해 주세요.",
         '<a class="btn btn--ghost" href="#visit">오시는 길 %s</a>' % ic("arrow")),
        ("", "phone", "전화 상담", "가장 빠른 방법입니다. 급한 일이라면 먼저 전화 주세요.",
         '<a class="btn btn--ghost" href="%s">%s</a>' % (TEL, PHONE)),
        ("", "globe", "화상 상담", "한국 등 해외에 계신 분은 화상으로 상담합니다. 시차를 맞춰 일정을 잡습니다. 사용 도구 " + tbd(),
         '<a class="btn btn--ghost" href="#form">화상 상담 신청</a>'),
        (" method--kakao", "chat", "카카오톡 상담", "간단한 문의와 일정 조율은 카카오톡으로 편하게 하세요. ID hkimlaw16",
         '<a class="btn btn--kakao" href="#" %s>카톡 열기</a>' % KAKAO),
    ]
    m_html = "".join('<article class="method%s"><span class="method__icon">%s</span><h3>%s</h3><p>%s</p>%s</article>'
                     % (c, ic(i), n, d, b) for c, i, n, d, b in methods)
    steps = [("01", "상담 신청", "전화·카카오톡·온라인 폼 중 편한 방법으로 신청하세요."),
             ("02", "연락·일정 확정", "내용을 확인한 뒤 연락드려 상담 방식과 일정을 정합니다."),
             ("03", "변호사 직접 상담", "김형걸 변호사가 상황을 듣고 가능한 길과 위험을 정직하게 설명합니다."),
             ("04", "수임·진행", "진행을 결정하시면 계약 후 서류 준비부터 결과까지 함께합니다.")]
    s_html = "".join('<li class="step"><span class="step__dot">%s</span><h3>%s</h3><p>%s</p></li>' % s for s in steps)
    fee = [("첫 상담료", tbd()), ("수임 시 상담료 차감", tbd()), ("결제 방법", tbd()), ("상담 시간", "30분 기준 " + tbd())]
    fee_html = "".join("<div><dt>%s</dt><dd>%s</dd></div>" % f for f in fee)
    prep_docs = ["여권과 현재 비자·I-94 기록", "영주권 카드(영주권자)", "이민국에서 받은 통지서(I-797, RFE, 거절 통지 등)",
                 "이민법원 서류(해당 시)", "궁금한 점을 적은 메모"]
    faq = [
        ("상담료가 있나요?", "상담 방식과 사안에 따라 다릅니다. 상담료와 수임 시 차감 여부는 상담 신청 후 안내해 드립니다."),
        ("한국에 있어도 상담할 수 있나요?", "네. 전화·화상·카카오톡으로 상담할 수 있습니다. 시차를 고려해 일정을 잡아 드립니다."),
        ("한국어로 상담하나요?", "네. 김형걸 변호사가 한국어와 영어로 직접 상담합니다."),
        ("상담 전에 무엇을 준비하면 좋을까요?", "여권, 현재 신분 서류, 이민국에서 받은 통지서가 있다면 준비해 주세요. 정확한 목록은 상담 예약 때 안내해 드립니다."),
        ("신청하면 언제 연락이 오나요?", "영업일 기준 1일 안에 연락드리는 것을 목표로 합니다. 급한 일은 전화가 가장 빠릅니다."),
        ("문의만 해도 변호사-의뢰인 관계가 생기나요?", "아닙니다. 웹사이트 문의나 상담 신청만으로는 변호사-의뢰인 관계가 성립하지 않습니다. 수임 계약을 맺은 뒤 관계가 시작됩니다."),
    ]
    faq_html = "".join("<details%s><summary>%s</summary><p>%s</p></details>" % ("", q, a)
                       for i, (q, a) in enumerate(faq))
    links = [("USCIS 케이스 조회", "접수번호로 진행 상황 확인", "https://egov.uscis.gov/casestatus/landing.do"),
             ("USCIS 처리 기간", "서식·센터별 처리 기간", "https://egov.uscis.gov/processing-times/"),
             ("국무부 Visa Bulletin", "매달 영주권 문호 발표", VB_URL),
             ("주한미국대사관", "비자 인터뷰·영사 업무", "https://kr.usembassy.gov/ko/"),
             ("주LA 대한민국 총영사관", "국적·여권·영사 업무", LA_CONSULATE),
             ("이민법원 케이스 조회", "A-Number로 재판 일정 확인", "https://acis.eoir.justice.gov/en/")]
    l_html = "".join('<a href="%s" target="_blank" rel="noopener"><span>%s<small>%s</small></span><span class="sr-only"> (새 창)</span>%s</a>'
                     % (u, n, d, ic("arrow-ur")) for n, d, u in links)

    main = """<section class="section" id="methods" aria-labelledby="methods-title">
  <div class="container">
    {methods_head}
    <div class="methods">{methods}</div>
  </div>
</section>
<section class="section sec-alt" id="steps" aria-labelledby="steps-title">
  <div class="container">
    {steps_head}
    <div class="process" data-process>
      <svg class="process__svg" aria-hidden="true"><path class="process__track"/><path class="process__line"/></svg>
      <ol class="steps-grid">{steps}</ol>
    </div>
  </div>
</section>
<section class="section" id="prepare" aria-labelledby="prep-title">
  <div class="container">
    {prep_head}
    <div class="prep">
      <div class="prep__card"><h3>상담료</h3><dl class="fee">{fee}</dl><p class="note-line">{shield}상담료 정책은 변호사님 확인 후 그대로 적습니다. 투명하게 공개할수록 상담 문의가 늘어나는 편입니다.</p></div>
      <div class="prep__card"><h3>준비하면 좋은 것</h3><ul class="docs docs--one">{docs}</ul></div>
    </div>
  </div>
</section>
<section class="section sec-alt" id="form" aria-labelledby="form-title">
  <div class="container">
    {form_head}
    <div class="cform">
      <div class="form-card">
        <h3>상담 신청서</h3>
        <p class="form-card__sub">필수 항목(*)만 적어 주셔도 됩니다.</p>
        <p class="notice">{shield}<span>여권번호·A-Number·SSN 같은 민감한 정보는 적지 마세요. 문의만으로 변호사-의뢰인 관계가 성립하지는 않습니다.</span></p>
        {form}
      </div>
      <aside class="cform__aside" aria-label="바로 연락하기">
        <h3>바로 연락하기</h3>
        {contacts}
        <p class="cform__note">{clock}<span>보내 주신 신청서는 변호사 사무실에서 확인한 뒤 남기신 연락처로 연락드립니다.</span></p>
      </aside>
    </div>
  </div>
</section>
<section class="section" id="visit" aria-labelledby="visit-title">
  <div class="container">
    {visit_head}
    <div class="visit">
      <div class="visit__map">
        <div class="map-fallback">
          <a href="https://maps.google.com/?q={q}" target="_blank" rel="noopener">Google 지도에서 열기<span class="sr-only"> (새 창)</span></a>
        </div>
        <iframe title="사무실 위치 지도" src="https://www.google.com/maps?q={q}&amp;output=embed" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
      </div>
      <div>
        <dl class="info-list">
          <div><dt>주소</dt><dd>{a1}<br>{a2}</dd></div>
          <div><dt>운영 시간</dt><dd>월–금 오전 9시 – 오후 6시 {tbd}</dd></div>
          <div><dt>주차</dt><dd>건물 주차장 이용 {tbd}</dd></div>
          <div><dt>대중교통</dt><dd>메트로 D라인 Wilshire/Normandie 역 인근 {tbd}</dd></div>
          <div><dt>전화</dt><dd><a href="{tel}">{phone}</a></dd></div>
        </dl>
        <div class="btns">
          <a class="btn btn--dark" href="https://www.google.com/maps/dir/?api=1&amp;destination={q}" target="_blank" rel="noopener">{pin}길찾기<span class="sr-only"> (새 창)</span></a>
          <a class="btn btn--ghost" href="{tel}">{phone_ic}전화하기</a>
        </div>
      </div>
    </div>
  </div>
</section>
<section class="section sec-alt" id="faq" aria-labelledby="faq-title">
  <div class="container">
    {faq_head}
    <div class="faq faq-narrow">{faq}</div>
  </div>
</section>
<section class="section" id="links" aria-labelledby="links-title">
  <div class="container">
    {links_head}
    <div class="link-grid">{links}</div>
  </div>
</section>
""".format(methods_head=sec_head("How to reach us", "상담 방법", "methods-title", "어떤 방법이든 김형걸 변호사가 직접 상담합니다."),
           methods=m_html, steps_head=sec_head("How it works", "상담은 이렇게 진행됩니다", "steps-title"), steps=s_html,
           prep_head=sec_head("Before you come", "상담료와 준비물", "prep-title"), fee=fee_html, shield=ic("shield"),
           docs="".join("<li>%s</li>" % d for d in prep_docs),
           form_head=sec_head("Request", "상담 신청", "form-title", "남겨 주시면 확인 후 연락드립니다. 급한 일은 전화나 카카오톡이 가장 빠릅니다."),
           form=consult_form(t), contacts=contact_list(), clock=ic("clock"),
           visit_head=sec_head("Office", "오시는 길", "visit-title"), q=MAP_Q, pin=ic("pin"), a1=ADDR1, a2=ADDR2,
           tbd=tbd(), tel=TEL, phone=PHONE, phone_ic=ic("phone"),
           faq_head=sec_head("FAQ", "상담 전에 자주 묻는 질문", "faq-title"), faq=faq_html,
           links_head=sec_head("Useful links", "이민 필수 링크", "links-title", "자주 찾는 공식 사이트를 모았습니다."), links=l_html)

    return (head(t, "상담 안내", "방문·전화·화상·카카오톡 상담. 상담 절차, 상담료, 오시는 길, 상담 신청서.", "has-subnav")
            + skip() + ticker() + header(t, "contact") + mnav("contact") + '<main id="main">\n' + hero + sub + main + "</main>\n"
            + footer(t, "디자인 시안입니다. 운영 시간·상담료·주차 정보는 확인 후 반영합니다.") + floating(t, "#form") + end(t, "상담 안내"))


# ---------------------------------------------------------------------------
# 게시글 상세 (전문가 칼럼 › 실무 가이드)
# ---------------------------------------------------------------------------
def page_post(t):
    cols = posts(board="column")
    rel_titles = ["이민비자·영주권 인터뷰, 공적부조 관련 준비사항", "영구영주권(정식영주권) 승인 없이 시민권 신청?", "영주권 신체검사는 이민국 지정 병원에서"]
    related = "".join(col_card(t, p) for p in cols if p["title"] in rel_titles)
    idx = [i for i, p in enumerate(cols) if p["src"] == "post"][0]
    newer, older = cols[idx - 1], cols[idx + 1]
    n_href, n_attrs = post_link(newer)
    o_href, o_attrs = post_link(older)
    body = """<script>if (/[?&]id=\\d/.test(location.search)) document.documentElement.classList.add('post-loading');</script>
<div class="progress" data-progress aria-hidden="true"></div>
{ticker}{header}{mnav}
<main id="main">
  <article data-article data-live-post>
    <header class="post-hero">
      <div class="container">
        <nav class="crumbs" aria-label="현재 위치" data-post-crumbs>
          <a href="index.html">홈</a><span class="sep" aria-hidden="true">›</span>
          <a href="column.html">전문가 칼럼</a><span class="sep" aria-hidden="true">›</span>
          <a href="column.html?cat=guide">실무 가이드</a>
        </nav>
        <div class="post-tags" data-post-tags>
          <span class="chip">실무 가이드</span>
          <a class="chip chip--line" href="practice-green-card.html">이민비자·영주권</a>
          <span class="chip chip--line">I-90</span>
          <span class="chip chip--line">ADIT</span>
        </div>
        <h1 class="post-title">영주권 카드를 분실했다면: 재발급(I-90)과 임시 증명(ADIT)</h1>
        <div class="post-meta" data-post-meta>
          <span class="author"><img src="../assets/attorney-face.jpg" alt="" width="38" height="38">김형걸 변호사</span>
          <span>작성 2026.11.10</span><span class="dot" aria-hidden="true"></span>
          <span>최종 업데이트 2026.11.10</span><span class="dot" aria-hidden="true"></span>
          <span>읽는 시간 4분</span>
        </div>
      </div>
    </header>

    <div class="container post-main">
      <div class="post-layout">
        <div class="prose">
          <p class="post-stale" data-post-stale hidden>{clock}<span></span></p>
          <section class="summary" aria-labelledby="sum-title" data-post-summary>
            <p class="summary__title" id="sum-title">3줄 요약</p>
            <ol>
              <li>미국 안에서 영주권 카드를 잃어버렸다면 Form I-90으로 재발급을 신청합니다.</li>
              <li>새 카드를 기다리는 동안 해외여행이나 취업 확인이 필요하면 임시 영주권 증명(ADIT)을 요청할 수 있습니다. 이제 이민국 방문 없이 우편으로 받을 수도 있습니다.</li>
              <li>해외에서 잃어버렸다면 미국으로 돌아오기 위한 여행 서류(Form I-131A)가 필요할 수 있습니다.</li>
            </ol>
          </section>

          <div class="post-body" data-post-body>
          <p>영주권 카드를 잃어버리면 당황스럽지만, 순서대로 처리하면 어렵지 않습니다. 다만 <strong>어디에서 잃어버렸는지</strong>, <strong>가까운 시일 안에 해외여행 계획이 있는지</strong>에 따라 필요한 절차가 달라집니다.</p>

          <h2 id="s1">1. 미국 안에서 분실했을 때</h2>
          <p>미국 안에서 카드를 잃어버리거나 도난당했다면 Form I-90(영주권 카드 교체 신청)을 제출해 새 카드를 받습니다. 온라인으로도 접수할 수 있습니다.</p>
          <ol class="steps">
            <li><strong>경위 정리</strong><br>언제, 어디서 잃어버렸는지 정리합니다. 도난이라면 경찰 신고 기록을 남겨 두면 신분 도용에 대비하는 데 도움이 됩니다.</li>
            <li><strong>Form I-90 제출</strong><br>신청서를 작성해 제출합니다. 수수료는 자주 바뀌므로 USCIS 공식 페이지에서 확인하세요.</li>
            <li><strong>접수증 보관</strong><br>접수 후 받는 접수증(I-797C)을 잘 보관하고, 생체정보(지문) 예약 통지를 확인합니다.</li>
          </ol>

          <h2 id="s2">2. 새 카드를 기다리는 동안: 임시 증명(ADIT)</h2>
          <p>새 카드가 나오기 전에 해외여행을 하거나 고용주에게 신분을 증명해야 한다면, 영주권자임을 보여 주는 임시 증명(흔히 ‘ADIT 스탬프’라고 부릅니다)을 요청할 수 있습니다. USCIS 고객센터에 요청하면 상황에 따라 우편으로 받거나, 현지 사무소 방문 예약을 잡게 됩니다.</p>
          <div class="callout">{clock}<div><strong>여행 계획이 있다면 먼저 확인하세요</strong>유효한 영주권 증명 없이 출국하면 다시 들어올 때 절차가 복잡해질 수 있습니다.</div></div>

          <h2 id="s3">3. 해외에서 분실했을 때</h2>
          <p>해외에 머무는 동안 카드를 잃어버렸다면, 미국행 항공기에 탑승하기 위한 여행 서류(Form I-131A)를 신청해야 할 수 있습니다. 해외 체류 기간이 길었다면 영주권 유지와 관련한 검토가 함께 필요할 수 있으니 미리 상담을 받는 것이 좋습니다.</p>

          <h2 id="s4">4. 상황별로 한눈에 보기</h2>
          <div class="table-wrap">
            <table>
              <thead><tr><th scope="col">상황</th><th scope="col">필요한 절차</th><th scope="col">참고</th></tr></thead>
              <tbody>
                <tr><td>미국 안에서 분실·도난</td><td>Form I-90으로 재발급 신청</td><td>도난이라면 경찰 신고 기록 보관</td></tr>
                <tr><td>새 카드 전에 여행·취업 증빙 필요</td><td>임시 증명(ADIT) 요청</td><td>USCIS 고객센터에 요청 (우편 또는 방문)</td></tr>
                <tr><td>해외에서 분실</td><td>Form I-131A(탑승용 여행 서류) 검토</td><td>장기 체류였다면 사전 상담 권장</td></tr>
              </tbody>
            </table>
          </div>
          <p>평소에 여권 사본, 영주권 카드 사본, 영주권 승인 통지서처럼 신분을 확인할 수 있는 서류를 따로 보관해 두면 분실했을 때 훨씬 수월합니다.</p>

          <aside class="official" aria-labelledby="off-title">
            <p class="official__title" id="off-title">공식 정보 확인</p>
            <ul>
              <li><a href="https://www.uscis.gov/i-90" target="_blank" rel="noopener">USCIS · Form I-90 (영주권 카드 교체) {ur}</a></li>
              <li><a href="https://www.uscis.gov/i-131a" target="_blank" rel="noopener">USCIS · Form I-131A (해외 분실 시 여행 서류) {ur}</a></li>
              <li><a href="https://www.uscis.gov/contactcenter" target="_blank" rel="noopener">USCIS 고객센터 {ur}</a></li>
              <li><a href="https://egov.uscis.gov/processing-times/" target="_blank" rel="noopener">USCIS 처리 기간 {ur}</a></li>
            </ul>
          </aside>
          </div>

          <p class="disclaim" data-post-case-disclaimer hidden>{shield}개별 사건의 결과는 사실관계와 법적 상황에 따라 다르며, 과거의 결과가 향후 유사한 사건의 결과를 보장하지 않습니다. 사례는 의뢰인 동의를 받아 식별 정보를 지운 뒤 싣습니다.</p>
          <p class="disclaimer">이 글은 일반적인 정보이며 법률 자문이 아닙니다. 개별 사안은 사실관계에 따라 달라질 수 있으니 상담으로 확인하세요. 작성일 기준 정보이며 이후 규정이 바뀌었을 수 있습니다.</p>

          <div class="share" aria-label="공유하기">
            <span class="share__label">공유</span>
            <button class="share__btn share__btn--kakao" type="button" aria-label="카카오톡으로 공유" data-share="kakao">{chat}</button>
            <button class="share__btn" type="button" aria-label="페이스북으로 공유 (새 창)" data-share="facebook">{fb}</button>
            <button class="share__btn" type="button" aria-label="스레드로 공유 (새 창)" data-share="threads">{th}</button>
            <button class="share__btn" type="button" aria-label="링크 복사" data-copy-link>{link}</button>
          </div>

          <section class="post-cta" aria-labelledby="cta-title">
            <div>
              <h2 id="cta-title">내 상황에 맞는 절차가 궁금하다면</h2>
              <p>분실 장소, 여행 계획, 체류 기간에 따라 준비할 서류가 달라집니다.</p>
            </div>
            <div class="btns">
              <a class="btn btn--primary" href="contact.html?area=green#form" data-post-area-link>{cta} {arrow}</a>
              <a class="btn btn--kakao" href="#" {kakao}>{chat}카톡 상담</a>
            </div>
          </section>

          <div class="author-box">
            <img src="../assets/attorney-face.jpg" alt="김형걸 변호사" width="92" height="92" loading="lazy">
            <div>
              <h3>김형걸 변호사 · Vincent Kim</h3>
              <p>로스앤젤레스 윌셔에서 20년 동안 이민법을 다뤄 왔습니다. 2015년부터 네이버 카페를 운영하며 이민자들의 질문에 직접 답하고 있습니다. <a href="about.html">변호사 소개</a></p>
            </div>
          </div>

          <nav class="prevnext" aria-label="이전 글, 다음 글" data-post-prevnext>
            <a href="{o_href}"{o_attrs}><span>이전 글</span><strong>{o_title}</strong></a>
            <a href="{n_href}"{n_attrs}><span>다음 글</span><strong>{n_title}</strong></a>
          </nav>
        </div>

        <aside class="post-aside">
          <nav class="toc" data-toc aria-label="목차">
            <p class="toc__title">목차</p>
            <div data-post-toc-links>
            <a href="#s1">1. 미국 안에서 분실했을 때</a>
            <a href="#s2">2. 새 카드를 기다리는 동안</a>
            <a href="#s3">3. 해외에서 분실했을 때</a>
            <a href="#s4">4. 상황별로 한눈에 보기</a>
            </div>
            <div class="aside-card">
              <h3>바로 상담하기</h3>
              <p>궁금한 점이 있다면 빨리 확인하는 것이 좋습니다.</p>
              <a class="btn {aside_btn} btn--sm" href="contact.html?area=green#form" data-post-area-link>{cta}</a>
              <a class="btn btn--kakao btn--sm" href="#" {kakao}>카톡 상담</a>
            </div>
          </nav>
        </aside>
      </div>
    </div>
  </article>

  <section class="section related-sec" aria-labelledby="rel-title">
    <div class="container">
      <div class="sec-head">
        <div>
          <p class="eyebrow">Related</p>
          <h2 class="sec-head__title" id="rel-title">함께 읽으면 좋은 글</h2>
        </div>
        <a class="link-arrow" href="column.html" data-post-board-link>전문가 칼럼 전체 {arrow}</a>
      </div>
      <div class="related" data-post-related>{related}</div>
    </div>
  </section>
</main>
""".format(ticker=ticker(), header=header(t, None, "column"), mnav=mnav(None, "column"), clock=ic("clock"), ur=ic("arrow-ur"),
           chat=ic("chat"), fb=ic("facebook"), th=ic("threads"), link=ic("link"), cta=t["cta"], arrow=ic("arrow"),
           kakao=KAKAO, aside_btn=t["aside_btn"], shield=ic("shield"), o_href=o_href, o_attrs=o_attrs, o_title=E(older["title"]),
           n_href=n_href, n_attrs=n_attrs, n_title=E(newer["title"]), related=related)
    # 고정 제목·설명은 중립 문구로 둔다. 글마다 같은 주소(post?id=)를 쓰므로, 여기 예시 글 제목을 넣으면
    # JS를 실행하지 않는 카카오톡·SNS 미리보기에 모든 글이 이 예시 글로 보인다. 글별 값은 live.js가 채우고,
    # 실제 사이트에서는 서버가 글마다 제목·설명·og 태그를 넣어 보낸다(SSR).
    return (head(t, "이민법 소식·칼럼", "김형걸 변호사가 쓰는 이민법 소식과 칼럼입니다. 일반 정보이며 법률 자문이 아닙니다.", og_type="article")
            + skip() + body + footer(t, "디자인 시안입니다. 예시 글은 실제 게시 전 변호사 검수를 거칩니다.") + floating(t) + end(t, "게시글 상세"))


# ---------------------------------------------------------------------------
# English
# ---------------------------------------------------------------------------
def page_en(t):
    if t["key"] == "b":
        return page_en_b(t)  # B는 한국어 홈(page_home_b)과 같은 구성의 영문 홈
    en_nav =[("en.html", "Home"), ("#about", "About"), ("#practice", "Practice Areas"), ("#contact", "Contact")]
    items = "".join('<li><a href="%s"%s>%s</a></li>' % (h, ' aria-current="page"' if i == 0 else "", l)
                    for i, (h, l) in enumerate(en_nav))
    m_links = "".join('<a class="mnav__link" href="%s">%s %s</a>' % (h, l, ic("arrow")) for h, l in en_nav)
    book = '<a class="btn btn--sm btn--primary" href="#contact">Book a consultation</a>' if t["book"] else ""
    header_en = """<header class="{cls}" data-header>
  <div class="container">
    {logo}
    <nav class="gnav" aria-label="Main"><ul>{items}</ul></nav>
    <div class="h-actions">
      {lang}
      <a class="btn btn--sm btn--ghost btn--call" href="{tel}">{phone_ic}{phone}</a>
      {book}
      <button class="nav-toggle" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="mnav" data-nav-toggle>{menu}</button>
    </div>
  </div>
</header>
<div class="mnav" id="mnav" role="dialog" aria-modal="true" aria-label="Menu">
  <button class="mnav__close" type="button" aria-label="Close menu" data-nav-close>{close}</button>
  {m_links}
  {lang}
  <div class="mnav__cta"><a class="btn btn--primary btn--lg" href="{tel}">{phone_ic}{phone}</a></div>
</div>
""".format(cls=t["header"], logo=EN_LOGO,
           items=items, lang=LANG_EN, tel=TEL, phone_ic=ic("phone"), phone=PHONE, book=book, menu=ic("menu"),
           close=ic("close"), m_links=m_links)

    photo = """<figure class="ph-photo">
      <div class="ph-photo__img"><img src="../assets/attorney.jpg" alt="Attorney Vincent Kim at his office" width="1230" height="1121">
        <figcaption><strong>Vincent Kim</strong><span>ATTORNEY AT LAW</span></figcaption></div>
    </figure>"""
    hero = """<section class="page-hero page-hero--en" aria-labelledby="ph-title">
  <div class="container page-hero__inner">
    <div>
      <p class="eyebrow">Los Angeles · Immigration Law</p>
      <h1 class="page-hero__title" id="ph-title">Twenty years of guiding immigrants in <em>Los Angeles</em></h1>
      <p class="page-hero__lead">Immigration counsel in Korean and English. Attorney Vincent Kim personally handles every consultation, from the first call to the final decision.</p>
      <div class="page-hero__actions"><a class="btn btn--primary btn--lg" href="#contact">Request a consultation {arrow}</a><a class="btn btn--ghost btn--lg" href="{tel}">{phone_ic}{phone}</a></div>
      <p class="page-hero__meta"><span>{check}Korean &amp; English</span><span>{check}20 years in immigration law</span><span>{check}Wilshire Blvd., Los Angeles</span></p>
    </div>
    {photo}
  </div>
</section>
""".format(arrow=ic("arrow"), tel=TEL, phone_ic=ic("phone"), phone=PHONE, check=ic("check"), photo=photo)

    areas = [
        ("green", "Family-based petitions for spouses, parents and children of U.S. citizens and permanent residents; employment-based green cards (EB-2, EB-3, NIW and registered nurses); EB-5 investment; adjustment of status, consular processing and removal of conditions (I-751).",
         ["Family", "EB-2 / EB-3", "NIW", "Nurses", "EB-5", "I-751"]),
        ("nonimm", "H-1B specialty occupation, L-1 intracompany transfer, E-2 treaty investor (Korea is a treaty country), O-1 extraordinary ability, F-1 students and OPT, and visitor and ESTA issues.",
         ["H-1B", "L-1", "E-2", "O-1", "F-1 / OPT", "B / ESTA"]),
        ("citizen", "Naturalization (N-400) eligibility review, interview and civics test preparation, certificates of citizenship (N-600), and issues such as long trips abroad or past arrests.",
         ["N-400", "Interview prep", "N-600"]),
        ("defense", "Immigration court defense, bond hearings, waivers (I-601, I-601A, I-212), asylum, and responses to denials, RFEs and NOIDs.",
         ["Removal defense", "Bond", "Waivers", "Asylum"]),
    ]
    cards = ""
    for k, text, chips in areas:
        h = HUBS[k]
        cards += """<article class="hub-card hub-card--static">
  <div class="hub-card__top"><span class="hub-card__icon">{icon}</span><span class="hub-card__no">{no}</span></div>
  <h3 lang="en">{name}</h3>
  <p>{text}</p>
  <ul>{chips}</ul>
  <div class="hub-card__foot"><a class="link-arrow" href="#contact">Ask about this {arrow}</a><a class="hub-card__ko" href="{slug}" lang="ko" hreflang="ko">한국어 안내</a></div>
</article>""".format(icon=ic(h["icon"]), no=h["no"], name=h["en"], text=text, chips="".join("<li>%s</li>" % c for c in chips),
                     arrow=ic("arrow"), slug=h["slug"])
    personas = [
        ("For spouses of U.S. citizens", "We guide U.S. citizens through sponsoring a spouse, from the I-130 petition to the interview, explaining each step in English for you and in Korean for your family."),
        ("For employers and HR teams", "We prepare H-1B, L-1, E-2 and employment-based green card filings and keep your team informed about deadlines and policy changes."),
        ("For clients in Korea", "Consultations by phone, video call or KakaoTalk, scheduled around the time difference between Seoul and Los Angeles."),
    ]
    pr = "".join('<article class="principle"><span class="principle__no">0%d</span><h3>%s</h3><p>%s</p></article>' % (i + 1, a, b)
                 for i, (a, b) in enumerate(personas))
    form = """<form data-mock-form novalidate data-msg-bad="Please check the required fields." data-msg-ok="Thank you. We received your request and will contact you soon.">
  <div class="form-grid">
    <div class="field"><label for="e-name">Name <span class="req">*</span></label><input id="e-name" name="name" autocomplete="name" required></div>
    <div class="field"><label for="e-phone">Phone <span class="req">*</span></label><input id="e-phone" name="phone" type="tel" autocomplete="tel" required></div>
    <div class="field"><label for="e-email">Email <span class="req">*</span></label><input id="e-email" name="email" type="email" autocomplete="email" required></div>
    <fieldset class="field"><legend>Preferred contact <span class="req">*</span></legend>
      <div class="seg"><label><input type="radio" name="contact" value="phone" required><span>Phone</span></label><label><input type="radio" name="contact" value="email" required><span>Email</span></label><label><input type="radio" name="contact" value="kakao" required><span>KakaoTalk</span></label></div></fieldset>
    <div class="field"><label for="e-where">Where are you now? <span class="req">*</span></label><select id="e-where" name="country" required><option value="">Select</option><option>United States</option><option>Korea</option><option>Other</option></select></div>
    <div class="field"><label for="e-area">Matter <span class="req">*</span></label><select id="e-area" name="area" required><option value="">Select</option><option value="green">Green card / immigrant visa</option><option value="nonimm">Nonimmigrant visa</option><option value="citizen">Citizenship</option><option value="defense">Removal defense &amp; waivers</option><option value="etc">Not sure</option></select></div>
    <div class="field full"><label for="e-msg">How can we help? <span class="req">*</span></label><textarea id="e-msg" name="message" maxlength="1000" required></textarea><span class="hint">Please do not include passport numbers, A-Numbers, Social Security numbers or other sensitive information.</span></div>
    {consent}
    <label class="check full"><input type="checkbox" name="agree2" required><span>(Required) I understand that contacting the firm does not create an attorney-client relationship, and I will not send confidential information before a consultation is scheduled.</span></label>
    <span class="hint full agree-note">We delete consultation requests after 12 months. Basic details needed for conflict checks (name, contact, practice area, date) may be kept longer as professional rules require. {tbd}</span>
    <button class="btn btn--primary btn--lg btn--block full" type="submit">Send request {arrow}</button>
  </div>
</form>""".format(arrow=ic("arrow"), tbd=tbd("to confirm"), consent=form_consent("en", "en-privacy.html"))
    main = """<section class="section" id="practice" aria-labelledby="pa-title">
  <div class="container">
    <div class="sec-head"><div><p class="eyebrow">Practice areas</p><h2 class="sec-head__title" id="pa-title">How we can help</h2></div><p class="sec-head__desc">Four areas of U.S. immigration law, handled personally by Attorney Vincent Kim.</p></div>
    <div class="hub-cards">{cards}</div>
  </div>
</section>
<section class="section sec-band" aria-labelledby="who-title">
  <div class="container">
    <div class="sec-head"><div><p class="eyebrow">Who we work with</p><h2 class="sec-head__title" id="who-title">Clear answers in your language</h2></div></div>
    <div class="principles">{pr}</div>
  </div>
</section>
<section class="section" id="about" aria-labelledby="about-title">
  <div class="container greet">
    <div>
      <p class="eyebrow">About the attorney</p>
      <h2 class="sec-head__title" id="about-title">Vincent Kim</h2>
      <ul class="en-facts">
        <li>{check}20 years in U.S. immigration law</li>
        <li>{check}1,500+ articles on immigration law (Naver Blog, in Korean)</li>
        <li>{check}KBS America News appearances (2015–2026)</li>
        <li>{check}Consultations in Korean and English</li>
      </ul>
    </div>
    <div class="greet__body">
      <p>Attorney Vincent Kim (김형걸) has practiced U.S. immigration law for twenty years from his office on Wilshire Boulevard in Los Angeles.</p>
      <p>Since 2015 he has answered immigration questions in a Korean-language online community with more than 2,100 members, and he has appeared on KBS America News to explain changes in immigration policy.</p>
      <p>He believes good decisions start with knowing exactly what a new rule means for your own case, so he explains both the options and the risks before you decide.</p>
      <dl class="cred cred--en"><div><dt>Bar admission</dt><dd>To be confirmed</dd></div><div><dt>Education</dt><dd>To be confirmed</dd></div><div><dt>Memberships</dt><dd>To be confirmed</dd></div></dl>
      {memo}
    </div>
  </div>
</section>
<section class="section sec-alt" id="contact" aria-labelledby="contact-title">
  <div class="container">
    <div class="sec-head"><div><p class="eyebrow">Contact</p><h2 class="sec-head__title" id="contact-title">Request a consultation</h2></div><p class="sec-head__desc">Tell us briefly about your situation. We will contact you to schedule an in-person, phone or video consultation.</p></div>
    <div class="cform">
      <div class="form-card">
        <h3 lang="en">Consultation request</h3>
        <p class="form-card__sub">Fields marked * are required.</p>
        {form}
      </div>
      <aside class="cform__aside" aria-label="Contact details">
        <h3>Contact us directly</h3>
        <ul class="contact-list">
          <li><a href="{tel}"><span class="ic-wrap">{phone_ic}</span><span><small>Phone</small><strong>{phone}</strong></span></a></li>
          <li><a href="mailto:{email}"><span class="ic-wrap">{mail}</span><span><small>Email</small><strong>{email}</strong></span></a></li>
          <li><div class="row"><span class="ic-wrap">{pin}</span><span><small>Office</small><strong>{a1}<br>{a2}</strong></span></div></li>
          <li><div class="row"><span class="ic-wrap">{clock}</span><span><small>Hours</small><strong>Mon–Fri, 9 a.m. – 6 p.m.<em class="tbd">TBC</em></strong></span></div></li>
        </ul>
        <a class="btn btn--light btn--block" href="https://www.google.com/maps/dir/?api=1&amp;destination={q}" target="_blank" rel="noopener">{pin}Get directions<span class="sr-only"> (opens in a new window)</span></a>
      </aside>
    </div>
  </div>
</section>
""".format(cards=cards, pr=pr, check=ic("check"),
           memo=memo("영문 원고는 제작사가 초안을 쓰고 변호사님이 검수합니다. 실제 사이트에서는 Home·About·Practice Areas·Contact 네 페이지로 나눕니다."),
           form=form, tel=TEL, phone_ic=ic("phone"), phone=PHONE, email=EMAIL, mail=ic("mail"), pin=ic("pin"),
           a1=ADDR1, a2=ADDR2, clock=ic("clock"), q=MAP_Q)
    footer_en = """<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div class="footer-brand">
        {logo}
        <p>Immigration counsel in Korean and English from Wilshire Boulevard, Los Angeles, for twenty years.</p>
      </div>
      <div>
        <p class="footer-title">CONTACT</p>
        <ul class="footer-contact">
          <li>{phone_ic}<a href="{tel}">{phone}</a></li>
          <li>{mail}<a href="mailto:{email}">{email}</a></li>
          <li>{pin}<span>{a1}<br>{a2}</span></li>
        </ul>
      </div>
      <div>
        <p class="footer-title">USEFUL LINKS</p>
        <ul class="footer-links">
          <li><a href="https://egov.uscis.gov/casestatus/landing.do" target="_blank" rel="noopener">USCIS Case Status</a></li>
          <li><a href="https://egov.uscis.gov/processing-times/" target="_blank" rel="noopener">USCIS Processing Times</a></li>
          <li><a href="{vb}" target="_blank" rel="noopener">Visa Bulletin</a></li>
          <li><a href="https://acis.eoir.justice.gov/en/" target="_blank" rel="noopener">Immigration Court Case Status</a></li>
        </ul>
      </div>
    </div>
    {legal}
  </div>
</footer>
<nav class="quick" aria-label="Quick contact">
  <a href="#contact">{pen}Request</a>
  <a href="{tel}">{phone_ic}Call</a>
  <a href="mailto:{email}">{mail}Email</a>
  <button type="button" data-top>{up}TOP</button>
</nav>
<nav class="mbar" aria-label="Quick contact">
  <a class="is-call" href="mailto:{email}">{mail}Email</a>
  <a class="is-main" href="#contact">{pen}Request</a>
  <a class="is-call" href="{tel}">{phone_ic}Call</a>
</nav>
""".format(logo=EN_LOGO,
           vb=VB_URL, phone_ic=ic("phone"), tel=TEL, phone=PHONE, mail=ic("mail"), email=EMAIL, pin=ic("pin"),
           a1=ADDR1, a2=ADDR2, pen=ic("pen"), up=ic("up"),
           legal=footer_legal("디자인 시안 · 영문 페이지 예시입니다. 문구는 변호사님 검수 후 확정합니다.", en=True))
    return (head(t, "Immigration Attorney in Los Angeles", "Law Offices of Vincent Kim. Immigration counsel in Korean and English in Los Angeles.",
                 lang="en", site="Law Offices of Vincent Kim")
            + skip("Skip to content") + header_en + '<main id="main">\n' + hero + main + "</main>\n" + footer_en + end(t, "English"))


# ---------------------------------------------------------------------------
# 시안 B · Personal Counsel 전용 조각
# 참고: jkparklaw.com(변호사가 주인공인 히어로, 주요 업무 체크리스트, 영상 칼럼, 뉴스 띠,
#       칼럼 아카이브, 가치 3가지, 후기 띠, 단일 상담 띠, 온라인 미디어 푸터)
#       kfreemanlawoffice.com(영문 소제목 + 강조어 + 짧은 막대, 큰 전화번호, 수치 타일,
#       서비스 카드, 사진 위 간단한 문의 폼, 변호사별 직통 연락처, 활성 메뉴 막대)
# 분석: docs/benchmark-jkpark-kfreeman.md
# ---------------------------------------------------------------------------
B_PROMISE = {
    "green": "가족과 함께 사는 길을 처음부터 설계합니다",
    "nonimm": "일하고, 공부하고, 사업하는 신분을 지킵니다",
    "citizen": "영주권 다음 단계까지 끝까지 챙깁니다",
    "defense": "기한이 있는 일, 통지서를 받은 날 바로 대응합니다",
}
B_TRACKS = [
    ("01", "이민·비자", "grant", "미국에 오고, 머물고,<br>시민이 되는 길", ["green", "nonimm", "citizen"]),
    ("02", "추방·구제", "defend", "신분 위기에서<br>가족을 지키는 길", ["defense"]),
]
# 비자·서류 코드 카탈로그 (kfreeman 업무분야의 비자 코드 목록을 업무분야 허브 앵커로 연결)
B_CODES = [
    ("I-130", "가족초청", "green", "t-family"), ("EB-2·3", "취업이민", "green", "t-employment"),
    ("NIW", "국가이익면제", "green", "t-niw"), ("RN", "간호사 취업이민", "green", "t-nurse"),
    ("EB-5", "투자이민", "green", "t-eb5"), ("I-485", "신분조정·인터뷰", "green", "t-aos"),
    ("I-751", "조건부 영주권 해지", "green", "t-i751"), ("I-131", "재입국허가서", "green", "t-reentry"),
    ("H-1B", "전문직 취업비자", "nonimm", "t-h1b"), ("L-1", "주재원비자", "nonimm", "t-l1"),
    ("E-2", "소액투자비자", "nonimm", "t-e2"), ("O-1", "특기자비자", "nonimm", "t-o1"),
    ("F-1·J-1", "학생·교환", "nonimm", "t-student"), ("B·ESTA", "방문·무비자", "nonimm", "t-visitor"),
    ("K-1", "약혼자비자", "nonimm", "t-other"), ("N-400", "귀화 신청", "citizen", "t-n400"),
    ("N-600", "시민권 증서", "citizen", "t-n600"), ("EOIR", "이민법원 추방재판", "defense", "t-court"),
    ("I-601", "입국금지 면제", "defense", "t-waiver"), ("I-589", "망명", "defense", "t-asylum"),
]
B_SIGNATURE = "복잡한 이민법, 끝까지 직접 챙기겠습니다"


def bhead(eyebrow, title, hid, desc="", center=False, right="", light=False):
    """kfreeman식 소제목: 영문 소제목 + 강조어(em) 제목 + 짧은 막대."""
    cls = "bhead" + (" bhead--center" if center else "") + (" bhead--row" if right else "") + (" bhead--light" if light else "")
    d = '<p class="bhead__desc">%s</p>' % desc if desc else ""
    inner = ('<p class="bhead__eyebrow">%s</p><h2 class="bhead__title" id="%s">%s</h2><span class="bar" aria-hidden="true"></span>%s'
             % (eyebrow, hid, title, d))
    if right:
        return '<div class="%s"><div>%s</div>%s</div>' % (cls, inner, right)
    return '<div class="%s">%s</div>' % (cls, inner)


def drop_practice_b():
    groups = ""
    for no, label, kind, _title, keys in B_TRACKS:
        links = "".join('<a href="%s"><b>%s</b><span>%s</span></a>' % (HUBS[k]["slug"], HUBS[k]["name"], B_PROMISE[k])
                        for k in keys)
        if kind == "defend":
            links += ('<a class="drop__call" href="%s">%s<span><b>통지서를 받으셨다면 바로 전화</b>%s</span></a>'
                      % (TEL, ic("phone"), PHONE))
        groups += ('<div class="drop__group drop__group--%s"><p class="drop__label">TRACK %s · %s</p>%s</div>'
                   % (kind, no, label, links))
    return ('<div class="drop drop--mega"><div class="drop__groups">%s</div>'
            '<a class="drop__all" href="practice.html">업무분야 한눈에 보기 %s</a></div>' % (groups, ic("arrow")))


def header_b(t, active, section=None):
    subs = {
        "news": [("news.html?cat=%s" % k, TYPE_LABEL[k]) for k in NEWS_TYPES],
        "column": [("column.html?cat=%s" % k, TYPE_LABEL[k]) for k in COLUMN_TYPES],
    }
    items = ""
    for h, l, k in NAV:
        if k == "practice":
            items += '<li class="has-drop has-drop--mega"><a href="%s"%s>%s</a>%s</li>' % (h, current(k, active, section), l, drop_practice_b())
        elif k in subs:
            drop = '<div class="drop">%s</div>' % "".join('<a href="%s">%s</a>' % x for x in subs[k])
            items += '<li class="has-drop"><a href="%s"%s>%s</a>%s</li>' % (h, current(k, active, section), l, drop)
        else:
            items += '<li><a href="%s"%s>%s</a></li>' % (h, current(k, active, section), l)
    return """<header class="{cls}" data-header>
  <div class="container">
    {logo}
    <nav class="gnav" aria-label="주 메뉴"><ul>{items}</ul></nav>
    <div class="h-actions">
      {lang}
      <a class="h-phone" href="{tel}"><small>전화 상담</small><strong>{phone}</strong></a>
      <a class="btn btn--sm btn--primary" href="contact.html#form">상담 신청</a>
      <button class="nav-toggle" type="button" aria-label="메뉴 열기" aria-expanded="false" aria-controls="mnav" data-nav-toggle>{menu}</button>
    </div>
  </div>
</header>
""".format(cls=t["header"], logo=logo(), items=items, lang=lang_ko(), tel=TEL, phone=PHONE, menu=ic("menu"))


def footer_b(page_note):
    """시안 B 푸터: 소개 / 연락처 / 온라인 미디어 / 이민 필수 링크 네 칸을 짧게.
    jkpark식 태그 구름은 정보가 많아 보여 뺐다. SNS 아이콘은 온라인 미디어 목록과 겹쳐 넣지 않는다."""
    return """<footer class="site-footer site-footer--b">
  <div class="container">
    <div class="footer-grid footer-grid--b">
      <div class="footer-brand">
        {logo}
        <p>로스앤젤레스 윌셔에서 20년 동안 이민법 한 분야만 다뤄 왔습니다. {sig}.</p>
      </div>
      <div>
        <p class="footer-title">연락처</p>
        <ul class="footer-contact footer-contact--b">
          <li>{phone_ic}<a href="{tel}">{phone}</a></li>
          <li>{chat}<a href="#" {kakao}>카카오톡 ID hkimlaw16</a></li>
          <li>{mail}<a href="mailto:{email}">{email}</a></li>
          <li>{pin}<a href="https://maps.google.com/?q={q}" target="_blank" rel="noopener">{a1}<br>{a2}<span class="sr-only"> (Google 지도, 새 창)</span></a></li>
        </ul>
      </div>
      <div>
        <p class="footer-title">온라인 미디어</p>
        <ul class="footer-links">
          <li><a href="https://cafe.naver.com/hkimlaw" target="_blank" rel="noopener">네이버 카페<span class="sr-only"> (새 창)</span></a></li>
          <li><a href="https://blog.naver.com/hkimlaw" target="_blank" rel="noopener">네이버 블로그<span class="sr-only"> (새 창)</span></a></li>
          <li><a href="{kbs}" target="_blank" rel="noopener">KBS America 출연<span class="sr-only"> (새 창)</span></a></li>
        </ul>
      </div>
      <div>
        <p class="footer-title">이민 필수 링크</p>
        <ul class="footer-links">
          <li><a href="https://egov.uscis.gov/casestatus/landing.do" target="_blank" rel="noopener">USCIS 케이스 조회</a></li>
          <li><a href="https://egov.uscis.gov/processing-times/" target="_blank" rel="noopener">USCIS 처리 기간</a></li>
          <li><a href="{vb}" target="_blank" rel="noopener">국무부 Visa Bulletin</a></li>
          <li><a href="https://acis.eoir.justice.gov/en/" target="_blank" rel="noopener">이민법원 케이스 조회</a></li>
        </ul>
      </div>
    </div>
    {legal}
  </div>
</footer>
""".format(logo=logo(), sig=B_SIGNATURE, pin=ic("pin"), a1=ADDR1, a2=ADDR2, phone_ic=ic("phone"), tel=TEL, phone=PHONE,
           chat=ic("chat"), kakao=KAKAO, q=MAP_Q, mail=ic("mail"), email=EMAIL, kbs=KBS_POST, vb=VB_URL, legal=footer_legal(page_note))


def callband_b(title, text, href, btn="김형걸 변호사에게 상담 신청", tel_label="바로 전화"):
    """jkpark식 단일 상담 띠: 한 문장 + 변호사 이름이 들어간 버튼 하나 + 전화번호."""
    return """<section class="callband" aria-labelledby="cta-title">
  <div class="container callband__inner">
    <div>
      <h2 id="cta-title">{title}</h2>
      <p>{text}</p>
    </div>
    <div class="callband__actions">
      <a class="btn btn--light btn--lg" href="{href}">{btn} {arrow}</a>
      <a class="callband__tel" href="{tel}">{phone_ic}<span><small>{tel_label}</small>{phone}</span></a>
    </div>
  </div>
</section>
""".format(title=title, text=text, href=href, btn=btn, tel_label=tel_label, arrow=ic("arrow"), tel=TEL,
           phone_ic=ic("phone"), phone=PHONE)


def inline_call_b(area_name):
    """jkpark식 본문 속 상담 줄: 읽던 흐름 그대로 바로 연락할 수 있게."""
    return ('<p class="inline-call">%s<span><b>%s 상담 문의</b> <a href="%s">%s</a> <i aria-hidden="true">|</i> '
            '<a href="#" %s>카카오톡 hkimlaw16</a> <i aria-hidden="true">|</i> <a href="mailto:%s">%s</a></span></p>'
            % (ic("phone"), area_name, TEL, PHONE, KAKAO, EMAIL, EMAIL))


def call_card_b():
    """kfreeman식 큰 전화번호 카드 (상담 안내 페이지 머리)."""
    return """<aside class="ph-card ph-card--call">
  <p class="ph-card__title">전화 한 통이면 시작됩니다</p>
  <a class="bigtel" href="{tel}">{phone}</a>
  <ul>
    <li>{clock}<span>월–금 오전 9시 – 오후 6시 {tbd}</span></li>
    <li>{chat}<span>카카오톡 ID hkimlaw16</span></li>
    <li>{mail}<span>{email}</span></li>
  </ul>
  <a class="btn btn--primary btn--block" href="{tel}">{phone_ic}지금 전화하기</a>
</aside>""".format(tel=TEL, phone=PHONE, clock=ic("clock"), tbd=tbd(), chat=ic("chat"), mail=ic("mail"), email=EMAIL,
                   phone_ic=ic("phone"))


def tracks_b(detail=False):
    """jkpark의 두 갈래 메뉴(미국 이민 / 추방재판·이민소송)를 화면 구조로 옮긴 것."""
    out = ""
    for no, label, kind, title, keys in B_TRACKS:
        hubs = ""
        for k in keys:
            h = HUBS[k]
            types = ""
            if detail:
                types = '<span class="track__types">%s</span>' % " · ".join(ty[1] for ty in h["types"][:5])
            hubs += ('<li><a href="%s"><span class="track__ic">%s</span><span><b>%s</b><small>%s</small>%s</span>%s</a></li>'
                     % (h["slug"], ic(h["icon"]), h["name"], B_PROMISE[k], types, ic("arrow")))
        chips = "".join('<a href="%s">%s</a>' % (hub_url(k, a), l) for l, k, a in VISA_CHIPS if k in keys)
        urgent = ""
        if kind == "defend":
            urgent = ('<div class="track__urgent">%s<div><strong>%s</strong><p>%s</p></div>'
                      '<a class="btn btn--light" href="%s">%s지금 전화하기</a></div>'
                      % (ic("clock"), HUBS["defense"]["urgent"][0], HUBS["defense"]["urgent"][1], TEL, ic("phone")))
        out += """<article class="track track--{kind}" data-reveal>
        <p class="track__no">TRACK {no} · {label}</p>
        <h3>{title}</h3>
        <ul class="track__hubs">{hubs}</ul>
        <p class="track__label">비자·서류 이름으로 바로 가기</p>
        <div class="track__chips">{chips}</div>
        {urgent}
      </article>""".format(kind=kind, no=no, label=label, title=title, hubs=hubs, chips=chips, urgent=urgent)
    return '<div class="tracks__grid">%s</div>' % out


B_PILLARS = [
    ("chat", "직접 상담하는 변호사", "첫 상담부터 인터뷰 준비까지 김형걸 변호사가 직접 듣고 설명합니다. 결과를 장담하지 않고, 가능한 길과 위험을 근거와 함께 말씀드립니다."),
    ("cap", "공부하는 변호사", "이민법은 자주 바뀝니다. 2015년부터 새 규정과 판결을 정리해 카페와 블로그에 글로 나눠 왔습니다. 공부한 만큼 정확하게 진단합니다."),
    ("users", "소통하는 변호사", "진행 상황을 먼저 알려 드립니다. 규정이 바뀌면 내 케이스에 어떤 영향이 있는지 바로 설명합니다."),
]


# 홈 소개 구역 옆에 붙이는 한 줄짜리 '일하는 방식'. 긴 문장은 변호사 소개 페이지(B_PILLARS)에만 둔다
B_PILLARS_HOME = [
    ("chat", "직접 상담하는 변호사", "첫 상담부터 인터뷰 준비까지 변호사가 직접 듣고 설명합니다."),
    ("cap", "공부하는 변호사", "바뀌는 규정과 판결을 정리해 카페와 블로그에 나눠 왔습니다."),
    ("users", "소통하는 변호사", "진행 상황과 바뀐 규정의 영향을 먼저 알려 드립니다."),
]


def pillars_b(items=B_PILLARS):
    return '<div class="pillars__grid">%s</div>' % "".join(
        '<article class="pillar" data-reveal data-delay="%d"><span class="pillar__ic">%s</span><h3>%s</h3><p>%s</p></article>'
        % (i, ic(a), b, c) for i, (a, b, c) in enumerate(items))


def vthumb(text, series, toast, size=""):
    """jkpark 영상 칼럼 썸네일처럼 변호사 얼굴 + 큰 제목 글자. 실제 영상이 생기면 유튜브 썸네일로 바뀐다."""
    return ('<button class="vthumb%s" type="button" data-toast="%s">'
            '<span class="vthumb__face" aria-hidden="true"><img src="../assets/attorney-face.jpg" alt="" width="320" height="320" loading="lazy"></span>'
            '<span class="vthumb__text" aria-hidden="true">%s</span><span class="vthumb__series" aria-hidden="true">%s</span>'
            '<span class="vthumb__play" aria-hidden="true">%s</span><span class="sr-only">영상 재생</span></button>'
            % (size, toast, text, series, ic("play")))


TILE_TAG_CODE = {"학생·교환": "F-1", "취업·투자비자": "H-1B", "시민권": "N-400", "방문·무비자": "ESTA",
                 "영주권 일반": "I-485", "서류 기한": "USCIS", "가족이민": "I-130", "취업이민": "EB"}
TILE_TYPE_CODE = {"bulletin": "VISA", "policy": "POLICY", "court": "COURT", "notice": "USCIS"}


def tile_code(p):
    m = re.search(r"(I-\d{3}[A-Z]?|H-1B|F-1|OPT|ESTA|N-\d{3}|EB-\d|NIW|E-2|L-1|DACA)", p["title"])
    if m:
        return m.group(1)
    for tg in p["tags"]:
        if tg in TILE_TAG_CODE:
            return TILE_TAG_CODE[tg]
    return TILE_TYPE_CODE.get(p["type"], "NEWS")


def news_tile(p):
    href, attrs = post_link(p)
    return ('<li class="ntl"><a href="%s"%s><span class="ntl__code" aria-hidden="true">%s</span>'
            '<time datetime="%s">%s</time><h3>%s%s</h3><span class="ntl__cat">%s</span></a></li>'
            % (href, attrs, tile_code(p), iso(p["date"]), p["date"], E(nobr(p["title"])), new_win(p), TYPE_LABEL[p["type"]]))


def col_row(p):
    href, attrs = post_link(p)
    return ('<li><a href="%s"%s><span class="colrow__meta"><time datetime="%s">%s</time><span class="chip">%s</span></span>'
            '<h3>%s%s</h3><p>%s</p></a></li>'
            % (href, attrs, iso(p["date"]), p["date"], TYPE_LABEL[p["type"]], E(nobr(p["title"])), new_win(p), E(nobr(p["sum"]))))


def story_slide(p):
    href, attrs = post_link(p)
    # 인용부호 아이콘은 넣지 않는다: 의뢰인 후기(testimonial)처럼 읽히면 B&P §6157.2·Rule 7.1 문제가 된다.
    return ('<li class="sslide"><p class="sslide__chip">%s</p>'
            '<h3><a href="%s"%s>%s%s</a></h3><p class="sslide__sum">%s</p>'
            '<p class="sslide__meta"><time datetime="%s">%s</time> · 김형걸 변호사 블로그</p></li>'
            % (" · ".join(p["tags"][:2]), href, attrs, E(nobr(p["title"])), new_win(p), E(nobr(p["sum"])), iso(p["date"]), p["date"]))


# ---------------------------------------------------------------------------
# 시안 B 홈
# ---------------------------------------------------------------------------
def page_home_b(t):
    news_all = posts(board="news")
    vb = [p for p in news_all if p["type"] == "bulletin"][0]
    vb_href, vb_attrs = post_link(vb)
    news = [p for p in news_all if p["type"] != "bulletin"][:5]
    cols = [p for p in posts(board="column") if p["type"] != "case"][:3]
    cases = posts(typ="case")[:5]

    # 홈 구성 (7개): 히어로 → 소개 → 두 갈래 업무분야 → 소식 띠 → 칼럼 → 승인 사례 → 상담.
    # 같은 내용은 한 번만: 경력 수치는 히어로 아래 띠에만, 변호사 이야기는 소개 구역에만, 비자 진단은 업무분야에만.
    # 영상 칼럼은 유튜브 채널을 연 뒤 다시 넣는다(vthumb, live.js의 vids 모양은 그대로 둠).
    hero = """<section class="bhero" aria-labelledby="hero-title">
  <div class="bhero__media"><img src="../assets/attorney.jpg" alt="사무실 책상에서 업무 중인 김형걸 변호사" width="1230" height="1121" fetchpriority="high"></div>
  <div class="container bhero__inner">
    <div class="bhero__copy">
      <p class="bhero__kicker" data-reveal>로스앤젤레스 윌셔 · 한국어·영어 상담</p>
      <h1 class="bhero__title" id="hero-title" data-reveal data-delay="1">복잡한 이민법,<br>끝까지 <em>직접</em><br>챙기겠습니다</h1>
      <p class="bhero__firm" data-reveal data-delay="2"><strong>김형걸 변호사</strong><span lang="en">Law Offices of Vincent Kim</span></p>
      <p class="bhero__lead" data-reveal data-delay="2">영주권·비자·시민권·추방재판. 첫 상담부터 결과까지 변호사가 직접 듣고, 직접 설명하고, 직접 챙깁니다.</p>
      <div class="bhero__cta" data-reveal data-delay="3" data-hero-cta>
        <a class="btn btn--primary btn--lg" href="#reach">상담 신청하기 {arrow}</a>
        <a class="btn btn--ghost btn--lg bhero__call" href="{tel}">{phone_ic}전화 상담</a>
      </div>
      <a class="bhero__phone" href="{tel}" data-reveal data-delay="4"><span>전화·카카오톡 상담</span><strong>{phone}</strong></a>
    </div>
  </div>
  <div class="bhero__facts bhero__facts--num" aria-label="숫자로 보는 김형걸 변호사">
    <ul class="container">
      <li><strong><span data-count="20">20</span><small>년</small></strong><span>이민법 한길</span></li>
      <li><strong><span data-count="1500" data-suffix="+">1,500+</span></strong><span>직접 쓴 이민법 글 · 블로그</span></li>
      <li><strong><span data-count="2100" data-suffix="+">2,100+</span></strong><span>카페 회원 · 2015년부터</span></li>
      <li><strong>KBS</strong><span>America 뉴스 출연 7회</span></li>
    </ul>
  </div>
</section>
""".format(arrow=ic("arrow"), tel=TEL, phone=PHONE, phone_ic=ic("phone"))

    intro = """<section class="section intro intro--home" id="intro" aria-labelledby="intro-title">
  <div class="container intro__grid">
    <div class="intro__main">
      {head}
      <p class="intro__bio"><b>김형걸 변호사</b>는 로스앤젤레스 윌셔에서 영주권·비자·시민권·추방재판을 다뤄 왔습니다. 이민 서류 한 장에는 한 가족의 몇 년이 걸려 있기에, 가능한 길과 위험을 정직하게 말씀드립니다.</p>
      <a class="btn btn--ghost intro__more" href="about.html">변호사 소개 자세히 {arrow}</a>
    </div>
    <div class="intro__ways" aria-label="일하는 방식">{ways}</div>
  </div>
</section>
""".format(head=bhead("About", "이민법 한 분야만<br><em>한길</em>로 걸어왔습니다", "intro-title"),
           ways=pillars_b(B_PILLARS_HOME), arrow=ic("arrow"))

    tracks = """<section class="section tracks" id="practice" aria-labelledby="tracks-title">
  <div class="container">
    {head}
    <button class="tracks__quiz tracks__quiz--top" type="button" data-quiz-open>{compass}<span><b>어느 쪽인지 잘 모르겠다면</b>질문 세 개로 1분 비자 진단</span>{arrow}</button>
    {grid}
  </div>
</section>
""".format(head=bhead("Practice areas", "어떤 <em>길</em>이 필요하신가요?", "tracks-title",
                      "이민법 일은 크게 두 갈래입니다. 미국에서 신분을 얻는 일, 그리고 위기에 놓인 신분을 지키는 일. 지금 상황에 맞는 쪽을 고르세요.", center=True),
           grid=tracks_b(), compass=ic("compass"), arrow=ic("arrow"))

    newsband = """<section class="newsband" id="news" aria-labelledby="news-title">
  <div class="newsband__head">
    <div class="container">
      {head}
      <p class="newsband__quote">“급변하는 이민법, 발표 직후 정리합니다”</p>
    </div>
  </div>
  <div class="ntrack">
    <aside class="ntl-vb" aria-label="이달의 영주권 문호" data-live-vb>
      <p class="vb__month">11<span>월</span></p>
      <p class="ntl-vb__label">이달의 영주권 문호</p>
      <h3>{vb_title}</h3>
      <p class="vb__desc">{vb_sum}</p>
      <a class="btn btn--light btn--sm" href="{vb_href}"{vb_attrs}>이번 달 문호 보기<span class="sr-only"> (새 창)</span> {ur}</a>
    </aside>
    <ul class="nlist" data-live-home="news" data-variant="tiles">{tiles}</ul>
  </div>
  <div class="container newsband__more">
    <a class="link-arrow" href="news.html">이민법 소식 전체 보기 {arrow}</a>
  </div>
</section>
""".format(head=bhead("Immigration news", "미국 이민법 <em>최신 소식</em>", "news-title", center=True, light=True),
           vb_title=E(nobr(vb["title"])), vb_sum=E(nobr(vb["sum"])), vb_href=vb_href, vb_attrs=vb_attrs, ur=ic("arrow-ur"),
           tiles="".join(news_tile(p) for p in news), arrow=ic("arrow"))

    colarc = """<section class="section colarc" id="columns" aria-labelledby="col-title">
  <div class="container colarc__grid">
    <div class="colarc__side">
      <p class="bhead__eyebrow">Expert column</p>
      <h2 class="colarc__title" id="col-title">김형걸 변호사의<br>이민법 <em>칼럼</em></h2>
      <span class="bar" aria-hidden="true"></span>
      <p class="colarc__by"><img src="../assets/attorney-face.jpg" alt="" width="56" height="56" loading="lazy"><span><b>김형걸 변호사가 직접 씁니다</b></span></p>
      <a class="btn btn--ghost" href="column.html">칼럼 전체 보기 {arrow}</a>
    </div>
    <ol class="colrows" data-live-home="columns" data-limit="3" data-variant="rows">{rows}</ol>
  </div>
</section>
""".format(arrow=ic("arrow"), rows="".join(col_row(p) for p in cols))

    stories = """<section class="stories" aria-labelledby="stories-title">
  <div class="container" data-carousel>
    <div class="stories__head">
      {head}
      <div class="car-nav">
        <button class="car-btn" type="button" aria-label="이전 사례" data-carousel-prev>{left}</button>
        <button class="car-btn" type="button" aria-label="다음 사례" data-carousel-next>{right}</button>
      </div>
    </div>
    <ul class="stories__track hscroll" data-carousel-track data-live-home="cases" data-variant="slides">{slides}</ul>
    <p class="disclaim">{shield}개별 사건의 결과는 사실관계와 법적 상황에 따라 다르며, 과거의 결과가 향후 유사한 사건의 결과를 보장하지 않습니다.</p>
  </div>
</section>
""".format(head=bhead("Case stories", "승인 사례 <em>이야기</em>", "stories-title", light=True), left=ic("arrow-left"),
           right=ic("arrow"), slides="".join(story_slide(p) for p in cases), shield=ic("shield"))

    areas = "".join('<option value="%s">%s</option>' % (k, HUBS[k]["name"]) for k in HUB_ORDER)
    reach = """<section class="section reach" id="reach" aria-labelledby="reach-title">
  <div class="container">
    <div class="reach__card">
      <div class="reach__top">
        <div>
          {head}
          <p class="reach__lead">첫 상담부터 김형걸 변호사가 직접 듣습니다. 한국에 계셔도 전화·화상·카카오톡으로 상담할 수 있습니다.</p>
        </div>
        <ul class="reach__info">
          <li>{pin}<span><small>사무실</small><a href="https://maps.google.com/?q={q}" target="_blank" rel="noopener">{a1}<br>{a2}<span class="sr-only"> (Google 지도, 새 창)</span></a></span></li>
          <li>{phone_ic}<span><small>전화</small><a href="{tel}">{phone}</a></span></li>
          <li>{chat}<span><small>카카오톡</small><a href="#" {kakao}>ID hkimlaw16</a></span></li>
          <li>{mail}<span><small>이메일</small><a href="mailto:{email}">{email}</a></span></li>
        </ul>
      </div>
      <form class="reach__form" data-mock-form novalidate data-msg-ok="상담 신청을 받았습니다. 확인한 뒤 남기신 전화번호로 연락드리겠습니다.">
        <div class="form-grid form-grid--3">
          <div class="field"><label for="r-name">이름 <span class="req">*</span></label><input id="r-name" name="name" autocomplete="name" required></div>
          <div class="field"><label for="r-phone">전화번호 <span class="req">*</span></label><input id="r-phone" name="phone" type="tel" autocomplete="tel" placeholder="(213) 000-0000" required></div>
          <div class="field"><label for="r-area">상담 분야</label><select id="r-area" name="area"><option value="etc">잘 모르겠어요</option>{areas}</select></div>
          <div class="field full"><label for="r-msg">상담 내용 <span class="req">*</span></label><textarea id="r-msg" name="message" maxlength="1000" required placeholder="현재 상황을 간단히 적어 주세요. 여권번호·A-&#8288;Number·SSN 같은 민감한 정보는 적지 마세요."></textarea></div>
          {consent}
          {more}
          <button class="btn btn--primary btn--lg btn--block full" type="submit">상담 신청 보내기 {arrow}</button>
          <p class="form-note full">이메일·희망 일시까지 남기시려면 <a href="contact.html#form">자세한 상담 신청서</a>를 이용하세요.</p>
        </div>
      </form>
    </div>
  </div>
</section>
""".format(consent=form_consent(short=True), more=consent_more(), head=bhead("Contact", "혼자 <em>고민하지</em><br>마세요", "reach-title", light=True), pin=ic("pin"), q=MAP_Q, a1=ADDR1,
           a2=ADDR2, phone_ic=ic("phone"), tel=TEL, phone=PHONE, chat=ic("chat"), kakao=KAKAO, mail=ic("mail"), email=EMAIL,
           areas=areas, arrow=ic("arrow"))

    main = hero + intro + tracks + newsband + colarc + stories + reach
    return (head(t, "LA 이민법 변호사 (영주권·비자·시민권·추방재판)",
                 "로스앤젤레스 윌셔의 이민법 변호사 김형걸(Vincent Kim). 영주권·비자·시민권·추방재판 상담.", "is-home")
            + skip() + ticker() + header(t, "home") + mnav("home") + '<main id="main">\n' + main + "</main>\n"
            + footer(t, "디자인 시안입니다. 운영 시간 등 일부 내용은 예시이며 확인 후 반영합니다.")
            + floating(t, "#reach") + end(t, "홈"))


# ---------------------------------------------------------------------------
# 시안 B 영문 홈: 처음에는 한국어 홈(page_home_b)과 같은 구성과 순서였다. 한국어 홈은 2026-11-20에
# 7개 구역으로 줄였고(기획서 §7.1), 영문 홈은 아직 이전 구성(소개·수치·일하는 방식·상담 띠 포함)이다.
# 한국어로만 쓰는 글(이민법 소식·칼럼·승인 사례·영상 칼럼) 자리는 영어 사용자에게 맞는 내용으로 바꾼다:
#   영상 칼럼 → KBS 방송 출연(한국어 방송), 칼럼 아카이브 → 누구를 돕는지, 소식 띠 → 방송 출연 띠.
# 한 페이지 시안이라 업무분야 링크는 같은 페이지의 업무분야(#practice)나 간단 문의(#reach)로 간다.
# 간단 문의로 가는 링크는 data-pick-area로 상담 분야를 골라 둔다(mockup.js).
# ---------------------------------------------------------------------------
KAKAO_EN = 'data-toast="KakaoTalk ID: hkimlaw16 (the live site opens a KakaoTalk chat)"'
B_PROMISE_EN = {
    "green": "Planning your family’s path to a green card from day one",
    "nonimm": "Protecting the status you need to work, study and invest",
    "citizen": "Seeing you through to U.S. citizenship",
    "defense": "Deadlines matter. We act the day you get a notice",
}
B_TRACKS_EN = [
    ("01", "IMMIGRATION &amp; VISAS", "grant", "Come to the U.S., stay,<br>and become a citizen", ["green", "nonimm", "citizen"]),
    ("02", "REMOVAL DEFENSE &amp; RELIEF", "defend", "Protect your family<br>when status is at risk", ["defense"]),
]
VISA_CHIPS_EN = [
    ("Spouse of a U.S. citizen", "green"), ("Parents &amp; siblings", "green"), ("NIW", "green"), ("Nurses (RN)", "green"),
    ("EB-2 · EB-3", "green"), ("EB-5", "green"), ("I-751", "green"), ("Reentry permit", "green"),
    ("H-1B", "nonimm"), ("L-1", "nonimm"), ("E-2", "nonimm"), ("F-1 · OPT", "nonimm"), ("ESTA · Visitor", "nonimm"),
    ("N-400", "citizen"), ("N-600", "citizen"),
    ("Removal proceedings", "defense"), ("I-601 · I-601A waivers", "defense"), ("Asylum", "defense"),
]
B_DUTIES_EN = [
    "Spouse &amp; family petitions", "Employment-based EB-2 · EB-3", "National Interest Waiver (NIW)",
    "EB-5 investor green cards", "Removing conditions (I-751)", "H-1B work visas · L-1 transfers", "E-2 treaty investor visas",
    "F-1 student visas · OPT", "Naturalization (N-400)", "Immigration court defense", "Waivers (I-601 · I-601A)",
    "Denials, RFEs and past records",
]
B_PILLARS_EN = [
    ("chat", "Consults with you personally", "From the first consultation to interview preparation, Attorney Kim listens and explains everything himself. No promised outcomes, only the realistic options and risks, with the reasons behind them."),
    ("cap", "Keeps studying the law", "Immigration law changes often. Since 2015 he has written up new rules and court decisions for the Korean community. Careful study makes for an accurate assessment."),
    ("users", "Keeps you informed", "You hear about progress before you have to ask. When a rule changes, he explains right away what it means for your case."),
]
B_WHO_EN = [
    ("Families", "Spouses and families of U.S. citizens", "From the I-130 petition to the green card interview, each step explained in English for you and in Korean for your family."),
    ("Employers", "Employers and HR teams", "H-1B, L-1, E-2 and employment-based green card filings, with clear deadlines and prompt updates when policy changes."),
    ("Students", "International students and graduates", "F-1 status, OPT and the move to H-1B or a green card, planned well before the deadlines arrive."),
    ("Abroad", "Clients still in Korea", "Consultations by phone, video call or KakaoTalk, scheduled around the time difference between Seoul and Los Angeles."),
]


def pick(area):
    """간단 문의(#reach)로 가면서 상담 분야를 골라 두는 링크 속성."""
    return 'href="#reach" data-pick-area="%s"' % area


def lang_en(ko_href, en_href):
    return ('<div class="lang" role="group" aria-label="Language"><a href="%s" lang="ko" hreflang="ko">KO</a>'
            '<a href="%s" aria-current="true">EN</a></div>' % (ko_href, en_href))


EN_NAV_B = [("en.html", "Home", "home"), ("en-about.html", "About", "about"), ("en-practice.html", "Practice Areas", "practice"),
            ("en-media.html", "Media", "media"), ("en-contact.html", "Contact", "contact")]


def header_en_b(active="home", ko_href="index.html", en_href="en.html"):
    """시안 B 영문 헤더. 메뉴는 손으로 관리하는 영문 하위 페이지(en-about·en-practice-*·en-contact)와 같은 모양."""
    cta = "#reach" if active == "home" else "en-contact.html#form"
    groups = ""
    for no, label, kind, _title, keys in B_TRACKS_EN:
        links = "".join('<a href="en-%s"><b>%s</b><span>%s</span></a>' % (HUBS[k]["slug"], HUBS[k]["en"].replace("&", "&amp;"), B_PROMISE_EN[k])
                        for k in keys)
        if kind == "defend":
            links += ('<a class="drop__call" href="%s">%s<span><b>Received a notice? Call now</b>%s</span></a>'
                      % (TEL, ic("phone"), PHONE))
        groups += ('<div class="drop__group drop__group--%s"><p class="drop__label">TRACK %s · %s</p>%s</div>'
                   % (kind, no, label, links))
    drop = ('<div class="drop drop--mega"><div class="drop__groups">%s</div>'
            '<a class="drop__all" href="en-practice.html">All practice areas %s</a></div>' % (groups, ic("arrow")))
    items = ""
    for h, l, key in EN_NAV_B:
        cur = ' aria-current="page"' if key == active else ""
        if key == "practice":
            items += '<li class="has-drop has-drop--mega"><a href="%s">%s</a>%s</li>' % (h, l, drop)
        else:
            items += '<li><a href="%s"%s>%s</a></li>' % (h, cur, l)
    # 휴대폰 메뉴: 한국어 B처럼 Practice Areas 아래에 4개 분야를 펼치고, 아래쪽에 상담 신청서 버튼을 둔다
    m_links = ""
    for h, l, k in EN_NAV_B:
        m_links += '<a class="mnav__link" href="%s"%s>%s %s</a>' % (h, ' aria-current="page"' if k == active else "", l, ic("arrow"))
        if k == "practice":
            m_links += '<div class="mnav__sub">%s</div>' % "".join(
                '<a href="en-%s">%s</a>' % (HUBS[x]["slug"], HUBS[x]["en"].replace("&", "&amp;")) for x in HUB_ORDER)
    return """<header class="site-header site-header--b site-header--en" data-header>
  <div class="container">
    {logo}
    <nav class="gnav" aria-label="Main"><ul>{items}</ul></nav>
    <div class="h-actions">
      {lang}
      <a class="h-phone" href="{tel}"><small>Call us</small><strong>{phone}</strong></a>
      <a class="btn btn--sm btn--primary" href="{cta}">Request a consultation</a>
      <button class="nav-toggle" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="mnav" data-nav-toggle>{menu}</button>
    </div>
  </div>
</header>
<div class="mnav" id="mnav" role="dialog" aria-modal="true" aria-label="Menu">
  <button class="mnav__close" type="button" aria-label="Close menu" data-nav-close>{close}</button>
  {m_links}
  {lang}
  <div class="mnav__cta">
    <div class="mnav__more"><a class="btn btn--ghost" href="{cta}">{pen}Request form</a></div>
    <a class="btn btn--kakao btn--lg" href="#" {kakao}>{chat}KakaoTalk</a>
    <a class="btn btn--primary btn--lg" href="{tel}">{phone_ic}{phone}</a>
  </div>
</div>
""".format(logo=EN_LOGO, pen=ic("pen"),
           items=items, lang=lang_en(ko_href, en_href), cta=cta, tel=TEL, phone=PHONE, menu=ic("menu"), close=ic("close"), m_links=m_links,
           kakao=KAKAO_EN, chat=ic("chat"), phone_ic=ic("phone"))


def footer_en_b(note="디자인 시안 · 영문 홈 예시입니다. 한국어 홈과 같은 구성이며, 문구는 변호사님 검수 후 확정합니다.", form_href="#reach"):
    return """<footer class="site-footer site-footer--b">
  <div class="container">
    <div class="footer-grid footer-grid--b">
      <div class="footer-brand">
        {logo}
        <p>Twenty years of immigration law from Wilshire Boulevard, Los Angeles. Complex immigration law, handled personally to the end.</p>
      </div>
      <div>
        <p class="footer-title">Contact</p>
        <ul class="footer-contact footer-contact--b">
          <li>{phone_ic}<a href="{tel}">{phone}</a></li>
          <li>{chat}<a href="#" {kakao}>KakaoTalk ID hkimlaw16</a></li>
          <li>{mail}<a href="mailto:{email}">{email}</a></li>
          <li>{pin}<a href="https://maps.google.com/?q={q}" target="_blank" rel="noopener">{a1}<br>{a2}<span class="sr-only"> (Google Maps, opens in a new window)</span></a></li>
        </ul>
      </div>
      <div>
        <p class="footer-title">Online media</p>
        <ul class="footer-links">
          <li><a href="https://cafe.naver.com/hkimlaw" target="_blank" rel="noopener">Naver Café (Korean)<span class="sr-only"> (opens in a new window)</span></a></li>
          <li><a href="https://blog.naver.com/hkimlaw" target="_blank" rel="noopener">Naver Blog (Korean)<span class="sr-only"> (opens in a new window)</span></a></li>
          <li><a href="{kbs}" target="_blank" rel="noopener">KBS America (Korean)<span class="sr-only"> (opens in a new window)</span></a></li>
        </ul>
      </div>
      <div>
        <p class="footer-title">Useful links</p>
        <ul class="footer-links">
          <li><a href="https://egov.uscis.gov/casestatus/landing.do" target="_blank" rel="noopener">USCIS Case Status</a></li>
          <li><a href="https://egov.uscis.gov/processing-times/" target="_blank" rel="noopener">USCIS Processing Times</a></li>
          <li><a href="{vb}" target="_blank" rel="noopener">Visa Bulletin</a></li>
          <li><a href="https://acis.eoir.justice.gov/en/" target="_blank" rel="noopener">Immigration Court Case Status</a></li>
        </ul>
      </div>
    </div>
    {legal}
  </div>
</footer>
<nav class="quick" aria-label="Quick contact">
  <a class="is-kakao" href="#" {kakao}>{chat}KakaoTalk</a>
  <a href="{form}">{pen}Request</a>
  <a href="{tel}">{phone_ic}Call</a>
  <a href="mailto:{email}">{mail}Email</a>
  <button type="button" data-top>{up}TOP</button>
</nav>
<nav class="mbar" aria-label="Quick contact">
  <a class="is-kakao" href="#" {kakao}>{chat}KakaoTalk</a>
  <a class="is-main" href="{form}">{pen}Request</a>
  <a class="is-call" href="{tel}">{phone_ic}Call</a>
</nav>
""".format(logo=EN_LOGO,
           phone_ic=ic("phone"), tel=TEL, phone=PHONE, chat=ic("chat"), mail=ic("mail"), email=EMAIL, pin=ic("pin"),
           a1=ADDR1, a2=ADDR2, q=MAP_Q, kbs=KBS_POST, vb=VB_URL, kakao=KAKAO_EN, pen=ic("pen"), up=ic("up"),
           form=form_href, legal=footer_legal(note, en=True))


def tracks_en_b():
    out = ""
    for no, label, kind, title, keys in B_TRACKS_EN:
        hubs = "".join('<li><a %s><span class="track__ic">%s</span><span><b>%s</b><small>%s</small></span>%s</a></li>'
                       % (pick(k), ic(HUBS[k]["icon"]), HUBS[k]["en"].replace("&", "&amp;"), B_PROMISE_EN[k], ic("arrow"))
                       for k in keys)
        chips = "".join('<a %s>%s</a>' % (pick(k), l) for l, k in VISA_CHIPS_EN if k in keys)
        urgent = ""
        if kind == "defend":
            urgent = ('<div class="track__urgent">%s<div><strong>A notice from immigration court, or a family member detained?</strong>'
                      '<p>Hearing dates and filing deadlines matter most. Please call the day you receive the notice.</p></div>'
                      '<a class="btn btn--light" href="%s">%sCall now</a></div>' % (ic("clock"), TEL, ic("phone")))
        out += """<article class="track track--{kind}" data-reveal>
        <p class="track__no">TRACK {no} · {label}</p>
        <h3>{title}</h3>
        <ul class="track__hubs">{hubs}</ul>
        <p class="track__label">Common visas and forms</p>
        <div class="track__chips">{chips}</div>
        {urgent}
      </article>""".format(kind=kind, no=no, label=label, title=title, hubs=hubs, chips=chips, urgent=urgent)
    return '<div class="tracks__grid">%s</div>' % out


def page_en_b(t):
    hero = """<section class="bhero bhero--en" aria-labelledby="hero-title">
  <div class="bhero__media"><img src="../assets/attorney.jpg" alt="Attorney Vincent Kim working at his desk" width="1230" height="1121" fetchpriority="high"></div>
  <div class="container bhero__inner">
    <div class="bhero__copy">
      <p class="bhero__kicker" data-reveal>Wilshire, Los Angeles · 20 years in immigration law</p>
      <h1 class="bhero__title" id="hero-title" data-reveal data-delay="1">Immigration law,<br>handled <em>personally</em>,<br>start to finish</h1>
      <p class="bhero__firm" data-reveal data-delay="2"><strong>Attorney Vincent Kim</strong><span>Law Offices of Vincent Kim</span></p>
      <p class="bhero__lead" data-reveal data-delay="2">Green cards, visas, citizenship and removal defense. From the first consultation to the final decision, Attorney Kim listens, explains and follows through himself, in English or Korean.</p>
      <div class="bhero__cta" data-reveal data-delay="3" data-hero-cta>
        <a class="btn btn--primary btn--lg" href="#reach">Request a consultation {arrow}</a>
        <a class="btn btn--ghost btn--lg" href="#practice">{compass}Find your path</a>
      </div>
      <a class="bhero__phone" href="{tel}" data-reveal data-delay="4"><span>Phone · KakaoTalk</span><strong>{phone}</strong></a>
    </div>
  </div>
  <div class="bhero__facts">
    <ul class="container">
      <li>{tv}<span>Featured on KBS America News</span></li>
      <li>{users}<span>Naver Café host since 2015</span></li>
      <li>{globe}<span>Consultations in English &amp; Korean</span></li>
      <li>{pin}<span>3600 Wilshire Blvd. Suite 412</span></li>
    </ul>
  </div>
</section>
""".format(arrow=ic("arrow"), compass=ic("compass"), tel=TEL, phone=PHONE, tv=ic("tv"), users=ic("users"),
           globe=ic("globe"), pin=ic("pin"))

    duties = "".join('<li><a href="#practice">%s<span>%s</span></a></li>' % (ic("check"), l) for l in B_DUTIES_EN)
    v = KBS[0]
    intro = """<section class="section intro" id="about" aria-labelledby="intro-title">
  <div class="container intro__grid">
    <div class="intro__main">
      {head}
      <p class="intro__firm">Law Offices of Vincent Kim</p>
      <p class="intro__bio"><b>Attorney Vincent Kim</b> (김형걸) has handled green cards, visas, citizenship and removal defense from Wilshire Boulevard in Los Angeles for twenty years. Since 2015 he has written about immigration law for the Korean community online, and he has appeared on KBS America News to explain policy changes.</p>
      <h3 class="intro__sub">Key services</h3>
      <ul class="duty">{duties}</ul>
      <div class="intro__call">
        <span>Call or email for a consultation<small>Clients in Korea can meet by video call or KakaoTalk</small></span>
        <a href="{tel}">{phone}</a>
      </div>
    </div>
    <aside class="intro__side" aria-labelledby="vc-title" data-reveal="fade">
      <p class="intro__side-label">Attorney Kim on KBS America News</p>
      {player}
      <h3 id="vc-title">{vtitle}</h3>
      <p>Broadcast {vdate}, in Korean. Attorney Kim explained what the expected changes to Optional Practical Training mean for international students.</p>
      <p class="inline-call">{phone_ic}<span><b>Consultations</b> <a href="{tel}">{phone}</a> <i aria-hidden="true">|</i> <a href="mailto:{email}">{email}</a></span></p>
    </aside>
  </div>
</section>
""".format(head=bhead("About", "One area of law,<br>for <em>twenty</em> years", "intro-title"), duties=duties, tel=TEL,
           phone=PHONE, player=kbs_player(v, en=True), vtitle=E(v["en"]), vdate=v["date"], phone_ic=ic("phone"), email=EMAIL)

    tracks = """<section class="section tracks" id="practice" aria-labelledby="tracks-title">
  <div class="container">
    {head}
    {grid}
    <a class="tracks__quiz" {pick}>{compass}<span><b>Not sure which applies?</b>Tell us briefly about your situation and we will point you the right way</span>{arrow}</a>
  </div>
</section>
""".format(head=bhead("Practice areas", "Which <em>path</em> do you need?", "tracks-title",
                      "Immigration work falls into two tracks: gaining status in the United States, and protecting status that is at risk. Start with the one that fits your situation.", center=True),
           grid=tracks_en_b(), pick=pick("etc"), compass=ic("compass"), arrow=ic("arrow"))

    numbers = """<section class="section numbers" aria-labelledby="num-title">
  <div class="container">
    {head}
    <div class="ntiles">
      <div class="ntile" data-reveal><p class="ntile__num"><span data-count="20">20</span><small>yrs</small></p><p class="ntile__label">In immigration law<small>Wilshire, Los Angeles</small></p></div>
      <div class="ntile" data-reveal data-delay="1"><p class="ntile__num"><span data-count="1500" data-suffix="+">1,500+</span></p><p class="ntile__label">Articles written<small>Naver Blog, in Korean</small></p></div>
      <div class="ntile ntile--hl" data-reveal data-delay="2"><p class="ntile__num"><span data-count="2100" data-suffix="+">2,100+</span></p><p class="ntile__label">Community members<small>Naver Café, since 2015</small></p></div>
      <div class="ntile" data-reveal data-delay="3"><p class="ntile__num ntile__num--text">KBS</p><p class="ntile__label">America News appearances<small>{rng} · {n} times</small></p></div>
    </div>
  </div>
</section>
""".format(head=bhead("By the numbers", "<em>Twenty years</em> at a glance", "num-title"), rng=KBS_RANGE.replace("–", " – "), n=len(KBS))

    who_rows = "".join('<li><a %s><span class="colrow__meta"><span class="chip">%s</span></span><h3>%s</h3><p>%s</p></a></li>'
                       % (pick("etc"), a, b, c) for a, b, c in B_WHO_EN)
    who = """<section class="section colarc colarc--alt" id="who" aria-labelledby="who-title">
  <div class="container colarc__grid">
    <div class="colarc__side">
      <p class="bhead__eyebrow">Who we work with</p>
      <h2 class="colarc__title" id="who-title">Clear answers<br>in <em>your language</em></h2>
      <span class="bar" aria-hidden="true"></span>
      <p class="colarc__by"><img src="../assets/attorney-face.jpg" alt="" width="56" height="56" loading="lazy"><span><b>One attorney, two languages</b>English for you, Korean for your family</span></p>
      <a class="btn btn--ghost" href="#reach">Request a consultation {arrow}</a>
    </div>
    <ol class="colrows">{rows}</ol>
  </div>
</section>
""".format(rows=who_rows, arrow=ic("arrow"))

    tiles = "".join(
        '<li class="ntl"><a href="%s" target="_blank" rel="noopener"><span class="ntl__code" aria-hidden="true">%s</span>'
        '<time datetime="%s">%s</time><h3>%s<span class="sr-only"> (opens YouTube in a new window)</span></h3>'
        '<span class="ntl__cat">KBS America News · in Korean</span></a></li>'
        % (yt_watch(k), k["date"][:4], iso(k["date"]), k["date"], E(k["en"])) for k in sorted(KBS[1:], key=lambda x: x["date"], reverse=True)[:5])
    media = """<section class="newsband" id="media" aria-labelledby="media-title">
  <div class="newsband__head">
    <div class="container">
      {head}
      <p class="newsband__quote">“Explaining new immigration rules the week they are announced”</p>
    </div>
  </div>
  <div class="ntrack">
    <aside class="ntl-vb" aria-label="KBS America News appearances">
      <p class="vb__month">{n}<span>times</span></p>
      <p class="ntl-vb__label">KBS AMERICA · {rng}</p>
      <h3>Analysis on Korean-language TV news</h3>
      <p class="vb__desc">Policy changes explained for the Korean-American community.</p>
      <a class="btn btn--light btn--sm" href="about.html#media" hreflang="ko">All appearances {arrow}</a>
    </aside>
    <ul class="nlist">{tiles}</ul>
  </div>
  <div class="container newsband__more">
    <a class="link-arrow" href="https://blog.naver.com/hkimlaw" target="_blank" rel="noopener">Read his articles on Naver Blog (Korean)<span class="sr-only"> (opens in a new window)</span> {ur}</a>
    <span>{globe}Immigration news and columns are published in Korean</span>
  </div>
</section>
""".format(head=bhead("In the media", "On <em>KBS America</em> News", "media-title", center=True, light=True),
           n=len(KBS), rng=KBS_RANGE, arrow=ic("arrow"), tiles=tiles, ur=ic("arrow-ur"), globe=ic("globe"))

    pillars = """<section class="section pillars" aria-labelledby="pil-title">
  <div class="container">
    {head}
    {grid}
    {memo}
  </div>
</section>
""".format(head=bhead("How I work", "The lawyer <em>I aim to be</em>", "pil-title", center=True), grid=pillars_b(B_PILLARS_EN),
           memo=memo_ko("한국어 홈과 같은 구성입니다. 한국어로만 쓰는 이민법 소식·칼럼·승인 사례·영상 칼럼 자리에는 방송 출연과 ‘누구를 돕는지’를 넣었습니다. "
                     "영문 원고는 제작사가 초안을 쓰고 변호사님이 검수하며, 실제 사이트에서는 Home·About·Practice Areas·Contact 네 페이지로 나눕니다."))

    areas = "".join('<option value="%s">%s</option>' % (k, HUBS[k]["en"].replace("&", "&amp;")) for k in HUB_ORDER)
    reach = """<section class="section reach" id="reach" aria-labelledby="reach-title">
  <div class="container">
    <div class="reach__card">
      <div class="reach__top">
        {head}
        <ul class="reach__info">
          <li>{pin}<span><small>Office</small>{a1}<br>{a2}</span></li>
          <li>{phone_ic}<span><small>Phone</small><a href="{tel}">{phone}</a></span></li>
          <li>{chat}<span><small>KakaoTalk</small><a href="#" {kakao}>ID hkimlaw16</a></span></li>
          <li>{mail}<span><small>Email</small><a href="mailto:{email}">{email}</a></span></li>
        </ul>
      </div>
      <form class="reach__form" data-mock-form novalidate data-msg-bad="Please check the required fields." data-msg-ok="Thank you. We received your request and will call you back at the number you left.">
        <div class="form-grid form-grid--3">
          <div class="field"><label for="r-name">Name <span class="req">*</span></label><input id="r-name" name="name" autocomplete="name" required></div>
          <div class="field"><label for="r-phone">Phone <span class="req">*</span></label><input id="r-phone" name="phone" type="tel" autocomplete="tel" placeholder="(213) 000-0000" required></div>
          <div class="field"><label for="r-area">Matter</label><select id="r-area" name="area"><option value="etc">Not sure</option>{areas}</select></div>
          <div class="field full"><label for="r-msg">How can we help? <span class="req">*</span></label><textarea id="r-msg" name="message" maxlength="1000" required placeholder="Briefly describe your situation. Please do not include passport numbers, A-Numbers, Social Security numbers or other sensitive information."></textarea></div>
          {consent}
          <span class="hint full agree-note">We delete consultation requests after 12 months. Basic details needed for conflict checks (name, contact, practice area, date) may be kept longer as professional rules require. {tbd}</span>
          <button class="btn btn--primary btn--lg btn--block full" type="submit">Send request {arrow}</button>
          <p class="form-note full">Four fields are all we need to get back to you.</p>
        </div>
      </form>
    </div>
  </div>
</section>
""".format(consent=form_consent("en", "en-privacy.html", short=True), tbd=tbd("to confirm"), head=bhead("Contact", "Questions?<br>Just <em>ask</em>", "reach-title", light=True), pin=ic("pin"), a1=ADDR1,
           a2=ADDR2, phone_ic=ic("phone"), tel=TEL, phone=PHONE, chat=ic("chat"), kakao=KAKAO_EN, mail=ic("mail"), email=EMAIL,
           areas=areas, arrow=ic("arrow"))

    main = (hero + intro + tracks + numbers + who + media + pillars
            + callband_b("You don’t have to figure it out alone",
                         "Your first consultation is with Attorney Kim himself. Clients in Korea can meet by phone, video call or KakaoTalk.",
                         "#reach", btn="Request a consultation", tel_label="Call now")
            + reach)
    return (head(t, "Immigration Attorney in Los Angeles", "Law Offices of Vincent Kim. Immigration counsel in English and Korean in Los Angeles.",
                 "is-home", lang="en", site="Law Offices of Vincent Kim")
            + skip("Skip to content") + header_en_b() + '<main id="main">\n' + main + "</main>\n"
            + footer_en_b() + end(t, "English"))


# ---------------------------------------------------------------------------
# 시안 B 변호사 소개 (jkpark 소개 페이지 구조 + kfreeman 변호사 카드)
# ---------------------------------------------------------------------------
def about_b(t, tl_html, media, community):
    actions = ('<a class="btn btn--primary btn--lg" href="contact.html#form">%s하기 %s</a>'
               '<a class="btn btn--ghost btn--lg" href="#media">%s방송 출연 보기</a>' % (t["cta"], ic("arrow"), ic("tv")))
    # 히어로 오른쪽 숫자 카드: 프로필 목록(plist)에 이미 있는 확정 수치만 쓴다. '확인 필요' 항목은 넣지 않는다.
    stats = [("20", "년", "이민법 한 분야"), ("1,500", "+", "블로그 이민법 글"),
             ("2,100", "+", "네이버 카페 회원"), (str(len(KBS)), "회", "KBS 방송 출연")]
    side = """<aside class="ph-card ph-card--stats" aria-labelledby="ph-stats-title">
      <p class="ph-card__title" id="ph-stats-title">한눈에 보는 김형걸 변호사</p>
      <dl class="ph-stats">{items}</dl>
      <p class="ph-stats__foot"><span>{chk}한국어·영어 상담</span><span>{chk}로스앤젤레스 윌셔</span></p>
    </aside>""".format(chk=ic("check"), items="".join(
        '<div><dt>%s</dt><dd>%s<small>%s</small></dd></div>' % (label, num, unit) for num, unit, label in stats))
    hero = page_hero([("about.html", "변호사 소개")], "About the attorney", "김형걸 변호사<br><em>Vincent Kim</em>",
                     "“%s.” 로스앤젤레스 윌셔에서 20년 동안 이민법 한 분야만 다뤄 왔습니다." % B_SIGNATURE, actions, side)
    sub = subnav([("profile", "프로필"), ("principles", "일하는 방식"), ("media", "미디어·기고"), ("community", "커뮤니티")])
    plist = [
        "Law Offices of Vincent Kim 대표 변호사",
        "로스앤젤레스 윌셔(3600 Wilshire Blvd.)에서 이민법 실무 20년",
        "변호사 자격: 등록 주·연도 " + tbd(),
        "학력: 학교·학위 " + tbd(),
        "미국이민변호사협회(AILA) 회원 " + tbd(),
        "KBS America News 출연 %d회 (%s)" % (len(KBS), KBS_RANGE),
        "네이버 카페 ‘김형걸 변호사의 미국 비자 미국 이민’ 운영 (2015년~, 회원 2,100명+)",
        "네이버 블로그 이민법 글 1,500편+",
        "미주 한인 언론 이민법 칼럼 기고 " + tbd(),
        "한국어·영어 상담",
    ]
    profile = """<section class="section profile" id="profile" aria-labelledby="profile-title">
  <div class="container profile__grid">
    <aside class="pcard">
      <div class="pcard__photo"><img src="../assets/attorney.jpg" alt="사무실에서 업무 중인 김형걸 변호사" width="1230" height="1121"></div>
      <div class="pcard__body">
        <p class="pcard__spec">이민법 · 추방재판 변호</p>
        <h2 class="pcard__name" id="profile-title">김형걸 변호사</h2>
        <p class="pcard__en" lang="en">Vincent Kim, Attorney at Law</p>
        <ul class="pcard__contact">
          <li><a href="{tel}">{phone_ic}<span>{phone}</span></a></li>
          <li><a href="#" {kakao}>{chat}<span>카카오톡 hkimlaw16</span></a></li>
          <li><a href="mailto:{email}">{mail}<span>{email}</span></a></li>
        </ul>
        <a class="btn btn--primary btn--block" href="contact.html#form">상담 신청하기 {arrow}</a>
      </div>
    </aside>
    <div class="profile__body">
      <div class="letter">
        <p class="letter__hello">안녕하세요. 이민법 변호사 김형걸입니다.</p>
        <p>이민법은 범위가 넓고, 자주 바뀝니다. 그래서 이민 서류 한 장에는 생각보다 많은 판단이 들어갑니다. 저는 20년 동안 로스앤젤레스 윌셔의 한 자리에서 영주권·비자·시민권·추방재판을 다뤄 왔고, 이민국(USCIS)과 이민법원에서 이민자들의 권리를 지키는 일을 해 왔습니다.</p>
        <p>의뢰인의 케이스는 시작하는 순간부터 어느 한 부분도 소홀히 할 수 없습니다. 그래서 첫 상담부터 결과까지 제가 직접 듣고, 직접 설명하고, 직접 챙기는 방식을 지켜 왔습니다.</p>
        <p>2015년부터 네이버 카페와 블로그에 새 소식을 정리해 온 것도 같은 이유입니다. 바뀐 규정이 내 상황에 어떤 의미인지 정확히 아는 것이 좋은 결정의 시작이라고 믿습니다.</p>
      </div>
      <blockquote class="signature">“{sig}”</blockquote>
      <h3 class="profile__h">변호사 프로필</h3>
      <ul class="plist">{plist}</ul>
      <h3 class="profile__h">걸어온 길</h3>
      <ol class="timeline">{tl}</ol>
      {memo}
    </div>
  </div>
</section>
""".format(tel=TEL, phone_ic=ic("phone"), phone=PHONE, kakao=KAKAO, chat=ic("chat"), mail=ic("mail"), email=EMAIL,
           arrow=ic("arrow"), sig=B_SIGNATURE, plist="".join("<li>%s</li>" % x for x in plist), tl=tl_html,
           memo=memo("인사말과 프로필은 예시 문안입니다. ‘확인 필요’ 항목은 변호사님께 받은 뒤 채우며, 같은 내용이 검색엔진용 변호사 정보(구조화 데이터)에도 들어갑니다."))
    principles = """<section class="section sec-alt" id="principles" aria-labelledby="pr-title">
  <div class="container">
    {head}
    {grid}
  </div>
</section>
""".format(head=bhead("How I work", "이런 변호사가 <em>되겠습니다</em>", "pr-title", center=True), grid=pillars_b())
    return (head(t, "변호사 소개", "김형걸(Vincent Kim) 변호사 소개. 인사말, 프로필, 일하는 방식, 방송 출연, 커뮤니티.", "has-subnav")
            + skip() + ticker() + header(t, "about") + mnav("about")
            + '<main id="main">\n' + hero + sub + profile + principles + media + community
            + cta_strip(t, "궁금한 점이 있다면 편하게 물어보세요") + "</main>\n"
            + footer(t, "디자인 시안입니다. 약력·인사말·원칙은 예시이며 확인 후 반영합니다.") + floating(t) + end(t, "변호사 소개"))


# ---------------------------------------------------------------------------
# 시안 B 업무분야 개요 (두 갈래 + 비자 코드 카탈로그)
# ---------------------------------------------------------------------------
def practice_b(t, hero, situations, how):
    tracks = """<section class="section tracks tracks--page" aria-labelledby="tracks-title">
  <div class="container">
    {head}
    {grid}
  </div>
</section>
""".format(head=bhead("Two tracks", "신분을 <em>얻는</em> 일, 신분을 <em>지키는</em> 일", "tracks-title",
                      "이민법 일은 크게 두 갈래입니다. 미국에서 신분을 얻는 일, 그리고 위기에 놓인 신분을 지키는 일. 내 상황이 어느 쪽인지 먼저 고르세요.", center=True),
           grid=tracks_b(detail=True))
    tiles = "".join('<a class="code code--%s" href="%s"><b>%s</b><span>%s</span><small>%s</small></a>'
                    % (k, hub_url(k, a), c, n, HUBS[k]["name"]) for c, n, k, a in B_CODES)
    codes = """<section class="section codes-sec sec-alt" aria-labelledby="codes-title">
  <div class="container">
    {head}
    <div class="codes">{tiles}</div>
  </div>
</section>
""".format(head=bhead("Visa &amp; form codes", "비자·서류 <em>번호</em>로 찾기", "codes-title",
                      "이민국 통지서나 서류에 적힌 번호를 그대로 누르면 해당 안내로 이동합니다."),
           tiles=tiles)
    return (head(t, "업무분야", "영주권·비이민비자·시민권·추방재판 등 김형걸 변호사의 업무분야 안내.")
            + skip() + ticker() + header(t, "practice") + mnav("practice")
            + '<main id="main">\n' + hero + tracks + codes + situations + how + cta_strip(t) + "</main>\n"
            + footer(t, "디자인 시안입니다. 업무분야 범위는 변호사님 확인 후 확정합니다.") + floating(t) + end(t, "업무분야"))


# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# 정책 페이지 (개인정보처리방침 · 면책 고지 · 접근성 안내), 한국어·영문
# CalOPPA(B&P §22575): 개인정보를 받는 사이트는 처리방침을 게시해야 한다. 시행일·자격 주(州)·보관 기간처럼
# 변호사님 확인이 필요한 값은 '확인 필요'로 둔다. 문구는 변호사님 검수 후 확정한다.
# ---------------------------------------------------------------------------
POLICY_FILES = {"privacy": "privacy.html", "disclaimer": "disclaimer.html", "accessibility": "accessibility.html"}
POLICY_LABEL = {"privacy": ("개인정보처리방침", "Privacy Policy"), "disclaimer": ("면책 고지", "Disclaimer"),
                "accessibility": ("접근성 안내", "Accessibility")}
TBD_EN = tbd("to confirm")


def policy_href(kind, en=False):
    return ("en-" if en else "") + POLICY_FILES[kind]


def policy_sections(kind, en):
    t, te = tbd(), TBD_EN
    office = ("김형걸(Vincent Kim) 변호사 · Law Offices of Vincent Kim · %s, %s · 전화 <a href=\"%s\">%s</a> · "
              "이메일 <a href=\"mailto:%s\">%s</a>" % (ADDR1, ADDR2, TEL, PHONE, EMAIL, EMAIL))
    office_en = ("Attorney Vincent Kim (김형걸) · Law Offices of Vincent Kim · %s, %s · Phone <a href=\"%s\">%s</a> · "
                 "Email <a href=\"mailto:%s\">%s</a>" % (ADDR1, ADDR2, TEL, PHONE, EMAIL, EMAIL))
    if kind == "privacy" and not en:
        return [
            ("시행일", "<p>이 방침은 20__년 __월 __일부터 적용됩니다. %s</p>" % t),
            ("수집하는 정보", "<p><b>상담 신청서에 직접 적어 주시는 정보:</b> 이름, 전화번호, 이메일, 선호 연락 방법과 카카오톡 ID, 현재 계신 곳, 상담 분야, 희망 상담 방식·일시, 상담 내용, 알게 된 경로.</p>"
                              "<p><b>신청서를 보낼 때 함께 남는 정보:</b> 동의 여부와 동의 문구의 판(날짜), 보낸 시각과 페이지, 스팸 방지를 위한 IP 주소의 암호화 요약값(해시). IP 주소 자체는 저장하지 않습니다.</p>"
                              "<p><b>자동으로 남는 정보:</b> 웹 호스팅 업체의 접속 기록(IP 주소, 브라우저 종류, 방문 시각). 이 사이트는 광고용·분석용 쿠키를 쓰지 않습니다. 방문 통계 도구를 넣으면 이 방침을 먼저 고칩니다.</p>"
                              "<p><b>페이지를 열 때 다른 업체로 가는 정보:</b> 글꼴(Google Fonts, jsDelivr), 게시글(Supabase), 상담 안내 페이지의 지도(Google 지도)를 불러오면서 브라우저가 이 업체들에 IP 주소와 브라우저 정보를 보냅니다. 저희는 이 업체들로부터 방문자 정보를 받지 않습니다.</p>"),
            ("이용 목적", "<ul><li>상담 연락과 일정 조율</li><li>이해충돌 확인(같은 사건의 상대방을 이미 돕고 있지 않은지 확인하는 변호사의 의무)</li><li>문의 기록 관리</li><li>스팸·부정 이용 방지</li></ul>"),
            ("보관 기간", "<p>상담 신청 내용은 받은 날부터 12개월 뒤 삭제합니다. 다만 이해충돌 확인에 필요한 최소 정보(이름, 연락처, 상담 분야, 문의 날짜)는 변호사 윤리 규정에 따라 더 오래 보관할 수 있습니다. 사건을 맡게 되면 의뢰인 파일로 따로 관리합니다. %s</p>" % t),
            ("제3자 제공과 처리 위탁", "<p>개인정보를 팔거나 광고 목적으로 제공하지 않습니다. 사이트 운영을 위해 아래 업체의 서비스를 씁니다.</p>"
                                     "<ul><li>웹 호스팅: Vercel Inc.(미국)</li><li>데이터베이스(상담 신청서·게시글 저장): Supabase Inc.(미국 서부 데이터센터)</li><li>글꼴: Google Fonts(Google LLC), jsDelivr</li><li>지도: Google 지도(상담 안내 페이지의 ‘오시는 길’에서 불러옵니다)</li><li>영상: YouTube(youtube-nocookie, 재생 버튼을 누를 때만 불러옵니다)</li><li>이메일: 사무소 이메일(Google Gmail)로 연락하실 때</li><li>카카오톡: 카카오톡으로 직접 연락하실 때</li></ul>"
                                     "<p>법원 명령 등 법에 따라 요구될 때에는 필요한 범위에서 제공할 수 있습니다.</p>"),
            ("국외 이전 (한국에서 신청하시는 분께)", "<p>보내 주신 정보는 미국에 있는 서버에 저장되고 로스앤젤레스 사무소에서 처리됩니다. 한국에서 신청하시면 신청서에서 국외 이전 동의를 따로 받습니다.</p>"
                                              "<ul><li>이전받는 곳: Supabase Inc.(데이터베이스), Vercel Inc.(웹 호스팅), Law Offices of Vincent Kim(로스앤젤레스)</li><li>이전 국가: 미국</li><li>이전 항목: 상담 신청서에 적은 내용 전부</li><li>이전 시기와 방법: 신청서를 보낼 때, 암호화된 연결(HTTPS)로</li><li>이용 목적과 보유 기간: 위 ‘이용 목적’과 ‘보관 기간’과 같습니다.</li></ul>"
                                              "<p>동의하지 않으실 수 있으며, 그 경우 온라인 신청 대신 전화나 이메일로 문의해 주세요.</p>"),
            ("열람·정정·삭제 요청", "<p>내 정보를 보거나 고치거나 지워 달라고 아래 연락처로 요청하실 수 있습니다. 법이나 윤리 규정상 보관해야 하는 정보는 그 이유를 알려 드립니다. 캘리포니아 소비자 개인정보 보호법(CCPA) 적용 여부 %s</p>" % t),
            ("추적 거부(Do Not Track) 신호", "<p>이 사이트는 방문자를 다른 사이트까지 따라가며 추적하지 않으므로, 브라우저의 추적 거부 신호에 따라 동작이 달라지지 않습니다.</p>"),
            ("어린이", "<p>만 13세 미만 어린이의 정보를 일부러 받지 않습니다.</p>"),
            ("보안", "<p>정보는 암호화된 연결(HTTPS)로 전송됩니다. 상담 신청서는 데이터베이스 권한으로 막아 사무소의 승인된 계정만 볼 수 있고, 그 계정은 비밀번호와 2단계 인증으로 로그인합니다. 다만 인터넷 전송은 완전한 보안을 보장할 수 없으니, 상담 일정이 잡히기 전에는 여권번호·A-Number·SSN 같은 민감한 정보를 보내지 마세요.</p>"),
            ("방침 변경", "<p>방침을 바꾸면 이 페이지에 게시하고 시행일을 고칩니다.</p>"),
            ("문의", "<p>%s</p>" % office),
        ]
    if kind == "privacy":
        return [
            ("Effective date", "<p>This policy is effective as of ____, 20__. %s</p>" % te),
            ("Information we collect", "<p><b>Information you give us in the consultation form:</b> name, phone number, email, preferred contact method and KakaoTalk ID, where you are now, practice area, preferred consultation format and time, a description of your matter, and how you heard about us.</p>"
                                       "<p><b>Recorded with your form:</b> whether you gave each consent and which version of the consent text you saw, the time and page, and a one-way hash of your IP address for spam prevention. We do not store the IP address itself.</p>"
                                       "<p><b>Information collected automatically:</b> our web host's server logs (IP address, browser type, time of visit). This site does not use advertising or analytics cookies. If we add a visitor statistics tool, we will update this policy first.</p>"
                                       "<p><b>Sent to other providers when a page loads:</b> to load fonts (Google Fonts, jsDelivr), articles (Supabase), and the map on the contact page (Google Maps), your browser sends your IP address and browser details to those providers. We do not receive visitor data from them.</p>"),
            ("How we use it", "<ul><li>To contact you and schedule a consultation</li><li>To check for conflicts of interest, as professional rules require</li><li>To keep a record of inquiries</li><li>To prevent spam and abuse</li></ul>"),
            ("How long we keep it", "<p>We delete consultation requests 12 months after we receive them. Basic details needed for conflict checks (name, contact information, practice area, date of inquiry) may be kept longer as professional rules require. If we take your matter, it becomes part of the client file. %s</p>" % te),
            ("Sharing and service providers", "<p>We do not sell your information or share it for advertising. We use these service providers to run the site:</p>"
                                              "<ul><li>Web hosting: Vercel Inc. (U.S.)</li><li>Database (consultation requests and articles): Supabase Inc. (U.S. West data center)</li><li>Fonts: Google Fonts (Google LLC), jsDelivr</li><li>Maps: Google Maps (loaded on the contact page’s location section)</li><li>Video: YouTube (youtube-nocookie, loaded only when you press play)</li><li>Email: the office email account (Google Gmail) when you email us</li><li>KakaoTalk: when you contact us there</li></ul>"
                                              "<p>We may disclose information when required by law, such as a court order.</p>"),
            ("Visitors outside the United States", "<p>Information you send is stored on servers in the United States and handled by our Los Angeles office. If you apply from Korea, the form asks for your separate consent to this overseas transfer. You may decline and contact us by phone or email instead.</p>"),
            ("Your choices", "<p>You may ask to see, correct, or delete your information using the contact details below. If we must keep certain information under law or professional rules, we will tell you why. Whether the California Consumer Privacy Act applies %s</p>" % te),
            ("Do Not Track", "<p>This site does not track visitors across other websites, so it does not respond differently to browser Do Not Track signals.</p>"),
            ("Children", "<p>We do not knowingly collect information from children under 13.</p>"),
            ("Security", "<p>Information is sent over an encrypted connection (HTTPS). Consultation requests are locked down by database permissions so only the office's authorized accounts can read them, and those accounts sign in with a password and two-step verification. No internet transmission is completely secure, so please do not send passport numbers, A-Numbers, Social Security numbers, or other confidential details before a consultation is scheduled.</p>"),
            ("Changes", "<p>If we change this policy, we will post the new version here and update the effective date.</p>"),
            ("Contact", "<p>%s</p>" % office_en),
        ]
    if kind == "disclaimer" and not en:
        return [
            ("법률 자문이 아닙니다", "<p>이 웹사이트의 글과 안내는 일반적인 법률 정보입니다. 특정 사건에 대한 법률 자문이 아니며, 개별 사정에 따라 결론이 달라질 수 있습니다. 내 사건에 대해서는 변호사와 상담하세요.</p>"),
            ("변호사-의뢰인 관계", "<p>웹사이트 이용, 상담 신청서·이메일·카카오톡 문의만으로는 변호사-의뢰인 관계가 생기지 않습니다. 관계는 서면 수임 계약을 맺은 뒤 시작됩니다. 상담 일정이 잡히기 전에는 기밀 정보나 서류를 보내지 마세요.</p>"),
            ("과거 결과", "<p>승인 사례와 과거 결과는 같은 결과를 보장하지 않습니다. 사건마다 사실관계와 적용되는 법이 다릅니다. 사례는 의뢰인 동의를 받고 알아볼 수 있는 정보를 지운 뒤 싣습니다.</p>"),
            ("변호사 자격과 업무 범위", "<p>김형걸(Vincent Kim) 변호사는 ____주 변호사입니다. %s 이민법은 연방법이므로 미국 어느 주에 계시든 이민국(USCIS)과 이민법원 사건을 대리할 수 있습니다. 형사·가정법처럼 주법 문제는 해당 주 변호사의 조언을 받으셔야 합니다.</p>" % t),
            ("전문 인증 표시", "<p>김형걸 변호사는 캘리포니아주 변호사협회가 인증한 이민법 전문변호사(Certified Specialist)라고 표시하지 않습니다. %s</p>" % t),
            ("글의 기준일", "<p>이민법과 정책은 자주 바뀝니다. 각 글은 작성일 기준이며, 이후 바뀐 내용이 반영되지 않았을 수 있습니다.</p>"),
            ("사진", "<p>칼럼 표지 등 일부 사진은 이해를 돕기 위한 이미지이며 실제 의뢰인이 아닙니다.</p>"),
            ("외부 링크", "<p>정부 기관·언론·블로그 등 외부 사이트 링크는 편의를 위한 것입니다. 외부 사이트의 내용은 저희가 관리하지 않습니다.</p>"),
            ("광고물 고지와 책임 변호사", "<p>이 웹사이트는 캘리포니아주 변호사 광고 규정의 적용을 받습니다. 책임 변호사: %s</p>" % office),
        ]
    if kind == "disclaimer":
        return [
            ("Not legal advice", "<p>The articles and information on this website are general legal information, not legal advice about any specific matter. Outcomes depend on individual facts. Please consult an attorney about your situation.</p>"),
            ("No attorney-client relationship", "<p>Using this website or contacting us by form, email, or KakaoTalk does not create an attorney-client relationship. A relationship begins only after a written engagement agreement is signed. Please do not send confidential information or documents before a consultation is scheduled.</p>"),
            ("Prior results", "<p>Case results and prior outcomes do not guarantee a similar result. Every matter depends on its own facts and law. Case summaries are published with client consent and with identifying details removed.</p>"),
            ("Licensing and scope", "<p>Attorney Vincent Kim is licensed in %s. Immigration law is federal, so he may represent clients before USCIS and the immigration courts nationwide. State-law questions (for example, criminal or family law) should be addressed by a lawyer licensed in that state.</p>" % te),
            ("No specialist certification", "<p>Attorney Kim does not claim to be a Certified Specialist in immigration law by the State Bar of California. %s</p>" % te),
            ("Dates of articles", "<p>Immigration law and policy change often. Each article speaks as of its publication date and may not reflect later changes.</p>"),
            ("Photos", "<p>Some photos, such as column cover images, are illustrative and do not depict actual clients.</p>"),
            ("External links", "<p>Links to government, news, and other sites are provided for convenience. We do not control the content of external sites.</p>"),
            ("Attorney advertising", "<p>This website is subject to California's rules on attorney advertising. Attorney responsible: %s</p>" % office_en),
        ]
    if kind == "accessibility" and not en:
        return [
            ("목표", "<p>장애가 있는 분을 포함해 누구나 이 사이트를 쓸 수 있도록 국제 웹 접근성 지침 WCAG 2.2 AA 수준을 목표로 만들고 점검합니다.</p>"),
            ("지원하는 기능", "<ul><li>키보드만으로 모든 메뉴·버튼·신청서를 쓸 수 있고, 지금 위치가 테두리로 보입니다.</li><li>각 페이지 맨 앞의 ‘본문으로 건너뛰기’ 링크</li><li>화면 낭독기를 위한 이미지 대체 텍스트와 제목 구조</li><li>기기에서 ‘동작 줄이기’를 켜면 애니메이션을 끕니다.</li><li>자동으로 바뀌는 소식 띠는 마우스를 올리거나 포커스하면 멈춥니다.</li><li>화면을 200%까지 확대해도 내용이 잘리지 않게 만들었습니다.</li></ul>"),
            ("알려진 한계", "<ul><li>KBS 방송 영상의 자막은 원본 영상을 따릅니다.</li><li>네이버 블로그·카페 등 외부 페이지의 접근성은 저희가 관리할 수 없습니다.</li><li>지도는 Google 지도를 그대로 넣었습니다. 주소와 길찾기 링크를 글자로도 함께 적었습니다.</li></ul>"),
            ("불편 신고", "<p>사이트를 쓰다 불편한 점이 있으면 알려 주세요. 필요한 정보를 다른 방법으로 바로 드리고, 영업일 기준 __일 안에 답변드립니다. %s</p><p>%s</p>" % (t, office)),
            ("최종 점검일", "<p>20__년 __월 __일 %s</p>" % t),
        ]
    return [
        ("Our goal", "<p>We aim for this site to be usable by everyone, including people with disabilities, and design and test it against WCAG 2.2 Level AA.</p>"),
        ("What the site supports", "<ul><li>All menus, buttons, and forms work with a keyboard, with a visible focus outline.</li><li>A “Skip to content” link at the top of each page</li><li>Text alternatives for images and a clear heading structure for screen readers</li><li>Animations turn off when your device’s “reduce motion” setting is on.</li><li>The rotating news ticker pauses on hover or focus.</li><li>Content reflows when zoomed to 200%.</li></ul>"),
        ("Known limitations", "<ul><li>Captions for KBS broadcast videos depend on the original videos, which are in Korean.</li><li>We cannot control the accessibility of external pages such as Naver Blog and Café.</li><li>The office map is an embedded Google Map; the address and a directions link are also given as text.</li></ul>"),
        ("Report a barrier", "<p>If something on this site is hard to use, please tell us. We will provide the information another way right away and reply within __ business days. %s</p><p>%s</p>" % (te, office_en)),
        ("Last reviewed", "<p>____, 20__ %s</p>" % te),
    ]


def policy_main(kind, en):
    secs = policy_sections(kind, en)
    toc = "".join('<li><a href="#p%d">%s</a></li>' % (i + 1, h) for i, (h, _) in enumerate(secs))
    body = "".join('<h2 id="p%d">%s</h2>%s' % (i + 1, h, b) for i, (h, b) in enumerate(secs))
    others = " · ".join('<a href="%s">%s</a>' % (policy_href(k, en), POLICY_LABEL[k][1 if en else 0])
                        for k in POLICY_FILES if k != kind)
    return """<section class="section" aria-label="{label}">
  <div class="container policy">
    <nav class="policy__toc" aria-label="{toc_label}"><p>{toc_title}</p><ol>{toc}</ol></nav>
    <div class="prose policy__body">{body}<p class="policy__others">{see}: {others}</p></div>
  </div>
</section>
""".format(label=POLICY_LABEL[kind][1 if en else 0], toc_label="On this page" if en else "이 페이지 목차",
           toc_title="On this page" if en else "목차", toc=toc, body=body, see="See also" if en else "함께 보기", others=others)


POLICY_LEAD = {
    "privacy": ("상담 신청서로 받는 정보를 어떻게 쓰고, 얼마나 보관하고, 누구와 나누는지 설명합니다.",
                "How we use, keep, and share the information you send through this website."),
    "disclaimer": ("이 웹사이트의 정보와 문의가 어떤 의미인지, 그리고 어떤 의미가 아닌지 알려 드립니다.",
                   "What the information on this website, and contacting us through it, does and does not mean."),
    "accessibility": ("누구나 이 사이트를 쓸 수 있도록 지키는 기준과, 불편할 때 연락하는 방법입니다.",
                      "Our accessibility standard, and how to reach us if something is hard to use."),
}


def en_hero(crumb, eyebrow, title, lead, hid="ph-title"):
    return """<section class="page-hero" aria-labelledby="{hid}">
  <div class="container page-hero__inner page-hero__inner--single">
    <div>
      <nav class="crumbs" aria-label="Breadcrumb"><a href="en.html">Home</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">{crumb}</span></nav>
      <p class="eyebrow">{eyebrow}</p>
      <h1 class="page-hero__title" id="{hid}">{title}</h1>
      <p class="page-hero__lead">{lead}</p>
    </div>
  </div>
</section>
""".format(hid=hid, crumb=crumb, eyebrow=eyebrow, title=title, lead=lead)


def page_policy(t, kind):
    ko = POLICY_LABEL[kind][0]
    hero = page_hero([(POLICY_FILES[kind], ko)], POLICY_LABEL[kind][1], ko, POLICY_LEAD[kind][0])
    return (head(t, ko, POLICY_LEAD[kind][0]) + skip() + ticker() + header(t, None) + mnav(None)
            + '<main id="main">\n' + hero + policy_main(kind, False) + "</main>\n"
            + footer(t, "디자인 시안 · 정책 페이지 초안입니다. ‘확인 필요’ 항목과 문구는 변호사님 검수 후 확정합니다.")
            + floating(t) + end(t, ko))


def header_en_a(t):
    """시안 A 영문 하위 페이지(정책 페이지)용 헤더. 영문 홈(page_en)의 헤더와 같은 모양에 홈 링크만 바꿨다."""
    nav = [("en.html", "Home"), ("en.html#about", "About"), ("en.html#practice", "Practice Areas"), ("en.html#contact", "Contact")]
    items = "".join('<li><a href="%s">%s</a></li>' % n for n in nav)
    m_links = "".join('<a class="mnav__link" href="%s">%s %s</a>' % (h, l, ic("arrow")) for h, l in nav)
    return """<header class="{cls}" data-header>
  <div class="container">
    {logo}
    <nav class="gnav" aria-label="Main"><ul>{items}</ul></nav>
    <div class="h-actions">
      {lang}
      <a class="btn btn--sm btn--ghost btn--call" href="{tel}">{phone_ic}{phone}</a>
      <button class="nav-toggle" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="mnav" data-nav-toggle>{menu}</button>
    </div>
  </div>
</header>
<div class="mnav" id="mnav" role="dialog" aria-modal="true" aria-label="Menu">
  <button class="mnav__close" type="button" aria-label="Close menu" data-nav-close>{close}</button>
  {m_links}
  {lang}
  <div class="mnav__cta"><a class="btn btn--primary btn--lg" href="{tel}">{phone_ic}{phone}</a></div>
</div>
""".format(cls=t["header"], logo=EN_LOGO, items=items, lang=LANG_EN, tel=TEL, phone_ic=ic("phone"), phone=PHONE,
           menu=ic("menu"), close=ic("close"), m_links=m_links)


def page_policy_en(t, kind):
    en = POLICY_LABEL[kind][1]
    hero = en_hero(en, "Policies", en, POLICY_LEAD[kind][1])
    note = "디자인 시안 · 영문 정책 페이지 초안입니다. 문구는 변호사님 검수 후 확정합니다."
    if t["key"] == "b":
        shell_head, shell_foot = header_en_b(None, policy_href(kind), policy_href(kind, True)), footer_en_b(note, "en-contact.html#form")
    else:
        shell_head = header_en_a(t)
        shell_foot = '<footer class="site-footer"><div class="container">%s</div></footer>\n' % footer_legal(note, en=True)
    return (head(t, en, POLICY_LEAD[kind][1], lang="en", site="Law Offices of Vincent Kim") + skip("Skip to content")
            + shell_head + '<main id="main">\n' + hero + policy_main(kind, True) + "</main>\n" + shell_foot + end(t, en))


# ---------------------------------------------------------------------------
# 시안 B 영문 미디어 (b/en-media.html). 확인된 KBS America 출연(content.py KBS)만 싣는다.
# ---------------------------------------------------------------------------
def page_en_media_b(t):
    cards = "".join("""<article class="video-card{mini}">
        {player}
        <p class="video-card__when">KBS America News · <time datetime="{iso}">{date}</time> · in Korean</p>
        <h3>{title}</h3>
        <p class="video-card__links"><a href="{yt}" target="_blank" rel="noopener">Watch on YouTube<span class="sr-only"> (opens in a new window)</span></a></p>
      </article>""".format(mini="" if v.get("featured") else " video-card--mini", player=kbs_player(v, en=True), iso=iso(v["date"]),
                           date=v["date"], title=E(v["en"]), yt=yt_watch(v)) for v in KBS)
    hero = en_hero("Media", "Media appearances", "Media",
                   "Attorney Vincent Kim has appeared on KBS America News %d times (%s) to explain U.S. immigration policy changes in Korean." % (len(KBS), KBS_RANGE))
    main = """<section class="section" id="media" aria-labelledby="media-title">
  <div class="container">
    {head}
    <div class="media-grid">{cards}</div>
    <ul class="press-list">
      <li><b>Broadcast</b><span>KBS America News immigration interviews and commentary</span><em>{range} · {n} times</em></li>
      <li><b>Column</b><span><a href="{wus}" target="_blank" rel="noopener">workingUS immigration law column (Korean)<span class="sr-only"> (opens in a new window)</span></a></span><em>Since 2008</em></li>
      <li><b>Q&amp;A</b><span><a href="{cafe}" target="_blank" rel="noopener">Naver Café community (Korean)<span class="sr-only"> (opens in a new window)</span></a></span><em>Since 2015</em></li>
    </ul>
  </div>
</section>
""".format(head=sec_head("KBS America News", "TV appearances", "media-title",
                         "Broadcasts are in Korean. Videos play from the KBS America YouTube channel."),
           cards=cards, range=KBS_RANGE, n=len(KBS), wus=WORKINGUS_COLUMN, cafe=CAFE)
    main += callband_b("Questions about your immigration situation?",
                       "Attorney Kim reviews the facts and explains your options and the risks at a consultation.",
                       "en-contact.html#form", btn="Request a consultation", tel_label="Call now")
    return (head(t, "Media", "Attorney Vincent Kim's KBS America News appearances on U.S. immigration law.", lang="en",
                 site="Law Offices of Vincent Kim")
            + skip("Skip to content") + header_en_b("media", "about.html#media", "en-media.html") + '<main id="main">\n'
            + hero + main + "</main>\n"
            + footer_en_b("디자인 시안 · 영문 페이지 예시입니다. 문구는 변호사님 검수 후 확정합니다.", "en-contact.html#form")
            + end(t, "Media"))


PAGES = [
    ("about.html", page_about), ("practice.html", page_practice), ("news.html", page_news),
    ("column.html", page_column), ("contact.html", page_contact), ("post.html", page_post), ("en.html", page_en),
]


# ---------------------------------------------------------------------------
# 시안 B 영문 하위 페이지 7개(손으로 관리)의 공통 부분 맞추기 (2026-11-28)
# 본문은 손으로 관리하지만, 헤더·휴대폰 메뉴·푸터·빠른 상담·스크립트는 생성기와 똑같이 다시 넣는다.
# 예전에는 이 부분을 따로 고쳐야 해서 한국어 페이지보다 뒤처졌다(푸터 연락처, 서랍 메뉴, '변호사 로그인' 등).
# ---------------------------------------------------------------------------
def en_hand_b():
    pages = {"en-about.html": ("about", "about.html"), "en-practice.html": ("practice", "practice.html"),
             "en-contact.html": ("contact", "contact.html")}
    pages.update({"en-" + HUBS[k]["slug"]: ("practice", HUBS[k]["slug"]) for k in HUB_ORDER})
    return pages


def sync_en_hand_b(t, out_dir):
    done = []
    for name, (active, ko) in en_hand_b().items():
        path = os.path.join(out_dir, name)
        with open(path, encoding="utf-8") as f:
            s = f.read()
        form_href = "#form" if name == "en-contact.html" else "en-contact.html#form"
        for pat, rep in (
            (r'<header class="site-header site-header--b site-header--en" data-header>.*?\n<main id="main">',
             header_en_b(active, ko, name) + '<main id="main">'),
            (r'<footer class="site-footer site-footer--b">.*?<nav class="mbar".*?</nav>\n', footer_en_b("", form_href)),
            (r'(?:<a class="mock-tag"[^\n]*\n)?<script src="\.\./assets/mockup\.js"></script>.*\Z', end(t, "")),
        ):
            s, n = re.subn(pat, lambda m: rep, s, count=1, flags=re.S)
            if n != 1:
                raise SystemExit("%s: 공통 부분(%s…)을 찾지 못했습니다" % (name, pat[:40]))
        s = re.sub(r'\s*<p class="mock-memo".*?</p>', "", s, flags=re.S)
        s = s.replace(" (Design mockup)", "")
        s = nobr_html(s)
        with open(path, "w", encoding="utf-8") as f:
            f.write(s)
        done.append(os.path.relpath(path, ROOT))
    return done


def main():
    written = []
    for t in THEMES.values():
        out_dir = os.path.join(ROOT, t["key"])
        jobs = [(name, fn) for name, fn in PAGES]
        jobs += [(HUBS[k]["slug"], (lambda key: (lambda th: page_hub(th, key)))(k)) for k in HUB_ORDER]
        jobs += [(POLICY_FILES[k], (lambda kind: (lambda th: page_policy(th, kind)))(k)) for k in POLICY_FILES]
        jobs += [(policy_href(k, True), (lambda kind: (lambda th: page_policy_en(th, kind)))(k)) for k in POLICY_FILES]
        if t["key"] == "b":
            jobs.append(("index.html", page_home_b))  # B 홈은 생성기로 만든다(A 홈은 손으로 관리)
            jobs.append(("en-media.html", page_en_media_b))  # 영문 미디어: 확인된 KBS 출연만 (content.py KBS)
        CURRENT["theme"] = t
        for name, fn in jobs:
            CURRENT["name"] = name
            path = os.path.join(out_dir, name)
            with open(path, "w", encoding="utf-8") as f:
                f.write(mark_en_eyebrows(nobr_html(fn(t))))
            written.append(os.path.relpath(path, ROOT))
        if t["key"] == "b":
            CURRENT["name"] = None
            written += sync_en_hand_b(t, out_dir)
    written.append(write_covers_js())
    print("%d files written:" % len(written))
    for w in written:
        print("  " + w)


if __name__ == "__main__":
    main()
