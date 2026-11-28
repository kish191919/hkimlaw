-- =====================================================================
-- 004 · 상담 신청 (사이트의 상담 신청서 → 데이터베이스)
-- 대상: 003_security_hardening.sql 까지 적용한 DB. 여러 번 실행해도 됩니다.
--
-- 방문자는 표를 직접 읽거나 쓰지 못한다. 신청은 함수 public.submit_inquiry(p jsonb) 로만 들어온다.
-- 읽기·처리 표시는 승인자(2단계 인증까지 마친 로그인)만. 12개월이 지난 신청은 매일 자동으로 지운다.
--
-- 화면에서 부르는 법: sb.rpc('submit_inquiry', { p: { ... } })
--   p 의 키: name, phone_cc, phone, email, contact, kakao, country, area, mode, when, message, from,
--           agree_privacy(true/false), agree_overseas(true/false), agree_sms(true/false), consent_version, page, lang,
--           website(사람에게는 보이지 않는 칸. 값이 있으면 저장하지 않고 성공처럼 돌려준다)
--   그 밖의 키는 무시한다.
--   필수: name, phone, message, agree_privacy = true
--   선택: area(기본 'etc'), contact(기본 'phone'), phone_cc(기본 '+1'), email(넣으면 형식 확인), 그 밖의 칸
-- 성공: {"ok": true}
-- 실패: 예외. 메시지(error.message)가 아래 코드 중 하나다.
--   invalid:payload            p 가 객체가 아니거나 너무 크다(10,000자 초과)
--   invalid:name               이름이 없거나 80자 초과
--   invalid:phone              전화번호 숫자가 7~15자리가 아니다
--   invalid:phone_cc           국가번호 형식이 아니다(+ 와 숫자 1~4자리)
--   invalid:email              이메일 형식이 아니다, 또는 contact = 'email' 인데 비어 있다
--   invalid:contact            contact 가 phone·kakao·email 이 아니다
--   invalid:kakao              contact = 'kakao' 인데 카카오톡 ID 가 비었다, 또는 50자 초과
--   invalid:area               area 가 green·nonimm·citizen·defense·etc 가 아니다
--   invalid:message            상담 내용이 비었거나 1,000자 초과
--   invalid:country / invalid:mode / invalid:when / invalid:from / invalid:page / invalid:consent_version / invalid:lang
--                              길이 초과(나라 40, 방식 40, 시간 80, 경로 40, 페이지 300, 동의 문구 버전 40) 또는 lang 이 ko·en 이 아님
--   consent_required           개인정보 수집·이용 동의(agree_privacy)가 없다
--   overseas_consent_required  한국 거주(country 가 '한국'·'Korea') 또는 +82 번호인데 국외 이전 동의(agree_overseas)가 없다
--   rate_limited               같은 곳에서 1시간에 5건, 또는 전체 1시간에 200건을 넘었다
-- =====================================================================
begin;

-- ---------- 표 ----------
create table if not exists public.inquiries (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  name text not null check (char_length(name) between 1 and 80),
  phone_cc text not null default '+1',
  phone text not null,
  email text,
  contact_pref text not null default 'phone' check (contact_pref in ('phone', 'kakao', 'email')),
  kakao_id text,
  country text,
  area text not null default 'etc' check (area in ('green', 'nonimm', 'citizen', 'defense', 'etc')),
  mode text,
  preferred_time text,
  message text not null check (char_length(message) between 1 and 1000),
  source text,
  lang text,
  consent_privacy boolean not null check (consent_privacy),
  consent_overseas boolean,
  consent_sms boolean not null default false,
  consent_text_version text,
  page text,
  ip_hash text,
  status text not null default 'new' check (status in ('new', 'handled')),
  handled_at timestamptz
);
alter table public.inquiries add column if not exists lang text;
comment on table public.inquiries is '상담 신청 (개인정보). 승인자만 읽는다. 12개월이 지나면 자동으로 지운다';
comment on column public.inquiries.ip_hash is '보낸 곳 IP 를 비밀 값과 섞은 SHA-256 (IP 자체는 남기지 않는다). 연속 신청 제한에만 쓴다';
comment on column public.inquiries.consent_text_version is '신청 당시 화면에 보인 동의 문구의 버전';
comment on column public.inquiries.consent_overseas is '개인정보 국외 이전 동의 (한국 거주자·+82 번호일 때 필수, 그 밖에는 비어 있을 수 있음)';
create index if not exists inquiries_created_idx on public.inquiries (created_at desc);
create index if not exists inquiries_ip_idx on public.inquiries (ip_hash, created_at desc);

alter table public.inquiries enable row level security;
-- Supabase 는 새 표에 anon·authenticated 권한을 자동으로 준다 → 모두 거두고 필요한 것만 준다
revoke all on public.inquiries from public, anon, authenticated;
grant select on public.inquiries to authenticated;
grant update (status) on public.inquiries to authenticated;

