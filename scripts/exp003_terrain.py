#!/usr/bin/env python3
"""exp003 式根島 地形分析: 国土地理院 標高タイル(dem5a_png, z15)から
陰影起伏図・標高段彩図・傾斜量図・断面図・標高統計を作成する。
標高タイル仕様: https://maps.gsi.go.jp/development/demtile.html
  x = 2^16*R + 2^8*G + B; x<2^23: h=x*0.01; x==2^23: 無効; x>2^23: h=(x-2^24)*0.01
出典: 国土地理院 標高タイル（基盤地図情報 数値標高モデル）
"""
import io, json, math, os, urllib.request
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from PIL import Image

OUT = os.path.expanduser("~/workspace/goals/12-28-30/exp003/figures")
os.makedirs(OUT, exist_ok=True)
Z = 15
# 式根島 bbox (lon 139.195-139.245, lat 34.305-34.345)
def tile_xy(lon, lat, z):
    n = 2**z
    x = int((lon + 180) / 360 * n)
    y = int((1 - math.log(math.tan(math.radians(lat)) + 1/math.cos(math.radians(lat))) / math.pi) / 2 * n)
    return x, y
x0, y1 = tile_xy(139.185, 34.308, Z)
x1, y0 = tile_xy(139.242, 34.342, Z)
print("tiles x", x0, x1, "y", y0, y1)
tiles = {}
for x in range(x0, x1+1):
    for y in range(y0, y1+1):
        url = f"https://cyberjapandata.gsi.go.jp/xyz/dem5a_png/{Z}/{x}/{y}.png"
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                tiles[(x, y)] = np.asarray(Image.open(io.BytesIO(r.read())).convert("RGB")).astype(np.int64)
        except Exception as e:
            print("miss", x, y, e)
W = (x1-x0+1)*256; H = (y1-y0+1)*256
rgb = np.zeros((H, W, 3), dtype=np.int64)
for (x, y), a in tiles.items():
    rgb[(y-y0)*256:(y-y0+1)*256, (x-x0)*256:(x-x0+1)*256] = a
v = rgb[:, :, 0]*65536 + rgb[:, :, 1]*256 + rgb[:, :, 2]
h = np.where(v == 2**23, np.nan, np.where(v < 2**23, v*0.01, (v-2**24)*0.01))
# 経Latitudeグリッド
def tile_lon(x, z): return x/2**z*360-180
def tile_lat(y, z):
    n = math.pi - 2*math.pi*y/2**z
    return math.degrees(math.atan(math.sinh(n)))
lons = np.linspace(tile_lon(x0, Z), tile_lon(x1+1, Z), W)
lats = np.linspace(tile_lat(y0, Z), tile_lat(y1+1, Z), H)
# 解像度(m)
dx = (lons[1]-lons[0])*111320*math.cos(math.radians(34.325))
dy = abs(lats[1]-lats[0])*110540
print(f"grid {h.shape} dx={dx:.2f}m dy={dy:.2f}m")
# 新島南端の混入を除くため式根島範囲に切り抜く
_cx = lons <= 139.242; _cy = lats <= 34.340
h = h[np.ix_(_cy, _cx)]; lons = lons[_cx]; lats = lats[_cy]
land = h > 0.5
stats = {}
hl = h[land]
stats["land_pixels"] = int(land.sum())
stats["pixel_area_m2"] = float(dx*dy)
stats["land_area_km2"] = float(land.sum()*dx*dy/1e6)
stats["elev_max_m"] = float(np.nanmax(hl)); stats["elev_mean_m"] = float(np.nanmean(hl))
stats["elev_median_m"] = float(np.nanmedian(hl))
for t in (10, 20, 30, 50, 70, 90):
    stats[f"area_ge_{t}m_pct"] = float((hl >= t).mean()*100)
gy, gx = np.gradient(np.where(np.isnan(h), 0, h), dy, dx)
slope = np.degrees(np.arctan(np.hypot(gx, gy)))
sl = slope[land]
stats["slope_mean_deg"] = float(np.nanmean(sl)); stats["slope_median_deg"] = float(np.nanmedian(sl))
for t in (5, 10, 20, 30):
    stats[f"slope_lt_{t}deg_pct"] = float((sl < t).mean()*100)
    stats[f"slope_ge_{t}deg_pct"] = float((sl >= t).mean()*100)
