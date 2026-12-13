"""Find reviewable excerpts in public notices. No network, no publishing."""

import re
from datetime import date

DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
DATE = re.compile(
    r"(?<![\d./-])(?:\d{4}-\d{2}-\d{2}|\d{1,2}([./-])\d{1,2}\1\d{4})(?!\d)"
)
LABELS = {
    "deadline": r"application (?:deadline|closing date|end date)|(?:last|closing) date(?: and time)? (?:for|of) (?:submission of |receipt of |submitting )?(?:online )?applications?|(?:ऑनलाइन )?आवेदन(?: पत्र)?(?: जमा| करने| भरने| प्राप्त करने| जमा करने)* की (?:अंतिम|अन्तिम) (?:तिथि|तारीख)",
    "start": r"application (?:start|opening) date|opening date (?:of|for) (?:online )?applications?|(?:ऑनलाइन )?आवेदन(?: करने| भरने)? की (?:प्रारंभिक|प्रारम्भिक|आरंभ) तिथि",
    "exam": r"exam(?:ination)? date|date of (?:the )?examination|परीक्षा की (?:तिथि|तारीख)",
    "cutoff": r"age (?:as (?:of|on)|cut[- ]?off date)|आयु की गणना की तिथि",
    "vacancies": r"total (?:number of )?(?:vacancies|posts)|कुल (?:रिक्तियां|रिक्तियाँ|रिक्त पद|पदों की संख्या)",
    "advertisement": r"(?:advt\.?|advertisement) (?:no\.?|number)|विज्ञापन (?:संख्या|सं०|सं\.)",
    "qualification": r"(?:essential |educational |minimum )?qualifications?|शैक्षणिक योग्यता|शैक्षिक योग्यता",
    "fee": r"application fee|आवेदन शुल्क",
    "salary": r"pay scale|salary|वेतनमान",
    "age": r"age limit|आयु सीमा",
    "documents": r"required documents|documents required|आवश्यक दस्तावेज",
    "summary": r"subject|विषय",
}
PATTERNS = {
    k: re.compile(
        r"^\s*(?:\d{1,2}[.)]\s+)?(?:" + v + r")\s*(?:[:=|–—-]+\s*|\s+)(.+)$", re.I
    )
    for k, v in LABELS.items()
}
DATES = {"deadline", "start", "exam", "cutoff"}


def iso_dates(text):
    for match in DATE.finditer(text.translate(DIGITS)):
        parts = list(map(int, re.split("[./-]", match.group())))
        if match[1]:
            parts.reverse()
        try:
            yield date(*parts).isoformat()
        except ValueError:
            continue


def extract_line(line):
    if not 5 <= len(line) <= 900:
        return
    for key, pattern in PATTERNS.items():
        m = pattern.fullmatch(line)
        if not m:
            continue
        val = m[1].strip()
        if key in DATES:
            if not DATE.fullmatch(val.translate(DIGITS)):
                return
            val = next(iso_dates(val), None)
        elif key == "vacancies":
            if not re.fullmatch(r"[1-9][0-9]{0,7}", val):
                return
        elif key == "advertisement":
            if not re.fullmatch(r"[A-Za-z0-9./-]{2,60}", val):
                return
        elif not re.search(r"[:=|–—]", line):
            return
        if val and len(val) <= 500:
            return key, val
        return


def candidates(docs):
    # Limit review payload even for pathological extracted text.
    found = {}
    uncertain = []
    truncated = False
    for index, doc in enumerate(docs, 1):
        for page in doc["pages"]:
            lines = page["text"].splitlines(keepends=True)
            for pos, line in enumerate(lines):
                quote = line.strip()
                parsed = extract_line(quote)
                if not parsed:
                    if (
                        page["method"] == "ocr"
                        and 5 <= len(quote) <= 500
                        and len(uncertain) < 10
                        and re.search(
                            r"तिथि|तारीख|deadline|date of|last date", quote, re.I
                        )
                        and re.search(r"\d", quote)
                    ):
                        uncertain.append(
                            dict(
                                value="",
                                doc=index,
                                page=page["page"],
                                quote=quote,
                                method="ocr",
                            )
                        )
                    continue
                key, val = parsed
                if key == "summary":
                    val = val.lstrip("- ").strip()
                    if not val:
                        continue
                    for offset in (1, 2):
                        if val.endswith((".", "।", "!", "?")) or pos + offset >= len(
                            lines
                        ):
                            break
                        extra = lines[pos + offset].strip()
                        if (
                            not extra
                            or len(extra) > 160
                            or extract_line(extra)
                            or re.match(r"^\d+[.)]", extra)
                        ):
                            break
                        combined = "".join(lines[pos : pos + offset + 1]).strip()
                        if len(combined) > 500:
                            break
                        quote = combined
                        val = combined[combined.index(val) :]

                bucket = found.setdefault(key, {})
                if val in bucket:
                    continue
                if len(bucket) >= 5:
                    truncated = True
                    continue
                bucket[val] = dict(
                    value=val,
                    doc=index,
                    page=page["page"],
                    quote=quote,
                    method=page["method"],
                )
    return dict(
        fields={k: list(v.values()) for k, v in found.items()},
        truncated=truncated,
        uncertain=uncertain,
    )
