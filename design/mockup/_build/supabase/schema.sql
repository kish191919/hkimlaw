-- =====================================================================
-- 김형걸 이민법 변호사 홈페이지 시연판 · Supabase 스키마 (지금 원하는 최종 상태)
-- 글(posts), 편집자(editors), 고친 기록(post_revisions), 사진 저장소(post-images)
-- 읽기: 누구나 '발행된' 글만(휴지통 글 제외), 공개해도 되는 칸만.
-- 쓰기·고치기·사진 올리기: editors 에 등록된 사람만. 사이트에 싣기(발행)는 role='approver' 인 사람만.
-- 새 프로젝트에는 이 파일을 그대로 실행한다. 이미 돌고 있는 프로젝트(예전 schema.sql)는
-- migrations/002_review_workflow.sql 을 실행하면 이 상태가 된다.
-- =====================================================================

-- 편집자 확인 함수는 API로 노출되지 않는 private 스키마에 둔다.
create schema if not exists private;
grant usage on schema private to anon, authenticated;

-- ---------- 편집자 ----------
-- role: author 는 글을 쓰고 '검토 요청'까지, approver(변호사님) 는 승인해서 사이트에 싣는다.
create table public.editors (
  user_id uuid primary key references auth.users (id) on delete cascade,
  display_name text not null default '',
  role text not null default 'author' check (role in ('author', 'approver')),
  created_at timestamptz not null default now()
);
comment on table public.editors is '글을 쓰고 고칠 수 있는 계정 목록';
comment on column public.editors.role is 'author: 쓰기·검토 요청, approver: 승인·발행 (변호사님)';
alter table public.editors enable row level security;

create or replace function private.is_editor()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (select 1 from public.editors e where e.user_id = (select auth.uid()));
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
  select exists (select 1 from public.editors e where e.user_id = (select auth.uid()) and e.role = 'approver');
$$;
revoke all on function private.is_approver() from public;
grant execute on function private.is_approver() to anon, authenticated;

-- 자기 정보만 읽기. 편집자 추가·역할 변경은 대시보드(SQL)에서만 한다 (쓰기 정책 없음 → API로는 못 바꾼다).
create policy "editors: 자기 정보만 읽기" on public.editors
  for select to authenticated
  using (user_id = (select auth.uid()));

-- ---------- 글 ----------
create table public.posts (
  id bigint generated always as identity primary key,
  board text not null check (board in ('news', 'column')),
  type text not null,
  title text not null check (char_length(title) between 1 and 200),
  summary text[] not null default '{}' check (coalesce(array_length(summary, 1), 0) <= 3),
  body_html text not null default '' check (char_length(body_html) <= 200000),
  has_body boolean generated always as (body_html <> '') stored,
  body_text text generated always as (
    left(regexp_replace(regexp_replace(body_html, '<[^>]+>', ' ', 'g'), '\s+', ' ', 'g'), 4000)
  ) stored,
  hubs text[] not null default '{}' check (hubs <@ array['green', 'nonimm', 'citizen', 'defense']),
  tags text[] not null default '{}',
  cover_url text constraint posts_cover_url_https check (cover_url ~ '^https://'),
  video_id text check (video_id ~ '^[A-Za-z0-9_-]{11}$'),
  video_shape text check (video_shape in ('short', 'wide')),
  external_url text constraint posts_external_url_https check (external_url ~ '^https://'),
  source text not null default 'site' check (source in ('site', 'blog', 'cafe')),
  status text not null default 'published' constraint posts_status_check check (status in ('draft', 'review', 'published')),
  published_at timestamptz not null default now(),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  author_id uuid default auth.uid() references auth.users (id) on delete set null,
  author_name text,
  reviewed_by uuid references auth.users (id) on delete set null,
  reviewed_at timestamptz,
  case_consent_at timestamptz,
  case_consent_by uuid references auth.users (id) on delete set null,
  client_key uuid,
  deleted_at timestamptz,
  constraint posts_type_matches_board check (
    (board = 'news' and type in ('bulletin', 'policy', 'court', 'notice')) or
    (board = 'column' and type in ('guide', 'qna', 'case', 'view'))
  ),
  -- 홈페이지에서 쓴 승인 사례는 의뢰인 동의 확인 없이 검토 요청·발행할 수 없다
  constraint posts_case_consent check (
    type <> 'case' or source <> 'site' or status = 'draft' or deleted_at is not null or case_consent_at is not null
  )
);
comment on table public.posts is '이민법 소식·전문가 칼럼 글. source=blog/cafe 는 기존 네이버 글(원문 링크), site 는 홈페이지에서 쓴 글';
comment on column public.posts.summary is '3줄 요약 (글 위 요약 상자, 목록 요약, 검색 설명, SNS 문구)';
comment on column public.posts.hubs is '업무분야 허브: green 이민비자·영주권, nonimm 비이민비자, citizen 시민권, defense 추방재판·이민구제';
comment on column public.posts.tags is '세부 업무분야 (가족이민, 학생·교환 등)';
comment on column public.posts.video_id is '글에 넣은 첫 유튜브 영상 ID (홈 1분 이민법 칸에 쓴다)';
comment on column public.posts.video_shape is 'short: 숏츠(세로), wide: 일반 영상(가로)';
comment on column public.posts.status is 'draft: 임시 저장, review: 검토 요청(승인 대기), published: 발행 (approver만)';
comment on column public.posts.body_text is '본문에서 태그를 뺀 글자 (게시판 검색용, 앞 4000자)';
comment on column public.posts.author_name is '글쓴이 표시 이름 (editors.display_name 을 트리거가 채운다. 공개 화면의 글쓴이 줄)';
comment on column public.posts.reviewed_at is '최종 검토일: approver 가 승인·발행한 때 (공개 화면에 표시)';
comment on column public.posts.case_consent_at is '승인 사례: 식별 정보 삭제·의뢰인 동의를 확인한 때';
comment on column public.posts.client_key is '글쓰기 화면이 새 글마다 만드는 키. 저장을 다시 눌러도 글이 두 번 생기지 않게 한다';
comment on column public.posts.deleted_at is '휴지통에 넣은 때. 값이 있으면 사이트에 보이지 않는다';

