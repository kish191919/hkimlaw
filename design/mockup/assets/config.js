/* 시연판 설정. Supabase 주소와 공개용(publishable/anon) 키는 브라우저에 공개되도록 만들어진 값이다.
   쓰기 권한은 데이터베이스의 행 수준 보안(RLS)과 편집자 목록(editors)이 막는다.
   비어 있으면 사이트는 정적 시안 내용으로 동작한다.
   로그인 칸에는 이메일 전체를 넣는다. 실제 계정 이메일은 이 파일(누구나 볼 수 있다)에 적지 않는다.
   loginDomain: '@' 없이 넣은 아이디를 '아이디@loginDomain' 으로 바꾼다. 시연용 계정(agency → agency@example.com)만을 위한 것이다.
     example.com 은 메일을 받을 수 없는 시연용 주소다. 실제 사이트에서는 지운다.
   Supabase 대시보드 설정(코드로는 못 바꾼다)과 순서는 _build/supabase/README.md 에 있다:
     가입 막기, 비밀번호 규칙, 2단계 인증(TOTP) 켜기, 로그인 시도 제한 등. 편집자 추가·역할(author/approver)은 SQL로 editors 표에 넣는다. */
window.VK_CONFIG = {
  supabaseUrl: 'https://inkaxcxdgrsluikccsln.supabase.co',
  supabaseKey: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imlua2F4Y3hkZ3JzbHVpa2Njc2xuIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTUxOTE4ODEsImV4cCI6MjExMDc2Nzg4MX0.C22r9VBN0LufcP7VqdxNCmQBeoOWjl2BTgLjOMKBVZU',
  loginDomain: 'example.com',
  sites: {
    cover: 'https://vk-proposal.vercel.app',
    a: 'https://vk-proposal-a.vercel.app',
    b: 'https://vk-proposal-b.vercel.app'
  }
};
