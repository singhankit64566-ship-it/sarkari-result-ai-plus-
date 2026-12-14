import { origin, catalog } from "../data";
export const dynamic = "force-dynamic";
const escapeXML = (s: string) =>
  s.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
export async function GET() {
  const data = await catalog();
  return new Response(
    `<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>SarkariPulse AI</title><link>${origin}</link><description>Official board notices and reviewed details</description>${data.demo ? "" : data.items.map(([n]) => `<item><title>${escapeXML(n.name + " • " + (n.automatic ? "Auto-published" : n.stage))}</title><link>${origin}/exam/${n.slug}</link><guid isPermaLink="false">${n.id}</guid><pubDate>${new Date(n.ts / 1000).toUTCString()}</pubDate></item>`).join("")}</channel></rss>`,
    { headers: { "Content-Type": "application/rss+xml" } },
  );
}
