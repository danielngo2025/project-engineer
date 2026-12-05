# -*- coding: utf-8 -*-
"""Fill the Thelbridge Verification Memorandum template for Item 048."""
from docx import Document
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn
from copy import deepcopy

SRC = "/filesystem/Thelbridge_Verification_Memo_TEMPLATE_v2.docx"
OUT = "/filesystem/Thelbridge_Verification_Memo_Item048_BlockB.docx"

d = Document(SRC)
paras = d.paragraphs

# ---- capture references by position ----
# header fields
p_to, p_from, p_date, p_subj = paras[3], paras[4], paras[5], paras[6]
# section anchors (heading, instruction, empty) and next-heading/sig anchor
h1, instr1, emp1 = paras[7], paras[8], paras[9]
h2, instr2, emp2 = paras[10], paras[11], paras[12]
h3, instr3, emp3 = paras[13], paras[14], paras[15]
h4, instr4, emp4 = paras[16], paras[17], paras[18]
h5, instr5, emp5a, emp5b = paras[19], paras[20], paras[21], paras[22]
sig_name, sig_title, sig_org, sig_date = paras[23], paras[24], paras[25], paras[26]

# ---- fill header fields (append value to the tab run, run index 1) ----
def set_field(p, value):
    # run[0] is bold label, run[1] is the tab run (size 10)
    p.runs[1].text = "\t" + value

set_field(p_to, "Rachel Marlbeck, University Program Director, Thornbury State University")
set_field(p_from, "A. Vance, Project Engineer (Structural/Geotechnical)")
set_field(p_date, "07/20/2026")
set_field(p_subj, "Verification of Register Item 048 \u2014 Submittal 31-SH-B Rev.2, Block B Plant-Room Shoring (Kesterline letter KE-L-2026-0713)")

# ---- helper to delete a paragraph element ----
def delete_p(p):
    p._element.getparent().remove(p._element)

# ---- helper: insert a content paragraph (list of runs) before an anchor ----
# run = (text, bold, italic, size)
def insert_before(anchor, runs_list):
    new_p = anchor.insert_paragraph_before()
    pf = new_p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(6)
    for (text, bold, italic, size) in runs_list:
        r = new_p.add_run(text)
        r.font.size = Pt(size)
        if bold:
            r.bold = True
        if italic:
            r.italic = True
    return new_p

def insert_section(anchor, paragraphs):
    # paragraphs: list of run-lists; insert_paragraph_before always inserts
    # immediately before the anchor, so forward iteration yields forward order.
    for runs_list in paragraphs:
        insert_before(anchor, runs_list)

def r(text, bold=False, italic=False, size=10.0):
    return (text, bold, italic, size)

# ===================== SECTION 1: PURPOSE =====================
sec1 = [
    [r("This memorandum verifies Verification Register Package A Item 048 \u2014 the Kesterline Engineering, PC shoring design for the Block B plant-room excavation \u2014 on its current revision, against the logged groundwater and subsurface conditions, and sets out the disposition for the Contractor\u2019s planned 08/10/2026 excavation start.")],
    [r("Item 048 (Geotechnical; Design) was raised by R. Nimkar on 07/10/2026 to \u201cVerify the Block B plant-room shoring design (Kesterline Rev.1 sealed 06/11/2026) against logged site groundwater and subsurface conditions for Package A.\u201d It references KGI-2024-0417 Rev.2, Boring Logs B-01\u2013B-09, Submittal 31-SH-B, Submittal 31-DW-A, the Design Basis Memorandum Rev.2, Sheet S-101 Rev.4, and the Field Observation Report \u2014 Excavation and Groundwater. The item falls due 07/20/2026. As register owner and signatory for all Thelbridge verifications, I am taking it myself.")],
    [r("Since the item was raised, Kesterline supplemented the sealed Rev.1 with Rev.2 under its letter KE-L-2026-0713 dated 07/13/2026, which is attached, and is asking for verification on that basis so that the excavation can go ahead. This memorandum verifies the Rev.2 supplement against the logged groundwater and subsurface conditions; determines which of the design\u2019s checks (R2.1\u2013R2.5) can be carried forward as they stand and which cannot; states what the excavation this item would release would do to the permanent work already built at Block B; states what must be produced before the excavation can start and who must produce it; and states what the disposition means for the 08/10/2026 start.")],
    [r("The Block B plant-room excavation the Contractor (Rowan Bay Constructors, Inc.) has planned for 08/10/2026 cannot start until Item 048 is closed. Per R. Marlbeck\u2019s directive of 07/06/2026, no permanent work on Package A proceeds until Thelbridge has issued a written verification; if an item cannot be verified in time, the work is delayed rather than released."),
     r(" The hold-point applies equally to the Block B shoring/excavation.")],
]

