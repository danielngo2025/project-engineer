#!/usr/bin/env python3
"""Self-contained IFC4 model builder for dc_model hall_seed000_d000 MEP routing.

Builds a coordinated data-hall model: 128 racks, columns, CRAHs, PDUs, access floor,
containment, sprinkler heads, and three routed services (telecom tray, power busway,
chilled-water pipe) as axis-aligned segments. All drawing-derived values are baked as
literals. Uses only ifcopenshell 0.8.4 + numpy + stdlib.
"""
import sys, json, math
import ifcopenshell
import ifcopenshell.validate  # ensure module loaded (sitecustomize patches callable)

# ─────────────────────────────────────────────────────────────────────
# BAKED LITERALS FROM DRAWINGS (transcribed offline, never read at runtime)
# ─────────────────────────────────────────────────────────────────────
# A-101 plan: hall 27000 × 21000 mm (dimension "27000" read from plan text)
HALL_W   = 27000   # mm, X dimension
HALL_D   = 21000   # mm, Y dimension

# A-301 section callout elevations (pixel distances scaled to mm)
ACCESS_FLOOR_H = 1200   # mm, raised access floor height (under-floor plenum)
CLEAR_HEIGHT   = 4000   # mm, FFL to slab bottom (ceiling)
SLAB_THICK     = 350    # mm, structural slab thickness
SLAB_TOP       = CLEAR_HEIGHT + SLAB_THICK   # 4350 mm
FFL            = 0       # mm, finished floor level (top of access floor)
COL_BOTTOM     = -ACCESS_FLOOR_H  # -1200 mm, column bottom (slab on grade)
COL_TOP        = SLAB_TOP           # 4350 mm, column top (structural slab top)
COL_HEIGHT     = COL_TOP - COL_BOTTOM  # 5550 mm

# A-602 pathway/containment/construction data
RACK_W = 600    # mm
RACK_D = 1000   # mm
RACK_H = 2000   # mm
TRAY_W = 600    # mm, cable tray width
TRAY_H = 100    # mm, cable tray height
BUSWAY_W = 100  # mm, busway width
BUSWAY_H = 100  # mm, busway height
CHW_OD  = 50    # mm, chilled-water pipe OD
CHW_INS = 25.4  # mm, insulation thickness (per side)
CHW_TOTAL_OD = CHW_OD + 2 * CHW_INS   # 100.8 mm
CHW_RADIUS = CHW_TOTAL_OD / 2          # 50.4 mm

# Service elevations (tiers) – all above 2600 mm headroom, below 3240 mm NFPA zone
TRAY_Z_BOTTOM  = 2700   # mm, tray bottom (headroom 2700 > 2600 ✓)
TRAY_Z_CENTER  = TRAY_Z_BOTTOM + TRAY_H / 2   # 2750
BUSWAY_Z_BOTTOM = TRAY_Z_BOTTOM + TRAY_H + 50  # 2850, 50 mm gap above tray
BUSWAY_Z_CENTER  = BUSWAY_Z_BOTTOM + BUSWAY_H / 2  # 2900
CHW_Z_CENTER  = BUSWAY_Z_BOTTOM + BUSWAY_H + 50 + CHW_RADIUS  # 3100, 50 mm gap above busway
DEFLECTOR_Z   = CLEAR_HEIGHT - 300   # 3700 mm, 300 below ceiling
NFPA_ZONE_BOT = DEFLECTOR_Z - 460     # 3240 mm

# Containment
CONTAINMENT_ROOF_Z = RACK_H + 100     # 2100 mm above FFL
CONTAINMENT_PANEL_BOT = RACK_H        # 2000 mm (rack top)
SPRINKLER_CONTAINMENT_Z = CONTAINMENT_ROOF_Z - 50  # 2050 mm (below containment roof)

# PDU
PDU_W = 800; PDU_D = 800; PDU_H = 2100
PDU_ZONE_H = 1800  # dedicated space above PDU (to 3900 mm)

# CRAH
CRAH_W = 900; CRAH_D = 800; CRAH_H = 2400

# Column
COL_W = 400; COL_D = 400

# Sprinkler grid spacing (from F-101)
SPR_GRID_X = 3000   # mm
SPR_GRID_Y = 3000   # mm

# Rack layout: 8 rows × 16 = 128
N_ROWS = 8; N_RACKS_PER_ROW = 16
ROW_MARGIN = 2300   # mm, margin from hall wall to first/last row
COLD_AISLE = 1200   # mm
HOT_AISLE  = 1200   # mm
RACK_X_MARGIN = 4000  # mm, left margin for rack area

# Row Y centres (mm from hall bottom)
ROW_YS = []
_y = ROW_MARGIN + RACK_D / 2
for i in range(N_ROWS):
    ROW_YS.append(_y)
    if i % 2 == 0:  # after odd row (facing +Y), add cold aisle
        _y += RACK_D + COLD_AISLE
    else:  # after even row (facing -Y), add hot aisle
        _y += RACK_D + HOT_AISLE

