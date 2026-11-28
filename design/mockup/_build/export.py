# -*- coding: utf-8 -*-
"""Vercel 배포용 폴더 만들기 (외부 라이브러리 없음, Python 3.9+).

실행: python3 design/mockup/_build/export.py [--cover URL] [--a URL] [--b URL]

design/mockup/dist/ 아래에 사이트 3개를 만든다. 원본 시안 폴더는 건드리지 않는다.
  vk-proposal/    표지(두 시안 비교) + 글쓰기 화면
  vk-proposal-a/  시안 A (주소 첫 화면이 홈) + 글쓰기 화면(/write)
  vk-proposal-b/  시안 B + 글쓰기 화면(/write)
폴더 이름이 그대로 Vercel 프로젝트 이름이 된다.

글쓰기 화면을 시안 사이트마다 같은 주소 안에 넣는 이유: 로그인 정보는 사이트 주소마다 따로 저장된다.
푸터 '변호사 로그인'으로 같은 사이트의 /write 에 로그인해야, 그 사이트를 볼 때 글쓰기 버튼(editbar.js)이 나타난다.

정식 공개: python3 design/mockup/_build/export.py --launch https://실제도메인  (아래 export_launch 참고)

발표용으로 바꾸는 것
- 시안 사이트에서 '시안' 배지, 시안 메모, '상세 화면 예시' 표시, 히어로 영상 안내 문구를 숨긴다.
  ('확인 필요' 표시, 푸터의 '디자인 시안' 한 줄, 상담 신청서의 '전송되지 않음' 안내는 남긴다.)
- 서로를 가리키는 링크(표지 ↔ 시안)를 배포 주소로 바꾼다. 시안 푸터의 '변호사 로그인'은 같은 사이트의 /write 로,
  표지의 '글쓰기 화면 보기'는 시안 A의 /write 로 보낸다.
- 모든 응답에 X-Robots-Tag: noindex 헤더를 붙이고, 주소에서 .html을 뺀다(cleanUrls).
- 보안 헤더(CSP, Referrer-Policy, X-Content-Type-Options, Permissions-Policy)를 붙인다. 아래 CSP_BASE 참고.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
NAMES = {"cover": "vk-proposal", "a": "vk-proposal-a", "b": "vk-proposal-b"}

PRESENT_CSS = ("<style>/* 발표용: 시안 배지·메모 숨김 (export.py) */"
               ".mock-tag,.mock-memo,.demo-flag,.hero__caption,.aside-card--memo{display:none!important}</style>\n")

# ---------- 보안 헤더 ----------
# 외부에서 불러오는 것 (모든 페이지·JS를 찾아 본 목록. 새 외부 서비스를 넣으면 여기에 더한다)
#  스크립트: 없음. supabase-js·DOMPurify는 assets/vendor/에 직접 둔다(2026-11-28, SRI integrity 유지).
#          예전처럼 cdn.jsdelivr.net 전체를 허용하면, 페이지에 HTML이 하나라도 끼어들 때 jsdelivr에 올라간
#          아무 스크립트로 CSP를 우회할 수 있다. 버전을 올리면 vendor 파일과 integrity를 함께 바꾼다.
#  글꼴·CSS: cdn.jsdelivr.net (Pretendard), fonts.googleapis.com / fonts.gstatic.com
#  iframe: www.youtube-nocookie.com (영상), www.google.com (상담 안내 지도), challenges.cloudflare.com (스팸 방지 Turnstile, 실제 사이트용)
#          표지(vk-proposal)는 시안 A·B를 미리보기 iframe으로, 글쓰기 화면은 글 미리보기로 A·B의 post를 띄운다.
#  사진: i.ytimg.com (유튜브 표지), Supabase 프로젝트 주소(올린 사진), blob:/data: (글쓰기 화면 미리보기)
#  영상·연결: Supabase 프로젝트 주소 하나만 (assets/config.js 의 supabaseUrl 에서 읽는다. *.supabase.co 전체는 열지 않는다)
# 페이지 안의 인라인 <script>(post.html 의 로딩 표시, 표지의 미리보기 크기 맞춤)는 내용의 sha256 을 계산해 허용한다.
# 인라인 onclick= 같은 속성은 쓰지 않는다 (CSP가 막는다).
def supabase_origin():
    """assets/config.js 의 supabaseUrl (예: https://abcd.supabase.co). 없으면 CSP에서 뺀다."""
    with open(os.path.join(ROOT, "assets", "config.js"), encoding="utf-8") as f:
        m = re.search(r"supabaseUrl:\s*'(https://[a-z0-9-]+\.supabase\.co)'", f.read())
    return m.group(1) if m else "'none'"


SUPABASE = supabase_origin()
CSP_BASE = {
    "default-src": ["'self'"],
    "script-src": ["'self'"],
    "style-src": ["'self'", "'unsafe-inline'", "https://cdn.jsdelivr.net", "https://fonts.googleapis.com"],
    "font-src": ["'self'", "https://cdn.jsdelivr.net", "https://fonts.gstatic.com"],
    "img-src": ["'self'", "data:", "blob:", SUPABASE, "https://i.ytimg.com"],
    "media-src": ["'self'", "blob:", SUPABASE],
    "connect-src": ["'self'", SUPABASE],
    "frame-src": ["'self'", "https://www.youtube-nocookie.com", "https://www.google.com", "https://challenges.cloudflare.com"],
    "object-src": ["'none'"],
    "base-uri": ["'self'"],
    "form-action": ["'self'"],
}
PERMISSIONS = "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
INLINE_SCRIPT = re.compile(r"<script>(.*?)</script>", re.S)


def inline_hashes(dirname):
    """폴더 안 HTML의 인라인 스크립트마다 'sha256-…' 를 만든다 (CSP가 이것만 실행을 허용)."""
    out = set()
    for base, _, files in os.walk(dirname):
        for name in files:
            if name.endswith(".html"):
                for body in INLINE_SCRIPT.findall(read(os.path.join(base, name))):
                    digest = hashlib.sha256(body.encode("utf-8")).digest()
                    out.add("'sha256-%s'" % base64.b64encode(digest).decode("ascii"))
    return sorted(out)


def csp(extra, hashes, frame_ancestors):
    d = {k: list(v) for k, v in CSP_BASE.items()}
    for k, v in extra.items():
        d[k] = d[k] + [x for x in v if x not in d[k]]
    d["script-src"] += hashes
    d["frame-ancestors"] = frame_ancestors
    return "; ".join("%s %s" % (k, " ".join(v)) for k, v in d.items()) + "; upgrade-insecure-requests"


def vercel_json(dirname, key, urls):
    """사이트마다 vercel.json. 시안 페이지는 표지가 iframe으로 띄울 수 있게, 글쓰기 화면은 다른 사이트가 띄우지 못하게."""
    hashes = inline_hashes(dirname)
    sites = [urls["a"], urls["b"]]
    common = [
        {"key": "X-Robots-Tag", "value": "noindex, nofollow"},
        {"key": "Referrer-Policy", "value": "strict-origin-when-cross-origin"},
        {"key": "X-Content-Type-Options", "value": "nosniff"},
        {"key": "Permissions-Policy", "value": PERMISSIONS},
        {"key": "Strict-Transport-Security", "value": "max-age=31536000"},
    ]
    page_frames = sites if key == "cover" else []
    # 시안 페이지를 iframe으로 띄울 수 있는 곳: 표지(미리보기), 세 사이트의 글쓰기 화면(글 미리보기)
    page_ancestors = ["'self'"] + [u for u in (urls["cover"], urls["a"], urls["b"]) if u.rstrip("/") != urls[key]]
    return {
        "cleanUrls": True,
        "trailingSlash": False,
        "headers": [
            {"source": "/(.*)", "headers": common},
            {"source": "/((?!write).*)", "headers": [
                {"key": "Content-Security-Policy", "value": csp({"frame-src": page_frames}, hashes, page_ancestors)}]},
            # 글쓰기 화면: 미리보기로 A·B의 글 화면만 띄우고, 자신은 어디에도 끼워 넣지 못하게
            {"source": "/write(.*)", "headers": [
                {"key": "Content-Security-Policy", "value": csp({"frame-src": sites}, hashes, ["'none'"])},
                {"key": "X-Frame-Options", "value": "DENY"},
                {"key": "Cache-Control", "value": "no-store"}]},
        ],
    }


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)


