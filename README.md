# European Freight Network Planner

A transport planning case study for a European manufacturing network: how often to ship on each lane, how to build loads (full truck vs groupage), when to move long lanes to road-rail, and when to combine small drops into milk runs. Every scenario is scored on transport cost, inventory holding cost, truck fill rate, transit time and CO2e.

> **About the data:** the network uses real European cities but a fictional company, simulated volumes and planning-level rates (listed in `src/config.py`). The method is what matters; swap in real lanes, tariffs and volumes and it runs the same way.

## The problem

A supplier ships parts between 5 plants, a central distribution centre in Venlo and 6 OEM customer plants across 9 countries (20 lanes, about 520 pallets a week). Today every lane ships **every working day**, small leftovers go as groupage (part loads), and everything moves by road. Trucks leave half empty and groupage is expensive per pallet.

## The approach

| Scenario | What changes |
|---|---|
| **A. Baseline** | Daily shipments on all lanes; full truck only if 10+ pallets are waiting, otherwise groupage; road only |
| **B. Frequency + mode choice** | Per lane, choose 5, 3, 2 or 1 shipments a week to minimise transport + holding cost (customer lanes keep at least 3 a week); build full loads; pick full truck vs groupage by cost; long lanes (900 km+) can use road-rail |
| **C. B + milk runs** | Small drops from the same origin on the same day are combined into multi-stop routes, solved as a capacitated vehicle routing problem with Google OR-Tools |

## Results (12 weeks)

| KPI | A. Baseline | B. Frequency + mode | C. + Milk runs | C vs A |
|---|---:|---:|---:|---:|
| Shipments | 1,090 | 672 | 647 | -41% |
| Transport cost (EUR) | 566,243 | 350,838 | 349,204 | -38% |
| Inventory holding cost (EUR) | 12,034 | 24,139 | 24,196 | +101% |
| Total cost (EUR) | 578,277 | 374,977 | 373,401 | -35% |
| Transport cost per pallet (EUR) | 108.87 | 67.46 | 67.14 | -38% |
| Truck fill rate | 40% | 58% | 60% | +20 pts |
| Pallets sent as groupage | 66% | 30% | 29% | -36 pts |
| Pallets on road-rail | 0% | 27% | 27% |  |
| CO2e (tonnes) | 177.4 | 100.2 | 101.9 | -43% |
| Average transit (days) | 1.69 | 2.23 | 2.24 | +0.55 |

**What drives the saving**

- **Fewer, fuller shipments.** Shipping long plant-to-DC lanes once a week and most customer lanes 3 times a week (instead of daily) cuts shipments from 1,090 to 647 and lifts truck fill from 40% to 60%.
- **Less groupage.** Groupage falls from 66% to 29% of pallets, because waiting one or two days builds loads that justify a dedicated truck.
- **Road-rail on long lanes.** Hungary, Poland and Spain to Venlo (1,100 to 1,400 km) move to road-rail: 27% of pallets, for 2 extra transit days.
- **Milk runs help at the margin.** Multi-stop routes beat separate part loads on 9 of 72 origin shipping days, saving about EUR 1,631. Most of the gain comes from frequency and mode, not routing.

**The trade-off.** Inventory holding cost doubles (EUR 12,034 to 24,196) and average transit grows by 0.6 days, because pallets wait for fuller loads and rail is slower. Transport savings are about 18 times larger than the extra holding cost, and customer lanes keep at least 3 deliveries a week.

![KPI comparison](outputs/charts/kpi_comparison.png)
![Mode mix](outputs/charts/mode_mix.png)
![Weekly cost](outputs/charts/weekly_cost.png)

## Power BI

`outputs/` holds a star schema (`fact_shipments`, `dim_lane`, `dim_site`) for a three-page Power BI report: network overview, lane performance and trends/carbon. Measures and layout are in [`powerbi/POWERBI_GUIDE.md`](powerbi/POWERBI_GUIDE.md).

## Run it

```bash
pip install -r requirements.txt
cd src
python run.py      # scenarios A, B, C -> outputs/*.csv
python charts.py   # charts -> outputs/charts/
```

## Key assumptions (see `src/config.py`)

- Trailer: 33 euro pallets, 24 t; average pallet 0.4 t
- Full truck: EUR 1.60 per km (minimum EUR 450); extra stop EUR 60
- Groupage: EUR 38 + EUR 0.105 per pallet-km
- Road-rail: 20% cheaper per load on lanes over 900 km, 2 extra transit days
- Inventory holding: pallet value EUR 2,500 at 20% a year
- CO2e: truck about 0.75 kg/km empty rising with load; rail 22 g/tkm; groupage 62 g/tkm x 1.35

## How I built this with AI

- **Framing.** I used Claude to turn a European transport planning job description into a planning question: how often to ship each lane, by which mode, and when milk runs pay off.
- **Model design.** The AI and I set up the network (5 plants, a DC in Venlo, 6 customer plants, 20 lanes) and the three scenarios. I chose the business rules, for example that customer lanes keep at least 3 deliveries a week.
- **Code.** The AI wrote the load building, frequency and mode choice, and the OR-Tools routing for milk runs. I checked the outputs for sense: pallets in equal pallets out per lane, no truck over 33 pallets, and transit times that match the mode.
- **Testing the result.** When the first run showed a large saving, I checked where it came from. Most of it is frequency and mode, not routing, and the README says so. The trade-off (more stock in the pipeline, longer transit) is shown next to the saving.
- **Write-up.** The AI drafted the charts and this README; every number comes from the scripts.

## Limits

- The volumes are generated for a fictional company, and the rates are planning-level, not real tariffs. The savings show how the method works, not what a specific network would save.
- Distances are straight-line estimates scaled for road, not routed distances.
- Daily demand is random around an average per lane with a mild 12% wave over the 12 weeks; real demand has trends, seasons and peaks that would change the best frequency per lane.

## Repository

```
src/config.py     assumptions
src/network.py    sites, lanes, distances, simulated daily demand
src/planner.py    load building, mode choice, frequency choice, OR-Tools milk runs
src/run.py        scenarios and KPI outputs
src/charts.py     charts
powerbi/          dashboard guide (and .pbix once built)
outputs/          CSV outputs and charts
```

Author: Salman Aboud