iy, ix = np.unravel_index(np.nanargmax(np.where(land, h, -999)), h.shape)
stats["max_point"] = {"lon": float(lons[ix]), "lat": float(lats[iy]), "elev_m": float(h[iy, ix])}
print(json.dumps(stats, ensure_ascii=False, indent=1))
json.dump(stats, open(os.path.join(OUT, "terrain_stats.json"), "w"), ensure_ascii=False, indent=1)
np.savez_compressed(os.path.join(OUT, "dem_grid.npz"), h=h, lons=lons, lats=lats, slope=slope)

extent = [lons[0], lons[-1], lats[-1], lats[0]]
hm = np.ma.masked_where(~land, h)
# 1 陰影起伏+標高
ls = LightSource(azdeg=315, altdeg=45)
fig, ax = plt.subplots(figsize=(8, 7))
ax.imshow(ls.hillshade(np.where(np.isnan(h), 0, h), vert_exag=2, dx=dx, dy=dy),
          cmap="gray", extent=extent, origin="upper")
im = ax.imshow(hm, cmap="terrain", alpha=0.55, extent=extent, origin="upper", vmin=0, vmax=110)
plt.colorbar(im, ax=ax, label="Elevation (m)")
ax.set_title("Shikinejima hillshade + elevation (GSI DEM tile dem5a z15)")
ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
fig.tight_layout(); fig.savefig(f"{OUT}/fig01_hillshade_elevation.png", dpi=180); plt.close(fig)
# 2 標高段彩のみ
fig, ax = plt.subplots(figsize=(8, 7))
im = ax.imshow(hm, cmap="terrain", extent=extent, origin="upper", vmin=0, vmax=110)
ax.contour(lons, lats, np.where(np.isnan(h), 0, h), levels=[10,30,50,70,90], colors="k", linewidths=0.3)
plt.colorbar(im, ax=ax, label="Elevation (m)")
ax.set_title("Shikinejima elevation (contours 10/30/50/70/90 m)")
ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
fig.tight_layout(); fig.savefig(f"{OUT}/fig02_elevation.png", dpi=180); plt.close(fig)
# 3 傾斜量
fig, ax = plt.subplots(figsize=(8, 7))
im = ax.imshow(np.ma.masked_where(~land, slope), cmap="YlOrRd", extent=extent, origin="upper", vmin=0, vmax=40)
plt.colorbar(im, ax=ax, label="Slope (deg)")
ax.set_title("Shikinejima slope")
ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
fig.tight_layout(); fig.savefig(f"{OUT}/fig03_slope.png", dpi=180); plt.close(fig)
# 4 断面: 最高点を通る東西・南北
fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharey=True)
prof_ew = h[iy, :]; dist_ew = (lons - lons[0])*111320*math.cos(math.radians(34.325))/1000
axes[0].fill_between(dist_ew, np.where(np.isnan(prof_ew), 0, prof_ew), color="seagreen", alpha=.6)
axes[0].set_title(f"E-W profile at lat {lats[iy]:.4f} (near summit)"); axes[0].set_xlabel("Distance from west edge (km)"); axes[0].set_ylabel("Elevation (m)"); axes[0].grid(alpha=.3)
prof_ns = h[:, ix]; dist_ns = (lats[0] - lats)*110540/1000
axes[1].fill_between(dist_ns, np.where(np.isnan(prof_ns), 0, prof_ns), color="darkorange", alpha=.6)
axes[1].set_title(f"N-S profile at lon {lons[ix]:.4f} (near summit)"); axes[1].set_xlabel("Distance from north edge (km)"); axes[1].set_ylabel("Elevation (m)"); axes[1].grid(alpha=.3)
fig.tight_layout(); fig.savefig(f"{OUT}/fig04_profiles.png", dpi=180); plt.close(fig)
# 5 標高ヒストグラム
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.hist(hl, bins=np.arange(0, 115, 5), color="steelblue", edgecolor="white")
ax.axvline(stats["elev_median_m"], color="red", ls="--", label=f"median {stats['elev_median_m']:.0f} m")
ax.axvline(stats["elev_mean_m"], color="orange", ls="--", label=f"mean {stats['elev_mean_m']:.0f} m")
ax.set_xlabel("Elevation (m)"); ax.set_ylabel("Pixels"); ax.legend()
ax.set_title("Shikinejima land elevation histogram (5 m bins)")
fig.tight_layout(); fig.savefig(f"{OUT}/fig05_elevation_histogram.png", dpi=180); plt.close(fig)
print("done", os.listdir(OUT))
