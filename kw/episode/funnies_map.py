"""Realistic terrain atlas for Hobart's Funnies (Mercator, north up). No political borders drawn."""
MAP = dict(
    style="real",
    sea="#0e2f55",
    levels=[
        dict(name="europe",   lon0=-14.0, lon1=32.0, lat0=38.0, lat1=72.0, px=5120, coast="h"),
        dict(name="channel",  lon0=-6.5,  lon1=3.5,  lat0=47.8, lat1=52.8, px=4096, coast="f", water_zmax=7),
        dict(name="normandy", lon0=-1.75, lon1=0.75, lat0=49.05, lat1=49.75, px=4096, coast="f", water_zmax=8),
    ],
    lon_center=10.0,
)
