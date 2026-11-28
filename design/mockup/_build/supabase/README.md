# Supabase: 적용 순서와 운영

글쓰기 화면(`write.html` + `assets/admin.js`)과 상담 신청서가 쓰는 데이터베이스입니다. 앞으로는 `migrations/` 가 기준입니다(`schema.sql` 은 002까지의 상태로 두고 고치지 않습니다).

| 파일 | 내용 |
|---|---|
| `schema.sql` | 새 프로젝트의 첫 상태 (= 002까지 적용한 상태) |
| `migrations/002_review_workflow.sql` | 검토·승인, 휴지통, 고친 기록 (시연판에 이미 적용됨) |
| `migrations/003_security_hardening.sql` | 2단계 인증 필수, 발행된 글은 승인자만, 휴지통·파일 지우기 제한, 숨긴 칸, 고친 기록 180일 보관 |
| `migrations/004_inquiries.sql` | 상담 신청 표와 `submit_inquiry` 함수, 12개월 보관 |
| `functions/notify-inquiry/` | (선택) 새 상담 신청 알림 메일 |
| `../backup.sh` | 백업 (데이터베이스 + 사진·영상) |

- 새 프로젝트: `schema.sql` → `seed.sql`(필요하면) → 003 → 004
- 지금 시연판: 003 → 004

모두 대시보드 → SQL Editor 에 파일 내용을 통째로 붙여 넣고 Run 합니다. 여러 번 실행해도 됩니다.

## 적용 순서 (지금 시연판)

1. **백업**: `_build/backup.sh` 를 한 번 돌립니다(아래 '백업과 되살리기').
2. **대시보드 → Authentication 설정** (코드로는 못 바꿉니다)
   1. Sign In / Providers → Email → **Allow new users to sign up 끄기**. 지금은 누구나 가입할 수 있습니다. 편집자 계정은 Users → Add user 로만 만듭니다.
      - 이미 생긴 모르는 계정 확인: `select u.email, u.created_at from auth.users u left join public.editors e on e.user_id = u.id where e.user_id is null;` → Users 에서 지웁니다.
   2. Multi-Factor → **TOTP(인증 앱) 켜짐** 확인 (기본으로 켜져 있음). 꺼져 있으면 로그인 뒤 등록 화면에서 오류가 납니다.
   3. Sign In / Providers → Email → 비밀번호: **최소 12자**, 영문 대소문자·숫자·기호 요구. 지금 비밀번호가 규칙보다 짧으면 Users 에서 바꿉니다.
   4. **Leaked password protection**(유출된 비밀번호 막기) 켜기. Pro 요금제부터 됩니다. 무료 요금제에서는 위 3)의 긴 비밀번호로 대신합니다.
   5. Rate Limits: 로그인·토큰 확인 횟수를 낮춥니다(예: sign-in/sign-up 5분에 IP 당 10회, token verifications 5분에 30회). 글쓰기 화면의 '여러 번 실패하면 잠시 막기'는 그 브라우저에서만 막는 것이라, 실제로 막는 곳은 여기입니다.
   6. CAPTCHA(Attack Protection): **지금은 켜지 마세요.** 켜면 로그인할 때 CAPTCHA 토큰을 보내야 하는데 글쓰기 화면에 아직 그 기능이 없어 로그인이 안 됩니다. 실제 구축 때 hCaptcha·Cloudflare Turnstile 화면과 함께 켭니다.
   7. (Pro) Sessions → 비활성 시간 제한(예: 8시간)과 최대 로그인 시간(예: 7일)을 정하면 오래된 로그인이 서버에서도 끝납니다.
3. **새 글쓰기 화면 배포**: 2단계 인증 화면이 든 `write.html`·`assets/admin.js`·`assets/admin.css`·`assets/config.js` 를 A·B·표지 사이트에 먼저 배포합니다.
4. **003 실행** → 결과 창에 오류가 없는지 확인. `pg_cron` 알림이 나오면 7번.
5. **004 실행**.
6. **각 편집자가 다시 로그인**: 비밀번호 다음에 인증 앱 등록 화면(QR 코드)이 나옵니다. Google Authenticator 등으로 찍고 6자리를 넣으면 끝. 시연용 `agency` 계정도 등록해야 합니다(여럿이 쓰면 한 휴대폰에만 등록되는 점에 주의).
7. **pg_cron**: Database → Extensions 에서 `pg_cron` 을 켜고, 003·004 맨 아래 `do $$ … $$` 부분만 다시 실행합니다. 확인: `select jobname, schedule from cron.job;`
8. (선택) 상담 신청 알림 메일: 아래 '알림 메일'.

