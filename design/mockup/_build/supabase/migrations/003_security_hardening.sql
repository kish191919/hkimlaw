-- =====================================================================
-- 003 · 보안 강화
-- 대상: 002_review_workflow.sql 까지 적용한 DB
-- 여러 번 실행해도 됩니다. Supabase 대시보드 → SQL Editor 에 통째로 붙여 넣고 Run.
--
-- 바뀌는 것
--  1) 2단계 인증(TOTP) 필수: 편집자 권한은 인증 앱 코드까지 확인한 로그인(aal2)에서만 생긴다.
--     비밀번호만 맞힌 로그인(aal1)으로는 글·사진을 쓰거나 고치거나 지울 수 없다.
--     (자기 편집자 정보 읽기는 aal1 에서도 된다. 글쓰기 화면이 역할을 먼저 확인하는 데 쓴다)
--  2) 발행된 글(예약 글 포함)은 승인자만 고치거나 내린다. 작성자는 손댈 수 없다.
--  3) 휴지통 넣기·되살리기: 승인자는 모든 글, 작성자는 '자기가 쓴, 발행되지 않은 글'만.
--     영구 삭제: 승인자는 휴지통의 모든 글, 작성자는 휴지통에 있는 '자기가 쓴, 발행되지 않은 글'만.
--  4) 사진·영상 파일 지우기: 올린 사람 본인 또는 승인자만.
--  5) 로그인한 일반 계정(편집자가 아닌 계정)에게도 방문자와 같은 칸만 보인다
--     (글쓴이 계정 ID·검토자·동의 확인자·client_key 숨김). 글쓰기 화면이 쓰던 client_key 찾기는 함수로 바꾼다.
--  6) 고친 기록(post_revisions) 보관 기간: 180일. 영구 삭제한 글의 기록을 지우는 함수(승인자만).
--
-- 순서 주의: 이 파일을 실행하는 순간 지금 로그인해 있는 편집자는 쓰기 권한을 잃는다.
--  새 글쓰기 화면(assets/admin.js, 2단계 인증 화면 포함)을 먼저 배포한 뒤 실행하고,
--  각자 다시 로그인해 인증 앱을 등록하게 한다.
-- =====================================================================
begin;

-- ---------- 1) 2단계 인증을 거친 로그인만 편집자로 본다 ----------
create or replace function private.is_editor()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select coalesce((select auth.jwt()) ->> 'aal', '') = 'aal2'
     and exists (select 1 from public.editors e where e.user_id = (select auth.uid()));
$$;
revoke all on function private.is_editor() from public;
grant execute on function private.is_editor() to anon, authenticated;

create or replace function private.is_approver()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select coalesce((select auth.jwt()) ->> 'aal', '') = 'aal2'
     and exists (select 1 from public.editors e where e.user_id = (select auth.uid()) and e.role = 'approver');
$$;
revoke all on function private.is_approver() from public;
grant execute on function private.is_approver() to anon, authenticated;

-- ---------- 2) 발행된 글은 승인자만 고친다 ----------
-- USING 은 '고치기 전' 줄, WITH CHECK 는 '고친 뒤' 줄에 적용된다.
-- 예약 글도 status = 'published' 라서 승인자만 고친다.
drop policy if exists "posts: 편집자만 고치기, 발행은 승인자만" on public.posts;
drop policy if exists "posts: 편집자만 고치기, 발행된 글은 승인자만" on public.posts;
create policy "posts: 편집자만 고치기, 발행된 글은 승인자만" on public.posts
  for update to authenticated
  using ((select private.is_editor()) and (status <> 'published' or (select private.is_approver())))
  with check ((select private.is_editor()) and (status <> 'published' or (select private.is_approver())));

-- ---------- 3) 영구 삭제: 휴지통에 있는 글만. 발행된 글은 승인자만 ----------
-- 작성자가 '자기 글'인지는 아래 트리거가 확인한다.
drop policy if exists "posts: 휴지통에 있는 글만 영구 삭제" on public.posts;
create policy "posts: 휴지통에 있는 글만 영구 삭제" on public.posts
  for delete to authenticated
  using ((select private.is_editor()) and deleted_at is not null
         and (status <> 'published' or (select private.is_approver())));

-- 휴지통 넣기·되살리기·영구 삭제를 작성자는 자기 글에만 할 수 있게 한다.
-- auth.uid() 가 없는 경우(대시보드 SQL 편집기·서비스 키·예약 작업)는 건너뛴다.
create or replace function private.posts_trash_guard()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  uid uuid := (select auth.uid());
begin
  if tg_op = 'UPDATE' and new.deleted_at is not distinct from old.deleted_at then
    return new;
  end if;
  if uid is not null and not private.is_approver()
     and (old.status = 'published' or old.author_id is distinct from uid) then
    raise exception 'trash_not_allowed' using errcode = '42501',
      hint = '다른 분이 쓴 글이나 발행된 글은 승인 권한이 있는 분만 휴지통에 넣거나 되살리거나 지울 수 있습니다.';
  end if;
  if tg_op = 'DELETE' then
    return old;
  end if;
  return new;
