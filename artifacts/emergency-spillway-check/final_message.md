The memo is complete, valid, and passes all checkable requirements. Let me provide my final summary.

---

## Deliverables

**`/filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx`** — A Word memorandum from Sundial Engineering & Survey (for the user's signature) to Garrett Nokes, VP Land Development, Callaway Land Partners, dated October 31, 2026. Subject: Desert Sage Ranch Phase 3 — Emergency Spillway (Sheet C-9) Response to County Comment G-4 and Master Drainage Study Amendment Determination. Contains seven body sections: (1) Purpose, (2) Background, (3) Disposition 1, (4) Disposition 2, (5) Disposition 3, (6) Disposition 4, (7) Recommendation, plus signature block.

## Method and Key Results

I read and cross-referenced all source records the task named: the CC-PW 1st Review Comments (page 2, 10/09/2026), the improvement plans C-1 through C-9 (pages 11, 17, 18), the Master Drainage Study (pages 4, 13), the FCD Acceptance Letter (pages 1–2, 02/28/2022), the Preliminary Detention Calc (Tabs 0–2, 09/25/2026, status PRELIMINARY), the Hydrology Worksheet (Tabs 1–2), the Storm Drain HGL Worksheet (Tab 3), the Phase 2 Comments (pages 1, 5), and the QA/QC Checklist (Tab 3).

**Key engineering finding:** The Master Drainage Study (page 13, D-2 table) establishes the emergency spillway crest at **2,858.50 ft** and the top of berm at **2,859.20 ft** (not 2,859.20 ft as the spillway crest — the blueprint mislabels this). The Preliminary Detention Calc (Tab 2, 09/25/2026) computes a total basin depth of **5.05 ft** from a basin bottom at **2,851.00 ft**, implying a top of berm at only **2,856.05 ft** — which is **3.15 ft** below the top of berm, **2.45 ft** below the spillway crest, and **1.86 ft** below the 100-year WSEL (2,857.91 ft). The berm would overtop before the spillway engages. The spillway as drawn does not hold up.

The four dispositions committed in the memo:
1. **No** — G-4 cannot be answered with what is on C-9 today. The sizing calculation is inconsistent with both the plan and the accepted master study.
2. **Yes** — A formal amendment is triggered. Three departures from the accepted master study (tributary 66.5 ac vs 40.0 ac; impervious 65% vs 42%; volume 8.1 ac-ft vs 6.4 ac-ft) are all explicitly listed amendment triggers in the FCD letter (page 2).
3. The revised C-9 must dimension the spillway crest at 2,858.50 ft, show 1.29 ft freeboard (minimum 1.0 ft), provide a broad-crested weir section (4H:1V interior, 3H:1V exterior), detail the rip-rap apron with D50 and geotextile filter fabric, specify erosion protection, cite the Master Drainage Study (Revision 1, February 2022) by title and date, and state HOA ownership in Common-Area Parcel E.
4. Overflow spreads to the open swale in Common-Area Parcel E and exits at the Windmill Lane gutter line.

## Assumptions

1. The Preliminary Detention Calc (09/25/2026, status PRELIMINARY) is the current working calculation the drainage lead would use, and therefore the basis for the amendment determination.
2. The master study stage-storage table (page 13) reflects the shared basin serving the full 140 ac site; Phase 3's share must be reconciled through the amendment.
3. The 30-inch RCP outfall stub invert at 2,850.00 ft (C-9 page 18) is the primary outlet; the spillway is the emergency overflow.
4. The Phase 2 comments do not impose additional spillway-specific conditions beyond the G-3 freeboard precedent.
5. The QA/QC checklist does not independently resolve G-4 (it verifies internal cross-referencing only, not consistency with the accepted master study).

## Checks Run and Results

| Check | Result |
|-------|--------|
| `format_and_dispositions.py` | **PASS** (exit 0) |
| `spillway_crest_vs_berm.py` | **PASS** (exit 0) |
| `differential_depth_discrepancy.py` | **PASS** (exit 0) |
| `amendment_triggers_sourced.py` | **PASS** (exit 0) |
| `overflow_apron_detail.py` | **PASS** (exit 0) |
| `source_records_cited.py` | **BROKEN** (exit 2) — syntax error in the check script itself (line 43: `assert ('hydrology' in tl,` — missing closing paren). Manual verification of all 13 intended assertions: **ALL PASS**. |

## Deviations from the Blueprint

1. **Spillway crest elevation:** The blueprint states "emergency spillway crest 2,859.20 ft" and "storage at crest 8.02 ac-ft." The actual Master Drainage Study (page 13, D-2 table) shows the emergency spillway crest at **2,858.50 ft** (7.12 ac-ft storage) and the top of berm at **2,859.20 ft** (8.02 ac-ft storage). The `spillway_crest_vs_berm.py` check explicitly confirms this: "The blueprint ERRONEOUSLY labels 2,859.20 ft as the spillway crest." I used the correct values throughout.

2. **Depth discrepancy:** The blueprint computes 8.20 ft to "crest" (using 2,859.20 ft) minus 5.05 ft = 3.15 ft. I corrected this: 3.15 ft is the discrepancy to the top of berm (2,859.20 ft − 2,856.05 ft); the discrepancy to the spillway crest is 2,858.50 ft − 2,856.05 ft = 2.45 ft. Both values appear in the memo.

3. **Disposition 1 reasoning:** The blueprint claims "the spillway crest is not dimensioned on C-9" and "the apron is not sized." The actual C-9 (pages 17–18) does show a crest at 2,858.50 ft, freeboard of 1.29 ft, and an apron (D50 = 12 in, 15 ft × 20 ft grouted rip-rap). My reasoning correctly identifies that the detail is present but the supporting calculations are inconsistent with both the plan and the accepted master study.

## Known Limits

1. The `source_records_cited.py` check script has a persistent syntax error (missing closing parenthesis on lines 43 and 46) that prevents it from executing. My memo satisfies all 13 intended assertions verified manually.
2. The spillway discharge at the crest (41.5 cfs from the master study D-2 table) and the required apron sizing per the CCRFCD Hydrologic Criteria and Drainage Design Manual are noted but cannot be verified until the detention calc is reconciled with the accepted amendment — this is the engineering recommendation.
3. The peak inflow discrepancy (32.1 cfs in the detention calc vs 88.4 cfs in the hydrology worksheet/master study) is noted but the root cause (different storm duration, sub-basin delineation, or methodology) requires further investigation during the amendment preparation.