def must_sub(pattern, repl, s, where, min_count=1):
    new, n = re.subn(pattern, repl, s)
    if n < min_count:
        raise SystemExit("%s: %r 를 찾지 못했습니다" % (where, pattern))
    return new


def reset(dirname):
    """폴더 안의 .vercel(프로젝트 연결 정보)은 남기고 나머지를 지운다."""
    os.makedirs(dirname, exist_ok=True)
    for name in os.listdir(dirname):
        if name == ".vercel":
            continue
        path = os.path.join(dirname, name)
        shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)


def finish(dirname, key, urls):
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(dirname, "assets"))
    write(os.path.join(dirname, "vercel.json"), json.dumps(vercel_json(dirname, key, urls), ensure_ascii=False, indent=2) + "\n")


def export_site(key, urls):
    src = os.path.join(ROOT, key)
    out = os.path.join(DIST, NAMES[key])
    reset(out)
    pages = sorted(f for f in os.listdir(src) if f.endswith(".html"))
    for name in pages:
        s = read(os.path.join(src, name))
        where = "%s/%s" % (key, name)
        s = must_sub(r'(href|src)="\.\./assets/', r'\1="assets/', s, where)
        s = must_sub(r'href="\.\./write\.html"', 'href="write"', s, where)
        s = must_sub(r'href="\.\./index\.html"', 'href="%s/"' % urls["cover"], s, where, 0)
        if "../" in s.replace("://", ""):
            raise SystemExit("%s: 바꾸지 못한 상위 폴더 링크가 남았습니다" % where)
        s = must_sub(r"</head>", PRESENT_CSS + "</head>", s, where)
        # 사이트 안 링크에서 .html 을 미리 뺀다(cleanUrls). 빼지 않으면 누를 때마다 308 리다이렉트가 한 번 더 걸린다.
        s = re.sub(r'href="index\.html(?=[?#"])', 'href="/', s)
        s = re.sub(r'href="([a-z0-9-]+)\.html(?=[?#"])', r'href="\1', s)
        write(os.path.join(out, name), s)
    shutil.copy(os.path.join(src, "style.css"), os.path.join(out, "style.css"))
    write(os.path.join(out, "write.html"), write_page(urls, urls["cover"] + "/"))
    finish(out, key, urls)
    return out, len(pages)


