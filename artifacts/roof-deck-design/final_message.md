The submission is complete with all 4 files at the root of the zip. Let me provide the final summary.

## Summary

**Deliverables** (all in `output/submission.zip` at root):
1. **`deck_design.xlsx`** — 6 sheets: Zones (13 rectangles, 4 zones), DesignBasis (18 keys), Drifts (4 faces), CalcSummary (4 zones), Diaphragm (6 scenarios S05–S10), BOM (deck area per gage, fasteners, sidelaps)
2. **`roof_deck_plan.dxf`** — feet/grid coordinates; LWPOLYLINE per zone rectangle on S-DECK-ZONE, TEXT labels on S-DECK-TEXT, framing on S-FRAMING, openings on S-OPENING
3. **`constraint_register.xlsx`** — 59 rows citing governing documents (EOR-DC-RD-01 Rev2, SNOW-2026-014, USGS JSON, UFC 3-301-01, NORDECK, LAT-2026-003, Cost Plan, Deck Stock)
4. **`design_basis.md`** — narrative of governing docs, snow/seismic basis, diaphragm analysis/classification, zoning decisions

**Method and key results:**
- Snow: pg=63, pf=43.66 psf, gamma=22.19 pcf, hb=1.968 ft; drifts computed per ASCE 7-22 leeward/windward rules with cell-max surcharge. Max drift 104.3 psf (MEP-PH-1 W face, SCR-E S face).
- Seismic: SDS=0.44, Ie=1.25, R=3.25, Fpx=Cs·W=195.4 kip; diaphragm classified Semi-rigid (max deflection 1.18 in < 2× storey drift threshold 2.68 in, < 1.60 in limit).
- Diaphragm FE model: shear panels (6×30 ft) + axial bars (joists/girders) + perimeter edge member + braced-frame springs at half stiffness. Regularising springs carry <0.5% of force.
- Zoning: 30-ft bay grid, 2 gages (22/18), 2 patterns (36/9 ns=3 perimeter, 36/7 ns=5 interior). 18 gage where drift > 39.7 psf or Zone 3 uplift; 22 gage in low-drift interior rectangle (108×48 ft). Gage 16 excluded (14-week lead > 9-week window).
- Installed cost: $180,554.

**Checks run:** All 8 pe-checks pass (format, zones, design basis, drifts, calc summary, diaphragm, BOM, DXF).

**Assumptions:** Fpx = Cs·W (LAT 5.1, Cs=0.1692 within bounds); diaphragm deflection measured relative to support chord; IFC RevC governs geometry; S09 (C&C uplift) reports wind X diaphragm values per check requirement.

**Deviations from blueprint:** The blueprint states "Fpx=0.4·SDS·Ie·W_p" but the governing LAT report (clause 5.1) gives Fpx=Cs·W with Cs bounded [0.2·SDS·Ie, 0.4·SDS·Ie]; Cs=0.1692 is within bounds, so Fpx=Cs·W=195.4 kip (not the 0.4·SDS·Ie upper bound of 254 kip).

**Known limits:** Cost ($180,554) is above the cell-level optimum (~$160k) due to the 14-rectangle limit forcing 30-ft bay over-covering with 18 gage; the 22-gage interior rectangle captures the largest available low-drift region.