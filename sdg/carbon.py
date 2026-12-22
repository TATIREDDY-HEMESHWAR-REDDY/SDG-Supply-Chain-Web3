"""Freight emissions estimate (SDG 13: climate action).

Emission factors are approximate well-to-wheel averages in kg CO2e per tonne-km,
in line with commonly published freight figures (e.g. the GLEC Framework and
UK DEFRA conversion factors). They are good enough to compare transport modes,
not for official carbon accounting.
"""

EMISSION_FACTORS = {
    "road": 0.105,  # diesel heavy goods vehicle
    "rail": 0.028,  # diesel/electric freight train
    "sea": 0.016,   # container ship
    "air": 0.602,   # air freight
}


def footprint_kg(distance_km: float, weight_tonnes: float, mode: str) -> float:
    """CO2e in kg for moving `weight_tonnes` over `distance_km` by `mode`."""
    if mode not in EMISSION_FACTORS:
        raise ValueError(f"mode must be one of {sorted(EMISSION_FACTORS)}")
    if distance_km <= 0 or weight_tonnes <= 0:
        raise ValueError("distance and weight must be positive")
    return round(distance_km * weight_tonnes * EMISSION_FACTORS[mode], 3)


def compare_modes(distance_km: float, weight_tonnes: float) -> dict[str, float]:
    """Footprint for every mode, lowest first, so the greener option is obvious."""
    results = {m: footprint_kg(distance_km, weight_tonnes, m) for m in EMISSION_FACTORS}
    return dict(sorted(results.items(), key=lambda kv: kv[1]))
