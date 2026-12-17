#!/usr/bin/env python3
"""exp003 到達圏(fig09)・viewshed(fig10)・POI監査。
OSMデータ: figures/osm_map_2026-12-17.xml（OSM API map, bbox 139.19,34.31,139.24,34.34, 2026-12-17取得。
Overpass APIは502/タイムアウトのため代替。© OpenStreetMap contributors, ODbL）
DEM: figures/dem_grid.npz（国土地理院標高タイル dem5a z15）
到達圏: highway全種（徒歩）／steps・footway除外（自転車）でダイクストラ法。速度一定・勾配無視。
viewshed: DEMを2倍間引き（約8m格子）、観測点高さ1.6m、対象高さ0m、直線視線判定。樹木・建物は無視。
"""
import csv, heapq, json, math, os, collections
import xml.etree.ElementTree as ET
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import LightSource
from matplotlib.lines import Line2D

BASE = os.path.expanduser("~/workspace/goals/12-28-30/exp003")
OUT = os.path.join(BASE, "figures")
for f in ("NotoSansJP-Regular.otf", "NotoSansJP-Bold.otf"):
    fm.fontManager.addfont(os.path.join(BASE, "fonts", f))
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "font.size": 12,
    "axes.titlesize": 14, "axes.titleweight": "bold", "figure.facecolor": "white",
    "savefig.facecolor": "white", "axes.unicode_minus": False})

root = ET.parse(os.path.join(OUT, "osm_map_2026-12-17.xml")).getroot()
nodes, ways = {}, []
for e in root:
    if e.tag == "node":
        nodes[e.get("id")] = (float(e.get("lat")), float(e.get("lon")),
                              {t.get("k"): t.get("v") for t in e})
    elif e.tag == "way":
        ways.append((e.get("id"), [n.get("ref") for n in e if n.tag == "nd"],
                     {t.get("k"): t.get("v") for t in e if t.tag == "tag"}))

def dist_m(a, b):
    return math.hypot((a[1]-b[1])*111320*math.cos(math.radians(34.325)),
                      (a[0]-b[0])*110540)

# 主要地点（座標出典を明記）
POIS = [
    # name, lat, lon, source
    ("野伏港", 34.33507, 139.21582, "OSM node 1635789608 (amenity=ferry_terminal)"),
    ("島宿わたなべ（推定）", 34.32431, 139.21628,
     "OSM未登録。住所606-2（観光協会等）＋旅行記「千代屋の向かい」から千代屋 OSM node 5008659102 付近と推定（±数十m）"),
    ("地鉈温泉", 34.31788, 139.21601, "OSM node 3259183358"),
    ("足付温泉", 34.31986, 139.21758, "OSM node 4271603487"),
    ("松が下雅湯", 34.32059, 139.21822, "OSM node 5008998805"),
    ("神引展望台", 34.32588, 139.20393, "OSM node 5007349789 (tourism=viewpoint)"),
    ("池村商店", 34.32901, 139.21479, "OSM way 444240607 (shop=convenience, building) 中心。Nominatimでも同座標"),
    ("泊海水浴場", 34.33601, 139.21146, "OSM way 428666961 中心"),
    ("大浦海水浴場", 34.32990, 139.20796, "OSM way 428666958 中心"),
    ("中の浦海水浴場", 34.32798, 139.20616, "OSM way 428666969 中心"),
    ("石白川海水浴場", 34.32353, 139.22226, "OSM way 428666970 中心"),
]

# 道路グラフ
def build_graph(mode):
    adj = collections.defaultdict(list); segs = []
    for wid, refs, t in ways:
        hw = t.get("highway")
        if not hw: continue
        if mode == "bike" and hw in ("steps", "footway"): continue
        pts = [(r, nodes[r]) for r in refs if r in nodes]
        for (r1, a), (r2, b) in zip(pts[:-1], pts[1:]):
            d = dist_m(a, b)
            adj[r1].append((r2, d)); adj[r2].append((r1, d))
            segs.append((r1, r2, a, b, d, hw))
    return adj, segs

def dijkstra(adj, src):
    dist = {src: 0.0}; pq = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 1e18): continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist.get(v, 1e18):
                dist[v] = nd; heapq.heappush(pq, (nd, v))
    return dist

graphs = {m: build_graph(m) for m in ("walk", "bike")}
speed = {"walk": 4000/60, "bike": 12000/60}  # m/min
# 各地点を最寄り道路ノードへスナップ
snap = {}
for name, lat, lon, src in POIS:
    for mode in graphs:
        cand = min(graphs[mode][0].keys(),
                   key=lambda r: dist_m((lat, lon), nodes[r]))
        snap[(name, mode)] = (cand, dist_m((lat, lon), nodes[cand]))

