#!/usr/bin/env python3
"""exp003 集落・散村の定量化: OpenStreetMap Overpass APIで建物中心点を取得し、
密度・最近隣距離・標高帯別分布を計算、建物分布図を作成する。
出典: (c) OpenStreetMap contributors, ODbL
"""
import json, math, os, urllib.parse, urllib.request
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = os.path.expanduser("~/workspace/goals/12-28-30/exp003/figures")
q = """[out:json][timeout:60];
(way["building"](34.308,139.185,34.342,139.242);
 relation["building"](34.308,139.185,34.342,139.242););
out center;"""
url = "https://overpass-api.de/api/interpreter?" + urllib.parse.urlencode({"data": q})
req = urllib.request.Request(url, headers={"User-Agent": "exp003-shikinejima-analysis"})
with urllib.request.urlopen(req, timeout=90) as r:
    data = json.load(r)
pts = [(e["center"]["lon"], e["center"]["lat"]) for e in data["elements"] if "center" in e]
print("buildings", len(pts))
json.dump(pts, open(os.path.join(OUT, "osm_buildings.json"), "w"))
lon = np.array([p[0] for p in pts]); lat = np.array([p[1] for p in pts])
# メートル換算
x = (lon - lon.mean())*111320*math.cos(math.radians(34.325))
y = (lat - lat.mean())*110540
# 最近隣距離（総当たり、件数が少なければ可）
nn = []
for i in range(len(x)):
    d = np.hypot(x-x[i], y-y[i]); d[i] = np.inf
    nn.append(d.min())
nn = np.array(nn)
# DEM標高を付与
z = np.load(os.path.join(OUT, "dem_grid.npz"))
h, lons, lats = z["h"], z["lons"], z["lats"]
elev = []
for lo, la in pts:
    ix = np.argmin(abs(lons-lo)); iy = np.argmin(abs(lats-la))
    elev.append(h[iy, ix])
elev = np.array(elev, dtype=float)
stats = {
    "building_count_osm": int(len(pts)),
    "nn_distance_mean_m": float(nn.mean()), "nn_distance_median_m": float(np.median(nn)),
    "nn_lt_10m_pct": float((nn < 10).mean()*100), "nn_ge_30m_pct": float((nn >= 30).mean()*100),
    "building_elev_mean_m": float(np.nanmean(elev)), "building_elev_median_m": float(np.nanmedian(elev)),
    "building_elev_lt20m_pct": float((elev < 20).mean()*100),
    "building_elev_20_50m_pct": float(((elev >= 20) & (elev < 50)).mean()*100),
    "building_elev_ge50m_pct": float((elev >= 50).mean()*100),
    "lon_range": [float(lon.min()), float(lon.max())], "lat_range": [float(lat.min()), float(lat.max())],
}
print(json.dumps(stats, ensure_ascii=False, indent=1))
json.dump(stats, open(os.path.join(OUT, "settlement_stats.json"), "w"), ensure_ascii=False, indent=1)
# 分布図（陰影起伏に重ねる）
from matplotlib.colors import LightSource
extent = [lons[0], lons[-1], lats[-1], lats[0]]
ls = LightSource(azdeg=315, altdeg=45)
fig, ax = plt.subplots(figsize=(9, 7))
ax.imshow(ls.hillshade(np.where(np.isnan(h), 0, h), vert_exag=2, dx=3.95, dy=3.92),
          cmap="gray", extent=extent, origin="upper")
ax.scatter(lon, lat, s=6, color="red", alpha=.7, label=f"OSM buildings (n={len(pts)})")
ax.set_xlim(139.19, 139.235); ax.set_ylim(34.31, 34.342)
ax.legend(); ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
ax.set_title("Shikinejima building distribution (OpenStreetMap) on hillshade")
fig.tight_layout(); fig.savefig(f"{OUT}/fig07_buildings.png", dpi=180); plt.close(fig)
# 最近隣距離ヒストグラム
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.hist(nn, bins=np.arange(0, 105, 5), color="darkred", alpha=.75, edgecolor="white")
ax.axvline(np.median(nn), color="black", ls="--", label=f"median {np.median(nn):.0f} m")
ax.set_xlabel("Nearest-neighbor distance (m)"); ax.set_ylabel("Buildings"); ax.legend()
ax.set_title("Nearest-neighbor distance of buildings (OSM)")
fig.tight_layout(); fig.savefig(f"{OUT}/fig08_nn_distance.png", dpi=180); plt.close(fig)
print("done")