create index posts_listing_idx on public.posts (status, published_at desc);
create index posts_hubs_idx on public.posts using gin (hubs);
create index posts_author_idx on public.posts (author_id);
create unique index posts_client_key_key on public.posts (client_key);
create unique index posts_external_url_key on public.posts (external_url) where external_url is not null;

create or replace function private.touch_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

create trigger posts_touch_updated_at
  before update on public.posts
  for each row execute function private.touch_updated_at();

-- 저장할 때 데이터베이스가 한 번 더 확인하는 것 (화면을 거치지 않은 요청도 막는다)
--  1) 본문에 스크립트·이벤트 속성·javascript: 링크가 있으면 거절 (화면의 DOMPurify 정리에 더한 이중 안전장치)
--  2) 글쓴이·최종 검토·사례 동의 기록은 로그인한 계정 기준으로 데이터베이스가 채운다 (화면에서 꾸밀 수 없다)
--  auth.uid() 가 없는 경우(대시보드 SQL 편집기·서비스 키)는 2)를 건너뛴다.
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

  -- 휴지통에 넣기·되살리기만 하는 저장은 검토 기록을 바꾸지 않는다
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

create trigger posts_guard
  before insert or update on public.posts
  for each row execute function private.posts_guard();

alter table public.posts enable row level security;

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

-- 방문자(anon)에게는 공개해도 되는 칸만 보인다 (글쓴이 계정 ID·검토자·동의 기록·client_key 는 숨김).
-- 그래서 공개 화면(live.js)은 select('*') 대신 칸 이름을 적어서 읽는다.
revoke all on public.posts from anon;
grant select (id, board, type, title, summary, body_html, has_body, body_text, hubs, tags, cover_url, video_id, video_shape,
              external_url, source, status, published_at, created_at, updated_at, author_name, reviewed_at, deleted_at)
  on public.posts to anon;

-- ---------- 고친 기록 (글을 고치거나 지우기 직전의 모습을 남긴다) ----------
create table public.post_revisions (
  id bigint generated always as identity primary key,
  post_id bigint not null,
  op text not null check (op in ('UPDATE', 'DELETE')),
  row_data jsonb not null,
  changed_by uuid,
  changed_at timestamptz not null default now()
);
comment on table public.post_revisions is '글을 고치거나 지우기 전의 모습 (row_data = 그때의 posts 한 줄). 편집자만 읽을 수 있다';
create index post_revisions_post_idx on public.post_revisions (post_id, changed_at desc);
alter table public.post_revisions enable row level security;
revoke all on public.post_revisions from anon, authenticated;
grant select on public.post_revisions to authenticated;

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

create trigger posts_save_revision
  after update or delete on public.posts
  for each row execute function private.save_post_revision();

-- ---------- 사진·영상 저장소 (파일 하나 최대 50MB, 영상은 mp4·webm만) ----------
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('post-images', 'post-images', true, 52428800,
        array['image/webp', 'image/jpeg', 'image/png', 'image/gif', 'video/mp4', 'video/webm'])
on conflict (id) do update
  set public = excluded.public, file_size_limit = excluded.file_size_limit, allowed_mime_types = excluded.allowed_mime_types;

create policy "post-images: 편집자만 목록 보기" on storage.objects
  for select to authenticated
  using (bucket_id = 'post-images' and (select private.is_editor()));

create policy "post-images: 편집자만 올리기" on storage.objects
  for insert to authenticated
  with check (bucket_id = 'post-images' and (select private.is_editor()));

create policy "post-images: 편집자만 지우기" on storage.objects
  for delete to authenticated
  using (bucket_id = 'post-images' and (select private.is_editor()));