drop policy if exists "inquiries: 승인자만 읽기" on public.inquiries;
create policy "inquiries: 승인자만 읽기" on public.inquiries
  for select to authenticated
  using ((select private.is_approver()));

drop policy if exists "inquiries: 승인자만 처리 표시" on public.inquiries;
create policy "inquiries: 승인자만 처리 표시" on public.inquiries
  for update to authenticated
  using ((select private.is_approver()))
  with check ((select private.is_approver()));

-- 처리 표시를 바꾸면 처리한 때를 데이터베이스가 적는다
create or replace function private.inquiries_touch()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  if new.status is distinct from old.status then
    new.handled_at := case when new.status = 'handled' then now() else null end;
  end if;
  return new;
end;
$$;
revoke all on function private.inquiries_touch() from public;
drop trigger if exists inquiries_touch on public.inquiries;
create trigger inquiries_touch
  before update on public.inquiries
  for each row execute function private.inquiries_touch();

-- ---------- IP 를 섞을 비밀 값 (이 DB 안에서만 만들고 밖으로 나가지 않는다) ----------
create table if not exists private.secrets (
  name text primary key,
  value text not null
);
revoke all on private.secrets from public, anon, authenticated;
insert into private.secrets (name, value)
values ('inquiry_ip_salt', replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', ''))
on conflict (name) do nothing;

-- ---------- 신청 받기 ----------
create or replace function public.submit_inquiry(p jsonb)
returns jsonb
language plpgsql
volatile
security definer
set search_path = ''
as $$
declare
  v_name text;
  v_cc text;
  v_phone text;
  v_email text;
  v_contact text;
  v_kakao text;
  v_country text;
  v_area text;
  v_mode text;
  v_when text;
  v_message text;
  v_from text;
  v_page text;
  v_version text;
  v_lang text;
  v_privacy boolean;
  v_overseas boolean;
  v_sms boolean;
  v_headers json;
  v_ip text;
  v_hash text;
begin
  if p is null or jsonb_typeof(p) <> 'object' or length(p::text) > 10000 then
    raise exception 'invalid:payload';
  end if;

  -- 사람에게는 보이지 않는 칸에 값이 있으면 자동 프로그램으로 보고, 저장하지 않고 성공처럼 돌려준다
  if coalesce(btrim(p ->> 'website'), '') <> '' then
    return jsonb_build_object('ok', true);
  end if;

  -- 글자 칸: 문자열이 아니면(숫자·객체 등) ->> 가 글자로 바꿔 준다. 앞뒤 공백은 지우고 빈 칸은 null
  v_name    := nullif(btrim(p ->> 'name'), '');
  v_cc      := coalesce(nullif(btrim(p ->> 'phone_cc'), ''), '+1');
  v_phone   := regexp_replace(coalesce(p ->> 'phone', ''), '\D', '', 'g');
  v_email   := nullif(lower(btrim(p ->> 'email')), '');
  v_contact := coalesce(nullif(btrim(p ->> 'contact'), ''), 'phone');
  v_kakao   := nullif(btrim(p ->> 'kakao'), '');
  v_country := nullif(btrim(p ->> 'country'), '');
  v_area    := coalesce(nullif(btrim(p ->> 'area'), ''), 'etc');
  v_mode    := nullif(btrim(p ->> 'mode'), '');
  v_when    := nullif(btrim(p ->> 'when'), '');
  v_message := nullif(btrim(p ->> 'message'), '');
  v_from    := nullif(btrim(p ->> 'from'), '');
  v_page    := nullif(btrim(p ->> 'page'), '');
  v_version := nullif(btrim(p ->> 'consent_version'), '');
  v_lang    := nullif(btrim(p ->> 'lang'), '');
  -- 동의는 JSON true 일 때만 동의로 본다 ("true" 글자, 1 등은 동의 아님)
  v_privacy  := coalesce(p -> 'agree_privacy' = 'true'::jsonb, false);
  v_overseas := case when p ? 'agree_overseas' and jsonb_typeof(p -> 'agree_overseas') = 'boolean'
                     then (p -> 'agree_overseas') = 'true'::jsonb end;
  v_sms      := coalesce(p -> 'agree_sms' = 'true'::jsonb, false);

  if v_name is null or char_length(v_name) > 80 then raise exception 'invalid:name'; end if;
  if char_length(v_phone) not between 7 and 15 then raise exception 'invalid:phone'; end if;
  if v_cc !~ '^\+[0-9]{1,4}$' then raise exception 'invalid:phone_cc'; end if;
  if v_contact not in ('phone', 'kakao', 'email') then raise exception 'invalid:contact'; end if;
  if v_email is not null and (char_length(v_email) > 254 or v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$') then
    raise exception 'invalid:email';
  end if;
  if v_contact = 'email' and v_email is null then raise exception 'invalid:email'; end if;
  if (v_contact = 'kakao' and v_kakao is null) or char_length(coalesce(v_kakao, '')) > 50 then
    raise exception 'invalid:kakao';
  end if;
  if v_area not in ('green', 'nonimm', 'citizen', 'defense', 'etc') then raise exception 'invalid:area'; end if;
  if v_message is null or char_length(v_message) > 1000 then raise exception 'invalid:message'; end if;
  if char_length(coalesce(v_country, '')) > 40 then raise exception 'invalid:country'; end if;
  if char_length(coalesce(v_mode, '')) > 40 then raise exception 'invalid:mode'; end if;
  if char_length(coalesce(v_when, '')) > 80 then raise exception 'invalid:when'; end if;
  if char_length(coalesce(v_from, '')) > 40 then raise exception 'invalid:from'; end if;
  if char_length(coalesce(v_page, '')) > 300 then raise exception 'invalid:page'; end if;
  if char_length(coalesce(v_version, '')) > 40 then raise exception 'invalid:consent_version'; end if;
  if v_lang is not null and v_lang not in ('ko', 'en') then raise exception 'invalid:lang'; end if;

  if not v_privacy then raise exception 'consent_required'; end if;
  if (v_country in ('한국', 'Korea') or v_cc = '+82') and v_overseas is not true then
    raise exception 'overseas_consent_required';
  end if;

  -- 보낸 곳: Cloudflare 가 붙이는 cf-connecting-ip 를 먼저, 없으면 x-forwarded-for 의 첫 값.
  -- (x-forwarded-for 첫 값은 보내는 쪽이 꾸밀 수 있다. 그래도 전체 1시간 200건 제한이 따로 막는다)
  begin
    v_headers := nullif(current_setting('request.headers', true), '')::json;
    v_ip := nullif(btrim(coalesce(v_headers ->> 'cf-connecting-ip',
                                  split_part(coalesce(v_headers ->> 'x-forwarded-for', ''), ',', 1))), '');
  exception when others then
    v_ip := null;
  end;
  if v_ip is not null then
    v_hash := encode(sha256(convert_to(
      (select s.value from private.secrets s where s.name = 'inquiry_ip_salt') || '|' || v_ip, 'UTF8')), 'hex');
  end if;

  -- 동시에 여러 건이 들어와도 횟수를 정확히 세도록 한 줄로 세운다
  perform pg_advisory_xact_lock(hashtext('vk_submit_inquiry'));
  if v_hash is not null and (select count(*) from public.inquiries i
                             where i.ip_hash = v_hash and i.created_at > now() - interval '1 hour') >= 5 then
    raise exception 'rate_limited';
  end if;
  if (select count(*) from public.inquiries i where i.created_at > now() - interval '1 hour') >= 200 then
    raise exception 'rate_limited';
  end if;

  insert into public.inquiries (name, phone_cc, phone, email, contact_pref, kakao_id, country, area, mode, preferred_time,
                                message, source, lang, consent_privacy, consent_overseas, consent_sms, consent_text_version,
                                page, ip_hash)
  values (v_name, v_cc, v_phone, v_email, v_contact, v_kakao, v_country, v_area, v_mode, v_when,
          v_message, v_from, v_lang, v_privacy, v_overseas, v_sms, v_version,
          v_page, v_hash);

  return jsonb_build_object('ok', true);
end;
$$;
revoke all on function public.submit_inquiry(jsonb) from public, anon, authenticated;
grant execute on function public.submit_inquiry(jsonb) to anon, authenticated;

-- ---------- 보관 기간: 기본 12개월 ----------
create or replace function private.purge_old_inquiries(months int default 12)
returns integer
language plpgsql
security definer
set search_path = ''
as $$
declare
  n integer;
begin
  delete from public.inquiries where created_at < now() - greatest(months, 1) * interval '1 month';
  get diagnostics n = row_count;
  return n;
end;
$$;
revoke all on function private.purge_old_inquiries(int) from public, anon, authenticated;

commit;

-- ---------- 매일 자동 정리 (pg_cron). 켤 수 없으면 알림만 남긴다 ----------
do $$
begin
  create extension if not exists pg_cron;
  perform cron.schedule('vk-purge-old-inquiries', '23 10 * * *', 'select private.purge_old_inquiries(12)');
exception when others then
  raise notice 'pg_cron 을 쓸 수 없어 상담 신청 자동 정리를 예약하지 못했습니다: %', sqlerrm;
end
$$;

-- ---------- 실행한 뒤 확인 (방문자 키로 부른 것처럼 시험하려면 사이트의 상담 신청서를 쓴다) ----------
--   select public.submit_inquiry('{"name":"시험","phone":"2135550100","message":"시험입니다","agree_privacy":true}');
--   select id, created_at, name, area, status from public.inquiries order by created_at desc limit 5;
--   delete from public.inquiries where name = '시험';