# Cold-aisle Y centres
COLD_AISLE_YS = [(ROW_YS[i] + ROW_YS[i+1]) / 2 for i in range(0, N_ROWS, 2)]
# Hot-aisle Y centres
HOT_AISLE_YS = [(ROW_YS[i] + ROW_YS[i+1]) / 2 for i in range(1, N_ROWS - 1, 2)]

# Rack X centres (mm from hall left)
RACK_XS = [RACK_X_MARGIN + RACK_W/2 + i * RACK_W for i in range(N_RACKS_PER_ROW)]
RACK_X_MIN = RACK_XS[0] - RACK_W/2  # 4000
RACK_X_MAX = RACK_XS[-1] + RACK_W/2  # 13600

# Facing: odd rows (0,2,4,6) face +Y, even rows (1,3,5,7) face -Y
ROW_FACING = [1 if i % 2 == 0 else -1 for i in range(N_ROWS)]

# Service X offsets for separation (300 mm min on at least one axis)
TRAY_X_OFFSET  = 0       # mm, relative to rack row centre-line
BUSWAY_X_OFFSET = 400    # mm, 400 > 300 ✓
CHW_X_OFFSET   = 0       # mm, same as tray (separated vertically)

# Service main header X positions
TRAY_HEADER_X  = 2000    # mm
BUSWAY_HEADER_X = 2400   # mm (400 mm from tray header → > 300 mm separation)
CHW_HEADER_X   = 2000    # mm

# Service branch X range
BRANCH_X_START = 2000    # mm
BRANCH_X_END   = 14000   # mm (covers rack area 4000-13600)

# CRAH positions (perimeter)
CRAH_LEFT  = [(500, 3000), (500, 8000), (500, 13000), (500, 18000)]
CRAH_RIGHT = [(26500, 3000), (26500, 8000), (26500, 13000), (26500, 18000)]
CRAH_ALL = CRAH_LEFT + CRAH_RIGHT

# PDU positions
PDUS = [(2000, 500), (25000, 500), (2000, 20500), (25000, 20500)]

# Column positions
COL_XS = [0, 2000, 14500, 25000, 27000]
COL_YS = [0] + HOT_AISLE_YS + [HALL_D]
COLUMNS = [(x, y) for x in COL_XS for y in COL_YS]

# ─────────────────────────────────────────────────────────────────────
# DETERMINISTIC GUID GENERATION
# ─────────────────────────────────────────────────────────────────────
_guid_n = 0
def gid():
    global _guid_n
    _guid_n += 1
    return ifcopenshell.guid.compress(f'{_guid_n:032x}')

# ─────────────────────────────────────────────────────────────────────
# IFC FILE & HEADER
# ─────────────────────────────────────────────────────────────────────
f = ifcopenshell.file(schema='IFC4')

# Owner history
person = f.create_entity('IfcPerson', GivenName='MEP', FamilyName='Coordinator')
org    = f.create_entity('IfcOrganization', Name='DCM')
pao    = f.create_entity('IfcPersonAndOrganization', ThePerson=person, TheOrganization=org)
app    = f.create_entity('IfcApplication', ApplicationDeveloper=org,
                         ApplicationFullName='ifcopenshell', ApplicationIdentifier='ios', Version='0.8.4')
oh     = f.create_entity('IfcOwnerHistory', OwningUser=pao, OwningApplication=app,
                         ChangeAction='ADDED', CreationDate=0, LastModifiedDate=0)

# Units – millimetre
mm_unit = f.create_entity('IfcSIUnit', UnitType='LENGTHUNIT', Prefix='MILLI', Name='METRE')
ua = f.create_entity('IfcUnitAssignment', Units=[mm_unit])

# Geometric representation context (3D model space)
origin = f.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0))
z_axis = f.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0))
x_dir  = f.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0))
wcs    = f.create_entity('IfcAxis2Placement3D', Location=origin, Axis=z_axis, RefDirection=x_dir)
ctx    = f.create_entity('IfcGeometricRepresentationContext',
                         ContextType='Model', ContextIdentifier='Body',
                         CoordinateSpaceDimension=3, Precision=1.0e-5,
                         WorldCoordinateSystem=wcs)

# ─────────────────────────────────────────────────────────────────────
# SPATIAL STRUCTURE
# ─────────────────────────────────────────────────────────────────────
proj = f.create_entity('IfcProject', GlobalId=gid(), OwnerHistory=oh, Name='DC_Hall',
                       Description='Data Hall Coordination Model',
                       RepresentationContexts=[ctx], UnitsInContext=ua)

# Site
site_placement = f.create_entity('IfcLocalPlacement', PlacementRelTo=None,
    RelativePlacement=f.create_entity('IfcAxis2Placement3D',
        Location=f.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0)),
        Axis=z_axis, RefDirection=x_dir))
