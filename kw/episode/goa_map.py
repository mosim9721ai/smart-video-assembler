"""Flat political map atlas for Goa 1961 (Mercator, north up). Borders: Natural Earth, India point of view.

The 1961 base: East Pakistan in Pakistan's colour; Portugal's empire (Angola, Mozambique, Guinea, Cape Verde,
Sao Tome, Macau, Timor, Goa, Daman, Diu) in Portugal's colour. Goa's change to India is animated at runtime.
"""
PRT_COL = "#3c9d63"
IND_COL = "#f3a43b"

MAP = dict(
    style="flat",
    countries="data/ne/ne_10m_admin_0_countries_ind.geojson",
    palette=dict(
        IND=IND_COL, PRT=PRT_COL, PAK="#b9a6e0", CHN="#e8857a", NPL="#eaa3bf", LKA="#f2d36b", BTN="#f0b866",
        MMR="#c3d88a", AFG="#d9b48f", IRN="#9fcf9a", FRA="#4f86d6", GBR="#e993b5", ESP="#f1cf58", ITA="#8fc66f",
        USA="#6d8fd8", RUS="#b4a5d8", SAU="#e2c27c", OMN="#d7a8d9", CHE="#e2856f", DEU="#d9b48f", MAR="#e59a7c",
        DZA="#9cc47a", BGD="#b9a6e0", TUR="#e8857a", EGY="#efc16b",
    ),
    merge=dict(BGD="PAK", MAC="PRT", TLS="PRT"),
    extras=[
        dict(file="data/ne/ind_admin1.geojson", name="Goa", as_="PRT"),
        # Daman (coastal) and Diu (island); Dadra and Nagar Haveli were already free in 1954
        dict(file="data/ne/ind_admin1.geojson", name="Dadra and Nagar Haveli and Daman and Diu", as_="PRT",
             parts=lambda lon, lat: lon < 72.95),
    ],
    alts=[
        # 1947: British India (today's India, Pakistan and Bangladesh) in Britain's colour, borders between them gone
        dict(name="raj", remap=dict(IND="GBR", PAK="GBR"), levels=["world", "india"]),
        # Dec 1961: Goa, Daman and Diu become India
        dict(name="lib", remap={"@extras": "IND"}, levels=["india", "west", "goa", "vasco"]),
    ],
    sea="#a7c1d1",
    halo="#d5e4ea",
    levels=[
        dict(name="world",  lon0=-25.0, lon1=145.0, lat0=-62.0, lat1=76.0, px=6144, coast="h"),
        dict(name="europe", lon0=-14.0, lon1=34.0,  lat0=33.0,  lat1=60.0, px=4096, coast="h"),
        dict(name="india",  lon0=58.0,  lon1=100.0, lat0=3.0,   lat1=37.0, px=5120, coast="h"),
        dict(name="west",   lon0=68.0,  lon1=80.5,  lat0=12.0,  lat1=24.5, px=5120, coast="f"),
        dict(name="goa",    lon0=72.9,  lon1=75.0,  lat0=14.4,  lat1=16.2, px=4096, coast="f"),
        dict(name="vasco",  lon0=73.55, lon1=74.05, lat0=15.25, lat1=15.62, px=4096, coast="f", px_scale=1.8),
    ],
    lon_center=60.0,
)
