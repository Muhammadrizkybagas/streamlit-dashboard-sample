import time
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import text

# -------------------------------
# Konfigurasi halaman Streamlit
# -------------------------------
st.set_page_config(
    page_title="DVDRental Explorer (MySQL)",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🎬 DVDRental Explorer")
st.markdown("Explore database **dvdrental** (MySQL / XAMPP) dengan berbagai visualisasi interaktif menggunakan Streamlit + Plotly.")

# -------------------------------
# Koneksi ke MySQL
# -------------------------------
try:
    conn = st.connection("mysql", type="sql")
    st.success("Koneksi MySQL berhasil!")
except Exception as e:
    st.error(f"Gagal terhubung ke database. Error: {e}")
    st.stop()

# -------------------------------
# Sidebar
# -------------------------------
st.sidebar.header("⚙️ Pengaturan Tampilan")
tabel_pilihan = st.sidebar.selectbox(
    "Pilih Tabel",
    ["film", "customer", "rental", "inventory", "store", "staff"]
)

limit = st.sidebar.slider("Jumlah baris ditampilkan", 5, 200, 20, 5)

st.markdown(f"## 📋 Data Tabel `{tabel_pilihan.upper()}`")

# -------------------------------
# Query data utama tabel
# -------------------------------
query_map = {
    "film": """
        SELECT film_id, title, release_year, rental_rate, length, rating
        FROM film ORDER BY film_id LIMIT :limit
    """,
    "customer": """
        SELECT customer_id, first_name, last_name, email, active, create_date
        FROM customer ORDER BY customer_id LIMIT :limit
    """,
    "rental": """
        SELECT rental_id, rental_date, inventory_id, customer_id, return_date, staff_id
        FROM rental ORDER BY rental_date DESC LIMIT :limit
    """,
    "inventory": """
        SELECT inventory_id, film_id, store_id, last_update
        FROM inventory ORDER BY inventory_id LIMIT :limit
    """,
    "store": """
        SELECT store_id, manager_staff_id, address_id, last_update
        FROM store ORDER BY store_id LIMIT :limit
    """,
    "staff": """
        SELECT staff_id, first_name, last_name, email, store_id, active
        FROM staff ORDER BY staff_id LIMIT :limit
    """
}

@st.cache_data(ttl=60)
def fetch_data(query, params):
    return conn.query(query, params=params, ttl=0)

df = fetch_data(query_map[tabel_pilihan], {"limit": limit})
st.dataframe(df, use_container_width=True)

# -------------------------------
# Filter
# -------------------------------
if tabel_pilihan == "film":
    st.markdown("### 🔍 Cari Film Berdasarkan Judul")
    kw = st.text_input("Keyword judul:")
    if kw:
        df_search = fetch_data(
            """
            SELECT film_id, title, release_year, rental_rate, length, rating
            FROM film WHERE LOWER(title) LIKE LOWER(:kw)
            ORDER BY title LIMIT 50
            """,
            {"kw": f"%{kw}%"}
        )
        st.dataframe(df_search, use_container_width=True)

elif tabel_pilihan == "customer":
    st.markdown("### 🔍 Cari Customer Berdasarkan Last Name")
    kw = st.text_input("Keyword nama belakang:")
    if kw:
        df_search = fetch_data(
            """
            SELECT customer_id, first_name, last_name, email, active, create_date
            FROM customer WHERE LOWER(last_name) LIKE LOWER(:kw)
            ORDER BY last_name LIMIT 50
            """,
            {"kw": f"%{kw}%"}
        )
        st.dataframe(df_search, use_container_width=True)

# -------------------------------
# Visualisasi Rental per Bulan
# -------------------------------
st.markdown("## 📈 Grafik Jumlah Rental per Bulan")

sql_rental_bulan = """
    SELECT DATE_FORMAT(rental_date, '%Y-%m') AS bulan,
           COUNT(*) AS jumlah_rental
    FROM rental
    GROUP BY bulan
    ORDER BY bulan;
"""

df_rental_bulan = fetch_data(sql_rental_bulan, {})

if not df_rental_bulan.empty:
    df_rental_bulan["bulan"] = pd.to_datetime(df_rental_bulan["bulan"])
    fig = px.line(
        df_rental_bulan, x="bulan", y="jumlah_rental",
        markers=True,
        title="Tren Rental DVD per Bulan"
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Belum ada data rental.")

# =======================================================
# VISUALISASI
# =======================================================

st.markdown("## 📊 Visualisasi Tambahan")

# =======================================================
# Pie Chart – Distribusi Rating Film
# =======================================================
df_film = fetch_data("SELECT rating FROM film", {})
if not df_film.empty:
    fig1 = px.pie(df_film, names="rating", title="Distribusi Rating Film")
    st.plotly_chart(fig1, use_container_width=True)

# =======================================================
# Bar Chart – Jumlah Film per Tahun Rilis
# =======================================================
df_film_year = fetch_data("""
    SELECT release_year, COUNT(*) AS jumlah 
    FROM film 
    GROUP BY release_year 
    ORDER BY release_year;
""", {})

if not df_film_year.empty:
    fig2 = px.bar(
        df_film_year, x="release_year", y="jumlah",
        title="Jumlah Film per Tahun Rilis",
        labels={"release_year": "Tahun", "jumlah": "Jumlah Film"}
    )
    st.plotly_chart(fig2, use_container_width=True)

# =======================================================
# Histogram – Sebaran Durasi Film
# =======================================================
df_length = fetch_data("SELECT length FROM film WHERE length IS NOT NULL", {})

if not df_length.empty:
    fig3 = px.histogram(
        df_length, x="length",
        title="Histogram Durasi Film (menit)",
        nbins=10
    )
    st.plotly_chart(fig3, use_container_width=True)

# =======================================================
# Bar Chart – Jumlah Customer per Store
# =======================================================
df_customer_store = fetch_data("""
    SELECT store_id, COUNT(*) AS jumlah 
    FROM customer 
    GROUP BY store_id;
""", {})

if not df_customer_store.empty:
    fig4 = px.bar(
        df_customer_store, x="store_id", y="jumlah",
        title="Jumlah Customer per Store"
    )
    st.plotly_chart(fig4, use_container_width=True)

# =======================================================
# Bar Chart – Jumlah Rental per Staff
# =======================================================
df_staff_rental = fetch_data("""
    SELECT staff_id, COUNT(*) AS jumlah
    FROM rental
    GROUP BY staff_id;
""", {})

if not df_staff_rental.empty:
    fig5 = px.bar(
        df_staff_rental, x="staff_id", y="jumlah",
        title="Jumlah Rental yang Dilayani per Staff"
    )
    st.plotly_chart(fig5, use_container_width=True)

st.caption("Dikembangkan oleh RizkyBagas")