### 003 을 실행하면 바로 생기는 일

- 지금 로그인해 있는 편집자는 **쓰기 권한을 잃습니다**(비밀번호만 확인한 로그인이라서). 새 화면에서 다시 로그인해 인증 앱을 등록하면 됩니다. 쓰던 글은 브라우저에 보관되어 있습니다.
- 작성자(author)는 발행된 글(예약 글 포함)을 고치거나 사이트에서 내릴 수 없습니다. 화면에서는 '열어 보기'만 됩니다. 고칠 점은 승인자(변호사님)가 고칩니다.
- 작성자는 **자기가 쓴, 발행되지 않은 글만** 휴지통에 넣고 되살리고 영구 삭제합니다. 승인자는 모든 글.
- 사진·영상 파일은 올린 사람 본인이나 승인자만 지울 수 있습니다. 작성자가 다른 분이 올린 사진을 본문에서 빼면 파일은 저장소에 남습니다(용량만 조금 차지).
- 로그인한 일반 계정에도 방문자와 같은 칸만 보입니다(글쓴이 계정 ID·검토자·client_key 숨김). 편집자 화면은 그대로 동작합니다.

## 계정 관리

- 편집자 추가: Authentication → Users → Add user(이메일·비밀번호, Auto confirm) → SQL:
  `insert into public.editors (user_id, display_name, role) select id, '김형걸 변호사', 'approver' from auth.users where email = '…';`
- 로그인 칸에는 이메일 전체를 넣습니다. `assets/config.js` 는 누구나 볼 수 있으므로 실제 이메일을 적지 않습니다. `loginDomain` 은 시연용 `agency`(→ agency@example.com)만을 위한 것입니다.
- **휴대폰을 잃어버렸거나 인증 앱을 지웠을 때**: Authentication → Users → 그 계정 → MFA factors 에서 지우거나, SQL: `delete from auth.mfa_factors where user_id = (select id from auth.users where email = '…');` 다음 로그인 때 다시 등록 화면이 나옵니다. 본인 확인을 한 뒤에만 지웁니다.
- 로그아웃 버튼은 그 계정의 **모든 기기**를 로그아웃시킵니다(이미 받은 접속 토큰은 길게는 1시간 남을 수 있음). 60분 자동 로그아웃은 그 브라우저만 끊습니다. 로그아웃할 때 그 컴퓨터에 보관된 쓰던 글을 지울지 묻습니다.

## 고친 기록 (post_revisions)

- 글을 고치거나 지우기 직전의 모습이 남습니다. 180일이 지나면 매일 자동으로 지웁니다(`private.purge_old_revisions`, pg_cron). 직접: `select private.purge_old_revisions(180);`
- 영구 삭제한 글의 기록을 바로 모두 지우기(예: 의뢰인이 삭제를 요청한 사례 글): 승인자가 글쓰기 화면에서 `sb.rpc('purge_post_revisions', { p_post_id: 123 })`, 또는 SQL Editor 에서 `delete from public.post_revisions where post_id = 123;`
- 실수로 영구 삭제한 글은 기록에서 찾을 수 있습니다: `select changed_at, row_data->>'title' from public.post_revisions where op = 'DELETE' order by changed_at desc;`

## 상담 신청 (004)

- 사이트의 상담 신청서는 `sb.rpc('submit_inquiry', { p: {…} })` 로만 보냅니다. 방문자는 표를 직접 읽거나 쓸 수 없습니다. 받는 키·오류 코드는 `004_inquiries.sql` 맨 위에 있습니다.
- 막는 것: 필수 칸·길이·형식 확인, 개인정보 동의·국외 이전 동의(한국 거주·+82 번호), 숨은 칸(website)에 값이 있으면 저장하지 않음, 같은 곳에서 1시간 5건·전체 1시간 200건.
- IP 는 저장하지 않고, DB 안에서만 만든 비밀 값과 섞은 해시(`ip_hash`)만 남깁니다.
- 보는 곳: 글쓰기 화면 왼쪽 **상담 신청함**(승인자만). 12개월이 지난 신청은 매일 자동으로 지웁니다(`private.purge_old_inquiries`).

### 알림 메일 (선택, Resend)

메일에는 접수 시각과 분야만 넣고, 이름·연락처·내용은 넣지 않습니다(글쓰기 화면 주소만).

