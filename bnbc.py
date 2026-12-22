"""BNBC 2020 Part 6 Ch. 2 formulas. Verify against your official copy before design use."""
import math

Z = {1: 0.12, 2: 0.20, 3: 0.28, 4: 0.36}                       # Table 6.2.14
I = {"I": 1.0, "II": 1.0, "III": 1.25, "IV": 1.5}               # Table 6.2.17
SITE = {"SA": (1.0, .15, .40, 2.0), "SB": (1.2, .15, .50, 2.0), "SC": (1.15, .20, .60, 2.0),
        "SD": (1.35, .20, .80, 2.0), "SE": (1.4, .15, .50, 2.0)}  # S, TB, TC, TD (Table 6.2.16)
CT_M = {"concrete_mrf": (.0466, .9), "steel_mrf": (.0724, .8),
        "steel_ebf": (.0731, .75), "other": (.0488, .75)}        # Table 6.2.20
DRIFT = {"I": .020, "II": .020, "III": .015, "IV": .010}         # Table 6.2.21, non-masonry


def period(height_m, structure="concrete_mrf"):
    ct, m = CT_M[structure]
    return ct * height_m ** m


def cs(T, site, damping=5.0):
    S, tb, tc, td = SITE[site]
    eta = max(math.sqrt(10 / (5 + damping)), 0.55)
    if not 0 <= T <= 4:
        raise ValueError("BNBC spectrum is defined for 0 <= T <= 4 s")
    if T <= tb:
        return S * (1 + T / tb * (2.5 * eta - 1))
    plateau = 2.5 * S * eta
    if T <= tc:
        return plateau
    if T <= td:
        return plateau * tc / T
    return plateau * tc * td / T ** 2


def sa(T, zone, site, occupancy, R, damping=5.0):
    z, i = Z[zone], I[occupancy]
    value = 2 / 3 * z * i / R * cs(T, site, damping)
    return max(value, 0.67 * 0.11 * z * i * SITE[site][0])       # lower bound, beta = 0.11


def k_exponent(T):
    return min(max(1 + (T - 0.5) / 2, 1.0), 2.0)


def base_shear(zone, site, occupancy, R, height_m, weight_kN, structure="concrete_mrf"):
    T = period(height_m, structure)
    c = sa(T, zone, site, occupancy, R)
    return {"T_s": round(T, 4), "Sa": round(c, 5), "k": round(k_exponent(T), 3),
            "V_kN": round(c * weight_kN, 2)}


# Strength combinations, Sec 2.7.3.1. Keys: D dead, L live, Lr roof live, W wind, E quake.
def combos(wind=("WX", "WY"), quake=("EQX", "EQY"), dead="Dead", live="Live", roof="Lr"):
    out = {"U1": {dead: 1.4}, "U2": {dead: 1.2, live: 1.6, roof: 0.5},
           "U3L": {dead: 1.2, roof: 1.6, live: 1.0}}
    for w in wind:
        for s, tag in ((1, "P"), (-1, "N")):
            out[f"U3W-{w}{tag}"] = {dead: 1.2, roof: 1.6, w: 0.8 * s}
            out[f"U4-{w}{tag}"] = {dead: 1.2, w: 1.6 * s, live: 1.0, roof: 0.5}
            out[f"U6-{w}{tag}"] = {dead: 0.9, w: 1.6 * s}
    for e in quake:
        for s, tag in ((1, "P"), (-1, "N")):
            out[f"U5-{e}{tag}"] = {dead: 1.2, e: 1.0 * s, live: 1.0}
            out[f"U7-{e}{tag}"] = {dead: 0.9, e: 1.0 * s}
    return out