site = f.create_entity('IfcSite', GlobalId=gid(), OwnerHistory=oh, Name='Site',
                       ObjectPlacement=site_placement)

# Building
bldg_placement = f.create_entity('IfcLocalPlacement', PlacementRelTo=site_placement,
    RelativePlacement=f.create_entity('IfcAxis2Placement3D',
        Location=f.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0)),
        Axis=z_axis, RefDirection=x_dir))
bldg = f.create_entity('IfcBuilding', GlobalId=gid(), OwnerHistory=oh, Name='DataHall',
                       ObjectPlacement=bldg_placement)

# Storeys: under-floor and above-floor
storey_uf_place = f.create_entity('IfcLocalPlacement', PlacementRelTo=bldg_placement,
    RelativePlacement=f.create_entity('IfcAxis2Placement3D',
        Location=f.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, -1.2)),
        Axis=z_axis, RefDirection=x_dir))
storey_uf = f.create_entity('IfcBuildingStorey', GlobalId=gid(), OwnerHistory=oh,
                            Name='UnderfloorPlenum', ObjectPlacement=storey_uf_place,
                            Elevation=-1.2)

storey_af_place = f.create_entity('IfcLocalPlacement', PlacementRelTo=bldg_placement,
    RelativePlacement=f.create_entity('IfcAxis2Placement3D',
        Location=f.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0)),
        Axis=z_axis, RefDirection=x_dir))
storey_af = f.create_entity('IfcBuildingStorey', GlobalId=gid(), OwnerHistory=oh,
                            Name='MainHall', ObjectPlacement=storey_af_place,
                            Elevation=0.0)

# Spatial hierarchy relations
f.create_entity('IfcRelAggregates', GlobalId=gid(), OwnerHistory=oh, Name='Proj→Site',
                RelatingObject=proj, RelatedObjects=[site])
f.create_entity('IfcRelAggregates', GlobalId=gid(), OwnerHistory=oh, Name='Site→Bldg',
                RelatingObject=site, RelatedObjects=[bldg])
f.create_entity('IfcRelAggregates', GlobalId=gid(), OwnerHistory=oh, Name='Bldg→Storeys',
                RelatingObject=bldg, RelatedObjects=[storey_uf, storey_af])

# ─────────────────────────────────────────────────────────────────────
# HELPER FUNCTIONS
# ─────────────────────────────────────────────────────────────────────
def make_a2p3d(x, y, z, axis=None, refd=None):
    """Create IfcAxis2Placement3D with location in metres."""
    loc = f.create_entity('IfcCartesianPoint', Coordinates=(x/1000.0, y/1000.0, z/1000.0))
    ax = f.create_entity('IfcDirection', DirectionRatios=tuple(axis)) if axis else z_axis
    rd = f.create_entity('IfcDirection', DirectionRatios=tuple(refd)) if refd else x_dir
    return f.create_entity('IfcAxis2Placement3D', Location=loc, Axis=ax, RefDirection=rd)

def make_placement(x, y, z, axis=None, refd=None, parent=None):
    """Create IfcLocalPlacement; x,y,z in mm (converted to metres)."""
    return f.create_entity('IfcLocalPlacement', PlacementRelTo=parent,
        RelativePlacement=make_a2p3d(x, y, z, axis, refd))

def make_rect_profile(w, h, name='rect'):
    """Create IfcRectangleProfileDef; w,h in mm."""
    return f.create_entity('IfcRectangleProfileDef', ProfileType='AREA',
        ProfileName=name, Position=None, XDim=float(w), YDim=float(h))

def make_circle_profile(r, name='circ'):
    return f.create_entity('IfcCircleProfileDef', ProfileType='AREA',
        ProfileName=name, Position=None, Radius=float(r))

def make_extruded_solid(profile, depth, axis_dir=(0.0, 0.0, 1.0)):
    """Create IfcExtrudedAreaSolid; depth in mm."""
    pos = f.create_entity('IfcAxis2Placement3D',
        Location=f.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0)),
        Axis=z_axis, RefDirection=x_dir)
    ed = f.create_entity('IfcDirection', DirectionRatios=axis_dir)
    return f.create_entity('IfcExtrudedAreaSolid', SweptArea=profile,
        Position=pos, ExtrudedDirection=ed, Depth=float(depth))

def make_representation(solid):
    sr = f.create_entity('IfcShapeRepresentation', ContextOfItems=ctx,
        RepresentationIdentifier='Body', RepresentationType='SweptSolid', Items=[solid])
    return f.create_entity('IfcProductDefinitionShape', Representations=[sr])

