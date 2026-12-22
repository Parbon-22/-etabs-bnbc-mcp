"""Run: python test_bnbc.py  (no ETABS needed; uses a fake model)."""
from unittest.mock import MagicMock

import bnbc
import server

# Dhaka (zone 2), SC, ordinary occupancy, R=8, 31 m concrete frame
r = bnbc.base_shear(2, "SC", "II", 8, 31, 10000)
assert abs(r["T_s"] - 1.0249) < 1e-3, r
assert abs(r["Sa"] - 0.028056) < 1e-4, r
assert abs(bnbc.cs(0.2, "SC") - bnbc.cs(0.6, "SC")) < 1e-9
assert bnbc.sa(4, 2, "SC", "II", 8) == 0.67 * 0.11 * 0.20 * 1.15
assert bnbc.k_exponent(0.4) == 1 and bnbc.k_exponent(3) == 2
assert bnbc.combos()["U7-EQXN"] == {"Dead": 0.9, "EQX": -1.0}

m = server._model = MagicMock()
m.LoadCases.GetNameList.return_value = [3, ("Dead", "Live", "Lr"), 0]
m.RespCombo.GetNameList.return_value = [0, (), 0]
m.RespCombo.Add.return_value = 0
m.RespCombo.SetCaseList.return_value = [0, 0]
assert server.bnbc_add_combos([], []) == ["BNBC-U1", "BNBC-U2", "BNBC-U3L"]

m.Results.Setup.DeselectAllCasesAndCombosForOutput.return_value = 0
m.Results.Setup.SetCaseSelectedForOutput.return_value = 0
m.Results.StoryDrifts.return_value = [1, ["S1"], ["EQX"], [""], [0], ["X"], [0.005], [""], [0], [0], [0], 0]
assert server.bnbc_drift_check("EQX", 5.5, "II")["all_pass"] is False
print("all tests passed")
