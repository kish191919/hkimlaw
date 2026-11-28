// 새 상담 신청 알림 메일 (Supabase Edge Function, Deno)
// - Database Webhook(public.inquiries INSERT)이 부른다. 배포·연결 방법은 _build/supabase/README.md.
// - 메일에는 이름·연락처·상담 내용을 넣지 않는다. 접수 시각·분야와 글쓰기 화면 주소만 보낸다.
//   (메일은 여러 서버를 거치고 오래 남으므로 개인정보는 글쓰기 화면 → 상담 신청함에서만 본다)
// - 비밀 값은 코드에 넣지 않는다. 모두 환경 변수(supabase secrets set)로 넣는다.
//     RESEND_API_KEY  Resend API 키
//     NOTIFY_TO       받는 주소 (여럿이면 쉼표로)
//     NOTIFY_FROM     보내는 주소 (Resend 에서 인증한 도메인. 없으면 Resend 시험 주소)
//     WRITE_URL       글쓰기 화면 주소 (예: https://사이트주소/write)
//     WEBHOOK_SECRET  Webhook 에 넣은 x-webhook-secret 헤더 값 (다른 곳에서 함부로 부르지 못하게)

const AREA: Record<string, string> = {
  green: "이민비자·영주권",
  nonimm: "비이민비자",
  citizen: "시민권",
  defense: "추방재판·이민구제",
  etc: "기타",
};

function env(name: string): string {
  return (Deno.env.get(name) ?? "").trim();
}

function laTime(iso: string | undefined): string {
  const d = iso ? new Date(iso) : new Date();
  return new Intl.DateTimeFormat("ko-KR", {
    timeZone: "America/Los_Angeles",
    dateStyle: "long",
    timeStyle: "short",
  }).format(d) + " (LA 시간)";
}

// 길이가 달라도 시간 차이로 값이 새지 않게 비교한다
function same(a: string, b: string): boolean {
  if (!a || !b || a.length !== b.length) return false;
  let r = 0;
  for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}

Deno.serve(async (req: Request) => {
  if (req.method !== "POST") return new Response("method not allowed", { status: 405 });

  const secret = env("WEBHOOK_SECRET");
  if (!secret || !same(req.headers.get("x-webhook-secret") ?? "", secret)) {
    return new Response("forbidden", { status: 403 });
  }

  const key = env("RESEND_API_KEY");
  const to = env("NOTIFY_TO").split(",").map((s) => s.trim()).filter(Boolean);
  if (!key || !to.length) return new Response("not configured", { status: 500 });

  let payload: { type?: string; table?: string; record?: { created_at?: string; area?: string } } = {};
  try {
    payload = await req.json();
  } catch {
    return new Response("bad request", { status: 400 });
  }
  if (payload.type !== "INSERT" || payload.table !== "inquiries") return new Response("ignored", { status: 200 });

  const rec = payload.record ?? {};
  const when = laTime(rec.created_at);
  const area = AREA[rec.area ?? ""] ?? "기타";
  const link = env("WRITE_URL");
  const text = [
    "새 상담 신청이 있습니다.",
    "",
    `접수: ${when}`,
    `분야: ${area}`,
    "",
    "이름·연락처·내용은 메일에 넣지 않았습니다. 글쓰기 화면에 로그인한 뒤 '상담 신청함'에서 확인해 주세요.",
    link ? link : "",
  ].join("\n");

  const res = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      from: env("NOTIFY_FROM") || "onboarding@resend.dev",
      to,
      subject: "새 상담 신청이 있습니다",
      text,
    }),
  });
  if (!res.ok) {
    // 응답 본문에는 개인정보가 없다(우리가 보낸 것은 시각·분야뿐). 원인 확인용으로 상태만 남긴다
    console.error("resend failed", res.status);
    return new Response("send failed", { status: 502 });
  }
  return new Response("ok", { status: 200 });
});
