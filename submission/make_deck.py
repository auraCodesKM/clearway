"""Generate Clearway charts + a real .pptx pitch deck from canonical stats. Run from anywhere."""
import os, sys, json
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.getcwd())
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

S = json.loads(open("submission/stats.json").read())
A = "submission/assets"; os.makedirs(A, exist_ok=True)

# palette
INK="#1A1A2E"; SOFT="#4F566B"; FAINT="#8A94A6"; ACCENT="#635BFF"; CANVAS="#F6F8FB"; LINE="#E6E8EF"; P1="#E0455A"; SLATE="#CBD3E0"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":12,"axes.edgecolor":LINE,"axes.linewidth":1,
                     "text.color":INK,"axes.labelcolor":SOFT,"xtick.color":FAINT,"ytick.color":FAINT,"figure.dpi":200})

# ---------- charts ----------
def chart_scatter():
    st = pd.read_parquet("artifacts/streets.parquet")
    m = st[st["tickets"]>=15].copy()
    m["tp"]=m["tickets"].rank(pct=True)*100; m["ip"]=m["impact"].rank(pct=True)*100
    blind=m[m.ip-m.tp>25]; norm=m[m.ip-m.tp<=25]
    if len(norm)>560: norm=norm.sample(560,random_state=42)
    if len(blind)>320: blind=blind.sample(320,random_state=42)
    fig,ax=plt.subplots(figsize=(7.6,4.5))
    ax.plot([0,100],[0,100],"--",color="#B9C0CF",lw=1.5,zorder=1)
    ax.scatter(norm.tp,norm.ip,s=15,color=SLATE,alpha=.6,zorder=2,label="consistent")
    ax.scatter(blind.tp,blind.ip,s=20,color=ACCENT,alpha=.9,zorder=3,label="under-ticketed (blind spot)")
    ax.set_xlim(0,100);ax.set_ylim(0,100)
    ax.set_xlabel("Ticketing percentile  →",fontsize=11);ax.set_ylabel("Congestion-impact percentile  →",fontsize=11)
    ax.spines[["top","right"]].set_visible(False)
    ax.legend(loc="lower right",frameon=False,fontsize=10)
    ax.text(2,104,"Above the line = high congestion, under-ticketed",fontsize=9.5,color=ACCENT,weight="bold")
    fig.tight_layout();fig.savefig(f"{A}/scatter.png",transparent=True);plt.close(fig)

def chart_vehicles():
    v=S["vehicles"]; names=list(v.keys())[::-1]; vals=[v[k] for k in names]
    pcu={"SCOOTER":.5,"MOTOR CYCLE":.5,"MOPED":.5,"PASSENGER AUTO":.8,"CAR":1,"MAXI-CAB":1.4,"LGV":1.5}
    cols=[ACCENT if pcu.get(k,1)>=1.4 else (SLATE if pcu.get(k,1)<=0.5 else "#9AA0B4") for k in names]
    fig,ax=plt.subplots(figsize=(7.2,3.8))
    ax.barh(names,vals,color=cols,height=.62)
    for i,val in enumerate(vals): ax.text(val+0.6,i,f"{val}%",va="center",fontsize=10,color=FAINT)
    ax.set_xlim(0,max(vals)*1.18);ax.spines[["top","right","left"]].set_visible(False);ax.tick_params(left=False)
    ax.set_title("Tickets by vehicle — colour = road space blocked (PCU)",fontsize=11,color=INK,loc="left",pad=10)
    fig.tight_layout();fig.savefig(f"{A}/vehicles.png",transparent=True);plt.close(fig)

def chart_deploy():
    fig,ax=plt.subplots(figsize=(5.4,4.2))
    bars=ax.bar(["By tickets\n(today)","By impact\n(Clearway)"],[S["deploy_count_pct"],S["deploy_impact_pct"]],
                color=["#C7CEDC",ACCENT],width=.56)
    for b,val in zip(bars,[S["deploy_count_pct"],S["deploy_impact_pct"]]):
        ax.text(b.get_x()+b.get_width()/2,val+0.6,f"{val}%",ha="center",fontsize=15,weight="bold",color=INK)
    ax.set_ylim(0,S["deploy_impact_pct"]*1.25);ax.spines[["top","right","left"]].set_visible(False);ax.tick_params(left=False);ax.set_yticks([])
    ax.set_title(f"Congestion cleared with {S['deploy_oh']} officer-hours",fontsize=11,color=INK,pad=10)
    ax.annotate(f"+{S['deploy_delta_pct']}%",xy=(1,S["deploy_impact_pct"]),xytext=(0.5,S["deploy_impact_pct"]*1.12),
                fontsize=13,weight="bold",color=ACCENT,ha="center")
    fig.tight_layout();fig.savefig(f"{A}/deploy.png",transparent=True);plt.close(fig)

