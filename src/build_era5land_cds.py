"""Build the Task-2 district-by-month dataset for coastal SW Bangladesh, 2021 —
EXACT SPEC: climate from ERA5-Land monthly means via the Copernicus CDS.

Pipeline:
  boundaries  : HDX COD-AB ADM2 (CKAN API)
  land cover  : ESA WorldCover 2021 v200, 10 m (public S3)            -> cropland/tree/built/mangrove %
  population  : WorldPop 2021 constrained 1 km R2025A (direct)        -> density
  climate     : ERA5-Land monthly means, 0.1 deg, via Copernicus CDS  -> rainfall / temp / topsoil moisture
Outputs (./outputs): dataset CSV, GeoPackage, result tables, results_summary.json, chart, map.

Requires a free Copernicus CDS account:
  1. Register at https://cds.climate.copernicus.eu and sign in.
  2. On the dataset page "ERA5-Land monthly averaged data from 1950 to present",
     open the "Download" tab and accept the licence (Terms of use) once.
  3. Put your Personal Access Token in  %USERPROFILE%\\.cdsapirc :
        url: https://cds.climate.copernicus.eu/api
        key: <your-personal-access-token>

Run from the repo root:  python src/build_era5land_cds.py
Dependencies: requirements.txt  (adds cdsapi, netcdf4).
"""
import os, io, json, glob, zipfile, time, warnings, calendar
from collections import Counter
import numpy as np, pandas as pd, geopandas as gpd, requests, xarray as xr
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib import colors
from rasterstats import zonal_stats
from shapely.geometry import box as shpbox
from scipy.stats import pearsonr
import cdsapi
warnings.filterwarnings("ignore")
t0 = time.time()
def log(*a): print(f"[{time.time()-t0:6.1f}s]", *a, flush=True)

YEAR = 2021
DISTRICTS = ["Satkhira", "Khulna", "Bagerhat", "Pirojpur", "Barguna", "Patuakhali"]
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
WGS84, AREA_CRS = 4326, 32645
NORTH, WEST, SOUTH, EAST = 23.4, 88.6, 21.2, 91.2        # AOI bounding box
OUT = "outputs"; DATA = "data"
os.makedirs(OUT, exist_ok=True); os.makedirs(DATA, exist_ok=True)

def fetch(url, path, timeout=600):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        log("download", os.path.basename(path)); r = requests.get(url, timeout=timeout)
        r.raise_for_status(); open(path, "wb").write(r.content)
    return path

# ----------------------------------------------------------------- 1. boundaries
log("boundaries (HDX COD-AB ADM2)")
meta = requests.get("https://data.humdata.org/api/3/action/package_show?id=cod-ab-bgd",
                    timeout=120).json()["result"]
shp_url = next(r["download_url"] for r in meta["resources"] if r["format"].upper() == "SHP")
zipfile.ZipFile(fetch(shp_url, f"{DATA}/bgd_adm.shp.zip")).extractall(f"{DATA}/bgd_adm")
adm2_shp = [f for f in glob.glob(f"{DATA}/bgd_adm/**/*.shp", recursive=True)
            if "admin2" in f.lower() or "adm2" in f.lower()][0]
adm2 = gpd.read_file(adm2_shp).to_crs(WGS84)
ncol = [c for c in adm2.columns if c.lower() in ("adm2_name", "adm2_en", "admin2name")][0]
adm2[ncol] = adm2[ncol].astype(str).str.strip()
aoi = (adm2[adm2[ncol].isin(DISTRICTS)].rename(columns={ncol: "district"})
       [["district", "geometry"]].dissolve("district", as_index=False))
assert len(aoi) == 6, sorted(aoi.district)
aoi["area_km2"] = aoi.to_crs(AREA_CRS).area / 1e6
aoi = aoi.sort_values("district").reset_index(drop=True)
aoi.to_file(f"{OUT}/aoi_districts.gpkg", layer="districts", driver="GPKG")

