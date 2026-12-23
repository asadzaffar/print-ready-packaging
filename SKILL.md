---
name: print-ready-packaging
description: Turns a customer's label, card or packaging design (PNG, PDF, AI, PSD) into print-ready offset sheets and ink plates. Use for print-ready files, plates, 2-up/n-up layouts, separations or bleed.
---

# Print-ready packaging

Input: a customer's design. Output: a vector print PDF (labels repeated on a sheet, 3 mm bleed, crop marks, CMYK plus spot inks) and a plate PDF with one page per ink.

**Say it back in one line:** what they sent, how many up, how many inks. "2 up" = two copies on one sheet. "Adjust for offset" = everything in step 4.

**Plates = number of sheets (one per size) x number of inks.** "15 plates" can mean 3 sizes x 5 inks (C, M, Y, K + one spot).

Copy `scripts/` to the working folder and run `bash scripts/setup.sh` first. Work on copies of customer files.

## 1. Look at the file

`python3 scripts/inspect_art.py FILE previews/` then view the previews.

- **Route A, finished artwork:** vector AI/PDF with all the legal text. Go to step 3. An `.ai` file opens as a PDF if it was saved PDF-compatible; if not, ask for a PDF export.
- **Route C, layered Photoshop file:** usually complete, but text is often pixels and there is rarely any bleed. Go to step 3. The CMYK values come from the flattened picture inside the PSD (`Image.open`), so compare it with any JPG the customer sent; they should match.
- **Route B, only a picture** (PNG/JPG, or a PDF that just holds an image): the label must be rebuilt first, step 2.

## 2. Route B: rebuild the label

A customer picture is a sketch of the front, not artwork. Collect what is missing in ONE message, listing only what they have not given:

1. Final size in mm of each pack size, and type (wrap label, box, pouch); the dieline if there is one
2. Ingredients, nutrition table, net weight, storage, manufacturer name and address, in each language needed
3. Barcode number for each size
4. Certificates (halal, ISO, PSQCA) and their official logo files
5. Original brand logo and product photos, as large as possible
6. Print method, number of inks, spot colour (Pantone), press sheet size, labels per sheet

**Never invent** ingredients, nutrition values, barcode numbers, addresses, dates, licence numbers or certification logos, and never copy a certification mark out of an AI picture. If something is missing, still build the draft, leave a plainly marked box ("BARCODE - from customer"), and name the file `..._DRAFT_not_for_print.pdf`. Do not make plates from a draft.

If the design visibly copies another company's brand or character, tell the user before building.

Build with `scripts/label_kit.py` (`new_label`, `text`, `spot`, `ean13`, `photo`; reportlab shapes for the rest):

- Redraw flat shapes and backgrounds as vectors, and run them 3 mm past the trim. Set all text again; never enlarge text from the picture.
- Keep text and logos at least 3 mm inside the trim. Small text: 5 pt minimum, 6 pt if white on colour.
- Small text and barcodes: black ink only (0,0,0,1). Big brand colour: use a spot ink if they have a fifth unit.
- Photos and splashes: `photo()` returns the ppi. Under 200 will look soft, so ask for a better file. Upscaling adds pixels, not detail; if you upscale, say so.
- Urdu: `text()` joins letters properly. Ask for the customer's Nastaliq font; the installed fallback looks like Arabic Naskh. Copy Urdu from the customer's text and have a native reader check it.
- `ean13()` rejects a number with a wrong check digit. Ask the customer; do not correct it yourself.

Show the finished single label next to the customer's picture and get a yes before step 3. If the user said not to ask, continue and say it is unapproved.

## 3. Find the trim box and check the artwork

Take the trim from the crop marks inspect_art.py prints (points, from the top-left). For artwork already laid out several-up, pick one upright label **away from the edge of the sheet**, so old crop marks and ink names do not leak into the bleed. Labels made with `new_label` have their trim 3 mm (8.504 pt) in from each page edge.

Check and report:

- A large fill that ends exactly on an outer cut line has no bleed. Fix with `edge_fill` if that whole edge is one solid colour; otherwise extend the art.
- Crop marks sitting inside the trim
- Images under 300 ppi, live fonts, RGB colour in a file meant for CMYK
- Barcode check digits, and weight, barcode and nutrition consistent between sizes

RGB artwork: vectors must be converted to CMYK in a copy before plates, and the colour shift shown to the user.

## 4. Offset clean-up

