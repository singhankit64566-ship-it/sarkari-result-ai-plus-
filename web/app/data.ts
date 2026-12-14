export type Fact = { value: string; quote: string; page: number; doc: number };
export type Notice = {
  id: string;
  automatic?: boolean;
  slug: string;
  name: string;
  org: string;
  stage: string;
  facts: Record<string, Fact>;
  ts: number;
  success: number | null;
  title: string;
  links: string[];
};
export type Catalog = { demo: boolean; items: Notice[][] };
export const origin = process.env.SITE_URL || "http://localhost:3000";
export async function catalog(): Promise<Catalog> {
  const res = await fetch(
    (process.env.API_ORIGIN || "http://127.0.0.1:8000") + "/api/catalog",
    { cache: "no-store", signal: AbortSignal.timeout(8000) },
  );
  if (!res.ok) throw Error("Catalog unavailable");
  return res.json();
}
export const stages = [
  "Jobs",
  "Results",
  "Admit cards",
  "Answer keys",
  "Admissions",
  "Syllabus",
  "Update",
  "Cancelled",
];
export const route = (s: string) => "/" + s.toLowerCase().replaceAll(" ", "-");
export const date = (v: string | number) =>
  new Date(v).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "Asia/Kolkata",
  });
