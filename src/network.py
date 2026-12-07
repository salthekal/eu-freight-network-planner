"""Simulated network: real European cities, fictional company and volumes."""
import math, numpy as np, pandas as pd
from config import *

SITES = [
 # id, name, city, country, lat, lon, type
 ("NLDC","Central Distribution Centre","Venlo","NL",51.37,6.17,"DC"),
 ("CZP1","Plant Thermal","Liberec","CZ",50.77,15.06,"Plant"),
 ("HUP1","Plant Electronics","Szekesfehervar","HU",47.19,18.41,"Plant"),
 ("PLP1","Plant Compressors","Lodz","PL",51.76,19.46,"Plant"),
 ("ITP1","Plant Powertrain","Turin","IT",45.07,7.69,"Plant"),
 ("ESP1","Plant Climate","Barcelona","ES",41.39,2.17,"Plant"),
 ("DEC1","OEM Customer","Wolfsburg","DE",52.42,10.79,"Customer"),
 ("DEC2","OEM Customer","Ingolstadt","DE",48.77,11.42,"Customer"),
 ("FRC1","OEM Customer","Valenciennes","FR",50.36,3.52,"Customer"),
 ("BEC1","OEM Customer","Ghent","BE",51.05,3.72,"Customer"),
 ("CZC1","OEM Customer","Mlada Boleslav","CZ",50.41,14.90,"Customer"),
 ("SKC1","OEM Customer","Bratislava","SK",48.15,17.11,"Customer"),
]

def sites_df():
    return pd.DataFrame(SITES, columns=["site_id","name","city","country","lat","lon","type"])

def road_km(a, b):
    R=6371.0
    p1,p2=math.radians(a.lat),math.radians(b.lat)
    dphi=p2-p1; dl=math.radians(b.lon-a.lon)
    h=math.sin(dphi/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))*ROAD_FACTOR

# Lanes: plant -> DC, plant -> customer, DC -> customer
LANES = [
 ("CZP1","NLDC",70),("HUP1","NLDC",45),("PLP1","NLDC",55),("ITP1","NLDC",30),("ESP1","NLDC",22),
 ("CZP1","CZC1",38),("CZP1","DEC1",14),("CZP1","SKC1",9),
 ("HUP1","SKC1",16),("HUP1","DEC2",11),
 ("PLP1","DEC1",19),("ITP1","DEC2",13),("ESP1","FRC1",8),
 ("NLDC","DEC1",26),("NLDC","FRC1",18),("NLDC","BEC1",12),("NLDC","DEC2",9),
 ("ESP1","CZP1",6),("ITP1","HUP1",5),("PLP1","CZP1",7),
]
JIT_CUSTOMERS = {"DEC1","DEC2","CZC1","SKC1","FRC1","BEC1"}  # need >= 3 deliveries a week

def lanes_df():
    s=sites_df().set_index("site_id")
    rows=[]
    for o,d,wk in LANES:
        km=road_km(s.loc[o],s.loc[d])
        rows.append(dict(lane_id=f"{o}-{d}",origin=o,dest=d,km=round(km,1),
            weekly_pallets_mean=wk, min_freq=3 if d in JIT_CUSTOMERS else 1,
            transit_days=max(1,math.ceil(km/TRUCK_KM_PER_DAY))))
    return pd.DataFrame(rows)

def demand(lanes, seed=SEED):
    """Daily pallets ready to ship per lane over the horizon (Poisson)."""
    rng=np.random.default_rng(seed)
    rows=[]
    for _,l in lanes.iterrows():
        lam=l.weekly_pallets_mean/WORKDAYS
        season=1+0.12*np.sin(np.linspace(0,2*np.pi,WEEKS*WORKDAYS))
        for day in range(WEEKS*WORKDAYS):
            rows.append(dict(lane_id=l.lane_id,day=day,week=day//WORKDAYS+1,
                             pallets=int(rng.poisson(lam*season[day]))))
    return pd.DataFrame(rows)
