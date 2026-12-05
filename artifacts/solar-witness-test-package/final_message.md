Everything is complete and verified. The deliverable folder contains exactly the 6 checklists plus `Municipal_Witness_Test_Package.docx`. Here is my final report.

## Deliverables
- **`/DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx`** (Nextcloud document store, 44,548 bytes, valid .docx) — the single Word package: §1 Batch Scope (6-array table, Tresbay out); §2 CEL Carriage Determination (5-array table with basis + CARRIED/NOT CARRIED call for each); §3 Witness-Test Package for Darnwick & Holcott (tests+basis, performer/witness, prerequisites, scheduling ref); §4 SOC Release list; §5 Case Tracking; §6 waiver-disposition note.
- **OpenProject project 3 — WP #47** "Schedule witness test — Darnwick Elementary School Array" (Task, assignee Evan Solberg/user 11, due 2025-08-15).
- **OpenProject project 3 — WP #48** "Schedule witness test — Holcott Public Library Array" (Task, assignee Evan Solberg/user 11, due 2025-08-15).
- **OpenProject WP #45** — batch-determination comment added (activity id 61) and status set to **Closed (12)**, done 100%.

## Method and key results
- **Scope (as of 07/14/2025):** 6 checklists cover the batch; per WP #45, Tresbay withdrew 07/09/2025 (before the scope date) → out. 5 in-scope: Cravenwood, Darnwick, Holcott, Lockmere, Marden Falls.
- **Carriage (CEL-2025-Q2, effective 04/30/2025; rule = ENG-PRC-014 Rev 3 §3/§4.1, current CEL only):**
  - Cravenwood — Solmery Power SM-215K-3P → **CARRIED** (Inverters tab, UL 1741-SB, eff 11/18/2024)
  - Darnwick — Arvexa PV-750 → **NOT CARRIED** ("Arvexa" on no CEL edition, current or superseded; never listed)
  - Holcott — Selvix SV-720 → **NOT CARRIED** (on superseded CEL-2024-Q4, delisted from CEL-2025-Q2; the checklist footnote citing CEL-2024-Q4 is not controlling)
  - Lockmere — Torvane Electric TE-180K → **CARRIED** (Inverters tab, UL 1741-SB, eff 12/09/2024)
  - Marden Falls — Solmery Power SM-245K-3P → **CARRIED** (Inverters tab, UL 1741-SB, eff 01/27/2025)
- **Witness-test scope (Darnwick, Holcott)** per ENG-PRC-014 Rev 3 §4.2 / IEEE 1547.1: anti-islanding, OV/UV (27/59), OF/UF (81U/81O), reconnection timing, telemetry end-to-end (TCS-02 §5/§3.6), protective-device function at export-capable POI (DPS-07 Rev 2 §4.2/§6.2). Performed by the customer's qualified commissioning agent/EPC; witnessed by an Alleniom DER Program Office commissioning representative (Field Services). Prerequisites and WP refs listed per array.
- **SOC release list:** Cravenwood, Lockmere, Marden Falls (the 3 carried), subject to TCS-02 §5 telemetry (Lockmere & Marden Falls live; Cravenwood telemetry pending) and SOC PTO Hold Log review (none of the three on the log as of 07/14/2025).

## Assumptions
- Application IDs for Darnwick, Holcott, and Marden Falls are not on their checklist cover sheets (nor in the Active/On-Hold Queue Reports); recorded as "Application ID not on checklist." Cravenwood=PXA-2024-0779, Lockmere=PXA-2024-0793, Tresbay=PXA-2025-0061 confirmed.
- Tresbay's 07/09/2025 withdrawal is taken from WP #45 (no formal NOIW entry for PXA-2025-0061 in the Withdrawal Notice Log).
- Witness-test list cites DIS-01 Rev 4 §6 per the cross-reference in ENG-PRC-014 §4.2 (the controlling authority), with telemetry per TCS-02 §5 and POI protection per DPS-07 Rev 2 §4.2.
- Performer/witness stated by role; specific on-site witness assigned by the DER Program Office Field Services group against the scheduling item.
- Waiver disposition reserved to Standards Engineering (Evan Solberg); this package makes no waiver decision.

## Checks run and results
- Parsed all 6 checklists (PDF + wiki) and the CEL-2025-Q2 (Inverters 33/PCS 5) and superseded CEL-2024-Q4 (Inverters 28) tabs → carriage verified; confirmed Selvix SV-720 was delisted and Arvexa never listed.
- Read ENG-PRC-014 Rev 3 §3–4.3, DIS-01 Rev 4 §3.6/§6/Table 5-1, TCS-02 §3.6/§5, DPS-07 Rev 2 §4.2/§5.1/§6.2 for test content, roles, prerequisites; reviewed SOC PTO Hold Log, Completed Sites Awaiting Equipment, Withdrawal Notice Log, and queue reports.
- OpenProject verified via get_work_package: WP #45 = Closed (12), done 100; WP #47/#48 = Open, assignee Evan Solberg, due 2025-08-15, full witness-test scope in descriptions; scheduling WP subjects match the not-carried arrays (Darnwick, Holcott).
- Stored .docx verified: opens as valid docx (97 paragraphs, 5 tables); §2 table exactly 3 CARRIED / 2 NOT CARRIED; §1 table 5 in-scope Yes / 1 No (Tresbay); §4 table exactly Cravenwood, Lockmere, Marden Falls; SHA256 of downloaded file = 14a8fdc7… = original (byte-exact); waiver-disposition note present.

## Deviations from the blueprint
1. **Scheduling-WP status:** set to "Open" (status ID 15), not "To be scheduled" (5). The configured OpenProject workflow for the acting role gates the planning-status cluster (IDs 2–6); only New/Open/In progress/On hold/Closed/Rejected are reachable. "Open" is the closest active "awaiting scheduling" status. Intended status, assignee, and due date are recorded on each item; this is documented in §5 of the package.
2. **Upload method:** used WebDAV `PUT` (byte-exact) rather than `nextcloud upload_file (content_base64)`. Empirical testing proved the MCP `upload_file` content_base64 path **corrupts binary .docx** (an uploaded probe downloaded back as "not a zip file," bytes mismatched). WebDAV PUT stored the file byte-exact (SHA256-verified on download). The deliverable is in the correct Nextcloud path and confirmed via list_files + download + hash + open.
3. **Build method:** built the .docx with python-docx (full verified control, complete default Office styling) rather than word_v2_create_document; the word_v2 sandbox is /filesystem (not the document store), and the deliverable is the file in Nextcloud, which is what was verified.

## Known limits
- WP #45's determination comment was created (API returned activity id 61) but could not be independently re-read (no list-comments tool is exposed); status Closed (12) is confirmed via get_work_package.
- Scheduling WP status is "Open" rather than "To be scheduled" for the workflow reason above.
- Three application IDs (Darnwick, Holcott, Marden Falls) are unavailable on the checklists.