results = {"pois": [{"name": n, "lat": la, "lon": lo, "source": s,
                     "snap_m_walk": snap[(n, "walk")][1],
                     "snap_m_bike": snap[(n, "bike")][1]} for n, la, lo, s in POIS],
           "travel_min": {}, "reachable_road_km": {}}
dists = {}
for mode in ("walk", "bike"):
    adj, segs = graphs[mode]
    for name, lat, lon, src in POIS:
        d = dijkstra(adj, snap[(name, mode)][0]); dists[(name, mode)] = d
        for tmin in (15, 30):
            lim = speed[mode]*tmin
            km = sum(s[4] for s in segs if min(d.get(s[0], 1e18), d.get(s[1], 1e18)) <= lim)/1000
            results["reachable_road_km"].setdefault(name, {}).setdefault(mode, {})[str(tmin)] = km
    results["travel_min"][mode] = {}
    for a, *_ in POIS:
        results["travel_min"][mode][a] = {}
        for b, *_ in POIS:
            d = dists[(a, mode)].get(snap[(b, mode)][0])
            results["travel_min"][mode][a][b] = (d/speed[mode] if d is not None else None)
results["road_segments"] = {m: len(graphs[m][1]) for m in graphs}
results["road_total_km"] = {m: sum(s[4] for s in graphs[m][1])/1000 for m in graphs}

# DEM背景
z = np.load(os.path.join(OUT, "dem_grid.npz"))
h, lons, lats = z["h"], z["lons"], z["lats"]
extent = [lons[0], lons[-1], lats[-1], lats[0]]
ls = LightSource(azdeg=315, altdeg=45)
hill = ls.hillshade(np.where(np.isnan(h), 0, h), vert_exag=2, dx=3.95, dy=3.92)

