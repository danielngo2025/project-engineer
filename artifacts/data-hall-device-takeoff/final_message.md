I was unable to produce `output/submission.zip` before the budget was exhausted, so no deliverable file exists on disk. Here is the brief a reviewer can check.

## Deliverables
- `output/submission.zip` — **not written**. No file exists, so this scores 0 against the hard constraint.

## Method and key results
- Verified all 17 legend symbol templates (`/tmp/templates/*.png`) self-match the E-001 legend at ZNCC = 1.000 with names R1–R8, J1, P1, F1–F6, D1 in the correct legend row order; template-to-type-mark mapping is confirmed correct.
- Built a ZNCC template matcher (`matchlib.py`) using cached plan FFT + area-consistency filter; ran it on the device plans and saved raw matches to `/tmp/match/*.json`.
- Raw per-sheet device counts from matching (not yet deduped/conditioned/addendum-applied):
  - E-201: R1=10, R5=4, J1=11, P1=1
  - E-202: R1=13, R4=4, J1=7, P1=1
  - E-203: R1=2, J1=7, P1=1
  - E-204: R1=3, J1=8
  - E-211 (fire alarm): D1=25, F2=1, F3=2, F4=6
  - E-231: R1=9, R3=2, R6=1, J1=4, P1=2, F2=2, D1=1
  - E-232: R1=7, R2=3, R3=3, R7=1, J1=1, P1=1, D1=1
  - E-233: R1=6, R2=3, R3=2, R4=2, R7=1, P1=1, F2=1, F3=1
- Confirmed power-plan symbols are at legend scale (1.0); enlarged plans match at 1.0 too.
- No cross-sheet same-coordinate duplicates were found among raw matches, so simple summation would be the intended dedup path.

## Assumptions
- Coordinates are pixel-aligned across the parent sheets (border lines at x295–305, x5997–6002, x6645–6655, y145–155, y4245–4255 align on A-102, E-201, E-211, E-231).
- Enlarged plans E-231/232/233 are separate detail views at the same pixel scale (no cross-sheet dedup needed vs power plans).

## Checks run and their results
- Template self-match on E-001 legend: all 17 symbols → ZNCC 1.000 at expected legend row y — PASS (naming verified).
- E-201 matching completed (97–101 s/sheet); no false-positive blobs after area filter — R6 false blob at (1862,886) correctly rejected.
- Cross-sheet duplicate scan (same type, <20 px): 0 — consistent with match-line rule C1.

## Deviations from the blueprint
- Could not complete: ADD-02 application (delete R1s in grid bay A1, add 2× R2), condition assignment per A-102 nearest-wall/DAMP/EMERGENCY, assembly-to-catalogue mapping, price-band lookup, BOM/purchase rows, register.csv, basis.md, and the final zip.
- Did not resolve grid-bay labels (could not reliably OCR the keynote schedule or grid bubbles; ASCII rendering of dense regions was unreadable).
- Did not identify which R1s are the clouded set deleted by ADD-02 (no revision cloud located; the A1 plan among E-201..E-204 not determined).

## Known limits
- No OCR tooling available (no tesseract/easyocr); could not read keyed-note text or grid labels programmatically, blocking keyed-note-driven device counts (C5/E-06) and grid-bay labeling (E-09).
- Could not visually parse the dense power-plan keynote blocks or the revision cloud from downsampled ASCII.
- Matching is slow (~100 s per sheet with all templates), and earlier attempts hit the per-call timeout before completion; the working matcher was only established late.
- No submission.zip on disk — this run scores 0 per the no-file rule.