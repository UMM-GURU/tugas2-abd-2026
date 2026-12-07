"""Kumpulan query DuckDB + helper Polars untuk dataset Pavana.

Taruh file ini di root repo (sejajar dengan folder data/) dan jalankan dari root:
    python queries.py     -> menjalankan pengecekan di blok __main__ paling bawah
"""
import duckdb
import polars as pl

HOTSPOT = "read_parquet('data/hotspot_kalimantan.parquet')"
PM25_OBS = "read_parquet('data/pm25_observasi_kalimantan.parquet')"
WEATHER = "read_parquet('data/weather_kubu_raya.parquet')"
CAMS = "read_parquet('data/cams_kubu_raya.parquet')"
PRAKIRAAN = "read_parquet('data/prakiraan_cuaca_kalimantan.parquet')"

# Zona waktu untuk memotong tanggal. Ganti ke 'Asia/Pontianak' kalau mau tanggal WIB.
TZ = "UTC"


def _sql(con: duckdb.DuckDBPyConnection, sql: str) -> pl.DataFrame:
    return con.sql(sql).pl()


# ---------------------------------------------------------------- utilitas

def cek_nilai_unik(con, source: str, kolom: str) -> pl.DataFrame:
    """Lihat nilai unik suatu kolom beserta jumlahnya (mis. confidence_class, is_demo)."""
    return _sql(con, f"SELECT {kolom}, COUNT(*) AS n FROM {source} GROUP BY 1 ORDER BY n DESC")


# ---------------------------------------------------------------- hotspot

def hotspot_harian(con, confidence=None) -> pl.DataFrame:
    """Jumlah hotspot dan total FRP per hari se-Kalimantan.

    confidence: list confidence_class yang dipakai, mis. ['h', 'n']. None = semua.
    """
    filt = ""
    if confidence:
        daftar = ",".join(repr(c) for c in confidence)
        filt = f"WHERE confidence_class IN ({daftar})"
    return _sql(con, f"""
        SELECT CAST(acquired_at AT TIME ZONE '{TZ}' AS DATE) AS tanggal,
               COUNT(*) AS n_hotspot,
               ROUND(SUM(frp_mw), 2) AS total_frp_mw
        FROM {HOTSPOT} {filt}
        GROUP BY 1 ORDER BY 1
    """)


def hotspot_bulanan(con) -> pl.DataFrame:
    """Jumlah hotspot per bulan."""
    return _sql(con, f"""
        SELECT date_trunc('month', CAST(acquired_at AT TIME ZONE '{TZ}' AS DATE)) AS bulan,
               COUNT(*) AS n_hotspot
        FROM {HOTSPOT}
        GROUP BY 1 ORDER BY 1
    """)


def hotspot_per_grid(con, res: float = 0.5, top_n: int = 20) -> pl.DataFrame:
    """Pengganti 'per wilayah': grid res x res derajat (0.5 derajat sekitar 55 km)."""
    return _sql(con, f"""
        SELECT FLOOR(lat / {res}) * {res} AS lat_grid,
               FLOOR(lon / {res}) * {res} AS lon_grid,
               COUNT(*) AS n_hotspot,
               ROUND(AVG(frp_mw), 2) AS rata_frp
        FROM {HOTSPOT}
        GROUP BY 1, 2
        ORDER BY n_hotspot DESC
        LIMIT {top_n}
    """)


# ---------------------------------------------------------------- PM2.5 observasi

def pm25_per_stasiun(con) -> pl.DataFrame:
    """Ringkasan PM2.5 observasi per stasiun."""
    return _sql(con, f"""
        SELECT stasiun,
               COUNT(*) AS n,
               ROUND(AVG(pm25_ug_m3), 2) AS rata_pm25,
               ROUND(MAX(pm25_ug_m3), 2) AS maks_pm25
        FROM {PM25_OBS}
        GROUP BY 1 ORDER BY rata_pm25 DESC
    """)


# ---------------------------------------------------------------- cuaca + CAMS

def cuaca_cams_harian(con) -> pl.DataFrame:
    """Gabungan cuaca + CAMS Kubu Raya per hari (join per jam lalu diagregasi)."""
    return _sql(con, f"""
        SELECT CAST(w.valid_at AT TIME ZONE '{TZ}' AS DATE) AS tanggal,
               ROUND(AVG(c.pm25_ug_m3), 2) AS pm25_cams,
               ROUND(AVG(w.temperature_c), 2) AS suhu,
               ROUND(AVG(w.rh_pct), 1) AS rh,
               ROUND(SUM(w.precip_mm), 2) AS hujan_mm,
               ROUND(AVG(w.wind_speed_ms), 2) AS angin_ms,
               ROUND(AVG(w.boundary_layer_height_m), 0) AS pblh
        FROM {WEATHER} w
        JOIN {CAMS} c USING (valid_at)
        GROUP BY 1 ORDER BY 1
    """)


