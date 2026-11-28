-- =====================================================================
-- 002 · 검토·승인 절차, 휴지통, 고친 기록, 데이터베이스 안전장치
-- 대상: 지금 운영 중인 시연판 DB (예전 _build/supabase/schema.sql 상태)
-- 결과: 새 _build/supabase/schema.sql 과 같은 상태
-- 여러 번 실행해도 됩니다 (이미 바뀐 부분은 건너뜀). Supabase 대시보드 → SQL Editor 에 통째로 붙여 넣고 Run.
--
-- 순서 주의: 공개 사이트(assets/live.js)를 새 버전으로 먼저 배포한 뒤 이 파일을 실행하세요.
--  새 live.js 는 예전 DB·새 DB 둘 다에서 동작하지만, 예전 live.js 는 select('*') 를 써서
--  이 마이그레이션 뒤에는 방문자 화면의 글 상세가 읽히지 않습니다(숨긴 칸 때문).
-- =====================================================================
begin;

-- ---------- 편집자 역할 ----------
alter table public.editors add column if not exists role text not null default 'author';
alter table public.editors drop constraint if exists editors_role_check;
alter table public.editors add constraint editors_role_check check (role in ('author', 'approver'));
comment on column public.editors.role is 'author: 쓰기·검토 요청, approver: 승인·발행 (변호사님)';

create or replace function private.is_approver()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (select 1 from public.editors e where e.user_id = (select auth.uid()) and e.role = 'approver');
$$;
revoke all on function private.is_approver() from public;
grant execute on function private.is_approver() to anon, authenticated;

-- ---------- 글: 새 칸 ----------
alter table public.posts add column if not exists author_name text;
alter table public.posts add column if not exists reviewed_by uuid references auth.users (id) on delete set null;
alter table public.posts add column if not exists reviewed_at timestamptz;
alter table public.posts add column if not exists case_consent_at timestamptz;
alter table public.posts add column if not exists case_consent_by uuid references auth.users (id) on delete set null;
alter table public.posts add column if not exists client_key uuid;
alter table public.posts add column if not exists deleted_at timestamptz;
alter table public.posts add column if not exists body_text text generated always as (
  left(regexp_replace(regexp_replace(body_html, '<[^>]+>', ' ', 'g'), '\s+', ' ', 'g'), 4000)
) stored;

comment on column public.posts.status is 'draft: 임시 저장, review: 검토 요청(승인 대기), published: 발행 (approver만)';
comment on column public.posts.body_text is '본문에서 태그를 뺀 글자 (게시판 검색용, 앞 4000자)';
comment on column public.posts.author_name is '글쓴이 표시 이름 (editors.display_name 을 트리거가 채운다. 공개 화면의 글쓴이 줄)';
comment on column public.posts.reviewed_at is '최종 검토일: approver 가 승인·발행한 때 (공개 화면에 표시)';
comment on column public.posts.case_consent_at is '승인 사례: 식별 정보 삭제·의뢰인 동의를 확인한 때';
comment on column public.posts.client_key is '글쓰기 화면이 새 글마다 만드는 키. 저장을 다시 눌러도 글이 두 번 생기지 않게 한다';
comment on column public.posts.deleted_at is '휴지통에 넣은 때. 값이 있으면 사이트에 보이지 않는다';

-- 상태에 '검토 요청' 추가
alter table public.posts drop constraint if exists posts_status_check;
alter table public.posts add constraint posts_status_check check (status in ('draft', 'review', 'published'));

-- 기존 글: 글쓴이 이름과 최종 검토일을 채운다 (최종 검토일 = 지금까지의 마지막 수정일)
update public.posts p set author_name = nullif(e.display_name, '')
  from public.editors e
  where p.author_id = e.user_id and p.author_name is null;
update public.posts set reviewed_at = updated_at
  where status = 'published' and reviewed_at is null;

-- 주소는 https:// 만, 사례 동의 확인. 예전 데이터가 맞지 않으면 새로 쓰는 글부터만 적용하고 알림을 남긴다.
do $$
declare
  c record;
begin
  for c in
    select * from (values
      ('posts_cover_url_https', 'check (cover_url ~ ''^https://'')'),
      ('posts_external_url_https', 'check (external_url ~ ''^https://'')'),
      ('posts_case_consent', 'check (type <> ''case'' or source <> ''site'' or status = ''draft'' or deleted_at is not null or case_consent_at is not null)')
    ) as t(name, def)
  loop
    execute format('alter table public.posts drop constraint if exists %I', c.name);
    execute format('alter table public.posts add constraint %I %s not valid', c.name, c.def);
    begin
      execute format('alter table public.posts validate constraint %I', c.name);
    exception when check_violation then
      raise notice '%: 예전 글 중 조건에 맞지 않는 글이 있어 새로 저장하는 글부터 적용합니다.', c.name;
    end;
  end loop;
end
$$;

create unique index if not exists posts_client_key_key on public.posts (client_key);
do $$
begin
  create unique index if not exists posts_external_url_key on public.posts (external_url) where external_url is not null;
exception when unique_violation then
  raise notice 'posts_external_url_key: 같은 원문 주소의 글이 두 번 들어 있습니다(seed 를 두 번 실행한 경우). 중복을 지운 뒤 이 파일을 다시 실행하세요. 찾기: select external_url, array_agg(id) from public.posts where external_url is not null group by 1 having count(*) > 1;';
end
$$;

-- ---------- 저장할 때 데이터베이스가 한 번 더 확인 ----------
create or replace function private.posts_guard()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  uid uuid := (select auth.uid());
  approver boolean := private.is_approver();
