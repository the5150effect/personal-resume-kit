#!/usr/bin/env python3
"""Small, dependency-free helpers for checking and comparing .docx resumes.

Commands:
  text FILE                 numbered paragraph text
  diff OLD NEW              changed / added / removed lines between two docs
  meta FILE                 author, last-modified-by, application, company
  fix-meta FILE "Name"      set author fields to Name, Application to
                            Microsoft Office Word, clear Company (in place)
  check FILE                zip integrity + every XML part parses
  ats FILE                  plain-language check for layouts that trip up
                            applicant tracking systems (tables, text boxes,
                            images, columns, contact info in headers, fonts,
                            standard section headings)
"""
import difflib
import os
import re
import shutil
import sys
import tempfile
import zipfile
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def paragraphs(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    out = []
    for p in root.iter(W + "p"):
        parts = []
        for el in p.iter():
            if el.tag == W + "t" and el.text:
                parts.append(el.text)
            elif el.tag == W + "tab":
                parts.append("\t")
            elif el.tag in (W + "br", W + "cr"):
                parts.append("\n")
        text = "".join(parts).strip()
        if text:
            out.append(text)
    return out


def cmd_text(path):
    for i, line in enumerate(paragraphs(path), 1):
        print(f"{i:4}  {line}")


def cmd_diff(old, new):
    a, b = paragraphs(old), paragraphs(new)
    changes = 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        changes += 1
        for line in a[i1:i2]:
            print(f"- {line}")
        for line in b[j1:j2]:
            print(f"+ {line}")
        print()
    print(f"{changes} change block(s).")


def _field(xml, tag):
    m = re.search(rf"<{tag}(?:\s[^>]*)?>(.*?)</{tag}>", xml, re.S)
    if m:
        return m.group(1)
    if re.search(rf"<{tag}(?:\s[^>]*)?/>", xml):
        return ""
    return None


def read_meta(path):
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        core = z.read("docProps/core.xml").decode("utf-8") if "docProps/core.xml" in names else ""
        app = z.read("docProps/app.xml").decode("utf-8") if "docProps/app.xml" in names else ""
    return {
        "creator": _field(core, "dc:creator"),
        "lastModifiedBy": _field(core, "cp:lastModifiedBy"),
        "Application": _field(app, "Application"),
        "Company": _field(app, "Company"),
    }


def cmd_meta(path):
    for k, v in read_meta(path).items():
        print(f"{k:15} {'(missing)' if v is None else repr(v)}")


def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _set(xml, tag, value):
    value = _esc(value)
    pat_full = rf"(<{tag}(?:\s[^>]*)?>)(.*?)(</{tag}>)"
    if re.search(pat_full, xml, re.S):
        return re.sub(pat_full, lambda m: m.group(1) + value + m.group(3), xml, count=1, flags=re.S)
    pat_empty = rf"<{tag}(\s[^>]*)?/>"
    if re.search(pat_empty, xml):
        return re.sub(pat_empty, f"<{tag}>{value}</{tag}>", xml, count=1)
    return xml  # field absent: leave the part alone rather than guess at namespaces


def cmd_fix_meta(path, name):
    fd, tmp = tempfile.mkstemp(suffix=".docx", dir=os.path.dirname(os.path.abspath(path)))
    os.close(fd)
    try:
        with zipfile.ZipFile(path) as src, zipfile.ZipFile(tmp, "w") as dst:
            for info in src.infolist():
                data = src.read(info.filename)
                if info.filename == "docProps/core.xml":
                    x = data.decode("utf-8")
                    x = _set(x, "dc:creator", name)
                    x = _set(x, "cp:lastModifiedBy", name)
                    data = x.encode("utf-8")
                elif info.filename == "docProps/app.xml":
                    x = data.decode("utf-8")
                    x = _set(x, "Application", "Microsoft Office Word")
                    x = _set(x, "Company", "")
                    data = x.encode("utf-8")
                dst.writestr(info, data)
        shutil.move(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    cmd_meta(path)


def cmd_check(path):
    ok = True
    try:
        with zipfile.ZipFile(path) as z:
            bad = z.testzip()
            if bad:
                print(f"FAIL  corrupt zip entry: {bad}")
                ok = False
            for n in z.namelist():
                if n.endswith(".xml") or n.endswith(".rels"):
                    try:
                        ET.fromstring(z.read(n))
                    except ET.ParseError as e:
                        print(f"FAIL  {n}: {e}")
                        ok = False
    except zipfile.BadZipFile as e:
        print(f"FAIL  not a valid zip: {e}")
        return 1
    print("OK    zip and all XML parts are well-formed" if ok else "Problems found.")
    return 0 if ok else 1


STANDARD_SECTIONS = {
    "summary": ("summary", "profile", "objective", "about"),
    "experience": ("experience", "employment", "work history", "career history"),
    "skills": ("skills", "technologies", "competencies", "technical"),
    "education": ("education", "training", "certification", "certifications"),
}
CONTACT_RE = re.compile(r"@|\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}|linkedin\.com", re.I)


def _xml_text(xml):
    return " ".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", xml))


def cmd_ats(path):
    """Plain-language check for the layout features that trip up applicant tracking systems."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        doc = z.read("word/document.xml").decode("utf-8")
        styles = z.read("word/styles.xml").decode("utf-8") if "word/styles.xml" in names else ""
        hf = {n: z.read(n).decode("utf-8") for n in names
              if re.match(r"word/(header|footer)\d*\.xml$", n)}

    results = []  # (ok, label, plain-language explanation)

    def add(ok, label, why):
        results.append((ok, label, why))

    n = len(re.findall(r"<w:tbl>", doc))
    add(n == 0, f"Tables: {n}",
        "Screening software often reads table cells out of order or skips them. Keep core content out of tables.")

    n = len(re.findall(r"<w:txbxContent", doc))
    add(n == 0, f"Text boxes: {n}",
        "Text inside a text box is often invisible to screening software.")

    n = len(re.findall(r"<w:drawing>|<v:imagedata|<pic:pic", doc))
    add(n == 0, f"Images or graphics: {n}",
        "Software can't read words inside a picture, logo or skills chart.")

    cols = [int(x) for x in re.findall(r'<w:cols\b[^>]*w:num="(\d+)"', doc)]
    multi = max(cols) if cols else 1
    add(multi <= 1, f"Columns: {multi}",
        "Two-column layouts can get read straight across, mixing your sentences together.")

    hidden = [n for n, x in hf.items() if CONTACT_RE.search(_xml_text(x))]
    add(not hidden, "Contact info in the page header/footer: " + (", ".join(hidden) if hidden else "none"),
        "Many systems skip headers and footers, so your name, phone or email can vanish. Put them in the body.")

    fonts = set(re.findall(r'w:ascii="([^"]+)"', doc + styles))
    fonts.discard("")
    add(len(fonts) <= 3, f"Fonts used: {len(fonts)} ({', '.join(sorted(fonts)) or 'default'})",
        "One or two plain fonts read most reliably.")

    paras = [p.lower() for p in paragraphs(path)]
    short = [p for p in paras if len(p) <= 40]
    missing = [k for k, words in STANDARD_SECTIONS.items()
               if not any(w in p for p in short for w in words)]
    add(not missing, "Standard section headings: " + ("all found" if not missing else "missing " + ", ".join(missing)),
        "Software looks for familiar headings (Summary, Experience, Skills, Education) to know where things are.")

    add(path.lower().endswith(".docx"), "File type: " + os.path.splitext(path)[1],
        ".docx is the format screening systems read most reliably.")

    for ok, label, why in results:
        print(f"{'PASS' if ok else 'FIX '}  {label}")
        if not ok:
            print(f"      Why it matters: {why}")
    fails = sum(1 for ok, _, _ in results if not ok)
    print(f"\n{len(results) - fails} of {len(results)} checks passed.")
    return 0 if fails == 0 else 1


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    cmd, args = argv[1], argv[2:]
    if cmd == "text":
        cmd_text(args[0])
    elif cmd == "diff" and len(args) == 2:
        cmd_diff(*args)
    elif cmd == "meta":
        cmd_meta(args[0])
    elif cmd == "fix-meta" and len(args) == 2:
        cmd_fix_meta(*args)
    elif cmd == "check":
        return cmd_check(args[0])
    elif cmd == "ats":
        return cmd_ats(args[0])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
