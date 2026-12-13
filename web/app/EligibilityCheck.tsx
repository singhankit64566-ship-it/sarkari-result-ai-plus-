import { useState } from "react";
import type { Notice } from "./data";
import { assess, levels } from "./eligibility";
import { ClipboardCheck } from "lucide-react";
export function EligibilityCheck({
  notice,
  today,
}: {
  notice: Notice;
  today: string;
}) {
  const [dob, birth] = useState(""),
    [education, level] = useState(""),
    [category, group] = useState("None"),
    [show, report] = useState(false);
  const result = show ? assess(notice.facts, dob, education, category) : null;
  if (notice.stage !== "Jobs") return null;
  return (
    <details className="eligibility">
      <summary>
        <ClipboardCheck size={18} /> Check my eligibility
      </summary>
      <p>
        Compare age and education with this notice. Your answers stay on this
        page.
      </p>
      <form
        onChange={() => report(false)}
        onSubmit={(e) => {
          e.preventDefault();
          report(true);
        }}
        autoComplete="off"
      >
        <label>
          Date of birth
          <input
            required
            type="date"
            min="1900-01-01"
            max={today}
            value={dob}
            onChange={(e) => birth(e.target.value)}
          />
        </label>
        <label>
          Highest qualification
          <select
            value={education}
            required
            onChange={(e) => level(e.target.value)}
          >
            <option value="">Select education</option>
            {levels.concat("Other").map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
        <label>
          Age relaxation
          <select value={category} onChange={(e) => group(e.target.value)}>
            {["None", "SC", "ST", "OBC", "EWS", "Other"].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
        <button>Check requirements</button>
        <button
          type="button"
          className="btn"
          onClick={() => {
            birth("");
            level("");
            group("None");
            report(false);
          }}
        >
          Clear answers
        </button>
      </form>
      {result && (
        <div role="status">
          <b>{result.label}</b>
          <ul>
            {result.explanations.map((x) => (
              <li key={x}>{x}</li>
            ))}
          </ul>
          <small>
            Check the official notice for domicile, proof of category, exact
            birth-date limits and all remaining conditions. This check does not
            determine final eligibility.
          </small>
        </div>
      )}
    </details>
  );
}
