"""Map atlas levels for the Perejil episode (Mercator, north up)."""
MAP = dict(
    levels=[
        dict(name="world",   lon0=-32.0, lon1=66.0, lat0=-24.0, lat1=76.0,  px=4096, coast="h", detail=0.0),
        dict(name="iberia",  lon0=-12.5, lon1=6.5,  lat0=29.5,  lat1=45.5,  px=4608, coast="h", detail=0.0),
        dict(name="strait",  lon0=-6.9,  lon1=-4.5, lat0=35.25, lat1=36.65, px=4096, coast="f", detail=0.04),
        dict(name="perejil", lon0=-5.62, lon1=-5.16, lat0=35.80, lat1=36.02, px=4096, coast="f", detail=0.05),
    ],
    shallow_km=1.5,
    lon_center=-3.0,
)
