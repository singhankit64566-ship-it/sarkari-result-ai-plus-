import { useEffect, useState } from "react";
import type { useCloudRecords } from "./student";
import { date, Notice } from "./data";
export const steps = ["Interested", "Preparing", "Applied", "Not applying"];
type Progress = { status: string; deadline: string | null };
type Records = Record<string, Progress>;
export function useProgress(
  key: string,
  cloud?: ReturnType<typeof useCloudRecords>,
) {
  const [local, set] = useState<Records>({});
  const [filter, choose] = useState("");
  const [warning, warn] = useState("");
  useEffect(() => {
    try {
      const raw = JSON.parse(localStorage.getItem(key) || "{}");
      set(
        Object.fromEntries(
          Object.entries(raw as Records).filter(
            ([, r]) =>
              r &&
              steps.includes(r.status) &&
              (r.deadline === null ||
                (typeof r.deadline === "string" &&
                  /^\d{4}-\d{2}-\d{2}$/.test(r.deadline))),
          ),
        ),
      );
    } catch {
      warn("Local progress couldn't be read. Check browser storage.");
    }
  }, [key]);
  const records: Records = cloud ? cloud.rows || {} : local;
  function write(next: Records) {
    set(next);
    try {
      localStorage.setItem(key, JSON.stringify(next));
      warn("");
    } catch {
      warn("Changes will be lost on reload. Browser storage is unavailable.");
    }
  }
  function status(n: Notice) {
    return records[n.slug]?.status || steps[0];
  }
  function change(n: Notice, value: string, reviewed = false) {
    const next = {
      status: value,
      deadline:
        !reviewed && records[n.slug]
          ? records[n.slug].deadline
          : n.facts.deadline?.value || null,
    };
    if (cloud) {
      void cloud.change(n.slug, next);
      return;
    }
    write({ ...records, [n.slug]: next });
  }
  function remove(n: Notice) {
    if (cloud) {
      void cloud.change(n.slug);
      return;
    }
    const copy = { ...records };
    delete copy[n.slug];
    write(copy);
  }
  return {
    busy: cloud?.busy,
    records,
    filter,
    choose,
    warning,
    status,
    change,
    remove,
  };
}
export function ProgressEditor({
  item,
  tracker,
  today,
}: {
  item: Notice;
  tracker: ReturnType<typeof useProgress>;
  today: string;
}) {
  const old = tracker.records[item.slug];
  const status = tracker.status(item);
  const deadline = item.facts.deadline?.value || null;
  const changed = old && old.deadline !== deadline;
  const action =
    item.stage === "Cancelled"
      ? "Cancelled · Check the notice"
      : status === "Applied"
        ? "Keep your application receipt"
        : status === "Not applying"
          ? "No action planned"
          : !deadline
            ? "Check the official notice for dates"
            : deadline < today
              ? "Application deadline passed"
              : item.facts.start?.value > today
                ? "Opens " + date(item.facts.start.value)
                : deadline === today
                  ? "Deadline today · Check the cutoff time"
                  : "Due " + date(deadline);
  return (
    <div className="progressEditor">
      <label>
        My status{" "}
        <select
          disabled={tracker.busy}
          aria-label={"My status for " + item.name}
          value={status}
          onChange={(e) => tracker.change(item, e.target.value)}
        >
          {steps.map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
      </label>
      <span>{action}</span>
      {changed && (
        <div className="deadlineChange">
          Deadline update ·{" "}
          {old.deadline ? date(old.deadline) : "Previously unknown"} →{" "}
          {deadline ? date(deadline) : "Date no longer listed"}{" "}
          <button
            disabled={tracker.busy}
            onClick={() => tracker.change(item, status, true)}
          >
            Mark reviewed
          </button>
        </div>
      )}
    </div>
  );
}