def write_page(urls, cover_href):
    """글쓰기 화면. 표지와 시안 사이트 어디에 두어도 링크가 맞도록 다른 사이트 링크는 절대 주소로 바꾼다."""
    w = read(os.path.join(ROOT, "write.html"))
    w = must_sub(r'href="index\.html"', 'href="%s"' % cover_href, w, "write.html")
    for key in ("a", "b"):
        w = must_sub(r'href="%s/index\.html"' % key, 'href="%s/"' % urls[key], w, "write.html")
        w = must_sub(r'href="%s/([a-z-]+)\.html(#[a-z-]+)?"' % key, r'href="%s/\1\2"' % urls[key], w, "write.html", 0)
    return w


def export_cover(urls):
    out = os.path.join(DIST, NAMES["cover"])
    reset(out)
    s = read(os.path.join(ROOT, "index.html"))
    for key in ("a", "b"):
        s = must_sub(r'src="%s/index\.html\?embed"' % key, 'src="%s/?embed"' % urls[key], s, "index.html")
        s = must_sub(r'href="%s/index\.html"' % key, 'href="%s/"' % urls[key], s, "index.html")
        s = must_sub(r'href="%s/([a-z-]+)\.html"' % key, r'href="%s/\1"' % urls[key], s, "index.html")
    # 표지의 '글쓰기 화면 보기'는 시안 A 안의 글쓰기 화면으로: 로그인한 뒤 A를 보면 글쓰기 버튼이 보인다
    s = must_sub(r'href="write\.html"', 'href="%s/write"' % urls["a"], s, "index.html")
    write(os.path.join(out, "index.html"), s)
    write(os.path.join(out, "write.html"), write_page(urls, "/"))
    finish(out, "cover", urls)
    return out


# ---------- 정식 공개용 (--launch) ----------
# 시안 B를 실제 도메인으로 공개할 때 쓴다. 결과는 dist/launch/ 한 곳. 발표용과 다른 점:
#  - 검색엔진 차단(noindex 메타, X-Robots-Tag 헤더)을 뺀다.
#  - canonical·og·hreflang·구조화 데이터의 Vercel 주소(build.py SITE_BASE)를 실제 도메인으로 바꾼다.
#  - 표지·다른 시안을 띄우는 iframe 허용(frame-ancestors)을 뺀다.
#  - '확인 필요'/'to confirm' 표시가 하나라도 남아 있으면 어느 페이지에 몇 개인지 보여 주고 멈춘다.
#    변호사님께 확인받아 content.py·build.py·손으로 관리하는 영문 페이지에 채운 뒤 다시 실행한다.
TBD_MARK = re.compile(r'확인 필요|to confirm|20__|____', re.I)
DEMO_BASE = "https://vk-proposal-b.vercel.app"


