# -*- coding: utf-8 -*-
"""시안 B를 Vercel Git 연동으로 배포할 때 Vercel 서버에서 실행하는 빌드 (외부 라이브러리 없음, Python 3.9+).

Vercel 프로젝트(vk-proposal-b) 설정:
  Root Directory   design/mockup
  Framework        Other
  Build Command    python3 _build/vercel_b.py
  Output Directory (비워 둔다. 이 스크립트가 .vercel/output 을 만든다)

왜 따로 있나: export.py 는 dist/vk-proposal-b/vercel.json 을 빌드할 때마다 새로 만든다(CSP에 인라인 스크립트 해시가 들어감).
Vercel은 vercel.json 을 빌드 전에 읽기 때문에 빌드 중에 생긴 vercel.json 은 무시된다.
그래서 export.py 로 B를 만든 뒤, 그 vercel.json 의 헤더·cleanUrls·trailingSlash 를
Vercel Build Output API(.vercel/output/config.json)로 옮긴다. Vercel은 빌드가 끝난 뒤 이 폴더를 그대로 배포한다.
로컬에서 실행해도 된다(결과: design/mockup/.vercel/output, .gitignore 에 들어 있음).
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export  # noqa: E402

OUTPUT = os.path.join(export.ROOT, ".vercel", "output")


def routes(cfg):
    out = []
    # 헤더: vercel.json 의 source(path-to-regexp)는 여기 쓰는 모양이 정규식과 같다: /(.*), /((?!write).*), /write(.*)
    for rule in cfg["headers"]:
        out.append({"src": "^%s$" % rule["source"],
                    "headers": {h["key"]: h["value"] for h in rule["headers"]},
                    "continue": True})
    if cfg.get("cleanUrls"):
        # /about.html, /index.html → /about, /  (vercel.json cleanUrls 와 같은 영구 이동)
        out.append({"src": "^/(?:(.+)/)?index(?:\\.html)?/?$", "headers": {"Location": "/$1"}, "status": 308})
        out.append({"src": "^/(.*)\\.html/?$", "headers": {"Location": "/$1"}, "status": 308})
    if cfg.get("trailingSlash") is False:
        out.append({"src": "^/(.+)/$", "headers": {"Location": "/$1"}, "status": 308})
    out.append({"handle": "filesystem"})
    return out


def main():
    urls = {k: "https://%s.vercel.app" % export.NAMES[k] for k in ("cover", "a", "b")}
    site, n = export.export_site("b", urls)
    with open(os.path.join(site, "vercel.json"), encoding="utf-8") as f:
        cfg = json.load(f)

    shutil.rmtree(OUTPUT, ignore_errors=True)
    static = os.path.join(OUTPUT, "static")
    shutil.copytree(site, static, ignore=shutil.ignore_patterns("vercel.json", ".vercel"))

    # cleanUrls: about.html 을 /about 주소로 내보낸다 (index.html 은 / 로 그대로)
    overrides = {}
    if cfg.get("cleanUrls"):
        for base, _, files in os.walk(static):
            for name in files:
                rel = os.path.relpath(os.path.join(base, name), static).replace(os.sep, "/")
                if rel.endswith(".html") and not rel.endswith("index.html"):
                    overrides[rel] = {"path": rel[:-5], "contentType": "text/html; charset=utf-8"}

    config = {"version": 3, "routes": routes(cfg), "overrides": overrides}
    export.write(os.path.join(OUTPUT, "config.json"), json.dumps(config, ensure_ascii=False, indent=2) + "\n")
    print("시안 B", site, "(%d쪽) →" % n, OUTPUT)


if __name__ == "__main__":
    main()
