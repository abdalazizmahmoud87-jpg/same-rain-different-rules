"""Study-area map (Fig. 1).
Data: Natural Earth 1:10m (admin-2 counties, urban areas, roads, rivers) and
US Census cartographic boundaries (plotly GeoJSON) for the inset.
MSD service area approximated as the City and County of St. Louis."""
import json, sys, warnings, matplotlib
matplotlib.use("Agg")
warnings.filterwarnings("ignore")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Patch, Rectangle, PathPatch
from matplotlib.path import Path
from matplotlib.lines import Line2D
from shapely.geometry import shape, box as sbox, Point
from shapely.ops import unary_union, transform
from pyproj import Transformer

D = sys.argv[1] if len(sys.argv) > 1 else "gisdata"
OUT = sys.argv[2] if len(sys.argv) > 2 else "figures/"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 7.5, "pdf.fonttype": 42})
MM = 1/25.4; W = 174*MM
C_MSD, C_EDW, C_MAD = "#009e7a", "#1f6fd1", "#e0601e"
LAND, URBAN, WATER, CNTY = "#f6f5f0", "#e2e0da", "#8fbde3", "#7d7d7d"

ld = lambda n: [f for f in json.load(open(f"{D}/{n}.json"))["features"] if f["geometry"]]
utm = Transformer.from_crs(4326, 32615, always_xy=True).transform
alb = Transformer.from_crs(4326, 5070, always_xy=True).transform
km = lambda g: transform(lambda x, y, z=None: tuple(v/1000 for v in utm(x, y)), g)

ext = sbox(-91.10, 38.25, -89.35, 39.22)
VIEW = (-90.95, 38.36, -89.55, 39.10)

def polys(g):
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon"]
def fillg(ax, g, **kw):
    for p in polys(g):
        verts = list(p.exterior.coords); codes = [Path.MOVETO] + [Path.LINETO]*(len(verts)-2) + [Path.CLOSEPOLY]
        for r in p.interiors:
            rv = list(r.coords); verts += rv; codes += [Path.MOVETO] + [Path.LINETO]*(len(rv)-2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(verts, codes), **kw))
def lineg(ax, g, **kw):
    for l in getattr(g, "geoms", [g]):
        if l.geom_type == "Polygon":
            lineg(ax, l.exterior, **kw); continue
        if l.geom_type in ("LineString", "LinearRing"):
            x, y = l.xy; ax.plot(x, y, **kw)

fig = plt.figure(figsize=(W, 100*MM))
axm = fig.add_axes([0.285, 0.015, 0.71, 0.97])
axi = fig.add_axes([0.0, 0.60, 0.27, 0.37])

# ---------------- main map
cty = [f for f in ld("ne_10m_admin_2_counties") if f["properties"].get("ISO_A2") == "US" and shape(f["geometry"]).intersects(ext)]
geo = {f["properties"]["CODE_LOCAL"]: shape(f["geometry"]).buffer(0) for f in cty}
axm.add_patch(Rectangle((-1e4, -1e4), 2e4, 2e4, fc=LAND, ec="none", zorder=0))
for f in ld("ne_10m_urban_areas"):
    g = shape(f["geometry"]).buffer(0)
    if g.intersects(ext): fillg(axm, km(g.intersection(ext)), fc=URBAN, ec="none", zorder=1)
msd = km(unary_union([geo["29510"], geo["29189"]]).intersection(ext))
mad = km(geo["17119"].intersection(ext))
fillg(axm, msd, fc=C_MSD, alpha=0.16, ec="none", zorder=2)
fillg(axm, mad, fc=C_MAD, alpha=0.14, ec="none", zorder=2)
for k, g in geo.items():
    lineg(axm, km(g.intersection(ext)), color=CNTY, lw=0.5, zorder=3)
lineg(axm, km(geo["29510"]), color=C_MSD, lw=0.6, ls=(0, (2, 1.2)), zorder=5)
for f in ld("ne_10m_roads"):
    g = shape(f["geometry"])
    if not g.intersects(ext): continue
    t = f["properties"].get("type"); g = km(g.intersection(ext))
    if t in ("Major Highway", "Beltway"):
        lineg(axm, g, color="#b9b6ad", lw=1.5, zorder=3.2, solid_capstyle="round")
        lineg(axm, g, color="white", lw=0.8, zorder=3.3, solid_capstyle="round")
    elif t == "Secondary Highway":
        lineg(axm, g, color="#c9c6be", lw=0.5, zorder=3.1)