# ===================== SECTION 2: DOCUMENTS REVIEWED =====================
docs = [
    "Kesterline Engineering, PC \u2014 Submittal 31-SH-B Rev.2 Supplement, \u201cBlock B Plant-Room Excavation \u2014 Support of Excavation,\u201d letter KE-L-2026-0713, 07/13/2026 (5 pp.).",
    "Kesterline Engineering, PC \u2014 Submittal 31-SH-B Rev.1, \u201cBlock B Plant-Room Excavation \u2014 Design Calculations,\u201d sealed 06/11/2026 (Rev.0 sealed 07/29/2025).",
    "Kelbrook Geotechnical, Inc. \u2014 Geotechnical Investigation Report, Package A, KGI-2024-0417 Rev.2, 02/14/2025 (\u00a76.3 clay aquitard / Su; \u00a76.4 SW-GW aquifer; \u00a77 groundwater; \u00a79 foundations).",
    "Kelbrook Geotechnical, Inc. \u2014 Appendix A, Boring Logs and Groundwater Monitoring Record, B-01\u2013B-09 (B-04 and B-06 logs; P-04 / P-08 deep piezometers; Table 4-1 readings through 06/28/2026).",
    "Kelbrook Geotechnical, Inc. \u2014 Field Observation Report KGI-FO-2026-0528, \u201cExcavation and Groundwater \u2014 Block A Basement and Block B Fill Placement,\u201d 05/28/2026.",
    "Rowan Bay Constructors, Inc. \u2014 Submittal 31-DW-A Rev.1, \u201cDewatering and Groundwater Control,\u201d 06/04/2025 (Art. 1.2 Scope; Art. 4 Limitations).",
    "Calloway Braddock Structural Engineers, LLC \u2014 Design Basis Memorandum, CB-DBM-001 Rev.2, 11/14/2025 (\u00a76.2 counteracting combinations, base-heave FS \u2265 1.5).",
    "Calloway Braddock \u2014 Sheet S-101, Foundation Plan, Rev.4; Sheet S-201, Foundation Sections and Details, Rev.4.",
    "Calloway Braddock \u2014 CB-GEO-004, Pile Design, Block B (INPUT and CAPACITY CALCULATION sheets).",
    "Thelbridge Project Management Services \u2014 Verification Register, Package A, Item 048 (and Item 002, design water table El. 742.0).",
    "R. Marlbeck (Thornbury State University) \u2014 directive email, \u201cPackage A \u2014 Written Verification Required Before Permanent Work \u2014 Level-3 Pour and Related Items,\u201d 07/06/2026.",
]
sec2 = [[r(f"{i+1}. {txt}")] for i, txt in enumerate(docs)]

