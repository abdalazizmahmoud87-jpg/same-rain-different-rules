"""Download the public map layers used by make_map.py (Fig. 1) into ./gisdata.
Sources: Natural Earth 1:10m (public domain) and US county boundaries derived from
US Census Bureau cartographic boundary files (plotly/datasets)."""
import os, urllib.request
os.makedirs("gisdata", exist_ok=True)
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
files = {
    "ne_10m_admin_2_counties.json": NE + "ne_10m_admin_2_counties.geojson",
    "ne_10m_urban_areas.json": NE + "ne_10m_urban_areas.geojson",
    "ne_10m_roads.json": NE + "ne_10m_roads.geojson",
    "ne_10m_rivers_north_america.json": NE + "ne_10m_rivers_north_america.geojson",
    "rivers.json": NE + "ne_10m_rivers_lake_centerlines.geojson",
    "counties.json": "https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json",
}
for name, url in files.items():
    print("downloading", name); urllib.request.urlretrieve(url, os.path.join("gisdata", name))
print("done")