def chart_concentration():
    cells=pd.read_parquet("artifacts/cells.parquet").sort_values("n",ascending=False)
    cum=np.cumsum(cells["n"].to_numpy());cum=100*cum/cum[-1]
    fig,ax=plt.subplots(figsize=(7.2,3.8))
    ax.plot(np.arange(1,len(cum)+1),cum,color=ACCENT,lw=2.5)
    ax.fill_between(np.arange(1,len(cum)+1),cum,color=ACCENT,alpha=.08)
    ax.axvline(200,color=P1,ls="--",lw=1.2);ax.scatter([200],[S["top200_pct"]],color=P1,zorder=5)
    ax.annotate(f"200 cells = {S['top200_pct']}%\nof all violations",xy=(200,S["top200_pct"]),xytext=(900,42),fontsize=10,color=P1,weight="bold")
    ax.set_xlim(0,3000);ax.set_ylim(0,100);ax.set_xlabel("Hotspot cells (ranked)",fontsize=11);ax.set_ylabel("% of all violations",fontsize=11)
    ax.spines[["top","right"]].set_visible(False)
    ax.set_title("Illegal parking is extremely concentrated — and persistent",fontsize=11,color=INK,loc="left",pad=10)
    fig.tight_layout();fig.savefig(f"{A}/concentration.png",transparent=True);plt.close(fig)

for f in (chart_scatter,chart_vehicles,chart_deploy,chart_concentration):
    f(); print("chart:",f.__name__)

# ---------- deck ----------
prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
BL=prs.slide_layouts[6];SW,SH=prs.slide_width,prs.slide_height
def rgb(h):return RGBColor.from_string(h.lstrip("#"))
def slide(bg=CANVAS):
    s=prs.slides.add_slide(BL)
    r=s.shapes.add_shape(1,0,0,SW,SH);r.fill.solid();r.fill.fore_color.rgb=rgb(bg);r.line.fill.background()
    r.shadow.inherit=False;s.shapes._spTree.remove(r._element);s.shapes._spTree.insert(2,r._element)
    return s
def tb(s,text,l,t,w,h,size,color=INK,bold=False,align=PP_ALIGN.LEFT,font="Arial",sp=1.0,anchor=MSO_ANCHOR.TOP):
    b=s.shapes.add_textbox(Inches(l),Inches(t),Inches(w),Inches(h));tf=b.text_frame;tf.word_wrap=True
    tf.vertical_anchor=anchor
    for i,line in enumerate(text.split("\n")):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.alignment=align;p.line_spacing=sp
        r=p.add_run();r.text=line;r.font.size=Pt(size);r.font.bold=bold;r.font.name=font;r.font.color.rgb=rgb(color)
    return b
def rect(s,l,t,w,h,color,line=None):
    sh=s.shapes.add_shape(1,Inches(l),Inches(t),Inches(w),Inches(h));sh.fill.solid();sh.fill.fore_color.rgb=rgb(color)
    if line:sh.line.color.rgb=rgb(line);sh.line.width=Pt(1)
    else:sh.line.fill.background()
    sh.shadow.inherit=False;return sh
def eyebrow(s,text,t=0.7):
    tb(s,text.upper(),0.9,t,11,0.3,12.5,ACCENT,bold=True)
def pic(s,path,l,t,w=None,h=None):
    if os.path.exists(path):
        kw={};
        if w:kw["width"]=Inches(w)
        if h:kw["height"]=Inches(h)
        s.shapes.add_picture(path,Inches(l),Inches(t),**kw)

# 1 title
s=slide(INK)
rect(s,0,0,SW,SH,INK)
tb(s,"Clearway",0.9,2.0,11,1.0,30,"FFFFFF",bold=True)
tb(s,"Targeted Enforcement System for Bengaluru Traffic Police",0.9,3.05,11.5,1.2,40,"FFFFFF",bold=True,sp=1.05)
tb(s,"AI-driven parking intelligence that turns 298,450 violations into a proactive, impact-prioritised enforcement plan — and proves the city is ticketing the wrong streets.",0.9,4.5,10.8,1.2,17,"C9CEDA",sp=1.15)
tb(s,"Gridlock Hackathon 2.0  ·  PS-1 Parking-Induced Congestion  ·  Flipkart × Bengaluru Traffic Police × MapMyIndia",0.9,6.4,11.5,0.5,12.5,"8A94A6")
rect(s,0.9,5.85,2.2,0.06,ACCENT)

