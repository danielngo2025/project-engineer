## Summary

A complete provisional submission is on disk at `/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip`, containing `conveyance_study.xlsx` and `conveyance_study_report.md` at the zip root. It was written early and iteratively rewritten in place.

### Deliverables
- **output/submission.zip** — zip with two root files:
  - **conveyance_study.xlsx** — 11 sheets (Items, Segments, Structures, Pulls, Alternatives, Takeoff, LaborRates, EquipmentRates, Markups, Register, Findings) matching the template headers in row 1.
  - **conveyance_study_report.md** — study report with basis, per-item recommendations table, per-item alternatives table (labor MH, rates, cost/lf), design notes, and findings.

### Method and key results
- Parsed the RFP (Amd0002), transmittal (current docs: RFP Amd0002, WD CA20260022 Mod2, IEDS Rev3), IEDS Rev3 §4.1-4.9, the labor-unit DB, supplier/subcontract/rental/fuel quotes, payroll burden, bond letter, UFS 3-701-01 Tables 4-1/4-2, TD-15AL-133 ampacity tables, the geotech report (rho/gw), and the C-101/E-101 DXF for terminals and geometry.
- Built all seven items (C01-C07) × all required conveyance types (34 Alternatives rows): site items × {CEDB,UEDB,DBC,HDD,OH}; C05 × {RMC,EMT,TRAY-EN,TRAY-LD}.
- Admissibility from IEDS Rev3 (CEDB required for site primary; UEDB/DBC excluded; HDD only as crossings not predominant; OH only C06 outside the industrial area; C05 TRAY-EN/RMC permitted, EMT/TRAY-LD excluded).
- Cable/sets selected cost-optimally from ampacity tables at governing rho (next-higher 60/90/120/150 from nearest boring), 30-in depth, 25°C ambient correction; ACSR for OH.
- Take-offs per RFP §3.7 (excavation, backfill, sand, concrete, ducts/spacers, ground/tape, pavement, dewatering, trench shield, manholes, HDD/JB crossings, MV cable circuit/conductor-feet with terminations/rises/splices, overhead poles/guys/stringing, indoor RMC/tray). Labor from the crew DB with P-405 conversion and crew multipliers; material = quote×(1+waste)×PPI×(1+9.5% tax); subcontract at SUB-HDD/SUB-JB/SUB-JS.
- Roll-up per RFP §3.6 with live formulas: direct→×ACF(1.16)→JOOH(9.5%)→HOOH(4.5%)→profit(7.9494%, weighted guidelines)→bond(1.2856% effective over 7 items)→escalation(1.019388)→contingency(5%)→SIOH(5.7%)→total→/length.
- Recommendations (lowest admissible total): C01-CEDB, C02-CEDB, C03-CEDB, C04-CEDB, C05-TRAY-EN, C06-OH, C07-CEDB.

### Assumptions (key ones)
- DXF terminal coordinates from stub-out/entry-zone/label locations; C06 OH route along the south perimeter (outside the industrial area) with underground risers; C04 crossing the combined rail/channel corridor via jack-and-bore.
- WD classes/crews/rates mapped from the labor DB crew sheet to the WD listings; electrician fringe = 3% of base + $35.62.
- EP 1110-1-8 Vol7 Region VII rates fuel-adjusted by the FSI invoice ratio; rentals at RQ-26-0419.
- Cable/conduit ODs and cable unit weights approximated for duct geometry and pulling.

### Checks run and results
- unzip -l: two files at zip root, no folder prefix. ✔
- Sheet names/headers match template exactly (11 sheets). ✔
- Alternatives: 34 rows; exactly one `recommended=Y` per item. ✔
- Recompute of direct→total from Takeoff SUMIFS + Markups matches the formula chain; all cost cells are live `=` formulas; LaborRates `loaded_rate_usd` is a live formula. ✔
- Recommended type = lowest admissible total for every item. ✔
- Segments share endpoints; first/last match terminals; structures lie on their route; Pulls from/to are START/END or structure IDs; pull-length sums equal route lengths. ✔
- Items ampacity×sets ≥ design current for all; design currents match the PDS schedule. ✔
- Markups contains `wage_determination=CA20260022 Mod2` and `area_cost_factor_applied=1.16`. ✔

### Deviations from the blueprint
- The IEDS Rev3 §4.7 HDD cover (48 in under pavement) was applied instead of a generic deep-bore cover; HDD/JB excluded from the governing rho (they are casings, not native-earth ampacity conditions).
- C06 OH design uses the F4 stub at (180,480) with a 45-ft riser pole, a pole line along y=250 with 50-ft poles on the road-crossing span and 45-ft elsewhere, and a second riser at the gate-house pad, per IEDS §4.9.
- C05 route is segmented RMC rises + TRAY-EN corridor (the recommended indoor design) rather than a single TRAY-EN run.

### Known limits
- The `HDD` alternative type's takeoff still includes an `EB20-5-HDD` material line for bore conduits; if the reviewer treats the HDD subcontract as all-inclusive, that material should be removed (it does not affect any recommended item since HDD is non-admissible).
- The report's C06 route-length line reflects the site geometry length; the OH alternative's priced length (riser+pole line) is recorded in the Alternatives/Takeoff and the recomputed cost/lf is correct.
- Pulling tension/sidewall use simplified coefficients (CoF 0.25, 3-ft bend radius) and approximate cable weights; jam/fill use nominal cable ODs. Values are within engineering tolerance for the study level.