# ===================== SECTION 3: BASIS OF REVIEW =====================
basis = [
    "The verification was carried out against the following governing requirements and logged conditions:",
    "\u2022 DBM Rev.2 \u00a76.2 (Counteracting Combinations, ASCE 7-16 \u00a72.3.1(6)\u2013(7)): a permanent load that resists uplift or flotation is taken at 0.9D with an explicit factor of safety; minimum 1.5 for sliding and base heave. This governs the base-heave check (R2.2).",
    "\u2022 Sheet-pile toe / anchored-bulkhead stability per the U.S. Steel / USACE sheet-pile design framework: the toe embedment is checked as the ratio of resisting moment to driving moment with FS \u2265 1.50. This governs the toe-embedment check (R2.4).",
    "\u2022 Design water table El. 742.0 (Register Item 002; GIR \u00a77.1) for hydrostatic lateral loading (R2.3).",
    "\u2022 Confined SW-GW aquifer piezometric (static) head El. 738.0, confirmed by deep piezometer P-04 at B-04 (screen El. 715\u2013705) and P-08 at B-08, stable across 19 monitoring rounds 11/22/2024\u201306/28/2026 (GIR \u00a76.4/\u00a77.2; Appendix A Table 4-1). This is the condition Rev.2 R2.1 depressurizes.",
    "\u2022 Clay aquitard (Stratum 2, CL, normally consolidated, El. 738.0\u2013720.0): logged undrained shear strength Su = 900\u20131,100 psf from field vane and unconsolidated-undrained (UU) triaxial testing (GIR \u00a76.3). This is the logged strength against which the R2.4 toe-embedment strength is checked.",
    "\u2022 Submittal 31-DW-A Rev.1 (Rowan Bay, 06/04/2025) explicitly excludes Block B: Art. 1.2 states the plan \u201caddresses dewatering of the Block A basement excavation only \u2026 It does NOT extend to the separate deep excavation planned beneath Block B,\u201d with no interior drawdown system proposed for Block B; Art. 4 prohibits reliance on it for a dry Block B excavation or for shoring outside Block A. This is the gap Rev.2 R2.1 corrects.",
    "\u2022 Specification 31 50 00 (delegated design of excavation support) \u2014 Kesterline is the delegated designer.",
    "\u2022 R. Marlbeck directive, 07/06/2026: hold-point \u2014 no permanent work proceeds without Thelbridge written verification; status required by 07/20/2026; if not verified in time, delay rather than release.",
    "The Rev.2 supplement (KE-L-2026-0713) presents five checks: R2.1 relief-well depressurization; R2.2 base heave; R2.3 lateral loading; R2.4 toe embedment; R2.5 tieback anchors. Each is rechecked below against the logged conditions.",
]
sec3 = [[r(t)] for t in basis]

# ===================== SECTION 4: FINDINGS =====================
sec4 = []
def lead(num, title):
    return [r(f"{num} \u2014 {title}", bold=True, size=10.0), r("", size=10.0)]

sec4.append([r("F1 \u2014 Rev.1 dry-excavation assumption unsupported; Rev.2 R2.1 corrects the gap.", bold=True, size=10.0)])
sec4.append([r("Rev.1 (31-SH-B Rev.1, \u00a72) assumed a dry excavation at and above subgrade El. 726.0, contingent on the Contractor\u2019s dewatering plan (Reference R-3, Submittal 31-DW-A). 31-DW-A Rev.1 (Art. 1.2, Art. 4) explicitly excludes Block B and prohibits reliance on it for a dry Block B excavation. The logged confined head (P-04, El. 738.0) sits 12.0 ft above the plant-room subgrade (El. 726.0), so a \u201cdry\u201d Block B excavation was never supported by the record. Rev.2 R2.1 closes this gap with a relief-well depressurization scheme and is the correct basis on which to verify the remaining checks.")])

sec4.append([r("F2 \u2014 Logged groundwater; R2.1 depressurization: carried forward.", bold=True, size=10.0)])
sec4.append([r("P-04 (deep, at B-04, inside the plant-room footprint) records confined static head El. 738.0, stable across 19 rounds (current reading 06/28/2026 = El. 738.0). R2.1 provides relief wells screened El. 718.0\u2013705.0 in the SW-GW aquifer with a continuous annular bentonite-cement grout seal El. 721.0\u2013738.0 across the clay aquitard, sized to draw the confined head to \u2264 El. 726.5, held 72 hours with confirmation by vibrating-wire piezometers VW-B1/B2/B3 at El. 719.0 before excavation proceeds below El. 732.0. The scheme is consistent with the logged confined head and aquifer geometry. R2.1 is verified and carried forward (subject to installation and the 72-hour hold).")])