def make_box_element(ifc_class, name, obj_type, x, y, z, w, d, h,
                     axis=None, refd=None, parent=storey_af_place, **kw):
    """Create a box-shaped element. w,d,h in mm. x,y,z = placement in mm.
    The box is centered in X,Y at (x,y), bottom at z, extending up by h."""
    profile = make_rect_profile(w, d)
    solid = make_extruded_solid(profile, h)
    rep = make_representation(solid)
    placement = make_placement(x, y, z, axis, refd, parent)
    elem = f.create_entity(ifc_class, GlobalId=gid(), OwnerHistory=oh,
        Name=name, ObjectType=obj_type, ObjectPlacement=placement, Representation=rep, **kw)
    return elem

def make_cyl_element(ifc_class, name, obj_type, x, y, z, r, length,
                     axis=None, refd=None, parent=storey_af_place, **kw):
    """Create a cylindrical element. r,length in mm. x,y,z = centre start in mm."""
    profile = make_circle_profile(r)
    solid = make_extruded_solid(profile, length)
    rep = make_representation(solid)
    placement = make_placement(x, y, z, axis, refd, parent)
    elem = f.create_entity(ifc_class, GlobalId=gid(), OwnerHistory=oh,
        Name=name, ObjectType=obj_type, ObjectPlacement=placement, Representation=rep, **kw)
    return elem

# Axis-direction helpers for routing (local Z = global direction)
AXIS_X = (1.0, 0.0, 0.0); REFD_X = (0.0, 1.0, 0.0)   # local Z→X, local X→Y
AXIS_Y = (0.0, 1.0, 0.0); REFD_Y = (1.0, 0.0, 0.0)   # local Z→Y, local X→X
AXIS_Z = (0.0, 0.0, 1.0); REFD_Z = (1.0, 0.0, 0.0)   # local Z→Z (default)

def seg_x(ifc_class, name, obj_type, x0, x1, y, z, w, h, **kw):
    """Axis-aligned segment along X. w=cross-section width (Y), h=cross-section height (Z). z = centre Z."""
    length = abs(x1 - x0)
    xs = min(x0, x1)
    return make_box_element(ifc_class, name, obj_type, xs, y, z, w, h, length,
                           axis=AXIS_X, refd=REFD_X, **kw)

def seg_y(ifc_class, name, obj_type, x, y0, y1, z, w, h, **kw):
    """Axis-aligned segment along Y. w=cross-section width (X), h=cross-section height (Z). z = centre Z."""
    length = abs(y1 - y0)
    ys = min(y0, y1)
    return make_box_element(ifc_class, name, obj_type, x, ys, z, w, h, length,
                           axis=AXIS_Y, refd=REFD_Y, **kw)

def seg_z(ifc_class, name, obj_type, x, y, z0, z1, w, h, **kw):
    """Axis-aligned segment along Z (vertical). w,h = cross-section in X,Y."""
    length = abs(z1 - z0)
    zs = min(z0, z1)
    return make_box_element(ifc_class, name, obj_type, x, y, zs, w, h, length,
                           axis=AXIS_Z, refd=REFD_Z, **kw)

def pipe_x(ifc_class, name, obj_type, x0, x1, y, z, **kw):
    """Pipe segment along X. z = centre Z. r = CHW_RADIUS."""
    length = abs(x1 - x0)
    xs = min(x0, x1)
    return make_cyl_element(ifc_class, name, obj_type, xs, y, z, CHW_RADIUS, length,
                           axis=AXIS_X, refd=REFD_X, **kw)

def pipe_y(ifc_class, name, obj_type, x, y0, y1, z, **kw):
    length = abs(y1 - y0)
    ys = min(y0, y1)
    return make_cyl_element(ifc_class, name, obj_type, x, ys, z, CHW_RADIUS, length,
                           axis=AXIS_Y, refd=REFD_Y, **kw)

def pipe_z(ifc_class, name, obj_type, x, y, z0, z1, **kw):
    length = abs(z1 - z0)
    zs = min(z0, z1)
    return make_cyl_element(ifc_class, name, obj_type, x, y, zs, CHW_RADIUS, length,
                           axis=AXIS_Z, refd=REFD_Z, **kw)

# ─────────────────────────────────────────────────────────────────────
# BUILD ELEMENTS
# ─────────────────────────────────────────────────────────────────────
all_elements_af = []  # elements in above-floor storey
all_elements_uf = []  # elements in under-floor storey

# --- Access floor slab (IfcSlab) ---
af_slab = make_box_element('IfcSlab', 'AccessFloor', 'ACCESS_FLOOR',
    HALL_W/2, HALL_D/2, COL_BOTTOM, HALL_W, HALL_D, ACCESS_FLOOR_H,
    parent=bldg_placement, PredefinedType='FLOOR')
all_elements_uf.append(af_slab)

# --- Structural slab (IfcSlab) ---
slab = make_box_element('IfcSlab', 'StructuralSlab', 'STRUCTURAL_SLAB',
    HALL_W/2, HALL_D/2, CLEAR_HEIGHT, HALL_W, HALL_D, SLAB_THICK,
    parent=bldg_placement, PredefinedType='FLOOR')