1. Resend 가입 → 보내는 도메인 인증 → API 키 만들기.
2. 대시보드 → Edge Functions → Secrets 에 넣기(터미널 기록에 남지 않게 대시보드에서):
   `RESEND_API_KEY`, `NOTIFY_TO`(받는 주소, 여럿이면 쉼표), `NOTIFY_FROM`(인증한 도메인의 주소), `WRITE_URL`(예: `https://사이트주소/write`), `WEBHOOK_SECRET`(길고 무작위한 값, 예: `openssl rand -hex 32`)
3. 배포(`_build` 폴더에서): `supabase functions deploy notify-inquiry --project-ref <ref> --no-verify-jwt`
   (`--no-verify-jwt`: Webhook 은 로그인 토큰 대신 `x-webhook-secret` 헤더로 확인합니다. 헤더가 맞지 않으면 403)
4. 대시보드 → Database → Webhooks → Create: 표 `public.inquiries`, 이벤트 **Insert**, 종류 Supabase Edge Functions → `notify-inquiry`, 방법 POST, HTTP 헤더 `x-webhook-secret: <2의 값>`.
5. 사이트에서 시험 신청 → 메일 확인 → 상담 신청함에서 시험 신청을 처리함으로 표시(또는 SQL 로 지우기).

## 백업과 되살리기

**무료 요금제에는 자동 백업이 없고, 7일 동안 사용이 없으면 프로젝트가 일시 정지됩니다**(정지되면 사이트는 정적 시안 내용으로 돌아가고, 대시보드에서 다시 켤 수 있습니다). Pro 요금제는 매일 자동 백업(7일 보관)이 됩니다. 어느 쪽이든 직접 백업을 정기적으로(예: 매주, 큰 작업 전) 받아 둡니다.

```sh
SUPABASE_DB_URL='postgresql://…'  SUPABASE_URL='https://<ref>.supabase.co'  SUPABASE_SERVICE_ROLE_KEY='…' \
  bash _build/backup.sh        # 기본 ~/vk-backups/날짜_시각/ 에 저장. 저장소(git) 안 폴더는 거부
```

- `SUPABASE_DB_URL`: 대시보드 → Connect → Session pooler 연결 문자열. 서비스 키와 함께 **절대 파일·저장소에 적지 않습니다.**
- 백업 폴더에는 상담 신청(개인정보)과 계정 정보(비밀번호 해시)가 들어 있습니다. 암호가 걸린 곳에 두고 오래된 것은 지웁니다.

### 새 프로젝트로 되살리기

1. 새 Supabase 프로젝트를 만들고 위 '대시보드 → Authentication 설정'을 똑같이 합니다.
2. 계정: `pg_restore --data-only --no-owner -d "$NEW_DB_URL" auth.dump`
   (Supabase 가 auth 스키마 쓰기를 막아 실패하면, 같은 이메일로 계정을 다시 만든 뒤 `editors.user_id`·`posts.author_id` 를 새 ID 로 바꿉니다. 공식 문서 'Migrating between projects' 참고)
3. 글·편집자·상담 신청: `pg_restore --no-owner -d "$NEW_DB_URL" db.dump` ('schema "public" already exists' 같은 알림은 괜찮습니다)
4. 저장소: `schema.sql` 의 '사진·영상 저장소' 부분과 `003` 의 저장소 정책 부분을 SQL Editor 에서 실행 → 백업의 `storage/post-images/uploads` 폴더를 대시보드 Storage → `post-images` 버킷에 폴더째 올립니다(경로 그대로 `uploads/…`).
5. 주소가 바뀌었으면 본문 속 사진 주소를 바꿉니다:
   `update public.posts set body_html = replace(body_html, 'https://<옛 ref>.supabase.co', 'https://<새 ref>.supabase.co'), cover_url = replace(cover_url, 'https://<옛 ref>.supabase.co', 'https://<새 ref>.supabase.co');`
6. `assets/config.js` 의 주소·공개 키를 새 프로젝트 값으로 바꾸고 배포합니다. pg_cron 을 켜고 003·004 맨 아래 부분을 다시 실행합니다.
7. 편집자는 다시 로그인해 인증 앱을 새로 등록합니다(2단계 인증 비밀 값은 백업하지 않습니다).

같은 프로젝트에서 글 한두 편만 되살릴 때는 백업보다 '고친 기록'(위)을 쓰는 편이 쉽습니다.
