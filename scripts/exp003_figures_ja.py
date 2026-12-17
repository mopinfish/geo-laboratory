#!/usr/bin/env python3
"""exp003 式根島 fig01-08 日本語化再生成。
入力: figures/dem_grid.npz, osm_buildings.json, terrain/settlement_stats.json
フォント: fonts/NotoSansJP-*.otf (Noto Sans CJK JP, OFL)
出典: 国土地理院 標高タイル（基盤地図情報 数値標高モデル）/ © OpenStreetMap contributors (ODbL)
地質注記（噴出中心・二次噴火口）は既存調査（interim-02）の「〜とされる」表現に基づく解釈であり、DEMからの直接の事実ではない。
"""
import json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import LightSource
from datetime import datetime, timedelta
import matplotlib.dates as mdates

BASE = os.path.expanduser("~/workspace/goals/12-28-30/exp003")
OUT = os.path.join(BASE, "figures")
for f in ("NotoSansJP-Regular.otf", "NotoSansJP-Bold.otf"):
    fm.fontManager.addfont(os.path.join(BASE, "fonts", f))
plt.rcParams.update({
    "font.family": "Noto Sans CJK JP", "font.size": 12,
    "axes.titlesize": 15, "axes.titleweight": "bold",
    "axes.labelsize": 12, "figure.facecolor": "white", "axes.facecolor": "white",
    "savefig.facecolor": "white", "axes.unicode_minus": False,
})
SRC_GSI = "出典：国土地理院 標高タイル（基盤地図情報 数値標高モデル dem5a・z15）を加工して作成"
SRC_OSM = "出典：© OpenStreetMap contributors（ODbL、2026-12-17取得）／陰影は国土地理院DEM"

z = np.load(os.path.join(OUT, "dem_grid.npz"))
h, lons, lats, slope = z["h"], z["lons"], z["lats"], z["slope"]
land = h > 0.5
extent = [lons[0], lons[-1], lats[-1], lats[0]]
dx = (lons[1]-lons[0])*111320*math.cos(math.radians(34.325))
dy = abs(lats[1]-lats[0])*110540
hm = np.ma.masked_where(~land, h)
ts = json.load(open(os.path.join(OUT, "terrain_stats.json")))
ss = json.load(open(os.path.join(OUT, "settlement_stats.json")))
maxlon, maxlat = ts["max_point"]["lon"], ts["max_point"]["lat"]

def finish(fig, name, source):
    fig.text(0.01, 0.005, source, fontsize=8, color="#555555", ha="left", va="bottom")
    fig.tight_layout(rect=[0, 0.03, 1, 1])
    fig.savefig(os.path.join(OUT, name), dpi=200)
    plt.close(fig); print(name)

def map_ax(figsize=(9, 7.5)):
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_xlim(139.192, 139.238); ax.set_ylim(34.310, 34.340)
    ax.set_xlabel("経度"); ax.set_ylabel("緯度")
    ax.set_aspect(1/math.cos(math.radians(34.325)))
    # 方位・スケールバー(1km: 経度換算)
    ax.annotate("N", xy=(0.96, 0.96), xycoords="axes fraction", fontsize=14,
                fontweight="bold", ha="center")
    ax.annotate("", xy=(0.96, 0.945), xytext=(0.96, 0.90), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="->", lw=1.8))
    km = 1/(111.32*math.cos(math.radians(34.325)))
    ax.plot([139.195, 139.195+km], [34.3115, 34.3115], color="black", lw=3)
    ax.text(139.195+km/2, 34.3122, "1 km", ha="center", fontsize=10)
    return fig, ax

# 丸い湾入部の注記位置は、湾の水面側にあるOSM実データから取得する。
# 泊: 泊海水浴場（natural=beach way）の頂点平均 / 大浦: 大浦（natural=bay node）
# 小浜: 小浜漁港（harbour=yes node）。地名ノード（place=neighbourhood）は陸側のため使わない。
import xml.etree.ElementTree as ET
_osm = ET.parse(os.path.join(OUT, "osm_map_2026-12-17.xml")).getroot()
_nodes = {n.get("id"): (float(n.get("lon")), float(n.get("lat")),
                        {t.get("k"): t.get("v") for t in n.iter("tag")})
          for n in _osm.iter("node")}
BAY_POINTS = {}
for _lo, _la, _tags in _nodes.values():
    if _tags.get("name") == "大浦" and _tags.get("natural") == "bay":
        BAY_POINTS["大浦"] = (_lo, _la)
    if _tags.get("name") == "小浜漁港" and _tags.get("harbour") == "yes":
        BAY_POINTS["小浜"] = (_lo, _la)
