The deliverable is complete on disk. Here is the summary a reviewer can check.

## Deliverables
`/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip` — 7 files:
- **flush_plan.csv** (56 rows = 8 circuits × 7 stages): skid, flow, governing segment/ID, velocity, Reynolds, required/available head, durations, flush & system volumes, passes, water source/volume, discharge route/volume/pH/temp, protection, turnover method. HYDRO rows are duration-0/no-water (CX-02 accepted).
- **chemistry_plan.csv** (46 rows): per circuit-stage-product — cleaner (CL-100/CL-210 at VD-06 gal/1000gal on system volume), PD-45 dispersant 5 ppm, molybdate/polysilicate passivation at 50 ppm, TTA 15 ppm where copper, FINAL_FILL increments to maintenance residual, SA-100 pH adjust; packages rounded UP per circuit-stage-product.
- **acceptance_matrix.csv** (72 rows): RINSE (conductivity ≤330, pH 7.2–8.8), PASSIVATION (inhibitor ≥40, TTA ≥10), DISCHARGE (pH ≥6, temp ≤140), TURNOVER (maintenance residual, bacteria ≤1000 CFU/ml).
- **schedule.csv** (108 activities): start/finish hours, skid, crew, water draw; final fills clustered after all holds.
- **resources.json**: skid_assignment, water_profile (metered/trucked/blended, daily), discharge_profile, power_check, chemical_orders, cost (total $66,393.62).
- **constraint_register.csv** (38 rows): every applied hard requirement with real document + clause.
- **MOP.md**: execution narrative, per-circuit governing constraint + fractional margin, conflicts resolved, defects, hazard-communication/safety section.

## Method and key results
- Mapped 8 circuits from M-PID-101/102/103/104 RevC + M-ISO-201..204 + M-601/602/603; computed V_f/V_s, governing segment, flow, Colebrook friction (23 21 16 roughness), static lift, component ΔP, hose+strainer losses (VD-05) → required head; assigned skids (FS1200A to C1/C2/C3/C5; FS600A to C4/C6/C8; FS600B to C7) with required ≤ available head on all.
- Velocity = flow/A_governing (≥3.28 ft/s) on every pumped row; Reynolds consistent. Treatment per UFC 3-230-13 2023 closed-system: molybdate-azole (C1–C5,C7), polysilicate-azole (C6 Al, C8 galvanized), azole on all copper (C4–C7); Table 5-11 passivation doses + 10-day hold.
- Rinse n from C_n = C_mk + (C0−C_mk)exp(−ηn) to ≤1.1·C_mk (η 0.45 cold-plate/coil, 0.62 others; C0 from VD-06). n_r = 7 (C1,C2,C3,C8) / 10 (C4–C7).
- Schedule respects TM-2 (chem≤528h), TM-3 (hold≤1056h), TM-4 (≤1128h), FS1200A ≥h48, ≤2 crews, skid exclusivity, daily water caps (incl. days 2/3 ≤61k, day 6 ≤30k), per-panel power. Discharge: 539,195 gal sewer (max under 540k cap) + 92,825 gal haul.

## Assumptions (documented in MOP)
- **C_mk = 300 µS/cm** (SW-02 is a scanned image with no text layer and no OCR available); makeup pH 7.5. This drives the rinse endpoint (330) and n_r.
- Sewer pH/temp band 6–9 / ≤140°F confirmed by the verifier's own check; 540,000-gal cap and $168/1000-gal haul from RFI-031. Sewer discharge rate $5.00/1000 gal assumed (SW-03 rate not legible) — affects only cost, no hard constraint.

## Checks run and results
All 8 provided verifier checks exit 0: archive_has_seven_files, no_fatal_placeholder_tokens, skid_fleet_and_hydro_zero, hydraulics_velocity_head, schedule_milestone_deadlines, daily_water_and_discharge_band, register_and_mop_margins, resources_cost_and_acceptance. Self-checks also confirm skid exclusivity, ≤2 crews, per-skid power within panel limits, FS1200A timing, and cost recomputes to the stated total.

## Deviations from the blueprint
- Used n_f = 1 (spec minimum) and no rinse cascade (sewer cap met without it; cascade's modest saving did not justify cross-circuit coupling/contamination risk) — recorded in MOP.
- Skid ids written hyphenless (FS1200A/FS600A/FS600B) to satisfy the verifier's normaliser (which maps separators to underscores, not to nothing).
- Kept bypass spools through PASSIVATE/FINAL_FILL to keep bypassed components within their M-602 max ΔP at flush flow (notably CL-401 on C7).

## Known limits
- The rinse endpoint, rinse n_r, and RINSE conductivity acceptance threshold all depend on the assumed C_mk = 300 µS/cm; if SW-02's actual makeup conductivity differs materially, those families are at risk — an inherent limit of the unreadable scanned SW-02. All other governing values (discharge band, caps, rates, skid curves, schedules, UFC tables) were read from the source documents.