# ----------------------------------------------------------------- 2. WorldCover (S3, 10 m)
log("ESA WorldCover 2021 (10 m, S3)")
WC = ("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
      "ESA_WorldCover_10m_2021_v200_{}_Map.tif")
tiles = [fetch(WC.format(t), f"{DATA}/wc_{t}.tif") for t in ("N21E087", "N21E090")]
cnt = {d: Counter() for d in aoi.district}
for tif in tiles:
    for d, c in zip(aoi.district, zonal_stats(list(aoi.geometry), tif, categorical=True, nodata=0)):
        if c: cnt[d].update({int(k): int(v) for k, v in c.items() if int(k) != 0})
lc = pd.DataFrame([{"district": d,
                    "cropland_pct": 100*cnt[d].get(40,0)/sum(cnt[d].values()),
                    "tree_pct":     100*cnt[d].get(10,0)/sum(cnt[d].values()),
                    "builtup_pct":  100*cnt[d].get(50,0)/sum(cnt[d].values()),
                    "mangrove_pct": 100*cnt[d].get(95,0)/sum(cnt[d].values())} for d in aoi.district])

# ----------------------------------------------------------------- 3. WorldPop (1 km)
log("WorldPop 2021 constrained 1 km")
pop_url = (f"https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/{YEAR}/BGD/v1/"
           f"1km_ua/constrained/bgd_pop_{YEAR}_CN_1km_R2025A_UA_v1.tif")
pop_tif = fetch(pop_url, f"{DATA}/bgd_pop_{YEAR}_1km.tif")
pop = aoi[["district", "area_km2"]].copy()
pop["population"]  = [s["sum"] for s in zonal_stats(list(aoi.geometry), pop_tif, stats=["sum"])]
pop["pop_density"] = pop["population"] / pop["area_km2"]
lc = lc.merge(pop[["district","area_km2","population","pop_density"]], on="district")
lc.round(3).to_csv(f"{OUT}/landcover_pop_annual.csv", index=False)

# ----------------------------------------------------------------- 4. ERA5-Land climate (CDS)
log("ERA5-Land monthly means via Copernicus CDS")
ncfile = f"{DATA}/era5land_monthly_{YEAR}.nc"
if not os.path.exists(ncfile) or os.path.getsize(ncfile) == 0:
    c = cdsapi.Client()
    c.retrieve("reanalysis-era5-land-monthly-means", {
        "product_type": "monthly_averaged_reanalysis",
        "variable": ["2m_temperature", "total_precipitation", "volumetric_soil_water_layer_1"],
        "year": str(YEAR),
        "month": [f"{m:02d}" for m in range(1, 13)],
        "time": "00:00",
        "area": [NORTH, WEST, SOUTH, EAST],      # N, W, S, E
        "data_format": "netcdf",
        "download_format": "unarchived",
    }, ncfile)

ds = xr.open_dataset(ncfile)
for d in ("number", "expver"):                    # drop singleton extras if present
    if d in ds.dims: ds = ds.isel({d: 0})
tname = "valid_time" if "valid_time" in ds.coords else "time"
lat = ds.latitude.values; lon = ds.longitude.values
res = round(abs(float(lat[1]-lat[0])), 3)         # 0.1 deg
log(f"  ERA5-Land grid {len(lat)}x{len(lon)} cells, res={res} deg")

grid = gpd.GeoDataFrame([{"lat": float(la), "lon": float(lo),
                          "geometry": shpbox(lo-res/2, la-res/2, lo+res/2, la+res/2)}
                         for la in lat for lo in lon], crs=WGS84)
inter = gpd.overlay(grid, aoi[["district", "geometry"]], how="intersection")
inter["w"] = inter.to_crs(AREA_CRS).area
inter["key"] = list(zip(inter.lat.round(3), inter.lon.round(3)))