for _way in _osm.iter("way"):
    _tags = {t.get("k"): t.get("v") for t in _way.iter("tag")}
    if _tags.get("name") == "泊海水浴場" and _tags.get("natural") == "beach":
        _pts = [_nodes[nd.get("ref")][:2] for nd in _way.iter("nd")]
        BAY_POINTS["泊"] = (sum(p[0] for p in _pts)/len(_pts),
                            sum(p[1] for p in _pts)/len(_pts))
assert set(BAY_POINTS) == {"泊", "大浦", "小浜"}, BAY_POINTS
print("bay points (OSM, water side):", BAY_POINTS)

ls = LightSource(azdeg=315, altdeg=45)
hill = ls.hillshade(np.where(np.isnan(h), 0, h), vert_exag=2, dx=dx, dy=dy)

# fig01 陰影起伏+標高（SNS第一投稿用：東西勾配の注記）
fig, ax = map_ax((10, 8))
ax.imshow(hill, cmap="gray", extent=extent, origin="upper")
im = ax.imshow(hm, cmap="terrain", alpha=0.55, extent=extent, origin="upper", vmin=0, vmax=110)
fig.colorbar(im, ax=ax, label="標高（m）", shrink=0.85)
ax.plot(maxlon, maxlat, marker="*", ms=20, color="red", mec="white", mew=1.2, zorder=6)
ax.annotate("西部高地＝噴出中心付近とされる\n最高点 107 m（DEM解析値）",
            xy=(maxlon, maxlat), xytext=(139.1935, 34.3138), fontsize=12, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.35", fc="white", alpha=0.9, ec="#888888"),
            arrowprops=dict(arrowstyle="->", lw=1.6, color="red"))
ax.annotate("東へ緩やかに下る溶岩流の面\n（中央〜東部は標高30〜50 m台）",
            xy=(139.222, 34.3255), xytext=(139.213, 34.3135), fontsize=12, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.35", fc="white", alpha=0.9, ec="#888888"),
            arrowprops=dict(arrowstyle="->", lw=1.6, color="#1a6b3c"))
# 東西勾配の矢印
ax.annotate("", xy=(139.230, 34.3285), xytext=(139.200, 34.3285),
            arrowprops=dict(arrowstyle="->", lw=2.2, color="#1a6b3c", ls="--"))
for name, tx, ty in [
        ("泊", 139.2045, 34.3378),
        ("大浦", 139.1935, 34.3345),
        ("小浜", 139.2235, 34.3335)]:
    lo, la = BAY_POINTS[name]
    ax.plot(lo, la, "o", ms=7, color="#7b2d8b", mec="white", zorder=6)
    ax.annotate(f"{name}：丸い湾入\n（二次噴火口跡とされる）", xy=(lo, la), xytext=(tx, ty),
                fontsize=9.5, color="#4a145a",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", alpha=0.85, ec="#b48ec7"),
                arrowprops=dict(arrowstyle="->", lw=1.1, color="#7b2d8b"))
ax.set_title("式根島の地形：西が高く、東へ下る\n—東西勾配は溶岩流の履歴そのもの—", fontsize=17)
finish(fig, "fig01_hillshade_elevation.png",
       SRC_GSI + "／地質の注記は既存文献調査に基づく解釈")

# fig02 標高段彩（SNS第3弾用：丸い湾入部の注記）
# 湾の位置は上記 BAY_POINTS（湾の水面側のOSM実データ）を使う。

fig, ax = map_ax((10, 8))
im = ax.imshow(hm, cmap="terrain", extent=extent, origin="upper", vmin=0, vmax=110)
ax.contour(lons, lats, np.where(np.isnan(h), 0, h), levels=[10, 30, 50, 70, 90],
           colors="k", linewidths=0.35)
fig.colorbar(im, ax=ax, label="標高（m）", shrink=0.85)
ax.plot(maxlon, maxlat, marker="*", ms=18, color="red", mec="white", zorder=6)
ax.annotate("最高点 107 m", xy=(maxlon, maxlat), xytext=(139.200, 34.318),
            fontsize=11, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", fc="white", alpha=0.9),
            arrowprops=dict(arrowstyle="->", lw=1.4))
for name, tx, ty in [
        ("泊", 139.2045, 34.3378),
        ("大浦", 139.1935, 34.3345),
        ("小浜", 139.2235, 34.3335)]:
    lo, la = BAY_POINTS[name]
    ax.plot(lo, la, "o", ms=7, color="#7b2d8b", mec="white", zorder=6)
    ax.annotate(f"{name}：丸い湾入\n（二次噴火口跡とされる）", xy=(lo, la), xytext=(tx, ty),
                fontsize=9.5, color="#4a145a",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", alpha=0.85, ec="#b48ec7"),
                arrowprops=dict(arrowstyle="->", lw=1.1, color="#7b2d8b"))
