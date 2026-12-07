"""Run all scenarios and write outputs for analysis and Power BI."""
import json, pandas as pd, numpy as np
from config import *
from network import sites_df, lanes_df, demand
from planner import simulate_lane, best_plan, solve_milk_run, ftl_cost, truck_co2_kg

import os
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","outputs"); sites=sites_df(); lanes=lanes_df(); dem=demand(lanes)
dem_by={k:g for k,g in dem.groupby("lane_id")}
rows_A, rows_B, plan = [], [], []

for _,l in lanes.iterrows():
    rA=simulate_lane(l,dem_by[l.lane_id],5,allow_rail=False,ltl_threshold=10,scenario="A_Baseline")
    rows_A+=rA
    f,rB=best_plan(l,dem_by[l.lane_id],allow_rail=True)
    for r in rB: r["scenario"]="B_Frequency_Mode"
    rows_B+=rB
    plan.append(dict(lane_id=l.lane_id,baseline_freq=5,optimised_freq=f,
                     rail_used=any(r["mode"]=="RAIL" for r in rB)))

# ---- Scenario C: B + milk runs for small drops from the same origin ----
GROUPS={"NLDC":["NLDC-DEC1","NLDC-FRC1","NLDC-BEC1","NLDC-DEC2"],
        "CZP1":["CZP1-CZC1","CZP1-DEC1","CZP1-SKC1"]}
grouped={x for g in GROUPS.values() for x in g}
rows_C=[dict(r,scenario="C_Plus_MilkRuns") for r in rows_B if r["lane_id"] not in grouped]
milk_log=[]
for origin,lane_ids in GROUPS.items():
    best=None
    for f in [3,5]:
        cand=[]
        for lid in lane_ids:
            l=lanes.set_index("lane_id").loc[lid]; l=l.copy(); l["lane_id"]=lid
            cand+=simulate_lane(l,dem_by[lid],f,allow_rail=True,scenario="C_Plus_MilkRuns")
        keep=[r for r in cand if r["pallets"]>=FTL_PALLETS or r["mode"]=="RAIL"]; small=[r for r in cand if r["pallets"]<FTL_PALLETS and r["mode"]!="RAIL"]
        new=[]; log=[]
        for day,grp in pd.DataFrame(small).groupby("day") if small else []:
            drops=list(zip(grp.dest,grp.pallets))
            ltl_cost=grp.transport_eur.sum()  # current cost of these part loads
            if len(drops)<2: new+=grp.to_dict("records"); continue
            routes=solve_milk_run(origin,drops,sites)
            mr_cost=sum(max(FTL_MIN_EUR,km*FTL_EUR_PER_KM)+STOP_EUR*(len(st)-1) for st,p,km in routes)
            if mr_cost<ltl_cost:
                for st,p,km in routes:
                    hold=grp[grp.dest.isin(st)].holding_eur.sum()
                    new.append(dict(scenario="C_Plus_MilkRuns",lane_id=f"{origin}-MILK",origin=origin,
                        dest="+".join(st),day=int(day),week=int(day)//WORKDAYS+1,mode="MILKRUN",pallets=int(p),
                        km=round(km,1),transport_eur=round(max(FTL_MIN_EUR,km*FTL_EUR_PER_KM)+STOP_EUR*(len(st)-1),2),
                        co2_kg=round(truck_co2_kg(km,p*PALLET_T*0.6),1),trucks=1,
                        fill_rate=round(p/FTL_PALLETS,3),transit_days=max(1,int(np.ceil(km/TRUCK_KM_PER_DAY))),
                        holding_eur=round(hold,2),stops=len(st)))
                log.append(dict(origin=origin,day=int(day),drops=len(drops),ltl_eur=round(ltl_cost),milkrun_eur=round(mr_cost),routes=len(routes)))
            else:
                new+=grp.to_dict("records")
        tot=sum(r["transport_eur"]+r["holding_eur"] for r in keep+new)
        if best is None or tot<best[0]: best=(tot,f,keep+new,log)
    rows_C+=best[2]; milk_log+=best[3]
    for p in plan:
        if p["lane_id"] in lane_ids: p["milkrun_group_freq"]=best[1]

fact=pd.DataFrame(rows_A+rows_B+rows_C)
fact["shipment_id"]=range(1,len(fact)+1)
fact["total_eur"]=fact.transport_eur+fact.holding_eur
fact.to_csv(f"{OUT}/fact_shipments.csv",index=False)
lanes.merge(pd.DataFrame(plan),on="lane_id").to_csv(f"{OUT}/dim_lane.csv",index=False)
sites.to_csv(f"{OUT}/dim_site.csv",index=False)
pd.DataFrame(milk_log).to_csv(f"{OUT}/milk_run_log.csv",index=False)

def kpis(g):
    tr=g[g.trucks>0]
    pal=g.pallets.sum()
    return pd.Series(dict(
        shipments=len(g), trucks=int(g.trucks.sum()), pallets=int(pal),
        transport_eur=round(g.transport_eur.sum()), holding_eur=round(g.holding_eur.sum()),
        total_eur=round(g.total_eur.sum()), eur_per_pallet=round(g.transport_eur.sum()/pal,2),
        truck_fill_rate=round(tr.pallets.sum()/(len(tr)*FTL_PALLETS),3) if len(tr) else None,
        ltl_share_pallets=round(g[g["mode"]=="LTL"].pallets.sum()/pal,3),
        rail_share_pallets=round(g[g["mode"]=="RAIL"].pallets.sum()/pal,3),
        co2_t=round(g.co2_kg.sum()/1000,1), co2_kg_per_pallet=round(g.co2_kg.sum()/pal,2),
        avg_transit_days=round((g.transit_days*g.pallets).sum()/pal,2)))
summary=fact.groupby("scenario").apply(kpis)
summary.to_csv(f"{OUT}/kpi_summary.csv")
print(summary.T.to_string())
