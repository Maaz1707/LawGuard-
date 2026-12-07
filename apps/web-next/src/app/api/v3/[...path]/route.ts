import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

async function proxy(request: NextRequest) {
  const configured = process.env.LAWGUARD_API_INTERNAL_URL;
  const backend = configured || (!process.env.VERCEL ? "http://127.0.0.1:3001" : "");
  const failure = (code: string, message: string) => NextResponse.json({ error: { code, message } }, { status: 503 });
  if (!backend) return failure("BACKEND_NOT_CONFIGURED", "The LawGuard analysis service has not been connected to this website yet. Please try again after the service is configured.");
  let target: URL;
  try {
    target = new URL(backend);
    if (!["http:", "https:"].includes(target.protocol) || target.username || target.password) throw new Error("Invalid backend URL");
    if (process.env.VERCEL && (target.protocol !== "https:" || /^(localhost|127\.|0\.|10\.|192\.168\.|\[?::1\]?$)/i.test(target.hostname))) throw new Error("Public HTTPS backend required");
    target.pathname = `${target.pathname.replace(/\/$/, "")}${request.nextUrl.pathname}`;
    target.search = request.nextUrl.search;
  } catch { return failure("BACKEND_CONFIGURATION_INVALID", "The configured LawGuard service address is invalid. A public HTTPS backend is required."); }
  const headers = new Headers();
  for (const name of ["authorization", "content-type", "accept", "x-request-id"]) {
    const value = request.headers.get(name); if (value) headers.set(name, value);
  }
  try {
    const response = await fetch(target, {
      method: request.method, headers,
      body: ["GET", "HEAD"].includes(request.method) ? undefined : await request.arrayBuffer(),
      signal: AbortSignal.timeout(45_000), cache: "no-store", redirect: "manual",
    });
    if (response.status >= 300 && response.status < 400) return failure("BACKEND_REDIRECT", "The analysis service returned an unexpected redirect.");
    const outgoing = new Headers({ "Cache-Control": "no-store" });
    for (const name of ["content-type", "x-request-id", "retry-after"]) {
      const value = response.headers.get(name); if (value) outgoing.set(name, value);
    }
    return new Response(response.body, { status: response.status, headers: outgoing });
  } catch { return failure("BACKEND_UNAVAILABLE", "The LawGuard analysis service is currently unreachable. Please try again later."); }
}

export { proxy as GET, proxy as POST, proxy as PATCH, proxy as PUT, proxy as DELETE, proxy as OPTIONS };