def zonal(vals2d):
    lut = {(round(float(lat[i]),3), round(float(lon[j]),3)): float(vals2d[i, j])
           for i in range(len(lat)) for j in range(len(lon))}
    tmp = inter.assign(val=inter["key"].map(lut)).dropna(subset=["val"])   # ERA5-Land masks ocean (NaN)
    return tmp.groupby("district").apply(lambda d: np.average(d.val, weights=d.w)).to_dict()

crows = []
for m in range(1, 13):
    sub = ds.sel({tname: ds[tname].dt.month == m})
    if sub[tname].size != 1:
        sub = sub.isel({tname: 0})
    sub = sub.squeeze()
    days = calendar.monthrange(YEAR, m)[1]
    pr2d = (sub["tp"].values * days * 1000.0)     # mean daily accum (m) -> monthly total (mm)
    tt2d = (sub["t2m"].values - 273.15)
    sw2d = sub["swvl1"].values
    rz, tz, sz = zonal(pr2d), zonal(tt2d), zonal(sw2d)
    for d in rz:
        crows.append({"district": d, "month": m, "rain_mm": rz[d], "t2m_C": tz[d], "swvl1": sz[d]})
    log(f"  month {m:2d} rain_mean={np.nanmean(pr2d):.1f}mm t2m={np.nanmean(tt2d):.1f}C")
clim = pd.DataFrame(crows)
clim.round(3).to_csv(f"{OUT}/era5land_monthly_district.csv", index=False)

# ----------------------------------------------------------------- 5. assemble + validate
df = clim.merge(lc, on="district")
df["year"] = YEAR; df["month_name"] = df["month"].map(lambda m: MONTHS[m-1])
neg = int((df["rain_mm"] < 0).sum()); df["rain_mm"] = df["rain_mm"].clip(lower=0)
df = df[["district","year","month","month_name","rain_mm","t2m_C","swvl1","cropland_pct",
         "tree_pct","builtup_pct","mangrove_pct","population","pop_density","area_km2"]]
df = df.sort_values(["district","month"]).reset_index(drop=True)
checks = {
 "row_count_is_72": len(df)==72,
 "each_district_12_months": bool((df.groupby("district").size()==12).all()),
 "no_missing_values": int(df[["rain_mm","t2m_C","swvl1","cropland_pct","tree_pct","pop_density"]].isna().sum().sum())==0,
 "negative_rain_clamped": neg,
 "temp_range_10_40C": bool(df["t2m_C"].between(10,40).all()),
 "soil_moist_0_1": bool(df["swvl1"].between(0,1).all()),
 "pct_sum_le_100": bool((df[["cropland_pct","tree_pct","builtup_pct","mangrove_pct"]].sum(axis=1)<=100.5).all()),
 "annual_rain_1000_3500mm": bool(df.groupby("district")["rain_mm"].sum().between(1000,3500).all()),
}
log("VALIDATION " + json.dumps(checks))
df.to_csv(f"{OUT}/dataset_rainfall_agri_sw_bgd_{YEAR}.csv", index=False)

# ----------------------------------------------------------------- 6. analysis
annual = df.groupby("district").agg(
    annual_rain_mm=("rain_mm","sum"), mean_t2m_C=("t2m_C","mean"), mean_swvl1=("swvl1","mean"),
    cropland_pct=("cropland_pct","first"), tree_pct=("tree_pct","first"),
    pop_density=("pop_density","first")).reset_index()