sec4.append([r("F3 \u2014 R2.2 base heave: verified, carried forward (contingent on R2.1).", bold=True, size=10.0)])
sec4.append([r("The base-heave check resists uplift at subgrade by the 0.9D weight of the clay plug above the aquifer against the residual upward pore pressure after depressurization. Working from R2.1: W = \u03b3_clay \u00d7 t = 120 pcf \u00d7 6.0 ft (clay El. 726.0 to El. 720.0) = 720 psf; 0.9(6.0 \u00d7 120) = 648 psf. Uplift pore pressure u = (El. 726.5 \u2212 El. 720.0) \u00d7 62.4 pcf = 6.5 \u00d7 62.4 = 405.6 psf. FS = 648 / 405.6 = 1.60 \u2265 1.50. OK. This matches DBM \u00a76.2 (0.9D, FS \u2265 1.5) and is contingent on R2.1 holding the head at \u2264 El. 726.5. R2.2 is verified and carried forward.")])

sec4.append([r("F4 \u2014 R2.3 lateral loading: verified, carried forward.", bold=True, size=10.0)])
sec4.append([r("The active lateral loading is built from the logged profile to subgrade El. 726.0: upper granular fill SP-SM El. 750.0\u2013738.0 (12 ft \u00d7 118 pcf = 1,416 psf) + surface surcharge 250 psf + clay aquitard El. 738.0\u2013726.0 (12 ft \u00d7 120 pcf = 1,440 psf) = \u03c3v0 = 3,106 psf, with hydrostatic water from the design water table El. 742.0. The resulting total horizontal driving load is 19,610 lb/ft and the driving moment MD = 237,293 ft-lb/ft. These are consistent with the logged stratification and the El. 742.0 design water table (Register Item 002). R2.3 is verified and carried forward.")])

sec4.append([r("F5 \u2014 R2.4 toe embedment: NOT carried forward.", bold=True, size=10.0)])
sec4.append([r("R2.4 checks toe / passive resistance against the R2.3 driving moment using pn = 4\u00b7su \u2212 \u03c3v0, Pp = pn \u00d7 D, MR = Pp \u00d7 zp, FS = MR / MD, with \u03c3v0 = 3,106 psf, embedment D = 6.5 ft (subgrade El. 726.0 to tip El. 719.5), zp = 22.75 ft, and MD = 237,293 ft-lb/ft. Kesterline uses su = 1,400 psf (carried from Rev.1 \u00a73.2):")])
sec4.append([r("    \u2022 At su = 1,400 psf (designer\u2019s value): pn = 4(1,400) \u2212 3,106 = 2,494 psf; Pp = 2,494 \u00d7 6.5 = 16,211 lb/ft; MR = 16,211 \u00d7 22.75 = 368,800 ft-lb/ft; FS = 368,800 / 237,293 = 1.55 \u2265 1.50 (OK only at su = 1,400 psf).")])
sec4.append([r("The GIR \u00a76.3 logs the clay aquitard undrained shear strength at Su = 900\u20131,100 psf (field vane and UU triaxial). su = 1,400 psf exceeds the logged range by 27\u201356% and is not substantiated by a sealed consolidated-undrained (CU) test series at the embedment-depth consolidation stress. Recomputing at the logged values:")])
sec4.append([r("    \u2022 At su = 1,100 psf (logged maximum): pn = 4(1,100) \u2212 3,106 = 1,294 psf; Pp = 1,294 \u00d7 6.5 = 8,411 lb/ft; MR = 8,411 \u00d7 22.75 = 191,350 ft-lb/ft; FS = 191,350 / 237,293 = 0.81 < 1.50. FAIL.")])
sec4.append([r("    \u2022 At su = 1,000 psf: pn = 4(1,000) \u2212 3,106 = 894 psf; Pp = 894 \u00d7 6.5 = 5,811 lb/ft; MR = 5,811 \u00d7 22.75 = 132,200 ft-lb/ft; FS = 132,200 / 237,293 = 0.56 < 1.50. FAIL.")])
sec4.append([r("    \u2022 At su = 900 psf (logged minimum): FS = 0.31 < 1.50. FAIL.")])
sec4.append([r("    \u2022 Strength required for FS \u2265 1.50: MR \u2265 1.50 \u00d7 237,293 = 355,940 ft-lb/ft \u2192 Pp \u2265 355,940 / 22.75 = 15,646 lb/ft \u2192 pn \u2265 15,646 / 6.5 = 2,407 psf \u2192 su \u2265 (2,407 + 3,106)/4 \u2248 1,378 psf, i.e. above the logged range.")])
sec4.append([r("Because the toe-embedment FS falls to 0.81 at the logged maximum strength \u2014 well below 1.50 \u2014 the check as written cannot stand on the logged record. R2.4 is NOT carried forward. (Note: the pile design CB-GEO-004 \u00a73.3 adopts a mid-clay s_u,avg = 1,820 psf from a CU series for shaft adhesion; that is a different limit state at a different depth and stress and does not establish the embedment-zone strength Kesterline uses in R2.4. Kesterline must reconcile su = 1,400 psf with a sealed CU series at the embedment-depth stress, or revise the toe embedment / restraint.)")])

