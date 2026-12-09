"""
PILAR 2 - DATA MINING (K-MEANS CLUSTERING)
Mengelompokkan vendor pernikahan per kota & kategori berdasarkan kelas harga,
kapasitas tamu, dan rating ke dalam 3 klaster: Hemat, Seimbang, dan Optimal.
"""

import os
import sqlite3
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DB_PATH = os.path.join(BASE_DIR, "database", "temuvendor.db")
PROCESSED_CSV = os.path.join(BASE_DIR, "data", "processed", "vendors_clean.csv")

CLUSTER_LABELS = ["Hemat", "Seimbang", "Optimal"]


def run_vendor_clustering(db_path: str = DB_PATH) -> pd.DataFrame:
    """Melatih K-Means Clustering (k=3) per kelompok (kota, kategori) dan memperbarui database."""
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query("SELECT * FROM vendors", conn)

    if df.empty:
        conn.close()
        return df

    # Jalankan K-Means untuk tiap kombinasi kota & kategori
    for (kota, kategori), group in df.groupby(["kota", "kategori"]):
        idx = group.index
        if len(group) < 3:
            # Jika data di kelompok < 3, urutkan langsung berdasarkan harga
            order = group["harga"].argsort()
            for rank_pos, row_i in enumerate(idx[order]):
                df.loc[row_i, "klaster_harga"] = CLUSTER_LABELS[min(rank_pos, 2)]
            continue

        features = group[["harga", "kapasitas_maks", "rating"]].copy()
        scaler = StandardScaler()
        x_scaled = scaler.fit_transform(features)

        kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
        raw_labels = kmeans.fit_predict(x_scaled)

        # Urutkan label klaster berdasarkan rata-rata harga (terendah -> Hemat, tertinggi -> Optimal)
        temp = group.copy()
        temp["raw_cluster"] = raw_labels
        cluster_price_order = (
            temp.groupby("raw_cluster")["harga"]
            .mean()
            .sort_values()
            .index.tolist()
        )
        mapping = {cid: CLUSTER_LABELS[rank] for rank, cid in enumerate(cluster_price_order)}
        df.loc[idx, "klaster_harga"] = [mapping[c] for c in raw_labels]

    # Simpan hasil klaster kembali ke SQLite & CSV
    cur = conn.cursor()
    for _, row in df.iterrows():
        cur.execute(
            "UPDATE vendors SET klaster_harga = ? WHERE vendor_id = ?",
            (row["klaster_harga"], int(row["vendor_id"])),
        )
    conn.commit()
    conn.close()

    df.to_csv(PROCESSED_CSV, index=False, encoding="utf-8")
    return df


if __name__ == "__main__":
    df_clustered = run_vendor_clustering()
    print("[CLUSTERING SELESAI] Distribusi Klaster Vendor Pernikahan:")
    print(df_clustered.groupby(["kota", "klaster_harga"]).size().unstack(fill_value=0))
