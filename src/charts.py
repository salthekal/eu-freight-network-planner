"""Charts for the README (Power BI dashboard is built separately)."""
import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import os
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","outputs"); C=os.path.join(OUT,"charts")
k=pd.read_csv(f"{OUT}/kpi_summary.csv",index_col=0)
f=pd.read_csv(f"{OUT}/fact_shipments.csv")
lanes=pd.read_csv(f"{OUT}/dim_lane.csv")
names={"A_Baseline":"A. Baseline\n(daily, road)","B_Frequency_Mode":"B. Frequency +\nmode choice","C_Plus_MilkRuns":"C. B + milk runs"}
col=["#9aa5b1","#3d7ea6","#1b4965"]
plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False})

fig,ax=plt.subplots(1,3,figsize=(12,3.6))
for a,(m,t,fmt) in zip(ax,[("transport_eur","Transport cost (EUR, 12 weeks)","{:,.0f}"),
                           ("truck_fill_rate","Truck fill rate","{:.0%}"),
                           ("co2_t","CO2e (tonnes, 12 weeks)","{:.1f}")]):
    v=k[m]; b=a.bar([names[i] for i in k.index],v,color=col)
    a.set_title(t); a.set_yticks([])
    for r,x in zip(b,v): a.text(r.get_x()+r.get_width()/2,r.get_height(),fmt.format(x),ha="center",va="bottom")
plt.tight_layout(); plt.savefig(f"{C}/kpi_comparison.png",dpi=150)

fig,ax=plt.subplots(figsize=(8,3.6))
mix=f.pivot_table(index="scenario",columns="mode",values="pallets",aggfunc="sum").fillna(0)
mix=mix.div(mix.sum(1),axis=0)[[c for c in ["FTL","LTL","RAIL","MILKRUN"] if c in mix]]
mix.index=[names[i].replace("\n"," ") for i in mix.index]
mix.plot.barh(stacked=True,ax=ax,color=["#1b4965","#ca6702","#6a994e","#bc4749"][:mix.shape[1]])
ax.set_xlabel("Share of pallets"); ax.set_title("Mode mix by scenario"); ax.legend(ncol=4,loc="lower center",bbox_to_anchor=(0.5,-0.42))
plt.tight_layout(); plt.savefig(f"{C}/mode_mix.png",dpi=150)

w=f.groupby(["scenario","week"]).transport_eur.sum().unstack(0)
fig,ax=plt.subplots(figsize=(8,3.4))
for c,cl in zip(w.columns,col): ax.plot(w.index,w[c],marker="o",color=cl,label=names[c].replace("\n"," "))
ax.set_xlabel("Week"); ax.set_ylabel("EUR"); ax.set_title("Weekly transport cost"); ax.legend()
plt.tight_layout(); plt.savefig(f"{C}/weekly_cost.png",dpi=150)
print("charts ok")
