"""Map atlas levels for the Honey War (Mercator, north up)."""
MAP = dict(
    levels=[
        dict(name="usa",     lon0=-112.0, lon1=-64.0, lat0=18.0, lat1=52.0, px=4096, coast="h", detail=0.0),
        dict(name="midwest", lon0=-99.0,  lon1=-86.0, lat0=36.0, lat1=44.5, px=4608, coast="h", detail=0.02),
        dict(name="border",  lon0=-96.4,  lon1=-90.8, lat0=39.85, lat1=41.35, px=4096, coast="f", detail=0.03),
    ],
    shallow_km=4.0,
    lon_center=-92.0,
)