def dataset_harian_kubu_raya(con, radius_deg: float = 1.0) -> pl.DataFrame:
    """Tabel analisis utama: cuaca + CAMS per hari, ditambah hotspot di sekitar Kubu Raya."""
    return _sql(con, f"""
        WITH pusat AS (
            SELECT AVG(lat) AS lat0, AVG(lon) AS lon0 FROM {WEATHER}
        ),
        hs AS (
            SELECT CAST(h.acquired_at AT TIME ZONE '{TZ}' AS DATE) AS tanggal,
                   COUNT(*) AS n_hotspot_sekitar,
                   SUM(h.frp_mw) AS frp_sekitar
            FROM {HOTSPOT} h, pusat p
            WHERE h.lat BETWEEN p.lat0 - {radius_deg} AND p.lat0 + {radius_deg}
              AND h.lon BETWEEN p.lon0 - {radius_deg} AND p.lon0 + {radius_deg}
            GROUP BY 1
        ),
        cw AS (
            SELECT CAST(w.valid_at AT TIME ZONE '{TZ}' AS DATE) AS tanggal,
                   AVG(c.pm25_ug_m3) AS pm25_cams,
                   AVG(w.temperature_c) AS suhu,
                   AVG(w.rh_pct) AS rh,
                   SUM(w.precip_mm) AS hujan_mm,
                   AVG(w.wind_speed_ms) AS angin_ms
            FROM {WEATHER} w
            JOIN {CAMS} c USING (valid_at)
            GROUP BY 1
        )
        SELECT cw.tanggal,
               ROUND(cw.pm25_cams, 2) AS pm25_cams,
               ROUND(cw.suhu, 2) AS suhu,
               ROUND(cw.rh, 1) AS rh,
               ROUND(cw.hujan_mm, 2) AS hujan_mm,
               ROUND(cw.angin_ms, 2) AS angin_ms,
               COALESCE(hs.n_hotspot_sekitar, 0) AS n_hotspot_sekitar,
               ROUND(COALESCE(hs.frp_sekitar, 0), 2) AS frp_sekitar
        FROM cw
        LEFT JOIN hs USING (tanggal)
        ORDER BY cw.tanggal
    """)


# ---------------------------------------------------------------- Polars

def moving_average(df: pl.DataFrame, kolom: str, window: int = 7, urut: str = "tanggal") -> pl.DataFrame:
    """Rata-rata bergerak; data diurutkan dulu berdasarkan kolom `urut`."""
    return (
        df.sort(urut)
          .with_columns(
              pl.col(kolom).rolling_mean(window_size=window).round(2).alias(f"ma_{window}_{kolom}")
          )
    )


def deteksi_outlier_iqr(df: pl.DataFrame, kolom: str, k: float = 1.5) -> pl.DataFrame:
    """Tandai outlier dengan metode IQR di kolom `is_outlier`."""
    q1, q3 = df[kolom].quantile(0.25), df[kolom].quantile(0.75)
    iqr = q3 - q1
    return df.with_columns(
        ((pl.col(kolom) < q1 - k * iqr) | (pl.col(kolom) > q3 + k * iqr)).alias("is_outlier")
    )


# ---------------------------------------------------------------- pengecekan

if __name__ == "__main__":
    con = duckdb.connect()
    pl.Config.set_tbl_rows(50)
    pl.Config.set_tbl_cols(-1)

    TOTAL_HOTSPOT = 1_156_755

    # 1. jumlah hotspot harian harus sama dengan total baris
    hh = hotspot_harian(con)
    assert hh["n_hotspot"].sum() == TOTAL_HOTSPOT, "hotspot_harian tidak cocok dengan total baris"

    # 2. jumlah hotspot bulanan juga harus sama
    assert hotspot_bulanan(con)["n_hotspot"].sum() == TOTAL_HOTSPOT, "hotspot_bulanan tidak cocok"

    # 3. grid tanpa batas harus sama dengan total
    assert hotspot_per_grid(con, top_n=10**9)["n_hotspot"].sum() == TOTAL_HOTSPOT, "hotspot_per_grid tidak cocok"

    # 4. join cuaca + CAMS: jumlah hari kira-kira 24432 / 24
    cc = cuaca_cams_harian(con)
    print("hari cuaca+CAMS:", cc.height, "(harapan sekitar 1018)")

    # 5. pembanding manual tanpa fungsi
    print(con.sql(f"SELECT COUNT(*) AS total_baris FROM {HOTSPOT}").pl())

    # 6. nilai unik yang perlu diketahui
    print(cek_nilai_unik(con, HOTSPOT, "confidence_class"))
    print(cek_nilai_unik(con, PM25_OBS, "is_demo"))
    print(cek_nilai_unik(con, PRAKIRAAN, "is_demo"))

    # 7. rentang waktu
    print(con.sql(f"SELECT MIN(acquired_at) AS awal, MAX(acquired_at) AS akhir FROM {HOTSPOT}").pl())
    print(con.sql(f"SELECT MIN(valid_at) AS awal, MAX(valid_at) AS akhir FROM {WEATHER}").pl())

    # 8. cek mata
    print(hh.head())
    print(pm25_per_stasiun(con))
    ds = dataset_harian_kubu_raya(con)
    print(ds.head(10))
    print(ds.describe())

    print("semua cek lolos")