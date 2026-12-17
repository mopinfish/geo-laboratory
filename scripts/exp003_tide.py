#!/usr/bin/env python3
"""exp003 潮位タイムライン（近似）
野伏港の満潮・干潮時刻（釣りサイト潮見表由来、2026-12-17取得の既存調査値）を
余弦補間した近似曲線。公式の潮位表ではないため、時刻の目安として使う。
12/29 満潮09:33 干潮15:17 満潮20:51 / 12/30 干潮03:24 満潮10:05
日の出 12/30 06:48頃。
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime, timedelta

OUT = os.path.expanduser("~/workspace/goals/12-28-30/exp003/figures")
# (時刻, 相対潮位 満=1 干=0) 近似
extrema = [
    (datetime(2026,12,29,3,0), 0.0),
    (datetime(2026,12,29,9,33), 1.0),
    (datetime(2026,12,29,15,17), 0.0),
    (datetime(2026,12,29,20,51), 1.0),
    (datetime(2026,12,30,3,24), 0.0),
    (datetime(2026,12,30,10,5), 1.0),
    (datetime(2026,12,30,16,30), 0.0),
]
ts, vs = [], []
for (t0, v0), (t1, v1) in zip(extrema[:-1], extrema[1:]):
    n = int((t1-t0).total_seconds()//600)
    for i in range(n):
        f = i/n
        ts.append(t0 + (t1-t0)*f)
        vs.append(v0 + (v1-v0)*(1-np.cos(np.pi*f))/2)
fig, ax = plt.subplots(figsize=(11, 4.8))
ax.plot(ts, vs, color="steelblue", lw=2)
ax.fill_between(ts, vs, alpha=.15)
for t, v in extrema[1:-1]:
    ax.plot(t, v, "o", color="navy")
    ax.annotate(f"{'high' if v==1 else 'low'} {t:%m/%d %H:%M}", (t, v),
                textcoords="offset points", xytext=(0, 10 if v==1 else -18), ha="center", fontsize=8)
# 入浴適時間帯（観光協会: 地鉈=満潮前後1〜1.5h、足付=干潮前後1h）
def band(center, hours, color, label):
    ax.axvspan(center-timedelta(hours=hours), center+timedelta(hours=hours), color=color, alpha=.25, label=label)
band(datetime(2026,12,29,15,17), 1, "green", "Ashitsuki window (low tide +-1h)")
band(datetime(2026,12,29,20,51), 1.25, "red", "Jinata window (high tide +-1.25h)")
band(datetime(2026,12,30,10,5), 1.25, "red", None)
sunrise = datetime(2026,12,30,6,48)
ax.axvline(sunrise, color="orange", lw=2.5)
ax.annotate("sunrise 12/30 06:48\n(Jinata visit)", (sunrise, 0.55), color="darkorange", fontsize=9, ha="left")
ax.axvspan(datetime(2026,12,29,14,30), datetime(2026,12,29,15,30), color="green", alpha=.5)
ax.annotate("plan: Ashitsuki\n12/29 14:30", (datetime(2026,12,29,14,30), 0.75), fontsize=8)
ax.set_ylabel("Relative tide level (approx.)")
ax.set_title("Shikinejima tide timeline 2026-12-29 to 30 (approx., cosine interpolation of high/low times)")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d %H:%M"))
ax.grid(alpha=.3); ax.legend(fontsize=8, loc="upper left")
fig.autofmt_xdate(); fig.tight_layout()
fig.savefig(f"{OUT}/fig06_tide_timeline.png", dpi=180)
print("saved fig06")
