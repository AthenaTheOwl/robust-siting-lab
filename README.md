# robust-siting-lab

In the toy benchmark, the Arizona candidate has the lowest construction cost.
It finishes 2.2% above the cheapest site after the model adds grid delay, water
shortfall and silicon delay. Its water input alone can change the choice.
Keep the other inputs fixed and move its water-shortfall risk from 0.30 to 0.29.
Arizona goes from second place to first.

## What it does

A siting decision pretends to be about land and dollars. It's really about three
clocks that don't agree: the interconnection queue, the water table, and the chip
order. A campus with the lowest capex can still be the wrong site if the grid won't
energize it, the river won't supply it, or the silicon won't arrive. Those risks sit
in separate filings — FERC, the Bureau of Reclamation, BIS, the SEC — and nobody adds
them into one number.

robust-siting-lab adds them into one number. It takes a set of candidate sites, each
with a capex and three risk fields, weights them, and ranks the sites by expected
cost. The benchmark designates Arizona as the announced choice and reports the
gap between its score and the lowest score. All three candidates and their
numeric inputs are illustrative. The agency links in the fixture identify
possible source families for a real study.

### What would change the Arizona decision?

The toy input is 0.41. With a water weight of 1.8, moving it to 0.30 gives
Arizona a score of 9.488 against west Texas at 9.474. At 0.29 Arizona scores
9.470. The tie occurs near 0.2922. The demo's water-shortfall control lets you
try both sides while holding the other inputs fixed.

A real Arizona project illustrates what evidence you would need. Glendale
approved Project Eagle/Baccara on October 27. The city identifies EPCOR as its
water provider. It describes closed-loop cooling for the data centers and water
consumption by the proposed gas turbines. The developer's water-use comparison
is a projection. Separate those demands and establish the site's actual service
terms before assigning it a shortage probability. [City of Glendale project FAQ](https://www.glendaleaz.gov/files/assets/city/v/1/communications/documents/newsroom/press-releases/2026/project-eagle_baccara-faqs.pdf)

Reclamation's November 16 probable-minimum study projects basin reservoir
operations under low inflows. It supplies no probability of interrupted service
for this customer. Neither document supplies the toy model's 0.41 input.
[Reclamation's November study](https://www.usbr.gov/lc/region/g4000/24mo/2026/NOV26_MIN.pdf)

## Try it

No flags, no setup, no keys. It reads the committed solution and prints the ranking:

```powershell
python -m robust_siting_lab show
```

```
robust-siting-lab - joint grid/water/silicon siting risk, instance=toy_public
Illustrative sites and risk inputs. Arizona is the benchmark's assumed choice.
3 candidate site(s), ranked by expected cost (lower is better)

rank  site            expected cost   note
------------------------------------------
   1  ercot-west              9.474   optimal
   2  pjm-west                9.596   
   3  az-campus               9.686   announced

lowest expected cost: ercot-west at 9.474.
announced choice az-campus costs 9.686, carrying regret of 0.212 (2.2% over optimal) versus picking ercot-west.

that percentage depends on the hand-set weights. scaling the grid_delay/water_shortfall/silicon_delay weights together (capex held fixed):
  x0.5   best ercot-west     announced regret 0.006 (0.1%)
  x0.75  best ercot-west     announced regret 0.109 (1.2%)
  x1.0   best ercot-west     announced regret 0.212 (2.2%)
  x1.25  best ercot-west     announced regret 0.315 (3.2%)
  x1.5   best pjm-west       announced regret 0.485 (4.8%)
az-campus is optimal when the risk weights are scaled by x0.000 to x0.485.
```

The optimal site is at the top, the announced site is wherever the weighted risk puts
it, and the gap between them is the regret. The last block shows how far that regret
leans on the hand-set weights: the three risk weights are scaled together over a
fixed grid (x0.5 to x1.5) with the capex weight held at 1.0, and the final line gives
the exact scale range at which the announced site would be the cheapest.

The report also carries `optimizer_regret_vs_best`. The v0.1 solver enumerates every
site and picks the cheapest, so that field is 0 by construction; it is a consistency
check, not evidence that the screen is optimal. A regret against a per-scenario
optimum (spec 0001, R-RST-007) needs scenarios, which v0.1 does not model.

## Live demo

A Streamlit app (`streamlit_app.py`) wraps the same result as an interactive page —
the ranked-site table, the optimal/announced/regret metrics, how the announced regret
moves when the risk weights are scaled, and the cost weights with their source
citations. It reads the committed `results/toy_public.json`; no network,
no secrets.

Run it locally:

```powershell
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

Live: deploy on [Streamlit Community Cloud](https://share.streamlit.io) - new app,
repo `AthenaTheOwl/robust-siting-lab`, branch `main`, main file `streamlit_app.py`.

<!-- live-url: (paste the Streamlit Community Cloud URL here once deployed) -->

## How it connects

robust-siting-lab is the decision layer over the same buildout the energy repos track.
The risk fields it weights come from the projects that score them upstream:

- [grid-silicon](https://github.com/AthenaTheOwl/grid-silicon) — scores how much of an
  announced megawatt is real, which is the grid-delay risk before it's a weight here.
- [site-atlas](https://github.com/AthenaTheOwl/site-atlas) — the civic-data front end
  over the same queue these candidate sites are drawn from.

## Run it in full

The no-argument gate validates the bundled v0.1 artifact:

```powershell
python -m robust_siting_lab validate
```

Regenerate the checked result:

```powershell
python -m robust_siting_lab solve --instance benchmarks/toy_public.json --out results/toy_public.json
```

For your own instance, `solve --instance campus.json --out result.json` writes
`result.json` and its matching regret record, `result.report.jsonl`. Omitting
`--out` writes `campus.result.json` and `campus.result.report.jsonl` beside the input.

## Layout

```
robust_siting_lab/         cli, model (load + solve), scoring (regret + weight sensitivity)
benchmarks/toy_public.json the three-site fixture + public-source citations
benchmarks/schema.json     the benchmark shape
results/toy_public.json    the checked solution
reports/toy_public.jsonl   one machine-readable report row
scripts/  specs/  tests/   schema + sources-public checks, design, gate
```

The next pass replaces the toy fixture with reviewed public benchmark instances.

## Method update

[October method update: A weighted screen is the baseline for a joint-risk experiment](docs/joint-risk-benchmark.md).

## License

MIT. See [LICENSE](LICENSE).