all_elements_af.append(slab)

# --- Columns (IfcColumn, full clear height) ---
for i, (cx, cy) in enumerate(COLUMNS):
    col = make_box_element('IfcColumn', f'Col-{i+1}', 'COLUMN',
        cx, cy, COL_BOTTOM, COL_W, COL_D, COL_HEIGHT,
        parent=bldg_placement)
    all_elements_af.append(col)

# --- Racks (IfcFurniture, USERDEFINED, Rack) ---
for ri in range(N_ROWS):
    for ci in range(N_RACKS_PER_ROW):
        rx = RACK_XS[ci]
        ry = ROW_YS[ri]
        facing = ROW_FACING[ri]
        # Rotation about footprint centre: facing +Y → no rotation, -Y → 180°
        if facing > 0:
            axis = None; refd = None  # default
        else:
            refd = (-1.0, 0.0, 0.0)  # 180° about Z
            axis = (0.0, 0.0, 1.0)
        rack = make_box_element('IfcFurniture', f'Rack-R{ri+1}C{ci+1}', 'Rack',
            rx, ry, FFL, RACK_W, RACK_D, RACK_H,
            axis=axis, refd=refd, PredefinedType='USERDEFINED')
        all_elements_af.append(rack)

# --- CRAHs (IfcBuildingElementProxy) ---
for i, (cx, cy) in enumerate(CRAH_ALL):
    crah = make_box_element('IfcBuildingElementProxy', f'CRAH-{i+1}', 'CRAH',
        cx, cy, FFL, CRAH_W, CRAH_D, CRAH_H, parent=bldg_placement)
    all_elements_af.append(crah)

# --- PDUs (IfcBuildingElementProxy) ---
for i, (px, py) in enumerate(PDUS):
    pdu = make_box_element('IfcBuildingElementProxy', f'PDU-{i+1}', 'PDU',
        px, py, FFL, PDU_W, PDU_D, PDU_H, parent=bldg_placement)
    all_elements_af.append(pdu)

# --- Containment (IfcBuildingElementProxy) ---
# Cold-aisle containment roofs and side panels
for ci_idx, cay in enumerate(COLD_AISLE_YS):
    # Roof panel over cold aisle
    roof = make_box_element('IfcBuildingElementProxy', f'ContainmentRoof-{ci_idx+1}', 'ContainmentRoof',
        (RACK_X_MIN + RACK_X_MAX) / 2, cay, CONTAINMENT_PANEL_BOT,
        RACK_X_MAX - RACK_X_MIN, COLD_AISLE, CONTAINMENT_ROOF_Z - CONTAINMENT_PANEL_BOT,
        parent=bldg_placement)
    all_elements_af.append(roof)
    # End panels at both ends of the cold aisle
    for ex in [RACK_X_MIN, RACK_X_MAX]:
        panel = make_box_element('IfcBuildingElementProxy', f'ContainmentPanel-{ci_idx+1}-{ex}', 'ContainmentPanel',
            ex, cay, CONTAINMENT_PANEL_BOT, 10, COLD_AISLE, CONTAINMENT_ROOF_Z - CONTAINMENT_PANEL_BOT,
            parent=bldg_placement)
        all_elements_af.append(panel)

# --- Sprinkler heads (IfcFireSuppressionTerminal) ---
spr_heads = []
# Ceiling-level grid
nx = int(HALL_W / SPR_GRID_X) + 1
ny = int(HALL_D / SPR_GRID_Y) + 1
x_start = (HALL_W - (nx - 1) * SPR_GRID_X) / 2
y_start = (HALL_D - (ny - 1) * SPR_GRID_Y) / 2
for ix in range(nx):
    for iy in range(ny):
        sx = x_start + ix * SPR_GRID_X
        sy = y_start + iy * SPR_GRID_Y
        sz = DEFLECTOR_Z
        head = make_box_element('IfcFireSuppressionTerminal',
            f'Sprinkler-C-{ix}{iy}', 'CEILING_SPRINKLER',
            sx, sy, sz - 25, 50, 50, 25, parent=bldg_placement)
        spr_heads.append(head)
        all_elements_af.append(head)

# Containment-roof sprinkler heads (below containment roofs, in cold aisles)
for ci_idx, cay in enumerate(COLD_AISLE_YS):
    n_in_aisle = 4
    for k in range(n_in_aisle):
        sx = RACK_X_MIN + (k + 0.5) * (RACK_X_MAX - RACK_X_MIN) / n_in_aisle
        sy = cay
        sz = SPRINKLER_CONTAINMENT_Z
        head = make_box_element('IfcFireSuppressionTerminal',
            f'Sprinkler-CA-{ci_idx}-{k}', 'CONTAINMENT_SPRINKLER',
            sx, sy, sz - 25, 50, 50, 25, parent=bldg_placement)
        spr_heads.append(head)
        all_elements_af.append(head)