end;
$$;
revoke all on function private.posts_trash_guard() from public;

drop trigger if exists posts_trash_guard on public.posts;
create trigger posts_trash_guard
  before update or delete on public.posts
  for each row execute function private.posts_trash_guard();

-- ---------- 4) 사진·영상 파일: 올린 사람 본인 또는 승인자만 지운다 ----------
drop policy if exists "post-images: 편집자만 지우기" on storage.objects;
drop policy if exists "post-images: 올린 사람이나 승인자만 지우기" on storage.objects;
create policy "post-images: 올린 사람이나 승인자만 지우기" on storage.objects
  for delete to authenticated
  using (bucket_id = 'post-images' and (select private.is_editor())
         and (owner_id = (select auth.uid())::text or (select private.is_approver())));

-- ---------- 5) 로그인한 계정에게도 공개해도 되는 칸만 ----------
-- 편집자가 아닌 계정(가입이 열려 있을 때 누군가 만든 계정)이 글쓴이 계정 ID 등을 읽지 못하게 한다.
-- 편집자는 글쓰기 화면에 필요한 칸(위 + case_consent_at)만 읽으면 된다.
-- 숨긴 칸(author_id, reviewed_by, case_consent_by, client_key)은 트리거(security definer)가 채우므로 쓰기에는 지장이 없다.
-- 쓰기(insert·update·delete) 권한은 그대로 두고 행 수준 보안이 막는다.
revoke select on public.posts from authenticated;
grant select (id, board, type, title, summary, body_html, has_body, body_text, hubs, tags, cover_url, video_id, video_shape,
              external_url, source, status, published_at, created_at, updated_at, author_name, reviewed_at, deleted_at,
              case_consent_at)
  on public.posts to authenticated;

-- 저장을 두 번 눌렀을 때 먼저 들어간 글 찾기 (예전에는 client_key 칸을 직접 읽었다)
create or replace function public.find_post_by_client_key(k uuid)
returns table (id bigint, status text, updated_at timestamptz, published_at timestamptz)
language sql
stable
security definer
set search_path = ''
as $$
  select p.id, p.status, p.updated_at, p.published_at
  from public.posts p
  where (select private.is_editor()) and p.client_key = k and p.author_id = (select auth.uid());
$$;
revoke all on function public.find_post_by_client_key(uuid) from public, anon, authenticated;
grant execute on function public.find_post_by_client_key(uuid) to authenticated;

-- ---------- 6) 고친 기록 보관 기간 ----------
-- 기본 180일이 지난 기록을 지운다. 지운 줄 수를 돌려준다.
create or replace function private.purge_old_revisions(days int default 180)
returns integer
language plpgsql
security definer
set search_path = ''
as $$
declare
  n integer;
begin
  delete from public.post_revisions where changed_at < now() - greatest(days, 1) * interval '1 day';
  get diagnostics n = row_count;
  return n;
end;
$$;
revoke all on function private.purge_old_revisions(int) from public, anon, authenticated;

-- 영구 삭제한 글의 고친 기록을 모두 지운다 (승인자만). 아직 남아 있는 글(휴지통 포함)의 기록은 지우지 않는다.
-- 사용: 글쓰기 화면에서 sb.rpc('purge_post_revisions', { p_post_id: 123 })
--       SQL 편집기에서는 직접: delete from public.post_revisions where post_id = 123;
create or replace function public.purge_post_revisions(p_post_id bigint)
returns integer
language plpgsql
security definer
set search_path = ''
as $$
declare
  n integer;
begin
  if not private.is_approver() then
    raise exception 'not_allowed' using errcode = '42501';
  end if;
  if exists (select 1 from public.posts where id = p_post_id) then
    raise exception 'post_still_exists' using errcode = '22023',
      hint = '영구 삭제한 글의 기록만 지울 수 있습니다.';
  end if;
  delete from public.post_revisions where post_id = p_post_id;
  get diagnostics n = row_count;
  return n;
end;
$$;
revoke all on function public.purge_post_revisions(bigint) from public, anon, authenticated;
grant execute on function public.purge_post_revisions(bigint) to authenticated;

commit;

-- ---------- 매일 자동 정리 (pg_cron) ----------
-- pg_cron 을 켤 수 없는 프로젝트에서도 이 파일이 실패하지 않게 따로 둔다.
-- 켜지지 않았으면 알림만 남긴다: 대시보드 → Database → Extensions 에서 pg_cron 을 켜고 이 부분만 다시 실행.
do $$
begin
  create extension if not exists pg_cron;
  perform cron.schedule('vk-purge-old-revisions', '17 10 * * *', 'select private.purge_old_revisions(180)');
exception when others then
  raise notice 'pg_cron 을 쓸 수 없어 고친 기록 자동 정리를 예약하지 못했습니다: %', sqlerrm;
end
$$;

-- ---------- 실행한 뒤 확인 ----------
--   select policyname, cmd from pg_policies where tablename in ('posts', 'objects') order by 1;
--   select jobname, schedule from cron.job;   -- pg_cron 을 켰을 때
