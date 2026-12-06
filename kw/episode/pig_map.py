"""Realistic terrain atlas for The Pig War 1859 (Mercator, north up). No political borders (1859 differs)."""
MAP = dict(
    style="real",
    sea="#0e2f55",
    levels=[
        dict(name="atlantic", lon0=-140.0, lon1=35.0,   lat0=-5.0,  lat1=74.0,  px=6144, coast="h"),
        dict(name="pacnw",    lon0=-132.0, lon1=-114.0, lat0=43.5,  lat1=53.5,  px=5120, coast="f", water_zmax=7),
        dict(name="salish",   lon0=-125.4, lon1=-121.6, lat0=47.3,  lat1=49.6,  px=5120, coast="f", water_zmax=8),
        dict(name="sanjuans", lon0=-123.62, lon1=-122.48, lat0=48.28, lat1=48.88, px=4096, coast="f", zmax=13, water_zmax=8, water_sigma=6.0),
        dict(name="sji",      lon0=-123.27, lon1=-122.89, lat0=48.41, lat1=48.67, px=4096, coast="f", zmax=14, water_zmax=8, water_sigma=10.0),
    ],
    lon_center=-60.0,
)