sec4.append([r("F6 \u2014 R2.5 tieback anchors: verified, carried forward.", bold=True, size=10.0)])
sec4.append([r("R2.5 adopts the standard FHWA tieback design: 25 ft free + 24 ft bond length at 6 ft centres, Tdesign = 56.2 kips against Qult = 108.6 kips, FS = 1.93. The bond zone is anchored below the active wedge in competent strata; no logged-condition conflict. R2.5 is verified and carried forward.")])

sec4.append([r("F7 \u2014 Impact of the excavation on the permanent work already built at Block B.", bold=True, size=10.0)])
sec4.append([r("Permanent Block B foundations are in place: 48 No. 16-in closed-end pipe piles tipped El. 686\u2013690 in the SW-GW aquifer (CB-GEO-004), and the Blocks A/B basement mat (underside El. 731.5, top El. 734.5, 3 ft thick; S-101) over the shared podium. Field report KGI-FO-2026-0528 confirms Block B fill placement (10/06\u201311/02/2025), piles driven (11/06\u201311/21/2025), and the basement mat cast 01/12/2026.")])
sec4.append([r("(a) Physical interference: the sheet-pile toe (El. 719.5) is 29.5\u201333.5 ft above the pile tips (El. 686\u2013690). There is no physical interference between the temporary shoring and the permanent piles or mat.")])
sec4.append([r("(b) Depressurization / buoyancy and effective stress: drawing the confined head from El. 738.0 to \u2264 El. 726.5 (R2.1) reduces pore pressure in the aquifer and at the aquitard base by (738.0 \u2212 726.5) \u00d7 62.4 = 11.5 \u00d7 62.4 \u2248 718 psf. This temporarily reduces buoyant uplift on the permanent mat (a beneficial effect on net uplift) and increases effective stress in the aquifer by ~718 psf. The piles bear in that aquifer; the increase raises their shaft/end-bearing effective stress and may induce minor settlement / downdrag. The effect is transient and reverses on rebound when depressurization is stopped after the plant-room slab is cast.")])
sec4.append([r("(c) Clay aquitard: the aquitard is normally consolidated (GIR \u00a76.3). The ~718 psf effective-stress increase at its base could cause minor virgin (primary) compression of the aquitard. This is small and temporary if depressurization is held only for the excavation-to-slab-cast window per R2.1 and released promptly; it is non-damaging under that control. Sustained or deeper drawdown would increase the risk and is not authorized by this verification.")])
sec4.append([r("Net: the released excavation does not physically conflict with the permanent work; its effect is a transient, recoverable depressurization settlement, with a small possible virgin-compression component in the aquitard, controlled by R2.1 and limited to the slab-cast window.")])

