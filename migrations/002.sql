CREATE TABLE IF NOT EXISTS holds(
 demo INTEGER NOT NULL, slug TEXT NOT NULL, notice TEXT NOT NULL REFERENCES notices,
 reason TEXT NOT NULL, ts BIGINT NOT NULL, PRIMARY KEY(demo,slug)
);
CREATE TABLE IF NOT EXISTS decision_notes(
 decision TEXT PRIMARY KEY REFERENCES audit, reason TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS event_notice ON events(notice,ts);
CREATE INDEX IF NOT EXISTS review_list ON notices(demo,status,created,id);
