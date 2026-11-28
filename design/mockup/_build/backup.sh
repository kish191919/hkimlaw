#!/usr/bin/env bash
# 시연판·운영 Supabase 백업 (데이터베이스 + 사진·영상 저장소)
#
# 무료 요금제에는 자동 백업이 없다. 이 스크립트를 정기적으로(예: 매주) 직접 돌린다.
# 백업에는 상담 신청(개인정보)이 들어 있으므로 저장소(git) 밖, 암호가 걸린 곳에 둔다.
#
# 필요한 것: pg_dump(데이터베이스 서버와 같거나 높은 버전. 대시보드 → Settings → Infrastructure 에서 확인), python3
# 환경 변수 (파일에 적지 말고 실행할 때만 넣는다):
#   SUPABASE_DB_URL            대시보드 → Connect → Session pooler 의 연결 문자열 (비밀번호 포함)
#   SUPABASE_URL               https://<ref>.supabase.co
#   SUPABASE_SERVICE_ROLE_KEY  대시보드 → Project Settings → API Keys 의 service_role(secret) 키
#   VK_BACKUP_DIR              (선택) 백업을 둘 곳. 기본 ~/vk-backups
#
# 사용: SUPABASE_DB_URL=... SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=... bash _build/backup.sh
# 결과: ~/vk-backups/2026-11-28_1030/
#         db.dump          public·private 스키마의 구조와 데이터 (pg_restore 로 되살린다)
#         db-schema.sql    구조만 글자로 (읽어 보기용)
#         auth.dump        계정 데이터 (auth.users·auth.identities)
#         storage/post-images/...   저장소 파일
#         storage-files.txt         저장소 파일 목록
# 되살리는 법은 _build/supabase/README.md '백업과 되살리기'.
set -euo pipefail

die() { echo "백업 중단: $*" >&2; exit 1; }

: "${SUPABASE_DB_URL:?SUPABASE_DB_URL 이 필요합니다}"
: "${SUPABASE_URL:?SUPABASE_URL 이 필요합니다}"
: "${SUPABASE_SERVICE_ROLE_KEY:?SUPABASE_SERVICE_ROLE_KEY 가 필요합니다}"
export SUPABASE_URL SUPABASE_SERVICE_ROLE_KEY

BASE="${VK_BACKUP_DIR:-$HOME/vk-backups}"
# 백업 폴더가 git 저장소 안이면 멈춘다 (개인정보·비밀 값이 실수로 올라가지 않게). 아직 없는 폴더면 있는 가장 가까운 위 폴더로 본다
CHECK="$BASE"
while [ ! -d "$CHECK" ]; do CHECK="$(dirname "$CHECK")"; done
if git -C "$CHECK" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  die "$BASE 는 git 저장소 안입니다. 저장소 밖 폴더를 VK_BACKUP_DIR 로 지정하세요."
fi
command -v pg_dump >/dev/null || die "pg_dump 가 없습니다 (macOS: brew install libpq && brew link --force libpq)"
command -v python3 >/dev/null || die "python3 가 없습니다"
mkdir -p "$BASE"
BASE="$(cd "$BASE" && pwd -P)"

OUT="$BASE/$(date +%Y-%m-%d_%H%M)"
[ -e "$OUT" ] && die "$OUT 이 이미 있습니다. 1분 뒤 다시 실행하세요."
umask 077
mkdir -p "$OUT/storage"
echo "백업 위치: $OUT"

# ---------- 1) 데이터베이스 ----------
# public: 글·편집자·고친 기록·상담 신청 / private: 편집자 확인 함수·트리거 함수·IP 비밀 값
# 권한(GRANT·REVOKE)도 함께 담는다. 빼면 되살린 뒤 방문자에게 숨긴 칸이 다시 보인다.
# auth: 계정(auth.users·auth.identities)의 데이터만. 편집자 표가 계정 ID 를 가리키므로 새 프로젝트로 옮길 때 필요하다.
#   비밀번호는 해시로만 들어 있다. 2단계 인증 비밀 값(auth.mfa_factors)은 넣지 않는다 → 되살린 뒤 인증 앱을 다시 등록한다.
# storage 스키마(파일 목록·저장소 정책)는 Supabase 가 관리하므로 넣지 않는다. 파일은 2) 에서 따로 받는다.
echo "1/2 데이터베이스 내려받는 중…"
pg_dump "$SUPABASE_DB_URL" --schema=public --schema=private --no-owner \
  --format=custom --file="$OUT/db.dump"
pg_dump "$SUPABASE_DB_URL" --schema=public --schema=private --no-owner \
  --schema-only --file="$OUT/db-schema.sql"
pg_dump "$SUPABASE_DB_URL" --data-only --table=auth.users --table=auth.identities \
  --format=custom --file="$OUT/auth.dump"

# ---------- 2) 저장소 (post-images) ----------
echo "2/2 사진·영상 파일 내려받는 중…"
python3 -I - "$OUT/storage" <<'PY'
import json, os, sys, urllib.parse, urllib.request

out = sys.argv[1]
base = os.environ["SUPABASE_URL"].rstrip("/")
key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
bucket = "post-images"
H = {"apikey": key, "Authorization": "Bearer " + key}

def call(url, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=dict(H, **({"Content-Type": "application/json"} if data else {})),
                                 method="POST" if data else "GET")
    return urllib.request.urlopen(req, timeout=120)

def walk(prefix):
    offset = 0
    while True:
        with call(f"{base}/storage/v1/object/list/{bucket}",
                  {"prefix": prefix, "limit": 1000, "offset": offset, "sortBy": {"column": "name", "order": "asc"}}) as r:
            items = json.load(r)
        for it in items:
            path = (prefix + "/" if prefix else "") + it["name"]
            if it.get("id") is None:      # 폴더
                yield from walk(path)
            else:
                yield path
        if len(items) < 1000:
            return
        offset += 1000

paths = list(walk(""))
with open(os.path.join(os.path.dirname(out), "storage-files.txt"), "w") as f:
    f.write("\n".join(paths) + ("\n" if paths else ""))

root = os.path.realpath(os.path.join(out, bucket))
fails = 0
for p in paths:
    dest = os.path.realpath(os.path.join(root, p))
    if not dest.startswith(root + os.sep):   # 이상한 경로(../)는 건너뛴다
        print("  건너뜀:", p); fails += 1; continue
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    try:
        with call(f"{base}/storage/v1/object/{bucket}/" + urllib.parse.quote(p)) as r, open(dest, "wb") as f:
            while True:
                b = r.read(1 << 20)
                if not b: break
                f.write(b)
    except Exception as e:
        print("  실패:", p, e); fails += 1
print(f"  파일 {len(paths) - fails}개 받음" + (f", {fails}개 실패" if fails else ""))
sys.exit(1 if fails else 0)
PY

echo "끝. $OUT"
echo "이 폴더에는 개인정보(상담 신청)가 들어 있습니다. 암호가 걸린 저장 장치·클라우드에 옮기고, 오래된 백업은 지우세요."
