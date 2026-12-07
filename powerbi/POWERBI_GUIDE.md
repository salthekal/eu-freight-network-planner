# Power BI dashboard: build it yourself (about 2 to 3 hours)

The model writes four CSV files to `outputs/`. Load them into Power BI Desktop
and build one report with three pages. This is the part you build by hand, so
you can explain every number.

## 1. Load the data

Home > Get data > Text/CSV, and load:

| File | Table name | What it is |
|---|---|---|
| `fact_shipments.csv` | `fact_shipments` | one row per shipment (truck, groupage pallets or milk run) for each scenario |
| `dim_lane.csv` | `dim_lane` | 20 lanes: origin, destination, km, weekly volume, chosen frequency |
| `dim_site.csv` | `dim_site` | 12 sites with city, country, latitude, longitude |
| `kpi_summary.csv` | `kpi_summary` | checked totals per scenario (use it to test your measures) |

## 2. Model view (relationships)

- `dim_lane[lane_id]` 1 to many `fact_shipments[lane_id]`
  (milk-run rows have lane ids like `NLDC-MILK`; add those two rows to dim_lane in Power Query, or leave them unmatched)
- `dim_site[site_id]` 1 to many `fact_shipments[origin]` (active)
- `dim_site[site_id]` 1 to many `dim_lane[dest]` (inactive, use with USERELATIONSHIP)

## 3. Measures (DAX)

```DAX
Pallets = SUM ( fact_shipments[pallets] )
Transport Cost = SUM ( fact_shipments[transport_eur] )
Holding Cost = SUM ( fact_shipments[holding_eur] )
Total Cost = [Transport Cost] + [Holding Cost]
Cost per Pallet = DIVIDE ( [Transport Cost], [Pallets] )
Trucks = SUM ( fact_shipments[trucks] )
Truck Fill Rate =
    DIVIDE (
        CALCULATE ( SUM ( fact_shipments[pallets] ), fact_shipments[trucks] > 0 ),
        [Trucks] * 33
    )
Groupage Share =
    DIVIDE ( CALCULATE ( [Pallets], fact_shipments[mode] = "LTL" ), [Pallets] )
CO2 Tonnes = SUM ( fact_shipments[co2_kg] ) / 1000
CO2 per Pallet kg = DIVIDE ( SUM ( fact_shipments[co2_kg] ), [Pallets] )
Baseline Transport =
    CALCULATE ( [Transport Cost], fact_shipments[scenario] = "A_Baseline" )
Saving vs Baseline % =
    1 - DIVIDE ( [Transport Cost], [Baseline Transport] )
```

Check: with a scenario slicer, your card values must match `kpi_summary.csv`.

## 4. Pages

**Page 1: Network overview**
- Slicer: scenario
- Cards: Transport Cost, Cost per Pallet, Truck Fill Rate, CO2 Tonnes, Saving vs Baseline %
- Map (latitude/longitude from dim_site), bubble size = Pallets by origin
- Clustered bar: Transport Cost by scenario

**Page 2: Lane performance**
- Table: lane_id, km, weekly_pallets_mean, baseline_freq, optimised_freq, Cost per Pallet, Truck Fill Rate, Groupage Share
- Conditional formatting: fill rate under 60% in red
- Scatter: km (x) vs Cost per Pallet (y), size = Pallets, legend = mode

**Page 3: Trends and carbon**
- Line chart: Transport Cost by week, legend = scenario
- Stacked column: Pallets by mode (FTL, LTL, RAIL, MILKRUN) per scenario
- Line: CO2 per Pallet kg by week

## 5. Save and publish

- Save as `powerbi/EU_Freight_Network.pbix` and commit it to the repo.
- Take a screenshot of each page into `outputs/charts/powerbi_page1.png` and so on, and add them to the README.
