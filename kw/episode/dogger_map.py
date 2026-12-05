"""Realistic terrain atlas for Dogger Bank 1904 (Mercator, north up). No political borders (1904 differs)."""
MAP = dict(
    style="real",
    sea="#0e2f55",
    levels=[
        dict(name="world",    lon0=-30.0, lon1=155.0, lat0=-58.0, lat1=80.0, px=6144, coast="h"),
        dict(name="europe",   lon0=-16.0, lon1=34.0,  lat0=34.0,  lat1=63.0, px=5120, coast="h"),
        dict(name="northsea", lon0=-4.5,  lon1=10.5,  lat0=50.5,  lat1=58.8, px=5120, coast="f"),
        dict(name="dogger",   lon0=-0.8,  lon1=4.6,   lat0=53.3,  lat1=56.0, px=4096, coast="f"),
        dict(name="humber",   lon0=-1.25, lon1=0.45,  lat0=53.40, lat1=54.05, px=4096, coast="f"),
        dict(name="africa",   lon0=0.0,   lon1=75.0,  lat0=-42.0, lat1=22.0, px=5120, coast="h"),
        dict(name="madag",    lon0=38.0,  lon1=54.0,  lat0=-27.5, lat1=-9.0, px=4096, coast="f"),
        dict(name="asia",     lon0=98.0,  lon1=146.0, lat0=4.0,   lat1=46.0, px=5120, coast="h"),
        dict(name="yellowsea",lon0=116.5, lon1=128.5, lat0=33.0, lat1=42.5, px=4096, coast="f"),
        dict(name="baltic", lon0=8.0, lon1=25.5, lat0=53.0, lat1=60.0, px=4096, coast="f"),
        dict(name="britain", lon0=-11.0, lon1=3.0, lat0=49.5, lat1=59.5, px=4096, coast="f"),
        dict(name="biscay", lon0=-12.0, lon1=0.0, lat0=41.0, lat1=51.0, px=4096, coast="f"),
        dict(name="tsushima", lon0=126.5, lon1=132.5, lat0=32.3,  lat1=36.2, px=4096, coast="f"),
    ],
    lon_center=60.0,
)