# 2 problem
s=slide()
eyebrow(s,"The operational challenge")
tb(s,"Enforcement is flying blind.",0.9,1.15,11,0.9,32,INK,bold=True)
items=[("Patrol-based & reactive","Officers roam or chase complaints. No system tells them where to be before congestion builds."),
       ("No map of violations vs. congestion impact","A ticket-count heatmap shows where officers write tickets — not where parking actually chokes traffic."),
       ("Impossible to prioritise zones","54 stations, 169 junctions, limited officers. Which corner, this shift, matters most? Nobody can say.")]
y=2.4
for h,d in items:
    rect(s,0.9,y+0.05,0.12,0.95,P1)
    tb(s,h,1.25,y,10.5,0.5,18,INK,bold=True)
    tb(s,d,1.25,y+0.5,10.6,0.7,14,SOFT,sp=1.1);y+=1.35
tb(s,"PS-1: How can AI-driven parking intelligence detect illegal-parking hotspots and quantify their impact on traffic flow to enable targeted enforcement?",0.9,6.55,11.6,0.7,13.5,FAINT)

# 3 insight
s=slide(INK);rect(s,0,0,SW,SH,INK)
eyebrow(s,"The insight",0.9)
tb(s,"A ticket-count map is a map of\nwhere scooters get caught —\nnot where traffic dies.",0.9,2.2,12,2.6,38,"FFFFFF",bold=True,sp=1.1)
tb(s,"So we stopped counting tickets and started pricing congestion.",0.9,5.4,11,0.7,18,ACCENT,bold=True)

# 4 the data
s=slide()
eyebrow(s,"The data — what we actually measured")
tb(s,"298,450 real BTP violations, interrogated column by column.",0.9,1.15,11.8,0.9,26,INK,bold=True)
stats=[(f"{S['tickets']:,}","geo-tagged violations"),("Nov 2023 – Apr 2024","5 months · 100% Bengaluru"),
       (f"{S['officers']:,}","officers · "+f"{S['police_stations']} stations"),(f"{S['distinct_vehicles']:,}","distinct vehicles"),
       ("24","columns parsed & enriched"),(f"{S['safety_pct']}%","footpath/bus/school/crossing")]
