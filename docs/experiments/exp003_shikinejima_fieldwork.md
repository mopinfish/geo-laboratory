# exp003_shikinejima_fieldwork.ipynb — 式根島フィールドワーク分析

## 概要

式根島（東京都新島村）を対象に、地形・地質・水を主軸として事前分析を行い、現地観察（2026-12-29〜30予定）で検証する実験。国土地理院DEMによる地形解析、文献による地質・水の整理、潮位と温泉の関係、OpenStreetMapによる建物分布・到達圏・viewshed・POI監査を含む。

実験計画書: `docs/plans/exp003_shikinejima_fieldwork.md`

## 重要な設定定数

```python
# DEM: 国土地理院 標高タイル dem5a_png, z15
# 対象範囲: lon 139.185-139.242, lat 34.308-34.342（切り抜き後 lat<=34.340）
# 到達圏: 徒歩 4 km/h、自転車 12 km/h（電動アシスト想定、勾配無視）
# viewshed: 神引展望台OSMノード (34.32588, 139.20393)、目線高 1.6 m
# 潮位: 満干時刻の余弦補間による近似（公式潮位表ではない）
```

## 主要クラス・関数

| スクリプト | 内容 |
|-----------|------|
| `scripts/exp003_terrain.py` | DEM取得、陰影起伏・標高段彩・傾斜・断面・標高統計 |
| `scripts/exp003_tide.py` | 潮位タイムライン（近似） |
| `scripts/exp003_settlement.py` | OSM建物分布、最近隣距離、標高帯別分布 |
| `scripts/exp003_figures_ja.py` | fig01-08の日本語ラベル再生成 |
| `scripts/exp003_isochrone_viewshed_poi.py` | 到達圏、viewshed、POI監査 |

## 処理フロー

```
DEM取得 -> 地形図・統計 -> 地質・水の文献整理 -> 潮位タイムライン
OSM取得 -> 建物分布 / 道路ネットワーク到達圏 / POI監査
DEM + 展望台座標 -> viewshed
-> 図表 (docs/results/exp003/) -> レポート (docs/reports/)
-> 現地観察で検証（予定）
```

## 出力ファイル

| ファイル | 内容 |
|---------|------|
| `docs/results/exp003/fig01_hillshade_elevation.png` | 陰影起伏+標高（東西勾配・噴出中心注記） |
| `docs/results/exp003/fig02_elevation.png` | 標高段彩 |
| `docs/results/exp003/fig03_slope.png` | 傾斜 |
| `docs/results/exp003/fig04_profiles.png` | 断面（東西勾配注記） |
| `docs/results/exp003/fig05_elevation_histogram.png` | 標高分布 |
| `docs/results/exp003/fig06_tide_timeline.png` | 潮位タイムライン（近似） |
| `docs/results/exp003/fig07_buildings.png` | 建物分布 |
| `docs/results/exp003/fig08_nn_distance.png` | 最近隣距離 |
| `docs/results/exp003/fig09_isochrone.png` | 徒歩・自転車到達圏 |
| `docs/results/exp003/fig10_viewshed.png` | 神引展望台viewshed |
| `docs/results/exp003/poi_audit.csv` | POI監査表 |

注: 図表PNGはバイナリのため、コネクタ経由では配置できない場合がある。その場合はローカルクローンでスクリプトを実行して生成し、コミットする。

## 結果例

- 陸域約3.74km²、最高107.3m（西部）、標高中央値38.4m、傾斜10度未満は42.8%。東西勾配は溶岩流の履歴として読める。
- 島宿わたなべ（推定位置）から徒歩30分で道路の約93%に到達（勾配無視の計算値）。
- 神引展望台OSMノード位置では可視は陸域の16.5%（観測標高を変えると31.6%）。現地確認が必須。
- POI 244件中 opening_hours は6件（2.5%）、島宿わたなべはOSM未登録。

## 次のステップ

- 現地観察（2026-12-29〜30）で仮説を検証し、レポート第4・5章を追記する
- 図表PNGを `docs/results/exp003/` に配置する
- 公式潮位表での裏取り、地理院地図POIとの比較
