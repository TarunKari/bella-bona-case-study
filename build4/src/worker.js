// Build 4 receiver. Public: POST /api/lead. Only for n8n (Bearer token): GET /api/pending, POST /api/ack.
// Everything else is the static page in public/.

const json = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });

const clean = (v, max = 120) => String(v ?? "").replace(/[\u0000-\u001f<>]/g, " ").replace(/\s+/g, " ").trim().slice(0, max);

async function sha(text) {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(d)].map(b => b.toString(16).padStart(2, "0")).join("").slice(0, 32);
}

function allowed(request, env) {
  const auth = request.headers.get("authorization") || "";
  return env.N8N_TOKEN && auth === `Bearer ${env.N8N_TOKEN}`;
}

async function saveLead(request, env) {
  if (!(request.headers.get("content-type") || "").includes("application/json")) return json({ ok: false, error: "Bitte das Formular benutzen." }, 415);
  let b;
  try { b = await request.json(); } catch { return json({ ok: false, error: "Ungültige Daten." }, 400); }
  if (b.website) return json({ ok: true });                       // honeypot: bots fill the hidden field, people do not
  const lead = {
    name: clean(b.name, 80), company: clean(b.company, 120), email: clean(b.email, 120).toLowerCase(),
    headcount: Math.round(Number(b.headcount)), city: clean(b.city, 60),
  };
  const problems = [];
  if (lead.name.length < 2) problems.push("Name");
  if (lead.company.length < 2) problems.push("Firma");
  if (!/^[^\s@]+@[^\s@]+\.[a-z]{2,}$/i.test(lead.email)) problems.push("E-Mail");
  if (!(lead.headcount >= 1 && lead.headcount <= 100000)) problems.push("Mitarbeitende");
  if (b.consent_result !== true) problems.push("Einwilligung");
  if (problems.length) return json({ ok: false, error: `Bitte prüft: ${problems.join(", ")}.` }, 400);

  const ip = request.headers.get("cf-connecting-ip") || "";
  const ipHash = await sha(ip + (env.N8N_TOKEN || ""));           // no plain IP is stored
  const hour = new Date(Date.now() - 3600e3).toISOString();
  const recent = await env.DB.prepare("SELECT COUNT(*) AS n FROM leads WHERE ip_hash = ? AND created_at > ?").bind(ipHash, hour).first();
  if (recent && recent.n >= 5) return json({ ok: false, error: "Zu viele Anfragen. Bitte versucht es später noch einmal." }, 429);

  const calc = JSON.stringify(b.calc && typeof b.calc === "object" ? b.calc : {}).slice(0, 4000);
  const id = `in-${Date.now().toString(36)}-${crypto.randomUUID().slice(0, 6)}`;
  await env.DB.prepare(`INSERT INTO leads (id, created_at, name, company, email, headcount, city, calc, utm_source, utm_campaign, utm_content,
      consent_result, consent_contact, ip_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`)
    .bind(id, new Date().toISOString(), lead.name, lead.company, lead.email, lead.headcount, lead.city, calc,
      clean(b.utm_source, 60), clean(b.utm_campaign, 80), clean(b.utm_content, 40), 1, b.consent_contact === true ? 1 : 0, ipHash)
    .run();
  return json({ ok: true, id });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/api/lead" && request.method === "POST") return saveLead(request, env);
    if (url.pathname === "/api/pending" && request.method === "GET") {
      if (!allowed(request, env)) return json({ error: "not allowed" }, 401);
      // Fetched leads are reserved, so the next check a minute later does not send the same email twice.
      // If n8n never confirms (Mac off mid-run), the lead is offered again after 15 minutes: nothing gets lost.
      const stale = new Date(Date.now() - 15 * 60e3).toISOString();
      const { results } = await env.DB.prepare("SELECT * FROM leads WHERE status = 'new' OR (status = 'claimed' AND claimed_at < ?) ORDER BY created_at LIMIT 10").bind(stale).all();
      const now = new Date().toISOString();
      for (const r of results) await env.DB.prepare("UPDATE leads SET status = 'claimed', claimed_at = ? WHERE id = ?").bind(now, r.id).run();
      return json({ leads: results.map(({ ip_hash, ...r }) => ({ ...r, calc: JSON.parse(r.calc || "{}") })) });
    }
    if (url.pathname === "/api/ack" && request.method === "POST") {
      if (!allowed(request, env)) return json({ error: "not allowed" }, 401);
      const { ids = [] } = await request.json().catch(() => ({}));
      for (const id of ids.slice(0, 50)) await env.DB.prepare("UPDATE leads SET status = 'synced' WHERE id = ?").bind(String(id)).run();
      return json({ ok: true, synced: ids.length });
    }
    if (url.pathname.startsWith("/api/")) return json({ error: "not found" }, 404);
    return env.ASSETS.fetch(request);
  },
};
