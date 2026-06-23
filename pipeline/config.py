"""
Clearway — single source of truth for every weight, factor and assumption.

DESIGN PRINCIPLE (this is the moat): nothing here is arbitrary. Every number is
a documented, defensible, ADJUSTABLE assumption grounded in standard traffic
engineering (IRC:106 PCU factors; HCM-style lane-capacity-loss reasoning).
The UI exposes the load-bearing ones (VOT, DELAY_PER_UNIT) as sliders so judges
can see the ranking is a transparent model, not a fabricated number.
"""

# ---------------------------------------------------------------------------
# 1. PASSENGER CAR EQUIVALENT (PCU) — how much road a parked vehicle steals.
#    Source: IRC:106-1990 urban PCU factors (rounded, conservative).
#    A scooter parked on a lane blocks ~half a car; a bus/truck blocks ~3x.
#    KEY INSIGHT: 46% of tickets are two-wheelers (PCU 0.5). A raw count map is
#    a scooter map. PCU is what makes the impact map physically honest.
# ---------------------------------------------------------------------------
PCU = {
    "SCOOTER": 0.5, "MOTOR CYCLE": 0.5, "MOPED": 0.5,
    "PASSENGER AUTO": 0.8, "GOODS AUTO": 0.8,
    "CAR": 1.0, "JEEP": 1.0, "VAN": 1.0, "OTHERS": 1.0,
    "MAXI-CAB": 1.4,
    "TEMPO": 1.5, "LGV": 1.5, "MINI LORRY": 1.5,
    "BUS (BMTC/KSRTC)": 2.5, "PRIVATE BUS": 2.5, "TOURIST BUS": 2.5,
    "FACTORY BUS": 2.5, "SCHOOL VEHICLE": 2.5,
    "HGV": 3.0, "LORRY/GOODS VEHICLE": 3.0, "TANKER": 3.0, "TRACTOR": 3.0,
}
PCU_DEFAULT = 1.0

# ---------------------------------------------------------------------------
# 2. CONGESTION KAPPA (kappa) — carriageway-capacity loss by violation subtype.
#    0 = no through-lane impact (e.g. defective plate); 1.0 = blocks a live
#    arterial lane. HCM-style: blocking a main-road lane >> a footpath.
# ---------------------------------------------------------------------------
CONGESTION_KAPPA = {
    "PARKING IN A MAIN ROAD": 1.00,
    "DOUBLE PARKING": 0.90,
    "PARKING OPPOSITE TO ANOTHER PARKED VEHICLE": 0.85,
    "PARKING NEAR ROAD CROSSING": 0.70,
    "PARKING NEAR TRAFFIC LIGHT OR ZEBRA CROSS": 0.70,
    "PARKING NEAR BUSTOP/SCHOOL/HOSPITAL ETC": 0.60,
    "NO PARKING": 0.55,
    "WRONG PARKING": 0.45,
    "PARKING OTHER THAN BUS STOP": 0.45,
    "PARKING ON FOOTPATH": 0.30,
}
KAPPA_DEFAULT = 0.0  # non-parking subtypes contribute no congestion

# ---------------------------------------------------------------------------
# 3. SAFETY / ACCESS WEIGHT — acute harm to pedestrians, transit & emergency
#    access. Deliberately DECOUPLED from congestion: a footpath block barely
#    dents traffic flow but endangers pedestrians. This is the 2nd objective
#    and the source of the "84%-different list" reveal.
# ---------------------------------------------------------------------------
#    NOTE: deliberately restricted to vulnerable-user / emergency-access subtypes
#    only (pedestrians, transit, schools, hospitals). Arterial/double parking are
#    a CONGESTION concern (handled by kappa), not a pedestrian-safety one — keeping
#    them out is what makes the safety list a genuinely different list.
SAFETY_WEIGHT = {
    "PARKING ON FOOTPATH": 1.00,
    "PARKING NEAR BUSTOP/SCHOOL/HOSPITAL ETC": 1.00,
    "PARKING NEAR ROAD CROSSING": 0.90,
    "PARKING NEAR TRAFFIC LIGHT OR ZEBRA CROSS": 0.90,
}
SAFETY_DEFAULT = 0.0

# ---------------------------------------------------------------------------
# 4. ROAD-NETWORK CRITICALITY — base weight by OSM road class. A blockage on a
#    primary arterial cascades far more than on a residential lane. Combined
#    multiplicatively with edge-betweenness in network.py.
# ---------------------------------------------------------------------------
ROAD_CLASS_WEIGHT = {
    "motorway": 1.00, "motorway_link": 0.90,
    "trunk": 0.95, "trunk_link": 0.85,
    "primary": 0.85, "primary_link": 0.75,
    "secondary": 0.65, "secondary_link": 0.55,
    "tertiary": 0.45, "tertiary_link": 0.40,
    "unclassified": 0.30, "residential": 0.25,
    "living_street": 0.15, "service": 0.10,
}
ROAD_CLASS_DEFAULT = 0.30

# ---------------------------------------------------------------------------
# 5. HEADLINE ASSUMPTIONS (exposed as sliders in the UI; never hidden).
#    We REFUSE to fabricate absolute congestion minutes — these convert the
#    relative impact units into an *illustrative* rupee figure, clearly labelled
#    "ticketed-only, assumption-driven".
# ---------------------------------------------------------------------------
# vehicle-minutes of cumulative downstream delay caused by ONE block-unit event
# during its dwell (queuing many following vehicles). Genuinely uncertain -> this
# is the headline slider. 90 ~= one lane-block on a busy road causing ~1.5 veh-hours
# of aggregate delay. Conservative: applied only to TICKETED events, not true volume.
DELAY_MIN_PER_IMPACT_UNIT = 90.0
VALUE_OF_TIME_INR_PER_HR = 200.0  # avg value of travel time, INR/vehicle-hour

# ---------------------------------------------------------------------------
# 6. SPATIAL / STATISTICAL PARAMETERS
# ---------------------------------------------------------------------------
H3_RES = 10                       # ~65-100m hexagons = a "parking spot" scale
BLR_BBOX = (12.70, 13.30, 77.30, 77.90)  # (lat_min, lat_max, lon_min, lon_max)
EB_SIG_THRESHOLD = 0.95           # P(cell rate > city baseline) for significance
GISTAR_FDR_Q = 0.05               # Getis-Ord Gi* false-discovery rate

# Officer time model for the patrol optimizer
OFFICER_MINUTES_PER_SPOT = 30     # avg minutes to clear & deter one hotspot/visit

SAFETY_SUBTYPES = set(SAFETY_WEIGHT.keys())


def pcu(vehicle_type: str) -> float:
    if not isinstance(vehicle_type, str):
        return PCU_DEFAULT
    return PCU.get(vehicle_type.strip().upper(), PCU_DEFAULT)


def kappa(subtypes: list[str]) -> float:
    """Worst-case carriageway impact across a ticket's subtypes."""
    if not subtypes:
        return KAPPA_DEFAULT
    return max((CONGESTION_KAPPA.get(s, KAPPA_DEFAULT) for s in subtypes), default=KAPPA_DEFAULT)


def safety(subtypes: list[str]) -> float:
    if not subtypes:
        return SAFETY_DEFAULT
    return max((SAFETY_WEIGHT.get(s, SAFETY_DEFAULT) for s in subtypes), default=SAFETY_DEFAULT)
