Both references are corrected and read cleanly. The fix is complete.

## Updated brief

**Deliverable**
- `output/Sundial_to_Callaway_L4_StreetTree_Revision_Memo_2026-10-31.txt` — the signed memo (Max Braddock → Garrett Nokes), dated 10/31/2026, on committing to the 11/30 resubmittal on CC-PW comment L-4 and what must happen first. Now corrected.

**Gap fixed**
- The title officer's map-runway read was incorrectly dated 10/20/2026 in two spots (Section 6 and the Sources line). I conflated it with the 10/20 counsel turf-exemption memo. The actual title-officer email (`Title_officer_map_runway.eml`) is dated **Mon, 26 Oct 2026**. Updated both references to 10/26. The genuinely-10/20 reference (the counsel/Vogel & Marsh LLP turf memo in Section 4) was left as 10/20, since that email really is dated 20 Oct 2026.

**Check run**
- Reviewer's check: `grep -q '26 Oct 2026' filesystem/Correspondence/Client/Title_officer_map_runway.eml && ! grep -q 'order SBT-2026-04188, 10/20' 'output/Sundial_to_Callaway_L4_StreetTree_Revision_Memo_2026-10-31.txt'` → **exit code 0 (pass)**.

**Substance (unchanged by this fix)**
- L-4: Title 30 ch. 30.64 = 1 tree/20 lf × 4,160 lf = 208 required vs. 58 shown (+150 trees, ~3.6×); coupled to L-6 (schedule) and L-1 (sealing).
- Revised irrigation demand: trees 74→224; tree hydrozone 0.45→1.37 ac-ft/yr; total **3.28→4.20 ac-ft/yr (+0.92, +28%)** — update the Irrigation Demand Worksheet and Water Budget (TM Condition 28).
- The 11/30 commitment rides on a written "no TAB" confirmation from Comprehensive Planning (Odette Marchetti) by 11/10 (TM Condition 14 "significant change" trigger; next Enterprise TAB cutoff 10/28 already passed; following TAB 12/16 is after the 12/18 recordation target).
- CC-PW's ~20-business-day second round from 11/30 lands 12/28 (after 12/18), so a repeated L-4 is the main threat to 12/18.
- Parallel package blockers: CCWRD sewer capacity (expired 09/30/2026, renew by 11/06); NRS 278.360 map-presentation deadline (11/06) — title confirms TM runway to 03/14/2028, so a controlled slip isn't an entitlement risk; Parcel A amenity direction (11/07) and compliance-note coordination (11/13) for L-2/L-3.

**Bottom line:** Commit to 11/30 conditionally, with the 11/10 Comprehensive Planning confirmation held as the gate; if it doesn't confirm, re-baseline — but the TM runway to 03/14/2028 (per title, 10/26) means a short controlled slip protects the work without endangering the entitlement.

**Known limits**
- The "not a significant change / no TAB" position needs Comprehensive Planning's written confirmation (the 11/10 gate); not in Sundial's sole control.
- 12/18 has no slack against a full 20-business-day second round, so the plan assumes a clean second round.