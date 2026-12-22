# ETABS BNBC 2020 MCP Server

Connect Claude to a running ETABS model, with BNBC 2020 (Bangladesh National Building Code) helpers.

> **Status: beta.** Calculations and logic are tested with a simulated model. The ETABS calls have not yet been verified on a live ETABS installation.

## Tools
| Tool | What it does |
|---|---|
| `model_info` | Stories, load patterns, combos |
| `etabs_api` | Calls any ETABS OAPI method |
| `bnbc_base_shear` | Period, seismic coefficient, k, base shear |
| `bnbc_spectrum_file` | Response spectrum file for ETABS import |
| `bnbc_add_combos` | Strength load combinations |
| `bnbc_drift_check` | Story drift pass/fail |

## Setup (Windows, ETABS 18+, Python 3.10+)
```
git clone https://github.com/Parbon-22/-etabs-bnbc-mcp
cd ./-etabs-bnbc-mcp
pip install -r requirements.txt
```
In Claude Desktop: Settings > Developer > Edit Config:
```json
{"mcpServers": {"etabs-bnbc": {"command": "python", "args": ["C:\\path\\to\\-etabs-bnbc-mcp\\server.py"]}}}
```
Restart Claude Desktop and open your model in ETABS.

Example prompts:
- "Show me the stories and load patterns in my model."
- "Base shear: zone 2, SC, occupancy II, R=8, height 31 m, weight 25000 kN."
- "Add BNBC combos with wind WX, WY and quake EQX, EQY."

## Safety
- Work on a **copy** of your model. `etabs_api` can change or delete anything.
- Review each tool call before approving it.
- This is not a substitute for an engineer's check. Verify every value against the official BNBC 2020.

## Limits
Site classes S1/S2 need a site-specific study. Load combinations exclude soil, flood, temperature and vertical seismic effects.

Not affiliated with CSI or Anthropic. MIT License.