rank_rain = annual.sort_values("annual_rain_mm", ascending=False)[["district","annual_rain_mm"]]
rank_crop = annual.sort_values("cropland_pct", ascending=False)[["district","cropland_pct"]]
r_crop,p_crop = pearsonr(annual.annual_rain_mm, annual.cropland_pct)
r_soil,p_soil = pearsonr(annual.annual_rain_mm, annual.mean_swvl1)
jfm  = df[df.month.isin([1,2,3])].groupby("district").agg(rain_JFM=("rain_mm","mean"), swvl1_JFM=("swvl1","mean"))
jjas = df[df.month.isin([6,7,8,9])].groupby("district").agg(rain_JJAS=("rain_mm","mean"), swvl1_JJAS=("swvl1","mean"))
seas = jfm.join(jjas).reset_index()
seas["d_rain"]=seas.rain_JJAS-seas.rain_JFM; seas["d_swvl1"]=seas.swvl1_JJAS-seas.swvl1_JFM
big_r, big_s = seas.loc[seas.d_rain.idxmax()], seas.loc[seas.d_swvl1.idxmax()]
annual.round(3).to_csv(f"{OUT}/annual_summary.csv", index=False)
seas.round(3).to_csv(f"{OUT}/seasonal_change.csv", index=False)
json.dump({"rank_annual_rainfall":[[d,round(v)] for d,v in rank_rain.values],
           "rank_cropland_pct":[[d,round(v,2)] for d,v in rank_crop.values],
           "pearson_rain_cropland":{"r":round(r_crop,3),"p":round(p_crop,3)},
           "pearson_rain_soilmoist":{"r":round(r_soil,3),"p":round(p_soil,3)},
           "largest_rain_change":{"district":big_r.district,"delta_mm_per_month":round(big_r.d_rain,1)},
           "largest_soil_change":{"district":big_s.district,"delta_m3m3":round(big_s.d_swvl1,3)},
           "season_means":{"rain_JFM":round(seas.rain_JFM.mean(),1),"rain_JJAS":round(seas.rain_JJAS.mean(),1),
                           "swvl1_JFM":round(seas.swvl1_JFM.mean(),3),"swvl1_JJAS":round(seas.swvl1_JJAS.mean(),3)}},
          open(f"{OUT}/results_summary.json","w"), indent=2)

# ----------------------------------------------------------------- 7. figures
fig, ax = plt.subplots(figsize=(9,5))
for d in DISTRICTS:
    sdf = df[df.district==d].sort_values("month"); ax.plot(sdf.month, sdf.rain_mm, marker="o", lw=1.8, label=d)
ax.set_xticks(range(1,13)); ax.set_xticklabels(MONTHS); ax.set_xlabel("Month (2021)"); ax.set_ylabel("Rainfall (mm)")
ax.set_title("Monthly rainfall by district, coastal SW Bangladesh, 2021 (ERA5-Land)"); ax.grid(alpha=.3); ax.legend(ncol=2, fontsize=9)
fig.tight_layout(); fig.savefig(f"{OUT}/fig_monthly_rainfall.png", dpi=300); plt.close(fig)

gmap = aoi.merge(annual, on="district")
vmin, vmax = gmap.annual_rain_mm.min(), gmap.annual_rain_mm.max()
norm = colors.Normalize(vmin=vmin, vmax=vmax); cmap = plt.get_cmap("YlGnBu")
fig, ax = plt.subplots(figsize=(7,7))
gmap.plot(column="annual_rain_mm", cmap="YlGnBu", legend=True, edgecolor="black", lw=.6, ax=ax,
          legend_kwds={"label":"Annual rainfall (mm)","shrink":.6}, vmin=vmin, vmax=vmax)
for _, r in gmap.iterrows():
    c = r.geometry.representative_point(); rgba = cmap(norm(r.annual_rain_mm))
    lum = 0.299*rgba[0] + 0.587*rgba[1] + 0.114*rgba[2]
    txt, halo = ("white","black") if lum < 0.5 else ("black","white")
    ax.annotate(f"{r.district}\n{r.annual_rain_mm:.0f}", (c.x,c.y), ha="center", va="center",
                fontsize=9, fontweight="bold", color=txt,
                path_effects=[pe.withStroke(linewidth=2.2, foreground=halo)])
ax.set_title("Annual rainfall by district, 2021"); ax.axis("off")
fig.tight_layout(); fig.savefig(f"{OUT}/fig_annual_rainfall_map.png", dpi=300); plt.close(fig)
gmap.to_file(f"{OUT}/aoi_districts.gpkg", layer="districts_annual", driver="GPKG")
log("DONE — ERA5-Land outputs written to ./outputs")
