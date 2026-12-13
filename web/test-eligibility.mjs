import assert from "node:assert/strict";
import { ageAt, assess } from "./app/eligibility.ts";
assert.equal(ageAt("2000-03-01", "2026-02-28"), 25);
assert.equal(ageAt("2000-03-01", "2026-03-01"), 26);
assert.equal(ageAt("2001-02-29", "2026-03-01"), undefined);
assert.equal(ageAt("2030-01-01", "2026-03-01"), undefined);
const facts = {
  cutoff: { value: "2026-03-01" },
  age: { value: "18–30 years" },
  relaxation: { value: "SC: 5 years, ST: 5 years, OBC: 3 years" },
  qualification: { value: "स्नातक" },
};
const check = (year, group = "None", degree = "Graduate") =>
  assess(facts, year + "-03-01", degree, group).label;
const yes = "Potentially eligible",
  no = "Does not meet a checked rule",
  unknown = "Insufficient information";
assert.equal(check(2008), yes);
assert.equal(check(2009), no);
assert.equal(check(1996), yes);
assert.equal(check(1995), no);
assert.equal(check(1991, "SC"), yes);
assert.equal(check(1991, "OBC"), no);
assert.equal(check(1991, "EWS"), unknown);
assert.equal(check(2000, "None", "12th pass"), no);
facts.relaxation.value += ", SC: 3 years";
assert.equal(check(1991, "SC"), unknown);
facts.qualification.value = "BSc Physics";
assert.equal(check(2000), unknown);
facts.qualification.value = "Graduate";
delete facts.cutoff;
assert.equal(check(2000), unknown);
