"use client";
import { Excerpts, Suggestions, Candidate, SourceText } from "./Excerpts";
import { useState } from "react";
import { Fact, stages } from "../data";
type N = {
  automatic?: boolean;
  reason?: string;
  slug?: string;
  id: string;
  title: string;
  status: string;
  org: string;
};
type Queue = {
  notices: N[];
  size: number;
  page: number;
  total: number;
  sources: {
    org: string;
    success: number;
    error: string;
    due: number;
    queued: number;
    failed: number;
  }[];
  jobs: { id: string; org: string; error: string }[];
  audit: {
    id: string;
    action: string;
    reason?: string;
    notice: string;
    ts: number;
  }[];
  fields: string[];
};
type Review = {
  candidates: Suggestions;
  notice: N;
  hold: { reason: string }[];
  docs: {
    url: string;
    digest: string;
    pages: { method: string; text: string; page: number; tables: unknown[] }[];
  }[];
  entry: {
    name: string;
    automatic?: boolean;
    links?: string[];
    slug: string;
    stage: string;
    facts: Record<string, Fact>;
  };
};
export default function Admin() {
  const [shown, setShown] = useState<Candidate>();
  const [search, setSearch] = useState(""),
    [status, setStatus] = useState(""),
    [reason, setReason] = useState("");
  const [token, K] = useState(""),
    [queue, Q] = useState<Queue>(),
    [review, R] = useState<Review>(),
    [msg, M] = useState(""),
    [field, F] = useState("deadline"),
    [confirmed, C] = useState(false);
  async function request(path = "", body?: unknown) {
    const r = await fetch("/api/admin" + path, {
      headers: {
        Authorization: "Bearer " + token,
        "Content-Type": "application/json",
      },
      ...(body !== undefined
        ? { method: "POST", body: JSON.stringify(body) }
        : {}),
    });
    if (!r.ok) throw Error(JSON.stringify((await r.json()).detail));
    return r.json();
  }
  async function run(fn: () => Promise<void>) {
    M("Working…");
    try {
      await fn();
      M("");
    } catch (e) {
      M(String(e));
    }
  }
  async function load(page = queue?.page || 1) {
    Q(
      await request(
        "?" + new URLSearchParams({ page: String(page), status, search }),
      ),
    );
    setReason("");
    R(undefined);
    setShown(undefined);
    C(false);
  }
  const e = review?.entry;
  function update(change: Partial<Review["entry"]>) {
    if (review) {
      C(false);
      R({ ...review, entry: { ...review.entry, ...change } });
    }
  }
  function decide(action: string) {
    run(async () => {
      await request(
        "/" + review?.notice.id + "/" + action,
        action === "reject" ? null : e,
      );
      await load();
    });
  }
  return (
    <main className="wrap admin">
      <div className="bar">
        <h1>Review desk</h1>
        {queue && (
          <button
            onClick={() => {
              Q(undefined);
              K("");
              setReason("");
              setSearch("");
              setStatus("");
              R(undefined);
              setShown(undefined);
              M("");
            }}
          >
            Sign out
          </button>
        )}
      </div>
      <p role="status">{msg}</p>
      {!queue ? (
        <form
          className="card"
          onSubmit={(a) => {
            a.preventDefault();
            run(() => load(1));
          }}
        >
          <label>
            Reviewer token
            <input
              type="password"
              required
              value={token}
              onChange={(a) => K(a.target.value)}
            />
          </label>
          <button>Sign in</button>
        </form>
      ) : (
        <>
          <div className="filters">
            {queue.sources.map((s) => (
              <span key={s.org}>
                {s.org} ·{" "}
                {s.success
                  ? new Date(s.success * 1000).toLocaleString()
                  : "No successful poll"}{" "}
                · {s.queued} queued · {s.failed} failed ·{" "}
                {s.due
                  ? "Next check due " +
                    new Date(s.due * 1000).toLocaleTimeString()
                  : "First check pending"}{" "}
                {s.error}
              </span>
            ))}
            <button onClick={() => run(() => load())}>Refresh queue</button>
          </div>
          {review && e ? (
            <section className="review">
              <article className="card">
                <h2>{review.notice.title}</h2>
                {e.automatic && (
                  <>
                    <p>
                      Auto-published from the official board. You can remove it
                      immediately, even while the PDF is waiting for processing.
                    </p>
                    {!review.docs.length &&
                      e.links?.map((url, index) => (
                        <p key={url}>
                          <a href={url} target="_blank" rel="noreferrer">
                            Open official PDF {index + 1} ↗
                          </a>
                        </p>
                      ))}
                  </>
                )}
                <Excerpts
                  shown={shown}
                  setShown={setShown}
                  key={review.notice.id}
                  suggestions={review.candidates}
                  facts={e.facts}
                  add={(k, c) => update({ facts: { ...e.facts, [k]: c } })}
                />
                {review.docs.map((d, i) => (
                  <div key={i}>
                    <a href={d.url} target="_blank" rel="noreferrer">
                      Document {i + 1} · Open original ↗
                    </a>
                    {!review.notice.id.startsWith("sample") && (
                      <button
                        onClick={() =>
                          run(async () => {
                            const r = await fetch(
                              "/api/admin/file/" + d.digest,
                              { headers: { Authorization: "Bearer " + token } },
                            );
                            if (!r.ok) throw Error("Archive unavailable");
                            const a = document.createElement("a");
                            a.href = URL.createObjectURL(await r.blob());
                            a.download = d.digest + ".pdf";
                            a.click();
                            setTimeout(
                              () => URL.revokeObjectURL(a.href),
                              30000,
                            );
                          })
                        }
                      >
                        Download archived version
                      </button>
                    )}
                    {d.pages.map((p) => (
                      <details
                        id={"source-" + (i + 1) + "-" + p.page}
                        key={p.page}
                        open={p.page === 1}
                      >
                        <summary>
                          Page {p.page} ·{" "}
                          {p.method === "ocr"
                            ? "OCR • check every digit"
                            : p.method}
                        </summary>
                        <SourceText
                          text={p.text}
                          quote={
                            shown?.doc === i + 1 && shown.page === p.page
                              ? shown.quote
                              : undefined
                          }
                        />
                        <a href="#excerpts">Back to suggested facts ↑</a>
                        {!!p.tables.length && (
                          <pre>{JSON.stringify(p.tables)}</pre>
                        )}
                      </details>
                    ))}
                  </div>
                ))}
              </article>
              <section className="card">
                <h2>Review publication</h2>
                {review.notice.status === "published" && (
                  <div className="visibility">
                    <b>
                      {review.hold.length ? "Withdrawn" : "Published"} ·{" "}
                      {review.entry.slug}
                    </b>
                    <p>
                      {review.hold.length
                        ? "Hidden from public pages. Reason: " +
                          review.hold[0].reason
                        : "Withdraw all versions from public listings, feeds and the exam page."}
                    </p>
                    <label>
                      Decision reason
                      <textarea
                        value={reason}
                        maxLength={500}
                        onChange={(event) => setReason(event.target.value)}
                      />
                    </label>
                    <button
                      disabled={reason.trim().length < 5 || msg === "Working…"}
                      onClick={() => {
                        const withdraw = !review.hold.length;
                        if (
                          window.confirm(
                            withdraw
                              ? "Withdraw the whole exam page?"
                              : "Restore the last published version and history? Unsaved edits are excluded.",
                          )
                        )
                          run(async () => {
                            await request("/visibility/" + review.notice.id, {
                              withdraw,
                              reason,
                            });
                            await load();
                          });
                      }}
                    >
                      {review.hold.length ? "Restore exam" : "Withdraw exam"}
                    </button>
                  </div>
                )}
                <p>
                  Use the same slug for updates to one exam cycle. Publishing
                  replaces the current fact sheet. Older versions remain in the
                  history.
                </p>
                <label>
                  Exam name
                  <input
                    value={e.name}
                    onChange={(a) => update({ name: a.target.value })}
                  />
                </label>
                <label>
                  Canonical slug
                  <input
                    placeholder={review.notice.org.toLowerCase() + "-exam-year"}
                    readOnly={review.notice.status === "published"}
                    value={e.slug}
                    onChange={(a) => update({ slug: a.target.value })}
                  />
                </label>
                <label>
                  Stage
                  <select
                    value={e.stage}
                    onChange={(a) => update({ stage: a.target.value })}
                  >
                    {stages.map((s) => (
                      <option key={s}>{s}</option>
                    ))}
                  </select>
                </label>
                {Object.entries(e.facts).map(([k, c]) => (
                  <fieldset key={k}>
                    <legend>{k}</legend>
                    {(["value", "quote", "page", "doc"] as (keyof Fact)[]).map(
                      (key) => (
                        <label key={key}>
                          {key}
                          <textarea
                            rows={key === "quote" ? 3 : 1}
                            value={c[key]}
                            onChange={(a) =>
                              update({
                                facts: {
                                  ...e.facts,
                                  [k]: {
                                    ...c,
                                    [key]:
                                      typeof c[key] === "number"
                                        ? Number(a.target.value)
                                        : a.target.value,
                                  },
                                },
                              })
                            }
                          />
                        </label>
                      ),
                    )}
                    <button
                      onClick={() => {
                        const f = { ...e.facts };
                        delete f[k];
                        update({ facts: f });
                      }}
                    >
                      Remove
                    </button>
                  </fieldset>
                ))}
                <select
                  aria-label="Fact"
                  value={field}
                  onChange={(a) => F(a.target.value)}
                >
                  {queue.fields.map((f) => (
                    <option key={f}>{f}</option>
                  ))}
                </select>
                <button
                  disabled={!!e.facts[field]}
                  onClick={() =>
                    update({
                      facts: {
                        ...e.facts,
                        [field]: { value: "", quote: "", doc: 1, page: 1 },
                      },
                    })
                  }
                >
                  Add evidence
                </button>
                <p>
                  Use exact text, ISO dates and verbatim quotes. Check related
                  notices, date meaning, eligibility and OCR against originals.
                </p>
                <label>
                  <input
                    type="checkbox"
                    checked={confirmed}
                    onChange={(a) => C(a.target.checked)}
                  />{" "}
                  I checked the original and every claim.
                </label>
                <button
                  disabled={!confirmed || !review.docs.length}
                  onClick={() =>
                    decide(
                      review.notice.status === "published"
                        ? "correct"
                        : "publish",
                    )
                  }
                >
                  {review.notice.status === "published"
                    ? review.hold.length
                      ? "Save hidden correction"
                      : "Publish correction"
                    : "Approve and publish"}
                </button>
                {review.notice.status === "pending" && (
                  <button onClick={() => decide("reject")}>Reject</button>
                )}
              </section>
            </section>
          ) : (
            <section className="card">
              <h2>Notice queue</h2>
              <form
                className="queueTools"
                onSubmit={(event) => {
                  event.preventDefault();
                  run(() => load(1));
                }}
              >
                <input
                  aria-label="Find notices"
                  type="search"
                  placeholder="Find a board, title or slug"
                  maxLength={120}
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                />
                <select
                  aria-label="Decision status"
                  value={status}
                  onChange={(event) => setStatus(event.target.value)}
                >
                  <option value="">All statuses</option>
                  {[
                    "pending",
                    "published",
                    "automatic",
                    "withdrawn",
                    "rejected",
                  ].map((t) => (
                    <option key={t}>{t}</option>
                  ))}
                </select>
                <button>Find notices</button>
              </form>
              <div className="queueNav">
                <span>
                  {queue.total} notices · Page {queue.page} of{" "}
                  {Math.max(1, Math.ceil(queue.total / queue.size))}
                </span>
                <button
                  disabled={queue.page === 1}
                  onClick={() => run(() => load(queue.page - 1))}
                >
                  Previous
                </button>
                <button
                  disabled={queue.page * queue.size >= queue.total}
                  onClick={() => run(() => load(queue.page + 1))}
                >
                  Next
                </button>
              </div>
              {!queue.notices.length && (
                <p>
                  No notices match this view. Check filters or worker status.
                </p>
              )}
              {queue.notices.map((n) => (
                <div key={n.id} className="queueListing">
                  <button
                    className="item"
                    key={n.id}
                    disabled={n.status === "rejected"}
                    onClick={() =>
                      run(async () => {
                        C(false);
                        setReason("");
                        R(await request("/" + n.id));
                      })
                    }
                  >
                    {n.org} ·{" "}
                    {n.reason
                      ? "withdrawn"
                      : n.automatic
                        ? "auto-published"
                        : n.status}{" "}
                    — {n.title}
                  </button>
                  {n.status === "published" && (
                    <button
                      className="btn moderation"
                      disabled={msg === "Working…"}
                      onClick={() => {
                        const withdraw = !n.reason;
                        if (
                          !window.confirm(
                            (withdraw
                              ? "Remove this notice and its history from the website?"
                              : "Restore this notice and its history?") +
                              "\n\n" +
                              n.title,
                          )
                        )
                          return;
                        run(async () => {
                          await request("/visibility/" + n.id, {
                            withdraw,
                            reason: withdraw
                              ? "Removed by admin from notice queue"
                              : "Restored by admin from notice queue",
                          });
                          await load();
                        });
                      }}
                    >
                      {n.reason ? "Restore notice" : "Remove from website"}
                    </button>
                  )}
                </div>
              ))}
              <h3>Failed jobs</h3>
              {queue.jobs.map((j) => (
                <p key={j.id}>
                  {j.org} {j.error}
                  <button
                    onClick={() =>
                      run(async () => {
                        await request("/retry/" + j.id, {});
                        await load();
                      })
                    }
                  >
                    Retry
                  </button>
                </p>
              ))}
              <h3>Decision log</h3>
              {queue.audit.map((a) => (
                <p key={a.id}>
                  {new Date(a.ts * 1000).toLocaleString()} · {a.action} ·{" "}
                  {a.notice.slice(0, 12)} {a.reason && " — " + a.reason}
                </p>
              ))}
            </section>
          )}
        </>
      )}
    </main>
  );
}
