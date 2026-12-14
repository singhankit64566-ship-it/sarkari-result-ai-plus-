import { catalog, origin, route, stages } from "../data";
import Portal from "../portal";
import { notFound } from "next/navigation";
import { cache } from "react";
const load = cache(catalog);
type Props = { params: Promise<{ path?: string[] }> };
const pages = [
  "Calendar",
  "Saved",
  "Dashboard",
  "Search",
  "State",
  "Qualification",
  "About",
  "Terms",
  "Disclaimer",
  "Privacy",
  "Contact",
  "SSC",
  "BPSC",
  "NTA",
  ...stages,
];
async function info({ params }: Props) {
  const { path = [] } = await params,
    data = await load(),
    url = "/" + path.join("/");
  const exam = data.items.find((g) => "/exam/" + g[0].slug === url);
  const page = url === "/" ? "Home" : pages.find((s) => route(s) === url);
  if (!page && !exam) notFound();
  return { data, page: page || "Exam", exam, url };
}
export async function generateMetadata(props: Props) {
  const { data, page, exam, url } = await info(props);
  return {
    title:
      (exam?.[0].name ||
        (page === "Home" ? "Government exams, results and deadlines" : page)) +
      " | SarkariPulse AI",
    description:
      exam?.[0].title ||
      "Find SSC, BPSC and NTA announcements, review source documents and track application dates.",
    alternates: { canonical: origin + url },
    robots: {
      index: !data.demo && !["Saved", "Dashboard", "Search"].includes(page),
    },
  };
}
export default async function Page(props: Props) {
  const { data, page, exam } = await info(props);
  const url = process.env.STUDENT_SUPABASE_URL || "";
  const key = process.env.STUDENT_PUBLISHABLE_KEY || "";
  const settings =
    !data.demo &&
    /^https:\/\/[a-z0-9]{20}\.supabase\.co$/.test(url) &&
    /^sb_publishable_[a-zA-Z0-9_-]+$/.test(key)
      ? { url, key }
      : undefined;
  return <Portal settings={settings} data={data} page={page} exam={exam} />;
}