x,y=0.9,2.5
for i,(v,l) in enumerate(stats):
    cx=0.9+(i%3)*4.1; cy=2.5+(i//3)*1.5
    rect(s,cx,cy,3.85,1.3,"FFFFFF",line=LINE)
    tb(s,v,cx+0.25,cy+0.18,3.4,0.6,26,ACCENT,bold=True)
    tb(s,l,cx+0.27,cy+0.82,3.4,0.4,12.5,SOFT)
tb(s,"Enriched each ticket with vehicle PCU (IRC:106), violation capacity-loss κ (HCM), validation status & H3 cell — the foundation every finding is built on.",0.9,5.85,11.8,0.8,13.5,FAINT,sp=1.1)

# 5 finding 1 scatter
s=slide()
eyebrow(s,"Finding 01 — counts ≠ congestion")
tb(s,f"{S['div_count_impact_pct']}% of the 50 worst-congestion streets aren't even in the 50 most-ticketed.",0.9,1.15,7.3,1.6,23,INK,bold=True,sp=1.05)
tb(s,"If tickets measured congestion, every street would sit on the diagonal. They don't. We rank by congestion caused — violation severity × vehicle size × road criticality — not tickets written.",0.9,3.0,5.4,2.4,14.5,SOFT,sp=1.2)
pic(s,f"{A}/scatter.png",6.5,1.4,w=6.3)

# 6 finding 2 blind spots
s=slide()
eyebrow(s,"Finding 02 — the streets you're missing")
tb(s,"High-impact corridors that are invisible to ticket-led patrols.",0.9,1.15,11.8,0.8,24,INK,bold=True)
# table
cols=[("Street",5.6),("Congestion rank",2.6),("Ticket rank",2.4),("Cost/day",1.6)]
x=0.9;y=2.4
cx=x
for c,w in cols:
    tb(s,c,cx+0.1,y,w,0.4,12,FAINT,bold=True);cx+=w
y+=0.55
for i,b in enumerate(S["blind_spots"][:6]):
    if i==0:rect(s,x,y-0.05,12.2,0.62,"F4F3FF")
    cx=x
    tb(s,b["label"],cx+0.1,y,5.6,0.5,14,INK,bold=(i==0));cx+=5.6
    tb(s,f"#{b['impact']}",cx+0.1,y,2.6,0.5,14,ACCENT,bold=True);cx+=2.6
    tb(s,f"#{b['ticket']:,}",cx+0.1,y,2.4,0.5,14,SOFT);cx+=2.4
    tb(s,f"{b['vehhr']} vh",cx+0.1,y,1.6,0.5,14,INK);y+=0.62
bs=S["blind_spots"][0]
tb(s,f"{bs['label']} is the #{bs['impact']} worst choke point in Bengaluru — and only the #{bs['ticket']:,} most ticketed.",0.9,6.5,11.8,0.7,14,ACCENT,bold=True)

# 7 finding 3 PCU
s=slide()
eyebrow(s,"Finding 03 — why ticket counts mislead")
tb(s,f"{S['two_wheeler_pct']}% of tickets are two-wheelers that barely block a lane.",0.9,1.15,6.0,1.8,22,INK,bold=True,sp=1.05)
tb(s,f"Scooters & bikes take 0.5 PCU of road. Just {S['heavy_pct']}% of tickets are buses/trucks (3 PCU) — but those, plus cars, are what actually choke carriageways. We weight every zone by the road space its vehicles truly steal (IRC:106 PCU × HCM capacity-loss).",0.9,3.0,5.6,2.6,14.5,SOFT,sp=1.2)
pic(s,f"{A}/vehicles.png",6.6,1.7,w=6.2)

# 8 finding 4 concentration/persistence/bias
s=slide()
eyebrow(s,"Finding 04 — predictable & under-sampled")
tb(s,"Hotspots don't move. Enforcement is a biased sample.",0.9,1.15,11.8,0.9,24,INK,bold=True)
pic(s,f"{A}/concentration.png",0.9,2.2,w=6.2)
facts=[(f"{S['top200_avg_months']}/6 months","top-200 hotspots are active — so teams can pre-position, not react"),
       (f"{S['pct_officers_for_80']}% of officers","write 80% of all tickets — counts measure where officers go, not where violations are"),
       (f"{S['rejected_pct']}% rejected","of validated tickets — we down-weight low-confidence zones"),
       (f"{S['repeat_ticket_share']}%","of tickets are repeat offenders (max {} for one vehicle)".format(S["max_tickets_one_vehicle"]))]
y=2.3
for v,d in facts:
    tb(s,v,7.4,y,5.3,0.45,17,ACCENT,bold=True)
    tb(s,d,7.4,y+0.42,5.5,0.7,12.5,SOFT,sp=1.05);y+=1.15

# 9 the engine
s=slide(INK);rect(s,0,0,SW,SH,INK)
eyebrow(s,"The engine — defensible, no black box",0.9)
tb(s,"Detect → Quantify → Enforce",0.9,1.15,11.8,0.9,30,"FFFFFF",bold=True)
pipe=[("DETECT","H3 r10 cells · Getis-Ord Gi* (FDR) OR Empirical-Bayes exceedance → 911 significant hotspots"),
      ("QUANTIFY","impact = EB occurrence × severity (HCM κ × vehicle PCU) × road criticality (OSM/MapMyIndia betweenness)"),
      ("ENFORCE","Budgeted max-coverage optimisation (greedy submodular, 1−1/e) → station-assigned dispatch")]
y=2.4
for h,d in pipe:
    rect(s,0.9,y,2.0,0.95,ACCENT);tb(s,h,0.9,y+0.28,2.0,0.5,15,"FFFFFF",bold=True,align=PP_ALIGN.CENTER)
    tb(s,d,3.2,y+0.05,9.4,0.9,15,"C9CEDA",sp=1.1);y+=1.3
tb(s,f"Built on {S['osm_nodes']:,}-node / {S['osm_edges']:,}-edge Bengaluru road graph · pandas · H3 · PySAL/esda · OSMnx · igraph · OR-Tools · FastAPI · local Qwen3-4B (briefings only, temp 0). No deep learning — hotspots are 99% persistent, so prediction is trivial.",0.9,6.5,11.8,0.8,12.5,"8A94A6",sp=1.1)

# 10 product
s=slide()
eyebrow(s,"The product — deployable tomorrow")
tb(s,"One screen a BTP control room opens each shift.",0.9,1.1,11.8,0.7,24,INK,bold=True)
pic(s,"frontend/shots/r1-verdict.png",0.9,2.0,w=7.6)
prod=[("Today's enforcement plan","ranked zones → the station team that covers them, with an action per zone"),
      ("Why these zones","the count-vs-impact proof, in plain sight"),
      ("Zones a patrol can't fix","structural referrals for infra / parking policy"),
      ("Every number traceable","drill any zone to its source tickets")]
y=2.2
for h,d in prod:
    tb(s,"• "+h,8.7,y,4.3,0.4,14,INK,bold=True);tb(s,d,8.9,y+0.38,4.1,0.7,12,SOFT,sp=1.05);y+=1.05

# 11 impact
s=slide()
eyebrow(s,"The impact — same officers, more road back")
tb(s,f"Deploy by impact and clear +{S['deploy_delta_pct']}% more congestion.",0.9,1.15,7.2,1.6,24,INK,bold=True,sp=1.05)
pic(s,f"{A}/deploy.png",8.2,1.5,w=4.6)
kpis=[(f"{S['deploy_impact_pct']}%","of city congestion cleared with just 40 officer-hours"),
      (f"{S['deploy_vehhr']:,.0f}","vehicle-hours/day handed back to Bengaluru"),
      (f"~{S['veh_hr_day']:,.0f}","veh-hr/day lost to ticketed illegal parking (≈ ₹{} Cr/yr, illustrative)".format(S["inr_cr_year"]))]
y=3.2
for v,d in kpis:
    tb(s,v,0.9,y,3.0,0.5,24,ACCENT,bold=True);tb(s,d,3.5,y+0.05,4.6,0.8,13.5,SOFT,sp=1.1);y+=1.15

# 12 what we can build
s=slide(INK);rect(s,0,0,SW,SH,INK)
eyebrow(s,"This is a platform, not a one-off",0.9)
tb(s,"What we can build on this engine next.",0.9,1.15,11.8,0.9,28,"FFFFFF",bold=True)
build=[("Live congestion calibration","Plug MapMyIndia speed/flow → turn relative impact into measured vehicle-minutes."),
       ("Predictive pre-positioning","Hotspots are persistent + seasonal → forecast shift-by-shift demand near metros & events."),
       ("ANPR / CCTV fusion","Auto-detect violations from city cameras → real-time hotspot updates, no manual tickets."),
       ("Dynamic paid-parking & policy","Price kerb space and site off-street supply where spillover is chronic."),
       ("Deterrence measurement","Did enforcement work? Track repeat-offender recidivism after deployment."),
       ("Citizen & 112 integration","Fuse complaints/incidents to re-rank zones live; close the feedback loop.")]
y=2.5
for i,(h,d) in enumerate(build):
    cx=0.9+(i%2)*6.1; cy=2.5+(i//2)*1.45
    rect(s,cx,cy+0.02,0.1,1.05,ACCENT)
    tb(s,h,cx+0.25,cy,5.6,0.4,15.5,"FFFFFF",bold=True);tb(s,d,cx+0.25,cy+0.42,5.7,0.8,12.5,"C9CEDA",sp=1.08)

# 13 why it wins
s=slide()
eyebrow(s,"Why it wins")
tb(s,"Real data. Rigorous method. Deployable. Honest.",0.9,1.15,11.8,0.9,26,INK,bold=True)
why=[("Operational, not analytical","A shift dispatch BTP runs — not a dashboard to explore."),
     ("Defensible every step","Published statistics (Gi*, Empirical-Bayes), traffic-engineering constants (PCU/HCM), optimisation with guarantees."),
     ("Honest by design","We refuse to fake congestion minutes; the ranking never depends on the rupee figure; every number traces to source tickets."),
     ("Partner-native","MapMyIndia road network is the load-bearing impact layer; ready for their live speed APIs.")]
y=2.5
for h,d in why:
    rect(s,0.9,y+0.04,0.12,0.9,ACCENT)
    tb(s,h,1.25,y,11,0.45,17,INK,bold=True);tb(s,d,1.25,y+0.44,11.4,0.6,13.5,SOFT,sp=1.08);y+=1.15

# 14 closing
s=slide(INK);rect(s,0,0,SW,SH,INK)
tb(s,"Clearway",0.9,2.5,11,0.9,26,"FFFFFF",bold=True)
tb(s,"Stop patrolling. Start targeting.",0.9,3.4,11.5,1.0,34,"FFFFFF",bold=True)
tb(s,"From 298,450 violations to the one ranked plan that wins Bengaluru's roads back.",0.9,4.7,11,0.7,17,ACCENT,bold=True)
tb(s,"Demo · Repository · Source code in submission.  Road network & maps by MapMyIndia.",0.9,6.5,11.5,0.5,12.5,"8A94A6")

out="submission/Clearway_Pitch_Deck.pptx";prs.save(out)
print("saved",out,"·",len(prs.slides.__iter__.__self__._sldIdLst),"slides")
