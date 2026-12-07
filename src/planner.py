"""Shipment planning: frequency, load building, mode choice and milk runs."""
import numpy as np, pandas as pd
from config import *
from network import sites_df, road_km

SHIP_DAYS = {5:[0,1,2,3,4], 3:[0,2,4], 2:[1,3], 1:[2]}

def truck_co2_kg(km, tonnes, rail=False):
    if rail:
        return km * tonnes * CO2_RAIL_G_TKM / 1000
    # articulated truck: about 0.75 kg/km empty, rising with load
    return km * (0.75 + 0.02 * tonnes)

def ftl_cost(km, rail=False):
    c = max(FTL_MIN_EUR, km * FTL_EUR_PER_KM)
    return c * (1 - RAIL_DISCOUNT) if rail else c

def build_loads(pallets, km, allow_rail, ltl_threshold=None):
    """Split one shipment into full trucks + remainder; pick cheapest per piece.
    ltl_threshold: baseline rule (FTL only if remainder >= threshold)."""
    out=[]
    full, rem = divmod(pallets, FTL_PALLETS)
    rail = allow_rail and km >= RAIL_MIN_KM
    for _ in range(full):
        out.append(("RAIL" if rail else "FTL", FTL_PALLETS))
    if rem:
        if ltl_threshold is not None:
            out.append(("FTL" if rem >= ltl_threshold else "LTL", rem))
        else:
            ltl = rem * ltl_eur_per_pallet(km)
            ftl = ftl_cost(km, rail)
            out.append((("RAIL" if rail else "FTL") if ftl < ltl else "LTL", rem))
    return out

def load_cost_co2(mode, pallets, km):
    t = pallets * PALLET_T
    if mode == "LTL":
        return pallets * ltl_eur_per_pallet(km), km * t * CO2_ROAD_G_TKM * CO2_LTL_FACTOR / 1000
    rail = mode == "RAIL"
    return ftl_cost(km, rail), truck_co2_kg(km, t, rail)

def simulate_lane(lane, dem, freq, allow_rail, ltl_threshold=None, scenario=""):
    """Return shipment rows for one lane at a given weekly frequency."""
    days = SHIP_DAYS[freq]
    rows=[]; queue=[]   # (ready_day, pallets)
    for _,r in dem.iterrows():
        d=int(r.day)
        if r.pallets: queue.append((d, int(r.pallets)))
        last = d == WEEKS*WORKDAYS-1
        if (d % WORKDAYS in days or last) and queue:
            P=sum(p for _,p in queue)
            wait_pd=sum(p*(d-rd) for rd,p in queue)          # pallet-days waiting
            queue=[]
            for mode,p in build_loads(P, lane.km, allow_rail, ltl_threshold):
                cost,co2 = load_cost_co2(mode,p,lane.km)
                transit = lane.transit_days + (RAIL_EXTRA_DAYS if mode=="RAIL" else 0)
                rows.append(dict(scenario=scenario,lane_id=lane.lane_id,origin=lane.origin,dest=lane.dest,
                    day=d,week=d//WORKDAYS+1,mode=mode,pallets=p,km=lane.km,
                    transport_eur=round(cost,2),co2_kg=round(co2,1),
                    trucks=0 if mode=="LTL" else 1,
                    fill_rate=None if mode=="LTL" else round(p/FTL_PALLETS,3),
                    transit_days=transit,
                    holding_eur=round((wait_pd*p/P + p*transit)*HOLD_EUR_PER_PALLET_DAY,2),
                    stops=1))
    return rows

def best_plan(lane, dem, allow_rail=True):
    """Pick frequency (and so mode mix) with the lowest transport + holding cost."""
    best=None
    for f in FREQUENCIES:
        if f < lane.min_freq: continue
        rows=simulate_lane(lane,dem,f,allow_rail)
        total=sum(r["transport_eur"]+r["holding_eur"] for r in rows)
        if best is None or total < best[0]:
            best=(total,f,rows)
    return best[1], best[2]

# ---------------- Milk runs (multi-stop) with OR-Tools ----------------
def solve_milk_run(origin, drops, sites):
    """drops: list of (dest, pallets). Returns list of routes [(stops, pallets, km)]."""
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2
    s=sites.set_index("site_id")
    nodes=[origin]+[d for d,_ in drops]
    dist=[[int(road_km(s.loc[a],s.loc[b])) if a!=b else 0 for b in nodes] for a in nodes]
    demand=[0]+[p for _,p in drops]
    nveh=len(drops)
    m=pywrapcp.RoutingIndexManager(len(nodes),nveh,0)
    R=pywrapcp.RoutingModel(m)
    def dcb(i,j): return dist[m.IndexToNode(i)][m.IndexToNode(j)]
    t=R.RegisterTransitCallback(dcb)
    # open routes: cost of returning to origin is zero (carrier's next load)
    def arc(i,j):
        a,b=m.IndexToNode(i),m.IndexToNode(j)
        return 0 if b==0 else int(dist[a][b]*FTL_EUR_PER_KM*100)+int(STOP_EUR*100)
    ac=R.RegisterTransitCallback(arc)
    R.SetArcCostEvaluatorOfAllVehicles(ac)
    for v in range(nveh): R.SetFixedCostOfVehicle(int(FTL_MIN_EUR*100*0.5),v)
    dem_cb=R.RegisterUnaryTransitCallback(lambda i: demand[m.IndexToNode(i)])
    R.AddDimensionWithVehicleCapacity(dem_cb,0,[FTL_PALLETS]*nveh,True,"Cap")
    p=pywrapcp.DefaultRoutingSearchParameters()
    p.first_solution_strategy=routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    p.local_search_metaheuristic=routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    p.time_limit.FromMilliseconds(400)
    sol=R.SolveWithParameters(p)
    routes=[]
    for v in range(nveh):
        i=R.Start(v); stops=[]; km=0; prev=0
        while not R.IsEnd(i):
            n=m.IndexToNode(i)
            if n: stops.append(nodes[n]); km+=dist[prev][n]; prev=n
            i=sol.Value(R.NextVar(i))
        if stops:
            routes.append((stops, sum(demand[nodes.index(x)] for x in stops), km))
    return routes