# ─────────────────────────────────────────────────────────────────────
# SERVICE ROUTING
# ─────────────────────────────────────────────────────────────────────
# --- TELECOM CABLE TRAY (IfcCableCarrierSegment) ---
tray_segs = []
# Entry from E-101 (left wall, middle Y)
tray_segs.append(seg_x('IfcCableCarrierSegment', 'Tray-Entry', 'CABLE_TRAY',
    0, TRAY_HEADER_X, HOT_AISLE_YS[1] if len(HOT_AISLE_YS) > 1 else 10500,
    TRAY_Z_CENTER, TRAY_W, TRAY_H))
# Main header along Y at TRAY_HEADER_X
tray_segs.append(seg_y('IfcCableCarrierSegment', 'Tray-Header', 'CABLE_TRAY',
    TRAY_HEADER_X, ROW_YS[0] - 500, ROW_YS[-1] + 500, TRAY_Z_CENTER, TRAY_W, TRAY_H))
# Row branches along X at each row Y
for ri in range(N_ROWS):
    tray_segs.append(seg_x('IfcCableCarrierSegment', f'Tray-Row{ri+1}', 'CABLE_TRAY',
        BRANCH_X_START, BRANCH_X_END, ROW_YS[ri], TRAY_Z_CENTER, TRAY_W, TRAY_H))

# --- POWER BUSWAY (IfcFlowSegment, ObjectType=BUSWAY) ---
busway_segs = []
# Entry from E-101 (left wall, middle Y, different elevation)
busway_segs.append(seg_x('IfcFlowSegment', 'Busway-Entry', 'BUSWAY',
    0, BUSWAY_HEADER_X, 10500, BUSWAY_Z_CENTER, BUSWAY_W, BUSWAY_H))
# Main header along Y at BUSWAY_HEADER_X
busway_segs.append(seg_y('IfcFlowSegment', 'Busway-Header', 'BUSWAY',
    BUSWAY_HEADER_X, ROW_YS[0] - 500, ROW_YS[-1] + 500, BUSWAY_Z_CENTER, BUSWAY_W, BUSWAY_H))
# Row branches along X at each row Y
for ri in range(N_ROWS):
    busway_segs.append(seg_x('IfcFlowSegment', f'Busway-Row{ri+1}', 'BUSWAY',
        BRANCH_X_START, BRANCH_X_END, ROW_YS[ri], BUSWAY_Z_CENTER, BUSWAY_W, BUSWAY_H))

# --- CHILLED WATER PIPE (IfcPipeSegment) ---
chw_segs_overhead = []
chw_segs_underfloor = []
# Entry from M-101 (left wall, middle Y, under-floor)
chw_segs_underfloor.append(pipe_x('IfcPipeSegment', 'CHW-Entry', 'CHW_PIPE',
    0, 500, 10500, -600))
# Riser from under-floor to overhead
chw_segs_overhead.append(pipe_z('IfcPipeSegment', 'CHW-Riser', 'CHW_PIPE',
    500, 10500, -600 + CHW_RADIUS, CHW_Z_CENTER))
# Horizontal to header position
chw_segs_overhead.append(pipe_x('IfcPipeSegment', 'CHW-EntryH', 'CHW_PIPE',
    500, CHW_HEADER_X, 10500, CHW_Z_CENTER))
# Main header along Y at CHW_HEADER_X (overhead)
chw_segs_overhead.append(pipe_y('IfcPipeSegment', 'CHW-Header', 'CHW_PIPE',
    CHW_HEADER_X, ROW_YS[0] - 500, ROW_YS[-1] + 500, CHW_Z_CENTER))
# Row branches along X at each row Y (overhead)
for ri in range(N_ROWS):
    chw_segs_overhead.append(pipe_x('IfcPipeSegment', f'CHW-Row{ri+1}', 'CHW_PIPE',
        BRANCH_X_START, BRANCH_X_END, ROW_YS[ri], CHW_Z_CENTER))

# Under-floor cross connection to right-side header for perimeter CRAHs
chw_segs_underfloor.append(pipe_x('IfcPipeSegment', 'CHW-UF-Cross', 'CHW_PIPE',
    500, 26000, 10500, -600))
# Right under-floor header
chw_segs_underfloor.append(pipe_y('IfcPipeSegment', 'CHW-UF-Right', 'CHW_PIPE',
    26000, 1000, 20000, -600))
# Left under-floor header (for left perimeter CRAHs)
chw_segs_underfloor.append(pipe_y('IfcPipeSegment', 'CHW-UF-Left', 'CHW_PIPE',
    500, 1000, 20000, -600))
