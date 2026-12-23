# Print-ready packaging

A Claude skill that turns a customer's packaging or label design into print-ready sheets and ink plates.

**You get**
- A vector print PDF: labels repeated on a sheet, 3 mm bleed, crop marks, CMYK plus spot inks
- A plate PDF with one page per ink (3 label sizes x 5 inks = 15 plates)
- A check that the sheets still match the original artwork, ink by ink

## Use it

1. Download this repo as a ZIP (Code > Download ZIP) and add it to Claude as a skill, if your plan or organization allows custom skills. For Claude Code, clone it into `~/.claude/skills/print-ready-packaging`.
2. Share a design and ask Claude to make it print ready.

A finished AI or PDF label goes straight to sheets and plates. A flat picture has to be rebuilt first, so Claude asks for the size, legal text, barcode number, certificates and logo files.

## Scripts

| Script | Does |
|---|---|
| `setup.sh` | Installs Ghostscript and the Python packages (Debian/Ubuntu) |
| `inspect_art.py` | Reports page size, inks, image resolution, crop marks |
| `label_kit.py` | Helpers to rebuild a label: outlined text (Urdu included), EAN-13, CMYK photos |
| `impose.py` | Repeats one label on a sheet with bleed and marks |
| `check_label.py` | Compares the sheet with the source label |
| `plates.py` | Splits the sheets into one page per ink |

## Limits

- Plate PDFs are 600 dpi previews without halftone dots, and no trapping is added.
- Rebuilding a label from a picture has only been tested on a small sample.
- Have the plate maker check the file and approve a proof before making plates.
