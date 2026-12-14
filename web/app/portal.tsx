"use client";
import { ProgressEditor, useProgress, steps } from "./tracker";
import { Account, CloudSettings, useStudent, useCloudRecords } from "./student";
import { EligibilityCheck } from "./EligibilityCheck";
import { useState, useEffect } from "react";
import { Catalog, Notice, stages, route, date } from "./data";
import {
  CalendarDays,
  ArrowUpRight,
  Search,
  SlidersHorizontal,
  Bookmark,
  ShieldCheck,
  ArrowRight,
  Landmark,
  FileText,
  ChevronRight,
} from "lucide-react";
const info: Record<string, string> = {
  About:
    "SarkariPulse AI is an independent examination guide. We automatically list SSC, BPSC and NTA headlines and source links. Reviewers check additional details before publishing them.",
  Privacy:
    "Guests store progress in this browser. Signed-in users store their email with Supabase Auth and sync saved exam IDs, status and deadline reminders to their account. Birth dates stay in the eligibility form. Remove cloud records using the bookmark control while signed in. Clearing site data only removes local records. We do not ask for identity documents.",
  Disclaimer:
    "This independent service is unaffiliated with government agencies. Check the original notice and any subsequent corrections before acting.",
  Terms:
    "Use this guide for personal research. Official documents remain with the issuing authorities. Dates may change and listings may be incomplete.",
  Contact:
    "For exam-specific enquiries use the issuing commission links below. For a correction, share the exam URL and official notice with the site operator.",
};
const day = (v: Notice) => v.facts.deadline?.value;
const href = (v: Notice) => "/exam/" + v.slug;
export default function Portal({
  data,
  page,
  exam,
  settings,
}: {
  settings?: CloudSettings;
  data: Catalog;
  page: string;
  exam?: Notice[];
}) {
  const [query, Q] = useState(""),
    [org, O] = useState(["BPSC", "SSC", "NTA"].includes(page) ? page : ""),
    [stage, S] = useState(stages.includes(page) ? page : ""),
    [extra, X] = useState(["State", "Qualification"].includes(page)),
    [state, T] = useState(""),
    [edu, E] = useState(""),
    [status, A] = useState(""),
    [before, B] = useState(""),
    [guest, save] = useState<string[]>([]),
    [ready, R] = useState(false);
  const key = data.demo ? "saved-demo" : "saved";
  const auth = useStudent(data.demo ? undefined : settings);
  const cloud = useCloudRecords(auth.student);
  const progress = useProgress(
    key + "-progress",
    auth.student ? cloud : undefined,
  );
  const saved = auth.loading
    ? []
    : auth.student
      ? Object.keys(cloud.rows || {})
      : guest;
  const pending = auth.loading || Boolean(auth.student && !cloud.rows);

  useEffect(() => {
    try {
      const raw = JSON.parse(localStorage.getItem(key) || "[]");
      save(Array.isArray(raw) ? raw.filter((x) => typeof x === "string") : []);
    } catch {
      save([]);
    } finally {
      R(true);
    }
  }, [key]);
  const all = data.items.map((g) => g[0]);
  const today = new Date().toLocaleDateString("sv-SE", {
    timeZone: "Asia/Kolkata",
  });
  const savedOnly = ["Saved", "Dashboard"].includes(page);
  const filtered = all.filter((n) => {
    const f = n.facts,
      deadline = day(n);
    return (
      (!savedOnly || saved.includes(n.slug)) &&
      (!savedOnly ||
        !progress.filter ||
        progress.status(n) === progress.filter) &&
      (!org || org === n.org) &&
      (!stage || stage === n.stage) &&
      (!state || state === f.state?.value) &&
      (!edu || edu === f.qualification?.value) &&
      (!status ||
        (deadline &&
          n.stage !== "Cancelled" &&
          (status === "Expired"
            ? deadline < today
            : deadline >= today && !!f.start && f.start.value <= today))) &&
      (!before || (deadline && deadline <= before)) &&
      query
        .toLowerCase()
        .trim()
        .split(/\s+/)
        .every((word) =>
          [
            n.name,
            n.title,
            n.org,
            n.stage,
            ...Object.values(f).map((c) => c.value),
          ]
            .join(" ")
            .toLowerCase()
            .includes(word),
        )
    );
  });
  const deadlines = filtered
    .filter(
      (n) =>
        !savedOnly || !["Applied", "Not applying"].includes(progress.status(n)),
    )
    .filter((n) => day(n) >= today && n.stage !== "Cancelled")
    .sort((a, b) => day(a).localeCompare(day(b)));
  const list =
    page === "Calendar"
      ? filtered
          .filter((n) => day(n) || n.facts.exam)
          .sort((a, b) =>
            (day(a) || a.facts.exam.value).localeCompare(
              day(b) || b.facts.exam.value,
            ),
          )
      : filtered;
  function mark(n: Notice) {
    const on = saved.includes(n.slug);
    return (
      <button
        disabled={pending || cloud.busy}
        className={"mark " + (on ? "on" : "")}
        aria-pressed={on}
        aria-label={(on ? "Remove " : "Save ") + n.name}
        onClick={() => {
          if (
            on &&
            progress.status(n) !== "Interested" &&
            !window.confirm("Remove this bookmark and its application status?")
          )
            return;
          if (on) progress.remove(n);
          else progress.change(n, "Interested");
          if (auth.student) return;
          const a = on
            ? saved.filter((x) => x !== n.slug)
            : saved.concat(n.slug);
          try {
            localStorage.setItem(key, JSON.stringify(a));
          } catch {
            window.alert(
              "Browser storage is disabled. This bookmark will last only on this page.",
            );
          }
          save(a);
        }}
      >
        <Bookmark size={19} fill={on ? "currentColor" : "none"} />
      </button>
    );
  }
  function select(
    label: string,
    v: string,
    set: (s: string) => void,
    options: string[],
  ) {
    return (
      <select
        aria-label={label}
        value={v}
        onChange={(e) => set(e.target.value)}
      >
        <option value="">{label}</option>
        {options.map((o) => (
          <option key={o}>{o}</option>
        ))}
      </select>
    );
  }
  function reset() {
    progress.choose("");
    Q("");
    S("");
    O("");
    T("");
    E("");
    A("");
    B("");
  }
  const n = exam?.[0];
  const links = (
    <section className="card authorities">
      <h3>
        <Landmark />
        Official portals
      </h3>
      <a href="https://ssc.gov.in/">
        Staff Selection Commission <ArrowUpRight />
      </a>
      <a href="https://bpsc.bihar.gov.in/">
        Bihar Public Service Commission <ArrowUpRight />
      </a>
    </section>
  );
  const home = page === "Home";
  return (
    <>
      {data.demo && (
        <div className="demo">
          Practice mode · All listings and dates are examples only
        </div>
      )}
      <main className="wrap">
        {savedOnly && settings && !data.demo && (
          <Account auth={auth} cloud={cloud} />
        )}
        {cloud.error && (
          <div role="alert" className="card">
            {cloud.error} <button onClick={cloud.refresh}>Retry sync</button>
          </div>
        )}

        {!home && (
          <a className="crumb" href="/">
            Home <ChevronRight size={15} /> {n?.org || page}
          </a>
        )}
        {info[page] ? (
          <div className="grid">
            <article className="card">
              <h1>{page}</h1>
              <p>{info[page]}</p>
            </article>
            {links}
          </div>
        ) : n && exam ? (
          <div className="grid">
            <article className="card detail">
              <div className="bar">
                <span className="kicker">
                  {n.automatic ? (
                    <FileText size={17} />
                  ) : (
                    <ShieldCheck size={17} />
                  )}
                  {data.demo
                    ? "Sample"
                    : n.automatic
                      ? "Auto-published"
                      : "Human reviewed"}{" "}
                  · {n.org} · {n.stage}
                </span>
                {mark(n)}
              </div>
              <h1>{n.name}</h1>
              {n.name !== n.title && <p>{n.title}</p>}
              {n.automatic && (
                <p>
                  This headline came from the official board and has not been
                  reviewed. Check the original PDF before acting.
                </p>
              )}
              <small>
                Published {date(n.ts / 1000)} · Source checked{" "}
                {data.demo
                  ? "N/A"
                  : n.success
                    ? new Date(n.success * 1000).toLocaleString("en-IN", {
                        timeZone: "Asia/Kolkata",
                      }) + " IST"
                    : "unknown"}
              </small>
              <EligibilityCheck notice={n} today={today} />
              {Object.entries(n.facts).map(([k, c]) => (
                <section className="fact" key={k}>
                  <b>{k}</b>
                  <div>
                    {k === "apply" ? (
                      <a href={c.value}>Official application ↗</a>
                    ) : (
                      c.value
                    )}
                    <details>
                      <summary>
                        Document {c.doc} · page {c.page}
                      </summary>
                      <blockquote>{c.quote}</blockquote>
                    </details>
                  </div>
                </section>
              ))}
              {!n.automatic && !Object.keys(n.facts).length && (
                <p>See the source document for full conditions and dates.</p>
              )}
              {n.links.map((url, i) => (
                <a key={url} className="primary" href={url}>
                  {data.demo
                    ? "Commission homepage"
                    : "Official PDF " + (i + 1)}{" "}
                  <ArrowUpRight size={16} />
                </a>
              ))}
              <h2>Notice history</h2>
              {exam.map((v, i) => (
                <details className="history" key={v.id}>
                  <summary>
                    {date(v.ts / 1000)} ·{" "}
                    {v.automatic ? "Auto-published" : v.stage}{" "}
                    {day(v) && " · Deadline " + date(day(v))}
                  </summary>
                  <p>{v.title}</p>
                  {Object.entries(v.facts).map(([k, c]) => (
                    <p key={k}>
                      {k} — {c.value}
                    </p>
                  ))}
                  {v.links.map((l, j) => (
                    <a key={l} href={l}>
                      Source {j + 1} ↗{" "}
                    </a>
                  ))}
                </details>
              ))}
            </article>
            <aside>
              {exam[1] && day(n) && day(exam[1]) && day(n) !== day(exam[1]) && (
                <section className="card">
                  <h3>Deadline changed</h3>
                  <s>{date(day(exam[1]))}</s> → {date(day(n))}
                </section>
              )}
              {links}
              <section className="card">
                <h3>More from {n.org}</h3>
                <a href={route(n.org)}>View all notices →</a>
              </section>
            </aside>
          </div>
        ) : (
          <>
            <section className={home ? "hero" : "plain"}>
              {home && (
                <div className="kicker">
                  <ShieldCheck size={17} /> Independent exam guide
                </div>
              )}
              <h1>
                {home ? (
                  <>
                    Find your next <em>government exam.</em>
                  </>
                ) : page === "Dashboard" ? (
                  "My dashboard"
                ) : (
                  page
                )}
              </h1>
              <p>
                {home
                  ? "Search official notices, follow results and keep track of deadlines."
                  : savedOnly
                    ? "Track your applications. Changing your status does not submit a form."
                    : "Browse announcements and check the original documents."}
              </p>
              <form
                className="search"
                onSubmit={(e) => {
                  e.preventDefault();
                  document
                    .getElementById("results")
                    ?.scrollIntoView({ behavior: "smooth" });
                }}
              >
                <Search size={21} />
                <input
                  type="search"
                  aria-label="Search notices"
                  value={query}
                  onChange={(e) => Q(e.target.value)}
                  placeholder="Search exams or boards"
                />
                <button>Search</button>
              </form>
            </section>
            {progress.warning && <p role="alert">{progress.warning}</p>}
            {savedOnly && ready && !pending && (
              <div className="trackerTabs" aria-label="Application progress">
                {["", ...steps].map((step) => (
                  <button
                    key={step}
                    aria-pressed={progress.filter === step}
                    onClick={() => progress.choose(step)}
                  >
                    {step || "All saved"}{" "}
                    <b>
                      {
                        all.filter(
                          (x) =>
                            saved.includes(x.slug) &&
                            (!step || progress.status(x) === step),
                        ).length
                      }
                    </b>
                  </button>
                ))}
              </div>
            )}
            <div className="grid" id="results">
              <section className="card feed">
                <div className="bar heading">
                  <h2>
                    {home
                      ? "Latest updates"
                      : page === "Calendar"
                        ? "Exam dates"
                        : "Notices"}
                  </h2>
                  <button
                    className="btn"
                    aria-expanded={extra}
                    onClick={() => X(!extra)}
                  >
                    <SlidersHorizontal size={15} />
                    Filters{(org || edu || status || state || before) && " •"}
                  </button>
                </div>
                <div className="tabs">
                  {["", ...stages.slice(0, 6)].map((s) => (
                    <button
                      key={s}
                      aria-pressed={s === stage}
                      onClick={() => S(s)}
                    >
                      {s || "All"}
                    </button>
                  ))}
                </div>
                {extra && (
                  <div className="filters">
                    {select("All boards", org, O, ["SSC", "BPSC", "NTA"])}
                    {select("All states", state, T, [
                      ...new Set(
                        all.map((v) => v.facts.state?.value).filter(Boolean),
                      ),
                    ])}
                    {select("Qualifications", edu, E, [
                      ...new Set(
                        all
                          .map((v) => v.facts.qualification?.value)
                          .filter(Boolean),
                      ),
                    ])}
                    {select("Applications", status, A, ["Open", "Expired"])}
                    <label>
                      Closing by{" "}
                      <input
                        type="date"
                        value={before}
                        onChange={(e) => B(e.target.value)}
                      />
                    </label>
                    <button onClick={reset}>Clear filters</button>
                  </div>
                )}
                {savedOnly && (!ready || pending) ? (
                  <p>Loading bookmarks…</p>
                ) : !list.length ? (
                  <div className="empty">
                    <FileText />
                    <h3>
                      {savedOnly && !saved.length
                        ? "No saved exams yet"
                        : all.length
                          ? "No matching notices"
                          : "No notices yet"}
                    </h3>
                    {(savedOnly && !saved.length) || !all.length ? (
                      <a href="/">Browse home →</a>
                    ) : (
                      <button onClick={reset}>Clear search and filters</button>
                    )}
                  </div>
                ) : (
                  list.map((v) => (
                    <div
                      key={v.id}
                      className={savedOnly ? "progressRow" : undefined}
                    >
                      <div className="row">
                        <a href={href(v)}>
                          <span className={"seal " + v.org}>
                            <Landmark size={20} />
                            {v.org}
                          </span>
                          <div>
                            <small>
                              <span
                                className={"tag t" + stages.indexOf(v.stage)}
                              >
                                {v.automatic ? "Auto-published" : v.stage}
                              </span>{" "}
                              {date(v.ts / 1000)}
                            </small>
                            <strong>{v.name}</strong>
                            {day(v) && <small>Apply by {date(day(v))}</small>}
                            {v.facts.exam && (
                              <small> · Exam {date(v.facts.exam.value)}</small>
                            )}
                          </div>
                        </a>
                        {mark(v)}
                      </div>
                      {savedOnly && (
                        <ProgressEditor
                          item={v}
                          tracker={progress}
                          today={today}
                        />
                      )}
                    </div>
                  ))
                )}
              </section>
              <aside>
                <section className="card dates">
                  <h3>
                    <CalendarDays />
                    {savedOnly ? "Deadlines to act on" : "Upcoming deadlines"}
                  </h3>
                  {!deadlines.length && (
                    <p>No upcoming deadlines for this selection.</p>
                  )}
                  {deadlines.slice(0, 4).map((v) => (
                    <a className="due" key={v.id} href={href(v)}>
                      <span>
                        {day(v).slice(-2)}
                        <small>{date(day(v)).split(" ")[1]}</small>
                      </span>
                      <div>
                        <b>{v.name}</b>
                        <small>
                          {v.org} ·{" "}
                          {day(v) === today
                            ? "Today"
                            : Math.round(
                                (Date.parse(day(v)) - Date.parse(today)) /
                                  86400000,
                              ) + " days left"}
                        </small>
                      </div>
                    </a>
                  ))}
                  <a className="more" href="/calendar">
                    View calendar <ArrowRight size={16} />
                  </a>
                </section>
                {links}
                <section className="card">
                  <h3>Explore by</h3>
                  <div className="links">
                    {["State", "Qualification", "SSC", "BPSC", "NTA"].map(
                      (t) => (
                        <a key={t} href={route(t)}>
                          {t}
                        </a>
                      ),
                    )}
                  </div>
                </section>
              </aside>
            </div>
          </>
        )}
      </main>
    </>
  );
}