# fig09: 島宿わたなべ起点、徒歩/自転車 15・30分
origin = "島宿わたなべ（推定）"
fig, axes = plt.subplots(1, 2, figsize=(13, 7.5), sharex=True, sharey=True)
for ax, mode, title in [(axes[0], "walk", "徒歩 4 km/h"), (axes[1], "bike", "自転車 12 km/h（電動アシスト想定）")]:
    ax.imshow(hill, cmap="gray", extent=extent, origin="upper", alpha=0.55)
    adj, segs = graphs[mode]; d = dists[(origin, mode)]
    for r1, r2, a, b, dd, hw in segs:
        t = min(d.get(r1, 1e18), d.get(r2, 1e18))/speed[mode]
        c, lw = ("#9e9e9e", 0.7) if t > 30 else ("#f59e0b", 2.2) if t > 15 else ("#16a34a", 2.6)
        ax.plot([a[1], b[1]], [a[0], b[0]], color=c, lw=lw, solid_capstyle="round")
    for name, lat, lon, src in POIS:
        ax.plot(lon, lat, "o", ms=6, color="red", mec="white", zorder=6)
        ax.annotate(name.replace("（推定）", "★"), (lon, lat), fontsize=8.5,
                    xytext=(4, 4), textcoords="offset points",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", alpha=0.75, ec="none"))
    ax.set_xlim(139.192, 139.238); ax.set_ylim(34.310, 34.340)
    ax.set_aspect(1/math.cos(math.radians(34.325)))
    ax.set_xlabel("経度"); ax.set_title(title)
axes[0].set_ylabel("緯度")
fig.suptitle("島宿わたなべ★（推定位置）からの到達圏：道路区間の色分け", fontsize=16, fontweight="bold")
fig.legend(handles=[Line2D([0], [0], color="#16a34a", lw=3, label="15分以内"),
                    Line2D([0], [0], color="#f59e0b", lw=3, label="15〜30分"),
                    Line2D([0], [0], color="#9e9e9e", lw=2, label="30分超／到達不可")],
           loc="lower center", ncol=3, fontsize=11, frameon=False)
fig.text(0.01, 0.005,
         "手法：OSM道路（highway）ネットワークでダイクストラ法。速度一定・勾配／路面／信号を考慮しないため実際より速い場合がある。"
         "自転車は階段・歩道を除外（神引展望台・中の浦へは遊歩道区間の押し歩きが必要で、自転車ネットワーク上は分断）。\n★島宿わたなべはOSM未登録のため推定位置。出典：© OpenStreetMap contributors（ODbL）／国土地理院DEM",
         fontsize=8.5, color="#555555")
fig.tight_layout(rect=[0, 0.07, 1, 0.95])
fig.savefig(os.path.join(OUT, "fig09_isochrone.png"), dpi=200); plt.close(fig)
print("fig09")

# fig10 viewshed 神引展望台
olat, olon = 34.32588, 139.20393
step = 2
hh = np.where(np.isnan(h), 0, h)[::step, ::step]
lo2, la2 = lons[::step], lats[::step]
land2 = hh > 0.5
oy, ox = int(np.argmin(abs(la2-olat))), int(np.argmin(abs(lo2-olon)))
oelev = float(hh[oy, ox]); obs = oelev + 1.6
# 周辺約110mの最高標高（約99mの照合）
near = h[(abs(lats[:, None]-olat) < 0.001) & (abs(lons[None, :]-olon) < 0.001)]
results["viewshed"] = {"observer_lat": olat, "observer_lon": olon,
    "dem_elev_at_node_m": oelev, "observer_height_m": 1.6,
    "max_elev_within_0.001deg_m": float(np.nanmax(near))}
vis = np.zeros_like(hh, dtype=bool)
Y, X = np.mgrid[0:hh.shape[0], 0:hh.shape[1]]
# 各セルへ視線サンプリング（ベクトル化を距離帯ごとに）
for ty in range(hh.shape[0]):
    for tx in range(hh.shape[1]):
        if not land2[ty, tx]: continue
        n = max(abs(ty-oy), abs(tx-ox))
        if n <= 1: vis[ty, tx] = True; continue
        ts_ = np.linspace(0, 1, n+1)[1:-1]
        ys = np.round(oy + (ty-oy)*ts_).astype(int)
        xs = np.round(ox + (tx-ox)*ts_).astype(int)
        line = obs + (hh[ty, tx]-obs)*ts_
        vis[ty, tx] = bool(np.all(hh[ys, xs] <= line + 0.5))
land_n = int(land2.sum()); vis_n = int((vis & land2).sum())
results["viewshed"].update({"land_cells": land_n, "visible_land_cells": vis_n,
    "visible_land_pct": vis_n/land_n*100, "grid_m_approx": 8})
# 地点ごとの可視判定（最寄りセル）
results["viewshed"]["poi_visible"] = {}
for name, lat, lon, src in POIS:
    py, px = int(np.argmin(abs(la2-lat))), int(np.argmin(abs(lo2-lon)))
    results["viewshed"]["poi_visible"][name] = bool(vis[py, px])
# 感度: 同地点で観測標高を約99m（周辺最高98.4m）とした場合
obs2 = 98.4 + 1.6; vis2 = np.zeros_like(hh, dtype=bool)
for ty in range(hh.shape[0]):
    for tx in range(hh.shape[1]):
        if not land2[ty, tx]: continue
        n = max(abs(ty-oy), abs(tx-ox))
        if n <= 1: vis2[ty, tx] = True; continue
        ts_ = np.linspace(0, 1, n+1)[1:-1]
        ys = np.round(oy + (ty-oy)*ts_).astype(int); xs = np.round(ox + (tx-ox)*ts_).astype(int)
        vis2[ty, tx] = bool(np.all(hh[ys, xs] <= obs2 + (hh[ty, tx]-obs2)*ts_ + 0.5))
results["viewshed"]["visible_land_pct_if_observer_98_4m"] = float((vis2 & land2).sum()/land_n*100)
results["viewshed"]["poi_visible_if_observer_98_4m"] = {
    name: bool(vis2[int(np.argmin(abs(la2-lat))), int(np.argmin(abs(lo2-lon)))])
    for name, lat, lon, src in POIS}
json.dump(results, open(os.path.join(OUT, "isochrone_viewshed_stats.json"), "w"),
          ensure_ascii=False, indent=1)
print(json.dumps(results["viewshed"], ensure_ascii=False))

fig, ax = plt.subplots(figsize=(10, 8))
ax.imshow(hill, cmap="gray", extent=extent, origin="upper")
overlay = np.ma.masked_where(~(vis & land2), np.ones_like(hh, dtype=float))
ax.imshow(overlay, cmap=matplotlib.colors.ListedColormap(["#facc15"]), alpha=0.65,
          extent=[lo2[0], lo2[-1], la2[-1], la2[0]], origin="upper")
ax.plot(olon, olat, marker="*", ms=22, color="red", mec="white", mew=1.2, zorder=7)
ax.annotate(f"神引展望台\nDEM標高 {oelev:.0f} m＋目線1.6 m", xy=(olon, olat),
            xytext=(139.1935, 34.3335), fontsize=11.5, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.35", fc="white", alpha=0.92, ec="#888888"),
            arrowprops=dict(arrowstyle="->", lw=1.6, color="red"))
for name, lat, lon, src in POIS:
    if name == "神引展望台": continue
    v = results["viewshed"]["poi_visible"][name]
    ax.plot(lon, lat, "o", ms=6, color="#16a34a" if v else "#6b7280", mec="white", zorder=6)
    ax.annotate(name.replace("（推定）", "★") + ("（可視）" if v else "（不可視）"),
                (lon, lat), fontsize=8.5, xytext=(4, 4), textcoords="offset points",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", alpha=0.75, ec="none"))
ax.set_xlim(139.192, 139.238); ax.set_ylim(34.310, 34.340)
ax.set_aspect(1/math.cos(math.radians(34.325)))
ax.set_xlabel("経度"); ax.set_ylabel("緯度")
ax.set_title(f"神引展望台からの可視領域（黄色）\n陸域の{vis_n/land_n*100:.1f}％が地形上は見える計算", fontsize=15)
fig.text(0.01, 0.005,
         "手法：国土地理院DEM（約8 m格子に間引き）で直線視線判定。観測点高さ1.6 m、対象高さ0 m。樹木・建物・霧は考慮しないため実際の見え方は狭くなる。"
         "出典：国土地理院 標高タイル／© OpenStreetMap contributors（ODbL）", fontsize=8.5, color="#555555")
fig.tight_layout(rect=[0, 0.04, 1, 1])
fig.savefig(os.path.join(OUT, "fig10_viewshed.png"), dpi=200); plt.close(fig)
print("fig10")

# POI監査
CATS = ("tourism", "amenity", "shop", "leisure", "man_made", "historic")
rows = []
def add(etype, eid, lat, lon, t):
    cat = None
    for k in CATS:
        if k in t: cat = f"{k}={t[k]}"; break
    if cat is None and t.get("natural") in ("beach", "spring", "hot_spring"):
        cat = f"natural={t['natural']}"
    if cat is None: return
    if t.get("amenity") in ("vending_machine", "traffic_signals"): return
    if not (34.310 <= lat <= 34.340 and 139.192 <= lon <= 139.238): return
    rows.append({
        "name": t.get("name", "（名称なし）"), "category": cat,
        "osm_type": etype, "osm_id": eid, "lat": round(lat, 6), "lon": round(lon, 6),
        "opening_hours": t.get("opening_hours", ""),
        "website": t.get("website", t.get("contact:website", "")),
        "phone": t.get("phone", t.get("contact:phone", "")),
        "address_tags": ";".join(f"{k}={v}" for k, v in t.items() if k.startswith("addr:")),
        "fixme": t.get("fixme", "")})
for nid, (lat, lon, t) in nodes.items(): add("node", nid, lat, lon, t)
for wid, refs, t in ways:
    pts = [nodes[r] for r in refs if r in nodes]
    if pts: add("way", wid, sum(p[0] for p in pts)/len(pts),
                sum(p[1] for p in pts)/len(pts), t)
rows.sort(key=lambda r: (r["category"], r["name"]))
with open(os.path.join(OUT, "poi_audit.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
summary = {"poi_total": len(rows),
    "by_category_top": collections.Counter(r["category"] for r in rows).most_common(),
    "with_opening_hours": sum(bool(r["opening_hours"]) for r in rows),
    "with_website": sum(bool(r["website"]) for r in rows),
    "with_phone": sum(bool(r["phone"]) for r in rows),
    "with_address": sum(bool(r["address_tags"]) for r in rows),
    "unnamed": sum(r["name"] == "（名称なし）" for r in rows),
    "with_fixme": sum(bool(r["fixme"]) for r in rows)}
json.dump(summary, open(os.path.join(OUT, "poi_audit_summary.json"), "w"),
          ensure_ascii=False, indent=1)
with open(os.path.join(BASE, "interim", "poi_audit.md"), "w", encoding="utf-8") as f:
    f.write("# POI監査表（OSM、2026-12-17取得）\n\n"
            "出典：© OpenStreetMap contributors（ODbL）。OSM API map（bbox 139.19,34.31,139.24,34.34）から抽出。"
            "空欄はタグ欠落を意味し、実在しないことではない。\n\n"
            "| 名称 | カテゴリ | opening_hours | website | phone | 住所タグ | OSM |\n"
            "|---|---|---|---|---|---|---|\n")
    for r in rows:
        f.write(f"| {r['name']} | {r['category']} | {r['opening_hours'] or '—'} | "
                f"{'有' if r['website'] else '—'} | {'有' if r['phone'] else '—'} | "
                f"{'有' if r['address_tags'] else '—'} | {r['osm_type']} {r['osm_id']} |\n")
print(json.dumps(summary, ensure_ascii=False))
