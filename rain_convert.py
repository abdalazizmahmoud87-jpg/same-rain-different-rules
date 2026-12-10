"""Convert a downloaded hourly-precipitation CSV to SWMM user format (STL YYYY MM DD HH 00 depth_in).
Handles:
  * NOAA NCEI Climate Data Online 'Precipitation Hourly' CSV (columns DATE, HPCP; 999.99 = missing)
  * Iowa Environmental Mesonet ASOS CSV (columns station, valid, p01i; 'M' missing, 'T' trace)
Usage: python3 rain_convert.py <in.csv> <out.dat>
Prints record length, missing fraction and annual totals so gaps can be judged before running SWMM."""
import sys
import pandas as pd

src, dst = sys.argv[1:3]
df = pd.read_csv(src, low_memory=False, comment="#")
cols = {c.lower(): c for c in df.columns}
if "hpcp" in cols:                                   # NCEI CDO
    t = pd.to_datetime(df[cols["date"]], errors="coerce")
    p = pd.to_numeric(df[cols["hpcp"]], errors="coerce")
    p[(p >= 999) | (p < 0)] = float("nan")
    s = pd.Series(p.values, index=t).dropna()
    s.index = s.index - pd.Timedelta(hours=1)        # CDO stamps the END of the hour
elif "p01i" in cols:                                 # IEM ASOS (METAR hourly precip, routine report ~:51-:54)
    t = pd.to_datetime(df[cols["valid"]], errors="coerce")
    p = df[cols["p01i"]].astype(str).str.strip().replace({"T": "0.0001", "M": None})
    s = pd.Series(pd.to_numeric(p, errors="coerce").values, index=t).dropna()
    # routine hourly report (~:51-:56, accumulation over the past hour); the 1991-mid-1996 archive
    # is stamped on the hour (:00) and holds the preceding hour's total
    routine = (s.index.minute >= 50) & (s.index.minute <= 56)
    onhour = (s.index.minute == 0) & (s.index < pd.Timestamp("1996-08-01"))
    s0 = s[onhour]; s0.index = s0.index - pd.Timedelta(hours=1)
    s1 = s[routine]; s1.index = s1.index.floor("h")
    s = pd.concat([s0, s1])
else:
    sys.exit(f"unrecognized columns: {list(df.columns)}")

s = s.groupby(level=0).max()                         # one value per hour
full = pd.date_range(s.index.min().floor("D"), s.index.max().ceil("D"), freq="h")
print(f"record {full[0]:%Y-%m-%d} to {full[-1]:%Y-%m-%d}; hours with a report: "
      f"{len(s) / len(full) * 100:.1f}% (dry hours may be unreported in CDO files)")
ann = s.groupby(s.index.year).sum()
print("annual totals (in):", ", ".join(f"{y}:{v:.1f}" for y, v in ann.items()))
wet = s[s > 0]
with open(dst, "w") as f:
    for ts, v in wet.items():
        f.write(f"STL {ts.year} {ts.month:02d} {ts.day:02d} {ts.hour:02d} 00 {v:.3f}\n")
print(f"wrote {len(wet)} wet hours to {dst}")