begin
  if new.body_html ~* '<\s*/?\s*(script|iframe|object|embed|frame|frameset|base|meta|link)\M'
     or new.body_html ~* '<[^>]*[\s/"'']on[a-z]+\s*='
     or new.body_html ~* '(href|src|action|formaction|xlink:href)\s*=\s*["'']?\s*(javascript|vbscript|data)\s*:' then
    raise exception 'body_html_unsafe' using errcode = '22023',
      hint = '본문에 허용되지 않는 코드(script, on…=, javascript:)가 들어 있습니다.';
  end if;

  if uid is null then
    return new;
  end if;

  if tg_op = 'INSERT' then
    new.author_id := uid;
    new.author_name := (select nullif(e.display_name, '') from public.editors e where e.user_id = uid);
    new.reviewed_by := null;
    new.reviewed_at := null;
  else
    new.author_id := old.author_id;
    new.author_name := old.author_name;
    new.client_key := old.client_key;
    new.created_at := old.created_at;
    new.reviewed_by := old.reviewed_by;
    new.reviewed_at := old.reviewed_at;
  end if;

  if new.status = 'published' and approver
     and (tg_op = 'INSERT' or new.deleted_at is not distinct from old.deleted_at) then
    new.reviewed_by := uid;
    new.reviewed_at := now();
  end if;

  if new.case_consent_at is null then
    new.case_consent_by := null;
  elsif tg_op = 'INSERT' or old.case_consent_at is null or new.case_consent_at is distinct from old.case_consent_at then
    new.case_consent_at := now();
    new.case_consent_by := uid;
  else
    new.case_consent_by := old.case_consent_by;
  end if;
  return new;
end;
$$;
revoke all on function private.posts_guard() from public;

drop trigger if exists posts_guard on public.posts;
create trigger posts_guard
  before insert or update on public.posts
  for each row execute function private.posts_guard();

-- ---------- 행 수준 보안 (예전 정책을 지우고 새로 만든다) ----------
drop policy if exists "posts: 발행된 글은 누구나, 편집자는 전부 읽기" on public.posts;
drop policy if exists "posts: 편집자만 쓰기" on public.posts;
drop policy if exists "posts: 편집자만 고치기" on public.posts;
drop policy if exists "posts: 편집자만 지우기" on public.posts;
drop policy if exists "posts: 편집자만 쓰기, 발행은 승인자만" on public.posts;
drop policy if exists "posts: 편집자만 고치기, 발행은 승인자만" on public.posts;
drop policy if exists "posts: 휴지통에 있는 글만 영구 삭제" on public.posts;

create policy "posts: 발행된 글은 누구나, 편집자는 전부 읽기" on public.posts
  for select to anon, authenticated
  using ((status = 'published' and published_at <= now() and deleted_at is null) or (select private.is_editor()));

create policy "posts: 편집자만 쓰기, 발행은 승인자만" on public.posts
  for insert to authenticated
  with check ((select private.is_editor()) and (status <> 'published' or (select private.is_approver())));

create policy "posts: 편집자만 고치기, 발행은 승인자만" on public.posts
  for update to authenticated
  using ((select private.is_editor()))
  with check ((select private.is_editor()) and (status <> 'published' or (select private.is_approver())));

create policy "posts: 휴지통에 있는 글만 영구 삭제" on public.posts
  for delete to authenticated
  using ((select private.is_editor()) and deleted_at is not null);

-- 방문자에게는 공개해도 되는 칸만
revoke all on public.posts from anon;
grant select (id, board, type, title, summary, body_html, has_body, body_text, hubs, tags, cover_url, video_id, video_shape,
              external_url, source, status, published_at, created_at, updated_at, author_name, reviewed_at, deleted_at)
  on public.posts to anon;

-- ---------- 고친 기록 ----------
create table if not exists public.post_revisions (
  id bigint generated always as identity primary key,
  post_id bigint not null,
  op text not null check (op in ('UPDATE', 'DELETE')),
  row_data jsonb not null,
  changed_by uuid,
  changed_at timestamptz not null default now()
);
comment on table public.post_revisions is '글을 고치거나 지우기 전의 모습 (row_data = 그때의 posts 한 줄). 편집자만 읽을 수 있다';
create index if not exists post_revisions_post_idx on public.post_revisions (post_id, changed_at desc);
alter table public.post_revisions enable row level security;
revoke all on public.post_revisions from anon, authenticated;
grant select on public.post_revisions to authenticated;

drop policy if exists "post_revisions: 편집자만 읽기" on public.post_revisions;
create policy "post_revisions: 편집자만 읽기" on public.post_revisions
  for select to authenticated
  using ((select private.is_editor()));

create or replace function private.save_post_revision()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.post_revisions (post_id, op, row_data, changed_by)
  values (old.id, tg_op, to_jsonb(old), (select auth.uid()));
  return null;
end;
$$;
revoke all on function private.save_post_revision() from public;

drop trigger if exists posts_save_revision on public.posts;
create trigger posts_save_revision
  after update or delete on public.posts
  for each row execute function private.save_post_revision();

-- ---------- 저장소: 영상은 mp4·webm 만 (.mov 는 브라우저마다 재생이 달라 받지 않는다) ----------
update storage.buckets
  set file_size_limit = 52428800,
      allowed_mime_types = array['image/webp', 'image/jpeg', 'image/png', 'image/gif', 'video/mp4', 'video/webm']
  where id = 'post-images';

commit;

-- ---------- 실행한 뒤 (따로 한 줄씩) ----------
-- 변호사님 계정을 승인자로 (아이디는 Authentication → Users 에서 확인):
--   update public.editors set role = 'approver' where user_id = (select id from auth.users where email = 'vincent@example.com');
-- 확인:
--   select e.display_name, e.role, u.email from public.editors e join auth.users u on u.id = e.user_id;
