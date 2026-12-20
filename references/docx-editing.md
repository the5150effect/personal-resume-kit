# Editing a .docx in place

Why in place: rebuilding a resume from extracted text loses the user's fonts, bullet styles, spacing and tab stops, and they notice. Editing the XML inside the file keeps everything you didn't mean to touch.

## The shape of a .docx

A .docx is a zip. The parts that matter:
- `word/document.xml` holds the body text, in paragraphs (`<w:p>`) made of runs (`<w:r>`) holding text (`<w:t>`).
- `docProps/core.xml` holds the author (`dc:creator`) and last-modified-by (`cp:lastModifiedBy`).
- `docProps/app.xml` holds the application name and company.

## Safe workflow

1. **Copy first.** If Word has the file open, it may be locked. Copy the master to the new tailored filename (or a temp folder) and work on the copy only.
2. **Look before you cut.** Run `python scripts/docx_tools.py text file.docx` to see the paragraphs, numbered. Then find the exact XML for the paragraph you're changing.
3. **Watch for split runs.** Word often splits one visible sentence across several `<w:r>` runs (spell-check marks, a bold word, revision IDs). A plain find-and-replace on the sentence will miss. Either:
   - replace the text inside each run separately, or
   - for a rewritten bullet, keep the first run's `<w:rPr>` (its formatting), put the whole new text in that run, and remove the other runs in that paragraph.
4. **New bullets:** copy an existing bullet paragraph whole (its `<w:pPr>` carries the bullet style and numbering) and change only its text. Don't hand-write numbering XML.
5. **Escape text:** `&` → `&amp;`, `<` → `&lt;`, `>` → `&gt;`. Add `xml:space="preserve"` to any `<w:t>` that starts or ends with a space.
6. **Repack the zip properly.** Copy every other entry across byte-for-byte, in the same order, with the same compression, and replace only the parts you changed. Write files as UTF-8.
7. **Verify** with `diff`, `meta` and `check` (below). Ask the user to open it in Word for a final look at the layout.

## scripts/docx_tools.py

Uses only the Python standard library.

```
python scripts/docx_tools.py text FILE            # numbered paragraphs
python scripts/docx_tools.py diff OLD NEW         # changed, added and removed lines
python scripts/docx_tools.py meta FILE            # creator, lastModifiedBy, Application, Company
python scripts/docx_tools.py fix-meta FILE "Full Name"   # set author fields, Application to Microsoft Office Word, clear Company
python scripts/docx_tools.py check FILE           # zip integrity plus every XML part parses
python scripts/docx_tools.py ats FILE             # ATS layout check, with plain-language reasons
```

`fix-meta` rewrites the file in place. Run it on the tailored copy, never on the user's master unless they ask.
