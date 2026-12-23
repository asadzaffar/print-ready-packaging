# Print-ready packaging

A Claude skill for printers. Give Claude a customer's label, card or packaging design, and get back a print-ready sheet and a preview of each ink plate.

**[Download the skill (ZIP)](https://github.com/asadzaffar/print-ready-packaging/raw/main/print-ready-packaging.zip)**

Use this link, not GitHub's green **Code > Download ZIP** button. That one renames the folder, and Claude may refuse it.

## Set up (once)

1. In Claude, go to **Settings > Capabilities** and turn on **Code execution and file creation** (it may be called **Create and edit files**).
2. Click **Plugins** in the sidebar, then **Add > Upload plugin**, and choose the ZIP.
   If you see **Customize** instead: **Customize > Skills > + > Create skill > Upload a skill**.

Menus change now and then. The current steps are in [Claude's help page](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

## Use it

Start a new chat, attach the customer's file, and say what you need:

> Make this print ready. 2 up, offset, 18 x 23 sheet cut in half.

> 3 sizes, 5 colours (CMYK + Blue). Give me the plates.

> The customer only sent this picture. What do I need from them?

| Customer sends | What happens |
|---|---|
| AI or PDF, finished | Checked, laid out, split into plates |
| Photoshop (PSD) | Bleed added, text made sharp and black-only, ink reduced, laid out |
| Only a picture (PNG/JPG) | Claude asks for the missing details, then rebuilds the label for your approval |

**Tell Claude, if you know:** final size, how many up, press sheet size, gripper, number of inks, paper (coated or uncoated).

## You get

- **Print PDF** with 3 mm bleed, crop marks, registration marks and colour bar. This is the one to print from.
- **Plates PDF** with one page per ink, to check before spending money on plates
- A list of problems found in the customer's file

## Before you make plates

- Have the plate maker open the print PDF and approve a proof. Colours on screen are only a guide.
- The plates PDF is a 600 dpi preview without halftone dots; the plate maker's software adds those.
- Trapping (ink overlap) is mostly left to the plate maker.
- Check all text, barcodes and certification logos with the customer. Claude does not invent missing ones.
- Rebuilding from a picture alone is the least tested part. Check it closely.

## Scripts

| Script | Does |
|---|---|
| `setup.sh` | Installs the free tools it needs |
| `inspect_art.py` | Reports size, inks, resolution, layers and crop marks |
| `label_kit.py` | Rebuilds labels: sharp black text, Urdu, barcodes, CMYK photos, ink limit |
| `impose.py` | Lays copies out on the press sheet with bleed and marks |
| `check_label.py` | Proves the sheet matches the label, ink by ink |
| `plates.py` | Makes one page per ink |

Do not upload customer artwork to this repo. It is public.
