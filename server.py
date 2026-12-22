"""MCP server: lets Claude drive a running ETABS model. Windows only for ETABS calls."""
from mcp.server.mcpserver import MCPServer

import bnbc

mcp = MCPServer("etabs-bnbc")
_model = None


def model():
    global _model
    if _model is None:
        import comtypes.client
        helper = comtypes.client.CreateObject("ETABSv1.Helper")
        import comtypes.gen.ETABSv1 as api
        helper = helper.QueryInterface(api.cHelper)
        etabs = helper.GetObject("CSI.ETABS.API.ETABSObject")
        if etabs is None:
            raise RuntimeError("Open ETABS and a model first.")
        _model = etabs.SapModel
    return _model


def ok(result, what):
    """CSI calls return a status code, last in the list when there are outputs. 0 = success."""
    code = result[-1] if isinstance(result, (list, tuple)) else result
    if code != 0:
        raise RuntimeError(f"ETABS rejected {what} (code {code})")
    return result


@mcp.tool()
def model_info() -> dict:
    """File name, story names, load patterns and combos of the open model."""
    m = model()
    return {"file": m.GetModelFilename(),
            "stories": list(ok(m.Story.GetNameList(), "stories")[1]),
            "load_patterns": list(ok(m.LoadPatterns.GetNameList(), "patterns")[1]),
            "combos": list(ok(m.RespCombo.GetNameList(), "combos")[1])}


@mcp.tool()
def etabs_api(method: str, args: list | None = None) -> str:
    """Call any ETABS OAPI method on SapModel, e.g. method='FrameObj.GetNameList'.
    Pass input arguments only; outputs come back with the status code last (0 = success).
    This can modify or delete the model: ask the user before any change, and save a copy first."""
    target = model()
    for part in method.split("."):
        if part.startswith("_"):
            raise ValueError("Private attributes are not allowed")
        target = getattr(target, part)
    return repr(target(*(args or [])))


@mcp.tool()
def bnbc_base_shear(zone: int, site: str, occupancy: str, R: float, height_m: float,
                    weight_kN: float, structure: str = "concrete_mrf") -> dict:
    """BNBC 2020 equivalent static: period, Sa (seismic coefficient), k, base shear.
    zone 1-4, site SA-SE, occupancy I-IV, structure concrete_mrf|steel_mrf|steel_ebf|other.
    Enter Sa and k in ETABS as a 'User Coefficient' seismic load pattern."""
    return bnbc.base_shear(zone, site, occupancy, R, height_m, weight_kN, structure)


@mcp.tool()
def bnbc_spectrum_file(zone: int, site: str, occupancy: str, R: float, path: str) -> str:
    """Write the BNBC 2020 design spectrum (period, Sa in g) for ETABS
    Define > Functions > Response Spectrum > From File. Use scale factor = g in model units."""
    with open(path, "x") as f:
        for n in range(81):
            T = n * 0.05
            f.write(f"{T:.2f} {bnbc.sa(T, zone, site, occupancy, R):.6f}\n")
    return f"Wrote {path}"


@mcp.tool()
def bnbc_add_combos(wind: list[str], quake: list[str], dead: str = "Dead",
                    live: str = "Live", roof: str = "Lr") -> list[str]:
    """Create BNBC 2020 strength load combinations from existing load case names.
    Pass [] for wind or quake if not used. Does not cover soil, flood or temperature loads,
    or vertical seismic effects."""
    m = model()
    wanted = bnbc.combos(wind, quake, dead, live, roof)
    cases = set(ok(m.LoadCases.GetNameList(), "cases")[1])
    missing = sorted({c for f in wanted.values() for c in f} - cases)
    if missing:
        raise ValueError(f"Missing load cases: {missing}. Available: {sorted(cases)}")
    existing = set(ok(m.RespCombo.GetNameList(), "combos")[1])
    clash = sorted(existing & {f"BNBC-{n}" for n in wanted})
    if clash:
        raise ValueError(f"Combos already exist: {clash}")
    for name, factors in wanted.items():
        ok(m.RespCombo.Add(f"BNBC-{name}", 0), name)
        for case, sf in factors.items():
            ok(m.RespCombo.SetCaseList(f"BNBC-{name}", 0, case, sf), name)
    return [f"BNBC-{n}" for n in wanted]


@mcp.tool()
def bnbc_drift_check(case: str, Cd: float, occupancy: str) -> dict:
    """Check story drift of an analysed seismic load case against BNBC 2020.
    Design drift = Cd * elastic drift / I."""
    m = model()
    ok(m.Results.Setup.DeselectAllCasesAndCombosForOutput(), "output reset")
    ok(m.Results.Setup.SetCaseSelectedForOutput(case), f"case {case}")
    r = ok(m.Results.StoryDrifts(), "story drifts")
    n, story, direction, drift = r[0], r[1], r[5], r[6]
    if n == 0:
        raise RuntimeError("No results. Run the analysis first.")
    limit = bnbc.DRIFT[occupancy]
    worst = {}
    for i in range(n):
        key = f"{story[i]} {direction[i]}"
        worst[key] = max(worst.get(key, 0), abs(drift[i]) * Cd / bnbc.I[occupancy])
    return {"limit": limit, "all_pass": all(v <= limit for v in worst.values()),
            "stories": {k: {"drift": round(v, 5), "pass": v <= limit} for k, v in worst.items()}}


if __name__ == "__main__":
    mcp.run()