for f in ld("rivers") + ld("ne_10m_rivers_north_america"):
    n = f["properties"].get("name") or ""
    g = shape(f["geometry"])
    if not g.intersects(ext) or n not in ("Mississippi", "Missouri", "Illinois", "Meramec", "Kaskaskia"): continue
    lw = 3.0 if n in ("Mississippi", "Missouri") else 1.6 if n == "Illinois" else 0.9
    lineg(axm, km(g.intersection(ext)), color=WATER, lw=lw, zorder=4, solid_capstyle="round", solid_joinstyle="round")
lineg(axm, msd, color=C_MSD, lw=1.5, zorder=6)
lineg(axm, mad, color=C_MAD, lw=1.5, zorder=6)

def pt(lon, lat): return km(Point(lon, lat)).coords[0]
halo = [pe.withStroke(linewidth=2.2, foreground="white")]
def place(lon, lat, t, dx=1.2, dy=0.0, ha="left", size=7, **kw):
    x, y = pt(lon, lat)
    axm.plot(x, y, "o", ms=3.2, mfc="white", mec="#333", mew=0.6, zorder=7)
    axm.text(x+dx, y+dy, t, ha=ha, va="center", fontsize=size, zorder=8, path_effects=halo, **kw)
place(-90.199, 38.627, "St. Louis", dx=1.4, dy=-1.6, size=8, fontweight="bold")
place(-90.481, 38.784, "St. Charles", dx=-1.3, dy=1.2, ha="right")
place(-90.322, 38.789, "Florissant", dx=1.3)
place(-90.184, 38.891, "Alton", dx=1.3)
place(-90.149, 38.701, "Granite City", dx=1.3, dy=0.4)
place(-89.984, 38.520, "Belleville", dx=1.3)
place(-90.577, 38.663, "Chesterfield", dx=-1.3, ha="right")
ex, ey = pt(-89.953, 38.811); axm.plot(ex, ey, marker="*", ms=12, mfc=C_EDW, mec="k", mew=0.5, zorder=9)
axm.text(ex+1.8, ey+0.2, "Edwardsville", fontsize=8, fontweight="bold", va="center", zorder=9, path_effects=halo, color="#123f7a")
gx, gy = pt(-90.370, 38.749); axm.plot(gx, gy, marker="^", ms=7.5, mfc="k", mec="white", mew=0.7, zorder=9)
axm.text(gx+1.4, gy-2.2, "Rain gauge\n(STL airport)", fontsize=7, ha="left", va="center", zorder=9, path_effects=halo)

lab = lambda lon, lat, t, **k: axm.text(*pt(lon, lat), t, zorder=8, path_effects=halo, **k)
lab(-90.80, 38.43, "MISSOURI", fontsize=10.5, color="#6b6b6b", fontweight="bold", ha="center")
lab(-89.70, 38.575, "ILLINOIS", fontsize=10.5, color="#6b6b6b", fontweight="bold", ha="center")
lab(-90.47, 38.58, "St. Louis\nCounty", fontsize=7.5, ha="center", color="#00664f", style="italic")
lab(-89.80, 38.95, "Madison\nCounty", fontsize=7.5, ha="center", color="#9c3f12", style="italic")
lab(-90.70, 38.96, "St. Charles\nCounty", fontsize=7, ha="center", color="#666", style="italic")
lab(-90.04, 38.455, "St. Clair\nCounty", fontsize=7, ha="center", color="#666", style="italic")
rv = dict(fontsize=7, style="italic", color="#2c6aa8", ha="center")
lab(-90.62, 38.845, "Missouri River", rotation=8, **rv)
lab(-90.275, 38.47, "Mississippi River", rotation=68, **rv)
lab(-90.47, 39.005, "Illinois River", rotation=-18, **rv)
lab(-90.52, 38.475, "Meramec R.", rotation=-25, **rv)