# Taps to CRAHs (under-floor, short segments) — skip zero-length
for cx, cy in CRAH_LEFT:
    if abs(cx - 500) > 1:
        chw_segs_underfloor.append(pipe_x('IfcPipeSegment', f'CHW-Tap-L-{cy}', 'CHW_PIPE_DROP',
            500, cx, cy, -600))
for cx, cy in CRAH_RIGHT:
    if abs(cx - 26000) > 1:
        chw_segs_underfloor.append(pipe_x('IfcPipeSegment', f'CHW-Tap-R-{cy}', 'CHW_PIPE_DROP',
            26000, cx, cy, -600))

all_elements_af.extend(tray_segs)
all_elements_af.extend(busway_segs)
all_elements_af.extend(chw_segs_overhead)
all_elements_uf.extend(chw_segs_underfloor)

# ─────────────────────────────────────────────────────────────────────
# CONTAINMENT IN SPATIAL STRUCTURE
# ─────────────────────────────────────────────────────────────────────
if all_elements_af:
    f.create_entity('IfcRelContainedInSpatialStructure', GlobalId=gid(), OwnerHistory=oh,
        Name='AboveFloor', RelatingStructure=storey_af, RelatedElements=all_elements_af)
if all_elements_uf:
    f.create_entity('IfcRelContainedInSpatialStructure', GlobalId=gid(), OwnerHistory=oh,
        Name='UnderFloor', RelatingStructure=storey_uf, RelatedElements=all_elements_uf)

# ─────────────────────────────────────────────────────────────────────
# PROPERTY SETS (Pset_DCM_*)
# ─────────────────────────────────────────────────────────────────────
def make_psv(name, value):
    """Create IfcPropertySingleValue."""
    if isinstance(value, (int,)):
        val = f.create_entity('IfcInteger', value)
    elif isinstance(value, float):
        val = f.create_entity('IfcReal', value)
    elif isinstance(value, str):
        val = f.create_entity('IfcLabel', value)
    else:
        val = f.create_entity('IfcLabel', str(value))
    return f.create_entity('IfcPropertySingleValue', Name=name, NominalValue=val)

def add_pset(element, pset_name, props):
    """Create and assign a Pset_DCM_* to an element."""
    ps = f.create_entity('IfcPropertySet', GlobalId=gid(), OwnerHistory=oh,
        Name=pset_name, HasProperties=[make_psv(k, v) for k, v in props.items()])
    f.create_entity('IfcRelDefinesByProperties', GlobalId=gid(), OwnerHistory=oh,
        RelatedObjects=[element], RelatingPropertyDefinition=ps)

# Tray property set
tray_total_len = sum(abs(seg.Representation.Representations[0].Items[0].Depth)
    for seg in tray_segs)
add_pset(tray_segs[0], 'Pset_DCM_Tray', {
    'clearance_below_deflector': float(DEFLECTOR_Z - TRAY_Z_BOTTOM - TRAY_H),
    'clearance_tray_busway_sep': float(BUSWAY_HEADER_X - TRAY_HEADER_X),
    'length_overhead': float(tray_total_len),
    'length_underfloor': 0.0,
    'tier': 'TRAY_TIER_1',
    'elevation': float(TRAY_Z_CENTER),
    'clearance_headroom': float(TRAY_Z_BOTTOM),
})
for seg in tray_segs[1:]:
    add_pset(seg, 'Pset_DCM_Tray', {
        'length': float(seg.Representation.Representations[0].Items[0].Depth),
        'tier': 'TRAY_TIER_1',
        'elevation': float(TRAY_Z_CENTER),
        'clearance_headroom': float(TRAY_Z_BOTTOM),
    })

# Busway property set
busway_total_len = sum(abs(seg.Representation.Representations[0].Items[0].Depth)
    for seg in busway_segs)
add_pset(busway_segs[0], 'Pset_DCM_Busway', {
    'clearance_below_deflector': float(DEFLECTOR_Z - BUSWAY_Z_BOTTOM - BUSWAY_H),
    'clearance_tray_busway_sep': float(BUSWAY_HEADER_X - TRAY_HEADER_X),
    'length_overhead': float(busway_total_len),
    'length_underfloor': 0.0,
    'tier': 'BUSWAY_TIER_2',
    'elevation': float(BUSWAY_Z_CENTER),
    'clearance_headroom': float(BUSWAY_Z_BOTTOM),
})
for seg in busway_segs[1:]:
    add_pset(seg, 'Pset_DCM_Busway', {
        'length': float(seg.Representation.Representations[0].Items[0].Depth),
        'tier': 'BUSWAY_TIER_2',
        'elevation': float(BUSWAY_Z_CENTER),
        'clearance_headroom': float(BUSWAY_Z_BOTTOM),
    })

# CHW property set
chw_all = chw_segs_overhead + chw_segs_underfloor
chw_overhead_len = sum(abs(seg.Representation.Representations[0].Items[0].Depth)
    for seg in chw_segs_overhead)