ax.set_title("式根島の標高と丸い湾入部（等高線 10・30・50・70・90 m）")
finish(fig, "fig02_elevation.png",
       "出典：国土地理院 標高タイル（dem5a・z15）を加工／湾の位置は© OpenStreetMap contributors（ODbL）"
       "／二次噴火口跡は既存文献調査に基づく解釈")

# fig03 傾斜
fig, ax = map_ax()
im = ax.imshow(np.ma.masked_where(~land, slope), cmap="YlOrRd", extent=extent,
               origin="upper", vmin=0, vmax=40)
fig.colorbar(im, ax=ax, label="傾斜（度）", shrink=0.85)
ax.set_title("式根島の傾斜量（約4 m格子DEMから計算）\n傾斜10度未満は陸域の42.8％のみ")
finish(fig, "fig03_slope.png", SRC_GSI + "／傾斜は格子間勾配の計算値")

# fig04 断面（SNS第一投稿用）
iy = int(np.argmin(abs(lats-maxlat))); ix = int(np.argmin(abs(lons-maxlon)))
fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharey=True)
prof = np.where(np.isnan(h[iy, :]), 0, h[iy, :])
# 距離の起点は、この断面で最初に陸地（標高0.5m超）に当たる西端
west_ix = int(np.argmax(prof > 0.5))
dist = (lons-lons[west_ix])*111.32*math.cos(math.radians(34.325))
m = (lons >= 139.192) & (lons <= 139.238)
axes[0].fill_between(dist[m], prof[m], color="seagreen", alpha=0.55)
axes[0].plot(dist[m], prof[m], color="#14532d", lw=1.2)
axes[0].axhspan(30, 50, color="gold", alpha=0.25)
axes[0].text(0.98, 0.38, "標高30〜50 mの面", transform=axes[0].transAxes,
             ha="right", fontsize=11)
peak_d = dist[ix]
axes[0].plot(peak_d, 107.3, marker="*", ms=18, color="red", mec="white", zorder=6)
axes[0].annotate("西部高地＝噴出中心付近とされる\n最高点 107 m", xy=(peak_d, 107.3),
                 xytext=(peak_d+0.45, 92), fontsize=12, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.35", fc="white", alpha=0.95, ec="#888888"),
                 arrowprops=dict(arrowstyle="->", lw=1.6, color="red"))
axes[0].annotate("東へ緩やかに下る溶岩流の面 →", xy=(1.55, 62),
                 fontsize=12, fontweight="bold", color="#14532d")
axes[0].set_title(f"東西断面（緯度 {lats[iy]:.4f}、最高点を通る）　西が高く東へ下る", loc="left")
axes[0].set_xlim(-0.15, 2.75)
axes[0].set_xlabel("この断面の西端からの距離（km）"); axes[0].set_ylabel("標高（m）"); axes[0].grid(alpha=0.3)
prof2 = np.where(np.isnan(h[:, ix]), 0, h[:, ix])
# 距離の起点は、この断面で最初に陸地に当たる北端
north_iy = int(np.argmax(prof2 > 0.5))
dist2 = (lats[north_iy]-lats)*110.54
m2 = (lats >= 34.310) & (lats <= 34.340)
axes[1].fill_between(dist2[m2], prof2[m2], color="darkorange", alpha=0.55)
axes[1].plot(dist2[m2], prof2[m2], color="#7c2d12", lw=1.2)
axes[1].set_title(f"南北断面（経度 {lons[ix]:.4f}、最高点を通る）", loc="left")
axes[1].set_xlim(-0.1, 0.9)
axes[1].set_xlabel("この断面の北端からの距離（km）"); axes[1].set_ylabel("標高（m）"); axes[1].grid(alpha=0.3)
fig.suptitle("式根島の断面図：東西勾配は溶岩流の履歴そのもの", fontsize=16, fontweight="bold")
finish(fig, "fig04_profiles.png",
       SRC_GSI + "／縦軸は強調表示（水平距離より拡大）。地質注記は既存文献調査に基づく解釈")

# fig05 標高ヒストグラム
hl = h[land]
fig, ax = plt.subplots(figsize=(9, 5))
ax.hist(hl, bins=np.arange(0, 115, 5), color="steelblue", edgecolor="white")
ax.axvline(ts["elev_median_m"], color="red", ls="--", lw=2, label=f"中央値 {ts['elev_median_m']:.1f} m")
ax.axvline(ts["elev_mean_m"], color="orange", ls="--", lw=2, label=f"平均 {ts['elev_mean_m']:.1f} m")
ax.set_xlabel("標高（m）"); ax.set_ylabel("ピクセル数（約4 m格子）"); ax.legend(fontsize=11)
ax.set_title("式根島の陸域の標高分布（5 m刻み）\n陸域の71.5％が標高30 m以上")
finish(fig, "fig05_elevation_histogram.png", SRC_GSI)