def export_launch(domain, check_only=False):
    src = os.path.join(ROOT, "b")
    pages = sorted(f for f in os.listdir(src) if f.endswith(".html"))
    left = []
    for name in pages:
        n = len(TBD_MARK.findall(read(os.path.join(src, name))))
        if n:
            left.append((name, n))
    if left:
        print("공개할 수 없습니다. 아직 '확인 필요' 표시가 남은 페이지:")
        for name, n in left:
            print("  b/%-38s %d곳" % (name, n))
        raise SystemExit(1)
    if check_only:
        print("확인 필요 표시 없음. 공개 빌드를 만들 수 있습니다.")
        return None
    out = os.path.join(DIST, "launch")
    reset(out)
    for name in pages:
        s = read(os.path.join(src, name))
        where = "b/%s" % name
        s = must_sub(r'(href|src)="\.\./assets/', r'\1="assets/', s, where)
        s = must_sub(r'href="\.\./write\.html"', 'href="write"', s, where)
        s = must_sub(r'<meta name="robots" content="noindex, nofollow">\n', "", s, where)
        s = s.replace(DEMO_BASE, domain)
        s = re.sub(r'href="index\.html(?=[?#"])', 'href="/', s)
        s = re.sub(r'href="([a-z0-9-]+)\.html(?=[?#"])', r'href="\1', s)
        if "../" in s.replace("://", "") or "vercel.app" in s:
            raise SystemExit("%s: 바꾸지 못한 링크나 시연 주소가 남았습니다" % where)
        write(os.path.join(out, name), s)
    shutil.copy(os.path.join(src, "style.css"), os.path.join(out, "style.css"))
    write(os.path.join(out, "write.html"), write_page({"cover": domain, "a": domain, "b": domain}, domain + "/"))
    # 주의: assets/config.js 의 sites(글쓰기 화면이 '홈'을 찾는 주소)도 실제 도메인으로 바꿔야 글쓰기 버튼이 그 사이트에 맞게 동작한다
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(out, "assets"))
    vj = vercel_json(out, "b", {"cover": domain, "a": domain, "b": domain})
    for rule in vj["headers"]:
        rule["headers"] = [h for h in rule["headers"] if h["key"] != "X-Robots-Tag"]
        for h in rule["headers"]:
            if h["key"] == "Content-Security-Policy":
                h["value"] = re.sub(r"frame-ancestors [^;]+", "frame-ancestors 'self'" if rule["source"] != "/write(.*)" else "frame-ancestors 'none'", h["value"])
                h["value"] = re.sub(r"frame-src ([^;]*?) https://vk-proposal[^;]*", r"frame-src \1", h["value"])
    write(os.path.join(out, "vercel.json"), json.dumps(vj, ensure_ascii=False, indent=2) + "\n")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for key in ("cover", "a", "b"):
        ap.add_argument("--" + key, default="https://%s.vercel.app" % NAMES[key], help="%s 사이트 주소" % NAMES[key])
    ap.add_argument("--launch", metavar="DOMAIN", help="정식 공개용 시안 B 빌드 (예: https://vincentkimlaw.com). '확인 필요'가 남으면 멈춘다")
    ap.add_argument("--check", action="store_true", help="--launch 와 함께: 만들지 않고 '확인 필요' 남은 곳만 확인")
    args = ap.parse_args()
    if args.launch:
        out = export_launch(args.launch.rstrip("/"), args.check)
        if out:
            print("공개용", out)
        return
    urls = {k: getattr(args, k).rstrip("/") for k in ("cover", "a", "b")}
    print("표지  ", export_cover(urls))
    for key in ("a", "b"):
        out, n = export_site(key, urls)
        print("시안 %s" % key.upper(), out, "(%d쪽)" % n)
    print("주소:", json.dumps(urls, ensure_ascii=False))


if __name__ == "__main__":
    main()