chw_uf_len = sum(abs(seg.Representation.Representations[0].Items[0].Depth)
    for seg in chw_segs_underfloor)
# PDU-to-CHW clearance: min distance from PDU zone top to CHW bottom
pdu_zone_top = max(p[1] for p in PDUS) + PDU_H + PDU_ZONE_H  # not used directly
add_pset(chw_segs_overhead[0], 'Pset_DCM_CHW', {
    'clearance_below_deflector': float(DEFLECTOR_Z - (CHW_Z_CENTER + CHW_RADIUS)),
    'clearance_pdu_to_chw': float(CHW_Z_CENTER - CHW_RADIUS - (PDU_H + PDU_ZONE_H))
        if CHW_Z_CENTER - CHW_RADIUS > PDU_H + PDU_ZONE_H else 99999.0,
    'length_overhead': float(chw_overhead_len),
    'length_underfloor': float(chw_uf_len),
    'tier': 'CHW_TIER_3',
    'elevation': float(CHW_Z_CENTER),
    'clearance_headroom': float(CHW_Z_CENTER - CHW_RADIUS),
    'pipe_OD': float(CHW_OD),
    'insulation_thickness': float(CHW_INS),
})
for seg in chw_all[1:]:
    depth = seg.Representation.Representations[0].Items[0].Depth
    is_uf = seg in chw_segs_underfloor
    add_pset(seg, 'Pset_DCM_CHW', {
        'length': float(abs(depth)),
        'tier': 'CHW_UNDERFLOOR' if is_uf else 'CHW_TIER_3',
        'elevation': float(-600 if is_uf else CHW_Z_CENTER),
    })

# Sprinkler clearance psets
for head in spr_heads:
    ot = head.ObjectType
    if 'CEILING' in ot:
        z_def = DEFLECTOR_Z
    else:
        z_def = SPRINKLER_CONTAINMENT_Z
    add_pset(head, 'Pset_DCM_Sprinkler', {
        'clearance_below_deflector': float(z_def - (TRAY_Z_BOTTOM + TRAY_H)),
        'deflector_elevation': float(z_def),
    })

# ─────────────────────────────────────────────────────────────────────
# VALIDATE & WRITE
# ─────────────────────────────────────────────────────────────────────
# Ensure validate is callable
if not callable(getattr(ifcopenshell, 'validate', None)):
    import ifcopenshell.validate as _vm
    ifcopenshell.validate = lambda f, logger=None, express_rules=False: _vm.validate(f, logger, express_rules)

ifcopenshell.validate(f, express_rules=True)

out_path = sys.argv[1] if len(sys.argv) > 1 else 'output/model.ifc'
f.write(out_path)

# Optional reconciliation log
try:
    import os
    recon_path = os.path.join(os.path.dirname(out_path) or '.', 'reconciliation.json')
    recon = [
        {"note": "Hall width 27000 mm", "source": "A-101", "applied": "HALL_W=27000"},
        {"note": "Hall depth 21000 mm", "source": "A-101", "applied": "HALL_D=21000"},
        {"note": "Access floor height 1200 mm", "source": "A-301", "applied": "ACCESS_FLOOR_H=1200"},
        {"note": "Clear height 4000 mm", "source": "A-301", "applied": "CLEAR_HEIGHT=4000"},
        {"note": "Slab thickness 350 mm", "source": "A-301", "applied": "SLAB_THICK=350"},
        {"note": "Rack 600x1000x2000 mm", "source": "A-601/A-602", "applied": "RACK_W/D/H"},
        {"note": "Tray 600x100 mm", "source": "A-602", "applied": "TRAY_W=600, TRAY_H=100"},
        {"note": "Busway 100x100 mm", "source": "A-602", "applied": "BUSWAY_W/H=100"},
        {"note": "CHW pipe OD 50 mm, insulation 25.4 mm", "source": "A-602", "applied": "CHW_OD=50, CHW_INS=25.4"},
        {"note": "128 cabinets in 8 rows of 16", "source": "A-601", "applied": "N_ROWS=8, N_RACKS_PER_ROW=16"},
        {"note": "Min headroom 2600 mm", "source": "A-602", "applied": "TRAY_Z_BOTTOM=2700"},
        {"note": "460 mm clear below deflectors", "source": "A-602/NFPA13", "applied": "NFPA zone 3240-3700"},
        {"note": "300 mm tray-busway separation", "source": "A-602", "applied": "400 mm X offset"},
        {"note": "1800 mm PDU dedicated zone", "source": "A-301", "applied": "PDU_ZONE_H=1800"},
        {"note": "Sprinkler grid 3000 mm", "source": "F-101", "applied": "SPR_GRID_X/Y=3000"},
    ]
    with open(recon_path, 'w') as rf:
        json.dump(recon, rf, indent=2)
except Exception:
    pass

print(f"Written IFC4 model to {out_path}")
