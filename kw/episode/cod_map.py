"""Map atlas levels for the Cod Wars (Mercator, north up)."""
MAP = dict(
    levels=[
        dict(name="world",   lon0=-180.0, lon1=180.0, lat0=-66.0, lat1=80.0,  px=6144, coast="h", detail=0.0),
        dict(name="natl",    lon0=-85.0,  lon1=30.0,  lat0=28.0,  lat1=78.0,  px=5120, coast="h", detail=0.0),
        dict(name="nordic",  lon0=-42.0,  lon1=8.0,   lat0=50.0,  lat1=73.5,  px=5120, coast="h", detail=0.0),
        dict(name="humber", lon0=-3.4, lon1=2.4, lat0=52.4, lat1=55.2, px=4096, coast="f", detail=0.04),
    dict(name="iceland", lon0=-28.5,  lon1=-9.5,  lat0=62.3,  lat1=67.6,  px=5120, coast="f", detail=0.04),
    ],
    shallow_km=6.0,
    lon_center=-20.0,
)
