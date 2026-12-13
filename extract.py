import sys, subprocess, json, os


def read(path):
    import pdfplumber

    out = []
    with pdfplumber.open(path) as pdf:
        if len(pdf.pages) > 100:
            raise ValueError("oversized document")
        for n, page in enumerate(pdf.pages, 1):
            text = page.extract_text() or ""
            tables = page.extract_tables()
            method = "native"
            if len(text.strip()) < 40:
                img = subprocess.check_output(
                    [
                        "pdftoppm",
                        "-f",
                        str(n),
                        "-l",
                        str(n),
                        "-singlefile",
                        "-scale-to",
                        "2400",
                        "-png",
                        path,
                    ],
                    timeout=20,
                )
                text = subprocess.check_output(
                    [
                        "tesseract",
                        "stdin",
                        "stdout",
                        "-l",
                        os.getenv("OCR_LANG", "eng"),
                    ],
                    input=img,
                    timeout=35,
                ).decode()
                method = "ocr"
            out.append(dict(page=n, text=text, tables=tables, method=method))
    return out


if __name__ == "__main__":
    if sys.platform.startswith("linux"):
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (1500 * 1024**2,) * 2)
        resource.setrlimit(resource.RLIMIT_CPU, (100, 100))
    print(json.dumps(read(sys.argv[1])))
