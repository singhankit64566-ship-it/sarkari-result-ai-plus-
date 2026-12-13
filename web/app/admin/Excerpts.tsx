import { Fact } from "../data";
export type Candidate = Fact & { method: string };
export type Suggestions = {
  fields: Record<string, Candidate[]>;
  truncated: boolean;
  uncertain: Candidate[];
};
export function Excerpts({
  suggestions,
  facts,
  add,
  shown,
  setShown,
}: {
  shown?: Candidate;
  setShown: (v: Candidate) => void;
  suggestions: Suggestions;
  facts: Record<string, Fact>;
  add: (field: string, citation: Fact) => void;
}) {
  const fields = Object.entries(suggestions.fields);
  function reveal(item: Candidate) {
    const page = document.getElementById(
      "source-" + item.doc + "-" + item.page,
    ) as HTMLDetailsElement | null;
    if (!page) return;
    page.open = true;
    setShown(item);
    requestAnimationFrame(() =>
      (page.querySelector("mark") || page).scrollIntoView({ block: "center" }),
    );
  }
  return (
    <section className="excerpts" id="excerpts">
      <h3>Suggested facts</h3>
      <p>
        {fields.length
          ? "Check each excerpt against the original before adding it."
          : "No matching labels found. Add evidence manually after checking the source."}
      </p>
      {suggestions.uncertain.length > 0 && (
        <details className="ocrReview">
          <summary>
            Check scanned dates manually ({suggestions.uncertain.length})
          </summary>
          <p>
            These lines could not be interpreted reliably. Read the original PDF
            before entering a date.
          </p>
          {suggestions.uncertain.map((item, i) => (
            <div key={i}>
              {item.quote}
              <br />
              <button className="btn" onClick={() => reveal(item)}>
                Document {item.doc} · Page {item.page}
              </button>
            </div>
          ))}
        </details>
      )}
      {suggestions.truncated && (
        <p>Only the first five distinct values per field are shown.</p>
      )}
      {fields.map(([key, rows]) => (
        <section key={key}>
          <b>{key}</b>
          {rows.length > 1 && <span className="warn">Conflicting values</span>}
          {rows.map((item) => {
            const { doc, page, value, quote, method } = item;
            const selected =
              facts[key]?.value === value &&
              facts[key]?.quote === quote &&
              facts[key]?.doc === doc &&
              facts[key]?.page === page;
            return (
              <div key={value} className="excerpt">
                <div>{quote}</div>
                <small>
                  Document {doc} · Page {page}{" "}
                  {method === "ocr" && " · OCR — verify digits"}
                </small>
                <div>
                  <button className="btn" onClick={() => reveal(item)}>
                    {item === shown ? "Highlighted" : "Locate text"}
                  </button>
                  <button
                    aria-label={"Use " + key + " " + value}
                    disabled={selected}
                    onClick={() => {
                      if (
                        !facts[key] ||
                        window.confirm(
                          "Replace the current " + key + " evidence?",
                        )
                      )
                        add(key, { doc, page, value, quote });
                    }}
                  >
                    {selected ? "Added" : facts[key] ? "Replace" : "Add"} ·{" "}
                    {value}
                  </button>
                </div>
              </div>
            );
          })}
        </section>
      ))}
    </section>
  );
}

export function SourceText({ text, quote }: { text: string; quote?: string }) {
  const start = quote ? text.indexOf(quote) : -1;
  return (
    <pre>
      {start < 0 || !quote ? (
        text
      ) : (
        <>
          {text.slice(0, start)}
          <mark>{quote}</mark>
          {text.slice(start + quote.length)}
        </>
      )}
    </pre>
  );
}