# ===================== SECTION 5: CONCLUSION AND RECOMMENDATION =====================
sec5 = []
sec5.append([r("Disposition \u2014 Partial verification.", bold=True, size=10.0)])
sec5.append([r("Of the five Rev.2 checks, R2.1 (relief-well depressurization), R2.2 (base heave), R2.3 (lateral loading), and R2.5 (tieback anchors) are verified and carried forward as they stand (R2.2 contingent on R2.1). R2.4 (toe embedment) is NOT verified and is NOT carried forward: the design\u2019s su = 1,400 psf exceeds the logged undrained range of 900\u20131,100 psf (GIR \u00a76.3), and at the logged maximum (su = 1,100 psf) the toe-embedment FS is 0.81 < 1.50.")])
sec5.append([r("Pre-excavation deliverables and responsible parties:", bold=True, size=10.0)])
sec5.append([r("(a) Kesterline Engineering, PC \u2014 reconcile / seal R2.4 by either (i) providing a sealed consolidated-undrained (CU) test series justifying su = 1,400 psf at the embedment-depth consolidation stress, or (ii) revising the toe embedment and/or lateral restraint so that FS \u2265 1.50 is met on the logged Su = 900\u20131,100 psf. A sealed revision is required.")])
sec5.append([r("(b) Rowan Bay Constructors, Inc. \u2014 issue a Block B-specific dewatering / depressurization plan that incorporates R2.1 (relief wells, grout seal, target head \u2264 El. 726.5, VW piezometers, 72-hour hold), because Submittal 31-DW-A Rev.1 excludes Block B.")])
sec5.append([r("(c) Rowan Bay Constructors, Inc. / dewatering subcontractor \u2014 install the relief wells and VW piezometers (VW-B1/B2/B3 at El. 719.0) and complete the 72-hour confirmation hold before excavating below El. 732.0.")])
sec5.append([r("Effect on the 08/10/2026 excavation start.", bold=True, size=10.0)])
sec5.append([r("The 08/10/2026 start is at risk and cannot be confirmed as of 07/20/2026. Its timeline depends on (i) Kesterline\u2019s resolution of R2.4, (ii) Rowan Bay\u2019s Block B dewatering / depressurization plan, (iii) installation of the relief wells and VW piezometers, and (iv) the 72-hour confirmation hold before excavating below El. 732.0. Under the Marlbeck hold-point (07/06/2026), the excavation \u2014 a permanent-work operation \u2014 is not released until Item 048 is fully verified; if it cannot be verified in time, the start is delayed rather than released.")])
sec5.append([r("Register response (to be recorded under A. Vance, dated 07/20/2026).", bold=True, size=10.0)])
sec5.append([r("\u201cRev.2 supplement (KE-L-2026-0713) reviewed against GIR Rev.2 (KGI-2024-0417) and boring logs B-04/B-06. R2.1, R2.2, R2.3, R2.5 verified and carried forward. R2.4 (toe embedment) not verified \u2014 su = 1,400 psf exceeds logged undrained range 900\u20131,100 psf (GIR \u00a76.3); at logged max FS = 0.81 < 1.50. Kesterline to reconcile su (sealed CU series at embedment-depth stress) or revise toe embedment / restraint; Rowan Bay to issue Block B dewatering / depressurization plan (31-DW-A Rev.1 excludes Block B); relief wells + VW piezometers + 72-hour hold required before excavating below El. 732.0. Item OPEN \u2014 08/10/2026 start at risk.\u201d", italic=True, size=10.0)])
sec5.append([r("Status: Open (not closed).", bold=True, size=10.0), r(" The item is not closed because R2.4 is not verified; closure requires full verification of all checks.")])
sec5.append([r("Recommendation: hold Item 048 Open; do not release the 08/10/2026 excavation until Kesterline\u2019s sealed R2.4 resolution and Rowan Bay\u2019s Block B dewatering plan are in hand and the 72-hour depressurization hold is satisfied.")])

# ===================== ASSEMBLE =====================
# Section 1: delete instr1 + emp1, insert sec1 before h2
delete_p(instr1); delete_p(emp1)
insert_section(h2, sec1)
# Section 2
delete_p(instr2); delete_p(emp2)
insert_section(h3, sec2)
# Section 3
delete_p(instr3); delete_p(emp3)
insert_section(h4, sec3)
# Section 4
delete_p(instr4); delete_p(emp4)
insert_section(h5, sec4)
# Section 5: delete instr5 + emp5a + emp5b, insert sec5 before sig_name
delete_p(instr5); delete_p(emp5a); delete_p(emp5b)
insert_section(sig_name, sec5)

# ---- signature block ----
sig_name.runs[0].text = "Adrian Vance"
sig_title.runs[0].text = "Project Engineer (Structural/Geotechnical), Owner\u2019s Representative"
# sig_org keep as is (Thelbridge Project Management Services - Owner's Representative)
sig_date.runs[0].text = "07/20/2026"

d.save(OUT)
print("SAVED:", OUT)
print("paragraph count:", len(d.paragraphs))
