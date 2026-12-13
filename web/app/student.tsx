"use client";
import { useEffect, useRef, useState } from "react";
import type { SupabaseClient, Session } from "@supabase/supabase-js";
import { Cloud, UserRound } from "lucide-react";
export type CloudSettings = { url: string; key: string };
export type Progress = {
  status: string;
  deadline: string | null;
  revision?: string;
};
type Saved = Record<string, Progress>;
type Student = { client: SupabaseClient; session: Session };
const table = "pulse_applications";
export function useStudent(settings?: CloudSettings) {
  const [client, setClient] = useState<SupabaseClient>();
  const [student, setStudent] = useState<Student>();
  const [loading, setLoading] = useState(Boolean(settings));
  const [error, setError] = useState("");
  useEffect(() => {
    if (!settings) return;
    let stop = false,
      unsubscribe = () => {};
    import("@supabase/supabase-js")
      .then(({ createClient }) => {
        if (stop) return;
        const api = createClient(settings.url, settings.key, {
          auth: { detectSessionInUrl: false },
        });
        setClient(api);
        const { data } = api.auth.onAuthStateChange((_, session) => {
          if (stop) return;
          setStudent(session ? { client: api, session } : undefined);
          setLoading(false);
        });
        unsubscribe = () => data.subscription.unsubscribe();
      })
      .catch(() => {
        setError("Sign-in unavailable. Reload to retry.");
        setLoading(false);
      });
    return () => {
      stop = true;
      unsubscribe();
    };
  }, [settings]);
  return { student, client, loading, error };
}

export function useCloudRecords(student?: Student) {
  const id = student?.session.user.id;
  const client = student?.client;
  const [snapshot, set] = useState<{ id: string; rows: Saved }>();
  const [busy, setBusy] = useState(false);
  const [error, warn] = useState("");
  const [tick, refresh] = useState(0);
  const version = useRef(0);
  const rows = id && snapshot?.id === id ? snapshot.rows : undefined;
  useEffect(() => {
    const current = ++version.current;
    set(undefined);
    warn("");
    setBusy(false);
    if (!client || !id) return;
    async function load() {
      const all: Saved = {};
      for (let from = 0; ; from += 250) {
        const { data, error } = await client!
          .from(table)
          .select("slug,status,deadline,revision")
          .eq("student_id", id!)
          .order("slug")
          .range(from, from + 249);
        if (error || !data) throw Error();
        for (const { slug, ...row } of data) all[slug] = row as Progress;
        if (data.length < 250) break;
      }
      if (current === version.current) set({ id: id!, rows: all });
    }
    load().catch(() => {
      if (current === version.current)
        warn(
          "Could not load your applications. Check your connection and refresh.",
        );
    });
    return () => {
      version.current++;
    };
  }, [client, id, tick]);
  async function change(slug: string, next?: Progress) {
    if (!id || !client || !rows || busy) return;
    const previous = rows[slug],
      current = version.current;
    setBusy(true);
    warn("");
    try {
      const auth = await client.auth.getSession();
      if (auth.data.session?.user.id !== id || current !== version.current)
        throw Error();
      const query = client.from(table);
      const op = next
        ? previous
          ? query
              .update({
                status: next.status,
                deadline: next.deadline,
                revision: crypto.randomUUID(),
              })
              .eq("slug", slug)
              .eq("revision", previous.revision!)
              .eq("student_id", id)
          : query.insert({ slug, status: next.status, deadline: next.deadline })
        : query
            .delete()
            .eq("slug", slug)
            .eq("revision", previous.revision!)
            .eq("student_id", id);
      const { data, error } = await op
        .select("slug,status,deadline,revision")
        .single();
      if (error || !data) throw Error();
      if (current !== version.current) return;
      const changed = { ...rows };
      if (next) changed[slug] = data as Progress;
      else delete changed[slug];
      set({ id, rows: changed });
    } catch {
      if (current === version.current)
        warn(
          "Change not confirmed. Refresh to check for edits from another device.",
        );
    } finally {
      if (current === version.current) setBusy(false);
    }
  }
  return { rows, busy, error, change, refresh: () => refresh((x) => x + 1) };
}

export function Account({
  auth,
  cloud,
}: {
  auth: ReturnType<typeof useStudent>;
  cloud: ReturnType<typeof useCloudRecords>;
}) {
  const [signup, mode] = useState(false),
    [message, report] = useState(""),
    [busy, working] = useState(false);
  const { student, client } = auth;
  if (!client) return <p role="status">{auth.error || "Checking sign-in…"}</p>;
  async function run(fn: () => Promise<void>) {
    report("");
    working(true);
    try {
      await fn();
    } catch {
      report("Unable to reach the account service. Try again.");
    } finally {
      working(false);
    }
  }
  return (
    <section className="account card">
      {student ? (
        <>
          <div className="accountBar">
            <Cloud size={20} />
            <b>{student.session.user.email}</b>
            <button
              className="btn"
              disabled={cloud.busy}
              onClick={cloud.refresh}
            >
              Refresh saved
            </button>
            <button
              className="btn"
              disabled={busy || cloud.busy}
              onClick={() =>
                run(async () => {
                  const { error } = await client.auth.signOut({
                    scope: "local",
                  });
                  if (error) report("Sign out failed. Please retry.");
                })
              }
            >
              Sign out
            </button>
          </div>
          <small>
            {cloud.busy
              ? "Saving…"
              : cloud.rows
                ? "Account bookmarks · Guest bookmarks stay separate. Refresh to see changes from other devices."
                : "Loading applications…"}
          </small>
        </>
      ) : (
        <details>
          <summary>
            <UserRound size={18} /> Sign in or create an account
          </summary>
          <p>
            Save exam progress across devices. Your guest list stays in this
            browser.
          </p>
          <form
            onSubmit={(event) => {
              event.preventDefault();
              const form = event.currentTarget;
              const values = new FormData(form);
              const email = String(values.get("email")).trim();
              const password = String(values.get("password"));
              run(async () => {
                const result = signup
                  ? await client.auth.signUp({ email, password })
                  : await client.auth.signInWithPassword({ email, password });
                if (result.error) {
                  report(
                    signup
                      ? "Registration could not be completed. Check your email and password or try again later."
                      : "Could not sign in. Check your credentials and email confirmation.",
                  );
                  return;
                }
                form.reset();
                if (!result.data.session) {
                  report(
                    "Check your inbox for a confirmation link, then return here to sign in.",
                  );
                  mode(false);
                }
              });
            }}
          >
            <label>
              Email
              <input name="email" type="email" autoComplete="email" required />
            </label>
            <label>
              Password
              <input
                name="password"
                type="password"
                autoComplete={signup ? "new-password" : "current-password"}
                minLength={signup ? 10 : 1}
                required
              />
            </label>
            <button disabled={busy}>
              {signup ? "Create account" : "Sign in"}
            </button>
            <button
              type="button"
              disabled={busy}
              className="btn"
              onClick={() => {
                mode(!signup);
                report("");
              }}
            >
              {signup ? "Use existing account" : "Register"}
            </button>
          </form>
          {signup && (
            <small>
              Use at least 10 characters. Confirm your email if requested.
            </small>
          )}
        </details>
      )}
      {message && <p role="status">{message}</p>}
    </section>
  );
}
