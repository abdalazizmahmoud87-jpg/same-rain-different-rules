"""Extra pond runs: MSD pond volume vs credited runoff-reduction volume (tipping-point curve)."""
import sys, json
from multiprocessing import Pool
sys.path.insert(0, ".")
import gi
WQV = gi.WQV
JOBS = {f"MSD|rr{f:.2f}": ("MSD", 80, f * WQV) for f in (0.75, 1.0, 1.5, 2.0, 2.5)}
JOBS["MSD|amend_rr1.00"] = ("MSD", 74, WQV)
if __name__ == "__main__":
    out = json.load(open("gi_ponds.json"))
    with Pool(2) as p:
        for name, rec in p.imap_unordered(gi.run, JOBS.items()):
            out[name] = rec
            print(name, round(rec["rr_cf"]), round(rec["storage_cf"]), flush=True)
    json.dump(out, open("gi_ponds.json", "w"), indent=1)