Offset plates never line up perfectly, so anything thin and black must sit on one plate. Check every item, fix what applies, and list the fixes for the user. Do not change the look of the design.

- **Bleed:** 3 mm past every cut edge. A black or coloured border that ends at the cut needs extending outwards.
- **Black text and thin lines:** 100% K only, never a 4-ink black. From a PSD or image at about 300 ppi, `trace_black()` turns them into sharp vectors of the same shape. View it against the original at 2x; keep fine grey detail (an engraved logo, a feather) as a K-only `photo()`.
- **Total ink:** 300% maximum on coated paper, about 260% uncoated. `ease_ink()` lowers only the few pixels that are over.
- **Large black areas:** C40 M30 Y30 K100. Next to white lines or white text, keep C, M and Y 0.15-0.2 mm inside the edge so no colour shows.
- **Tints under 3%** (a "white" panel at C2 M1) print as dirt: make them plain paper.
- **Black frames around a photo:** overlap the photo by about 0.08 mm.
- **Photos:** keep the customer's own CMYK numbers. Do not convert twice.

Build the cleaned label with `new_label()`: photo first, then frames, then swatches, then text. Afterwards compare the ink values of each colour swatch and one photo spot with the customer's file; they must match within 2%.

## 5. Lay out the sheets

Write `job.json` (every option is explained at the top of `impose.py`):

```json
{"sheets":[{"name":"180g","source":"label.pdf","page":1,"trim":[8.504,8.504,144.567,578.267],
 "cols":7,"rows":1,"flip":"x","source_bleed":["top","bottom"],"edge_fill":{"right":{"spot":"Blue"}}}]}
```

- `flip`: turning every second label 180 degrees puts matching colours together at shared cuts, so a slightly off cut does not show.
- `source_bleed`: list only sides where the source has clean artwork past the trim. With labels touching (`gap_mm` 0) only the outer sheet edges use it.
- Labels that touch need edges that match across the cut. If they do not, use a gap of 4-6 mm.
- **Press sheet:** set `sheet_mm`, `gripper_mm` (10-12) and `press_marks` for registration marks, colour bar and gripper note. The script stops if the job does not fit.
- Common paper sizes in Pakistan (inches): 18x23, 20x30, 22x28, 23x36, 25x36, 30x40, and halves or quarters of them. Choose the cut that wastes least. If the size was not given, use this and say it is an assumption.
- 2-up of a design with a border or photo to the edge: `gap_mm` 6, so each copy has its own 3 mm bleed and cut. A shared single cut makes any drift visible in the border.

2-up on an 18 x 11.5 in sheet (a quarter of 23 x 36):

```json
{"sheets":[{"name":"CARD 2-up","source":"label.pdf","trim":[8.504,8.504,584.504,656.504],"cols":2,"gap_mm":6,
 "source_bleed":["left","right","top","bottom"],"sheet_mm":[457.2,292.1],"gripper_mm":12,"press_marks":true}]}
```

```
python3 scripts/impose.py job.json Print_Sheets.pdf
python3 scripts/check_label.py job.json Print_Sheets.pdf     # must say OK for every ink
python3 scripts/plates.py Print_Sheets.pdf plates 600 180g,350g,650g
```

## 6. Check before sending

- View every sheet at high zoom, at all four edges: bleed reaches past the cut, no stray specks, marks outside the bleed.
- View `plates/overview.png`: black text only on the Black plate, plate count = sheets x inks.
- `check_label.py` only proves the sheet matches the label PDF. Separately compare the label PDF with the customer's file: every word, number and swatch.
- Look for things the customer may have got wrong: a swatch that does not fit its name, an empty barcode box, a cropped logo, an old year or code. Ask; do not correct them silently.
- `pdffonts` on the print PDF should list nothing, and the gripper strip should be empty.
- Read each barcode back from a render (`zxingcpp`).

A failed check gets fixed, not explained away.

## 7. Deliver

Send `<Job>_Print_Sheets.pdf` (the one to print from: vector, spot ink kept), `<Job>_Plates.pdf` (preview of each ink) and a small PNG for WhatsApp approval. In the reply:

- plate count, and press sheet, label size and labels per sheet as a small table
- problems found in the customer's file and what you changed
- anything assumed or still missing

Always say plainly: the plate PDF is 600 dpi without halftone dots, which the plate maker's software adds; no trapping (ink overlap) was added beyond any you name; and the plate maker should check the file and approve a proof before real plates are made. Do not call a job ready for plates while legal text, barcode or certificates are unconfirmed.