pts = [pt(VIEW[0], VIEW[1]), pt(VIEW[2], VIEW[3]), pt(VIEW[0], VIEW[3]), pt(VIEW[2], VIEW[1])]
x0 = max(pts[0][0], pts[2][0]); x1 = min(pts[1][0], pts[3][0]); y0 = max(pts[0][1], pts[3][1]); y1 = min(pts[1][1], pts[2][1])
axm.set_xlim(x0, x1); axm.set_ylim(y0, y1); axm.set_aspect("equal"); axm.set_xticks([]); axm.set_yticks([])
for s in axm.spines.values(): s.set_linewidth(0.8)
bx, by = x0 + 0.66*(x1-x0), y0 + 0.045*(y1-y0)
axm.add_patch(Rectangle((bx-2, by-1.6), 34, 6.2, fc="white", ec="none", alpha=0.85, zorder=9))
for i, c in enumerate(["k", "white", "k", "white"]):
    axm.add_patch(Rectangle((bx+i*5, by), 5, 1.1, fc=c, ec="k", lw=0.5, zorder=10))
for v in (0, 10, 20): axm.text(bx+v, by+2.4, str(v), ha="center", fontsize=7, zorder=10)
axm.text(bx+23, by+0.5, "km", fontsize=7, va="center", zorder=10)
nx, ny = x0 + 0.955*(x1-x0), y0 + 0.86*(y1-y0)
axm.annotate("", xy=(nx, ny+6), xytext=(nx, ny), arrowprops=dict(arrowstyle="-|>", lw=1.1, color="k", mutation_scale=11), zorder=10)
axm.text(nx, ny+7.6, "N", ha="center", fontsize=9, fontweight="bold", zorder=10, path_effects=halo)
axm.text(0.012, 0.985, "b", transform=axm.transAxes, fontsize=11, fontweight="bold", va="top", zorder=10, path_effects=halo)

hand = [Patch(fc=(0, 0.62, 0.48, 0.16), ec=C_MSD, lw=1.5, label="MSD service area (approx.)\nvolume-based code"),
        Patch(fc=(0.88, 0.38, 0.12, 0.14), ec=C_MAD, lw=1.5, label="Madison County, Illinois\nrate-only code (AMC III)"),
        Line2D([], [], marker="*", ls="", ms=11, mfc=C_EDW, mec="k", mew=0.5, label="City of Edwardsville, Illinois\nrate-only code"),
        Line2D([], [], marker="^", ls="", ms=7, mfc="k", mec="white", label="Hourly rain gauge,\n1991–2025"),
        Line2D([], [], color=C_MSD, lw=0.7, ls=(0, (2, 1.2)), label="City of St. Louis"),
        Line2D([], [], color=CNTY, lw=0.6, label="County boundary"),
        Line2D([], [], color=WATER, lw=3.0, label="River (Mississippi River\nforms the state line)"),
        Line2D([], [], color="#b9b6ad", lw=2.2, label="Interstate highway"),
        Patch(fc=URBAN, ec="none", label="Urbanized area")]
fig.legend(handles=hand, loc="lower left", bbox_to_anchor=(0.0, 0.0), frameon=False, fontsize=7,
           labelspacing=0.75, handlelength=2.0, borderaxespad=0.2)

us = [f for f in json.load(open(f"{D}/counties.json"))["features"] if f["properties"]["STATE"] not in ("02", "15", "72")]
st = {}
for f in us: st.setdefault(f["properties"]["STATE"], []).append(shape(f["geometry"]).buffer(0))
for s, gs in st.items():
    u = transform(alb, unary_union(gs).simplify(0.03))
    fc = "#cfeee5" if s == "29" else "#fbdcc9" if s == "17" else "#efefec"
    fillg(axi, u, fc=fc, ec="#9a9a9a", lw=0.3)
bb = transform(alb, sbox(*VIEW)); x, y = bb.exterior.xy
axi.fill(x, y, fc="none", ec="k", lw=1.1, zorder=5)
axi.text(*transform(alb, Point(-93.6, 37.6)).coords[0], "MO", fontsize=6.5, ha="center", va="center", color="#00664f", fontweight="bold")
axi.text(*transform(alb, Point(-89.1, 40.6)).coords[0], "IL", fontsize=6.5, ha="center", va="center", color="#9c3f12", fontweight="bold")
axi.set_aspect("equal"); axi.autoscale(); axi.axis("off")
axi.text(0.0, 1.0, "a", transform=axi.transAxes, fontsize=11, fontweight="bold", va="top")

fig.savefig(OUT+"Fig1.png", dpi=600); fig.savefig(OUT+"Fig1.tif", dpi=600, pil_kwargs={"compression": "tiff_lzw"})
print("map ok")
