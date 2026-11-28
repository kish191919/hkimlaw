/* 시연판 설정. Supabase 주소와 공개용(publishable/anon) 키는 브라우저에 공개되도록 만들어진 값이다.
   쓰기 권한은 데이터베이스의 행 수준 보안(RLS)과 편집자 목록(editors)이 막는다.
   비어 있으면 사이트는 정적 시안 내용으로 동작한다.
   loginDomain: 시연판 계정은 '아이디'만 입력하면 '아이디@loginDomain' 이메일로 로그인한다(예: vincent → vincent@example.com).
     example.com 은 실제로 메일을 받을 수 없는 시연용 주소다. 실제 사이트에서는 진짜 이메일 계정을 만들고
     로그인 칸에 이메일 전체(@ 포함)를 넣으면 그대로 쓴다. 이 값은 시연판에서만 필요하다.
   loginAliases: 아이디를 실제 이메일 계정에 연결한다(예: vincent → vinkimlaw@gmail.com). 이 파일은 공개되므로
     이미 사이트에 공개된 주소만 넣는다. 여기 없는 아이디는 loginDomain 규칙을 따른다(writer → writer@example.com).
   Supabase 대시보드 설정(코드로는 못 바꾼다): Authentication → Sign In / Providers 에서 'Allow new users to sign up' 끄기,
     편집자 계정 MFA(TOTP) 켜기, 비밀번호 최소 길이 늘리기. 편집자 추가·역할(author/approver)은 SQL로 editors 표에 넣는다. */
window.VK_CONFIG = {
  supabaseUrl: 'https://inkaxcxdgrsluikccsln.supabase.co',
  supabaseKey: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imlua2F4Y3hkZ3JzbHVpa2Njc2xuIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTUxOTE4ODEsImV4cCI6MjExMDc2Nzg4MX0.C22r9VBN0LufcP7VqdxNCmQBeoOWjl2BTgLjOMKBVZU',
  loginDomain: 'example.com',
  loginAliases: { vincent: 'vinkimlaw@gmail.com' },
  sites: {
    cover: 'https://vk-proposal.vercel.app',
    a: 'https://vk-proposal-a.vercel.app',
    b: 'https://vk-proposal-b.vercel.app'
  }
};
