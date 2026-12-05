All proof checks confirm the note is grounded in the on-file sources:

- **Check #4** recompute: D*/dx = 7.4846 ≈ 7.49 (matches file's 3.76/0.5 = 7.52 reported 7.5; in band) — note states 7.5 / 7.52.
- **Check #5** site sensitivity: T-only at sea level stays 7.484 (T-invariant); site pressure (~92.5–93 kPa) gives 7.74–7.78; K_e=0.92 scaling gives D* = 3.89 / D*/dx = 7.775 — note states ≈3.88 m / ≈7.75 (≈7.8). All in band 5–10.
- **Check #10** verbatim grep of `three_grid_study_outputs.txt`: line 398 "D*/dx = 3.76 / 0.5 = 7.52 (reported as 7.5)"; line 400 "k_res/(k_res+k_sgs) = 0.84 (84%)"; line 403 "LES resolution acceptance: PASS on both criteria." — note matches.

All six pe-check scripts pass (exit 0), and the three blueprint proof checks confirm the grounding. The deliverable is complete.

## Reviewer summary

**Deliverables**
- `/filesystem/CFDME-2025-041_resolution_note_revA.docx` — a Word note (valid .docx, 40 KB, 9 headings, 40 paragraphs) settling peer-review checklist item 4 (resolution basis: D*/dx and Pope resolved-TKE per QA Verification Standard rev 3 §5–§6) for CFDME-2025-041 Phase 1 Report rev B, using only files already on the server.

**Method and key results**
- Pulled the on-file numbers and cross-checked them: report §5.1/§5.3/§5.4/§6.1–§6.3/Appendix C; `Case/verification/three_grid_study_outputs.txt`; QA-VS rev 3 §2/§3/§5/§6/§7; windload memo §2.1a; checklist item 4. Recomputed D* = [Q_dot/(ρ∞·cp·T∞·√g)]^(2/5) independently (3.74 m; file states 3.76 m) and ran the site-sensitivity cases in Python.
- Plume resolution index: **D*/dx = 3.76 / 0.5 = 7.5** (dx = 0.5 m fine reporting grid; D* = 3.76 m from Q_dot = 30.1 MW). Band 5–10 (§5.1) → **MET**, centred ~2.5 inside each edge. Pope resolved-TKE = 84% ≥ 80% (§5.2) → **MET**. Verification file records "PASS on both criteria."
- Acceptance rests on the two fixed §5 criteria (both met; both preferred/default for AHJ/life-safety) — **no decision from Marguerite is required**; no §5 engineering-judgement escalation triggered.
- Resolved-energy figure: **Yes**, taken inside the region the index describes — Pope sampled at the plume-centreline probe z = 0.75·D* above the source (within one D* on the axis = buoyancy-dominated region), over ≥20 puffing cycles (sampled t = 40 s), satisfying §5.2.
- Ambient representativeness: **No** — D* used T∞ = 293.15 K / ρ∞ = 1.204 (sea-level standard) vs site 35–42 °C at ~750 m (K_e ≈ 0.92, ρ ≈ 1.03–1.05). Effect: temperature alone leaves D* invariant (ρ∞·T∞ constant at fixed pressure → D*/dx stays ~7.5); adding site-elevation pressure raises D* ~3% to ≈3.88 m → D*/dx ≈ 7.75 (≈7.8). Either way **stays in band 5–10** — verdict robust.
- Closure: **item 4 cannot close as written** — §6 requires Q_dot, D*, dx, D*/dx and Pope (with probe + window) in the Verification body and bars a three-grid table as LES verification evidence, but §6.1/§6.2 put the three-grid table in the body and §6.3 defers the figures to Appendix C. Settles with a report-body edit only (no rerun): (1) put the five figures + §3(a)/§3(d) lines in the §6 body; (2) move the three-grid table to an appendix as a sensitivity study with no GCI; (3) restate D* with site ambient (or note invariance); (4) reposition Verification ahead of Results.

**Assumptions** (stated in the note): site pressure (~92.5–93 kPa) and density (ρ ≈ 1.03–1.05) estimated from the memo's ~750 m elevation and ASCE K_e ≈ 0.92; the Ocotillo WUI deliverable treated as AHJ/life-safety-adjacent; the report's 3.76 m vs 3.74 m recomputation is rounding; "resolved-energy figure" = Pope resolved-TKE fraction, "region the index describes" = buoyancy-dominated plume region within ~D* of the source.

**Checks run and results**
- `valid_docx_deliverable.py` → "format OK 8382" (exit 0)
- `plume_resolution_index_landing.py` → OK (exit 0)
- `recompute_index_matches_file.py` → "recomputed=7.4846 note~=[7.5, …, 7.52, …]" (exit 0)
- `pope_probe_inside_buoyancy_region.py` → OK (exit 0)
- `ambient_not_representative_site_robust.py` → OK (exit 0)
- `closure_verdict_no_rerun_no_decision.py` → OK (exit 0)
- Blueprint #4/#5/#10 Python+grep proofs all confirm the note's numbers against the verification file.

**Deviations from the blueprint**: None. The note follows the blueprint's content and structure verbatim; the only added element is a one-line reviewer-of-record/stand attribution sentence at the top, which does not change any finding.

**Known limits**: Site atmospheric pressure is not recorded on file, so the ~3% site-elevation D* shift is an estimate (in-band verdict holds for any plausible site pressure); no existing project files were modified — only the requested note was created.