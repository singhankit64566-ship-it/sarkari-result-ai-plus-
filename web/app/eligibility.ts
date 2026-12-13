import type { Notice } from "./data";
export const levels = ["10th pass", "12th pass", "Graduate", "Postgraduate"];
const qualifications: Record<string, number> = {
  "10th pass": 0,
  matriculation: 0,
  "12th pass": 1,
  "higher secondary": 1,
  graduate: 2,
  graduation: 2,
  स्नातक: 2,
  postgraduate: 3,
  स्नातकोत्तर: 3,
};
export function ageAt(dob: string, cutoff: string) {
  for (const value of [dob, cutoff]) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return;
    const d = new Date(value);
    if (!Number.isFinite(d.getTime()) || d.toISOString().slice(0, 10) !== value)
      return;
  }
  if (dob > cutoff) return;
  return (
    Number(cutoff.slice(0, 4)) -
    Number(dob.slice(0, 4)) -
    Number(cutoff.slice(5) < dob.slice(5))
  );
}
export function assess(
  f: Notice["facts"],
  dob: string,
  education: string,
  category: string,
) {
  const explanations: string[] = [];
  let failed = false,
    incomplete = false;
  const range =
    /^(\d{1,2})\s*(?:[-–]|to|से)\s*(\d{1,2})(?:\s*(?:years?|वर्ष))?$/i.exec(
      f.age?.value.trim() || "",
    );
  const age = ageAt(dob, f.cutoff?.value || "");
  if (age === undefined || !range || +range[1] > +range[2]) {
    incomplete = true;
    explanations.push(
      "Age check needs a valid birth date, an exact age range and a published cutoff date.",
    );
  } else {
    const min = +range[1],
      max = +range[2];
    const allowances = (f.relaxation?.value || "")
      .split(/[;,\n]/)
      .map((s) =>
        /^(SC|ST|OBC|EWS)\s*[:–-]\s*(\d{1,2})\s*years?$/i.exec(s.trim()),
      )
      .filter((m) => m && m[1].toUpperCase() === category);
    const extra = allowances.length === 1 ? Number(allowances[0]![2]) : 0;
    explanations.push(
      "Age on " +
        f.cutoff.value +
        " is " +
        age +
        ". Published range " +
        min +
        "–" +
        max +
        " years." +
        (extra
          ? " Added " +
            extra +
            " years to the upper limit for " +
            category +
            "."
          : ""),
    );
    if (age < min) {
      failed = true;
      explanations.push("Below the stated minimum age.");
    }
    if (age > max + extra) {
      if (category !== "None" && !extra) {
        incomplete = true;
        explanations.push(
          "No unambiguous age relaxation found for your selection. Check the full notice.",
        );
      } else {
        failed = true;
        explanations.push("Above the upper limit for the selected rule.");
      }
    }
  }
  const required = qualifications[f.qualification?.value.trim().toLowerCase()];
  const level = levels.indexOf(education);
  if (typeof required !== "number" || level < 0) {
    incomplete = true;
    explanations.push(
      "Review the qualification manually. Subject, degree and equivalent qualifications may matter.",
    );
  } else if (level < required) {
    failed = true;
    explanations.push(
      "Your selected education is below the listed " +
        levels[required] +
        " requirement.",
    );
  } else
    explanations.push(
      "Your education meets the listed " + levels[required] + " level.",
    );
  return {
    label: failed
      ? "Does not meet a checked rule"
      : incomplete
        ? "Insufficient information"
        : "Potentially eligible",
    explanations,
  };
}