# fig06 潮位タイムライン（近似）
extrema = [(datetime(2026,12,29,3,0),0.0),(datetime(2026,12,29,9,33),1.0),
           (datetime(2026,12,29,15,17),0.0),(datetime(2026,12,29,20,51),1.0),
           (datetime(2026,12,30,3,24),0.0),(datetime(2026,12,30,10,5),1.0),
           (datetime(2026,12,30,16,30),0.0)]
ts_, vs = [], []
for (t0, v0), (t1, v1) in zip(extrema[:-1], extrema[1:]):
    n = int((t1-t0).total_seconds()//600)
    for i in range(n):
        f = i/n; ts_.append(t0+(t1-t0)*f); vs.append(v0+(v1-v0)*(1-np.cos(np.pi*f))/2)
fig, ax = plt.subplots(figsize=(11, 5.2))
ax.plot(ts_, vs, color="steelblue", lw=2.2); ax.fill_between(ts_, vs, alpha=0.15)
for t, v in extrema[1:-1]:
    ax.plot(t, v, "o", color="navy")
    ax.annotate(f"{'満潮' if v==1 else '干潮'} {t:%m/%d %H:%M}", (t, v),
                textcoords="offset points", xytext=(0, 11 if v==1 else -19),
                ha="center", fontsize=10)
def band(c, hrs, color, label):
    ax.axvspan(c-timedelta(hours=hrs), c+timedelta(hours=hrs), color=color, alpha=0.25, label=label)
band(datetime(2026,12,29,15,17), 1, "green", "足付温泉の入り時（干潮±1時間）")
band(datetime(2026,12,29,20,51), 1.25, "red", "地鉈温泉の入り時（満潮±1.25時間）")
band(datetime(2026,12,30,10,5), 1.25, "red", None)
sr = datetime(2026,12,30,6,48)
ax.axvline(sr, color="orange", lw=2.5)
ax.annotate("日の出 12/30 06:48\n（地鉈温泉の予定）", (sr, 0.55), color="#b45309",
            fontsize=10.5, ha="left", fontweight="bold")
ax.axvspan(datetime(2026,12,29,14,30), datetime(2026,12,29,15,30), color="green", alpha=0.5)
ax.annotate("予定：足付温泉\n12/29 14:30", (datetime(2026,12,29,14,30), 0.78), fontsize=10)
ax.set_ylabel("相対潮位（近似・満潮=1、干潮=0）")
ax.set_title("式根島の潮位と温泉の入り時（2026-12-29〜30・近似）")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d %H:%M"))
ax.grid(alpha=0.3); ax.legend(fontsize=10, loc="upper left")
fig.autofmt_xdate()
finish(fig, "fig06_tide_timeline.png",
       "注：満干時刻（既存調査値）を余弦補間した近似曲線。公式潮位表ではない。入り時は観光協会案内の目安")

# fig07 建物分布
pts = json.load(open(os.path.join(OUT, "osm_buildings.json")))
lon = np.array([p[0] for p in pts]); lat = np.array([p[1] for p in pts])
fig, ax = map_ax((9.5, 7.5))
ax.imshow(hill, cmap="gray", extent=extent, origin="upper")
ax.scatter(lon, lat, s=9, color="red", alpha=0.75, label=f"OSM建物（{len(pts):,}件）")
ax.legend(fontsize=11, loc="lower left")
ax.set_title("式根島の建物分布（OpenStreetMap）\n東半分の標高20〜50 mに81.3％が集まる")
finish(fig, "fig07_buildings.png", SRC_OSM)

# fig08 最近隣距離（建物中心点から再計算）
x = (lon-lon.mean())*111320*math.cos(math.radians(34.325)); y = (lat-lat.mean())*110540
nn = np.empty(len(x))
for i in range(len(x)):
    d = np.hypot(x-x[i], y-y[i]); d[i] = np.inf; nn[i] = d.min()
fig, ax = plt.subplots(figsize=(9, 5))
ax.hist(nn, bins=np.arange(0, 105, 5), color="darkred", alpha=0.78, edgecolor="white")
ax.axvline(np.median(nn), color="black", ls="--", lw=2, label=f"中央値 {np.median(nn):.1f} m")
ax.set_xlabel("最も近い建物までの距離（m）"); ax.set_ylabel("建物数"); ax.legend(fontsize=11)
ax.set_title("建物の最近隣距離（OSM建物中心点）\n島全体では面状でも、建物同士は意外に密")
finish(fig, "fig08_nn_distance.png", SRC_OSM.replace("／陰影は国土地理院DEM", ""))
print("done")
