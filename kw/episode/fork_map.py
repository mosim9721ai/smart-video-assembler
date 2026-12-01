"""Map atlas levels for Operation Fork (Mercator, north up). px = image width."""
MAP = dict(
    levels=[
        dict(name="atl",  lon0=-96.0, lon1=36.0,  lat0=14.0,  lat1=82.5,  px=5120, coast="h", detail=0.0),
        dict(name="nwe",  lon0=-34.0, lon1=24.0,  lat0=46.0,  lat1=70.5,  px=6144, coast="h", detail=0.0),
        dict(name="ice",  lon0=-25.5, lon1=-12.0, lat0=62.6,  lat1=67.4,  px=5120, coast="f", detail=0.04),
        dict(name="faxa", lon0=-24.4, lon1=-20.6, lat0=63.55, lat1=64.95, px=4096, coast="f", detail=0.045),
        dict(name="rvk",  lon0=-22.65,lon1=-21.25,lat0=63.95, lat1=64.45, px=4096, coast="f", detail=0.05),
    ],
    shallow_km=5.0,
)
