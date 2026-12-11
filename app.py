# -*- coding: utf-8 -*-
"""NanoPack Vision - rekomendasi kemasan nanokomposit, pindai kesegaran, simulasi umur simpan.
Semua data = nilai simulasi edukatif, BUKAN hasil uji laboratorium."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch
import streamlit as st
from PIL import Image, ImageOps

st.set_page_config(page_title="NanoPack Vision", page_icon="🧪", layout="wide")
BASE = Path(__file__).parent
DISCLAIMER = ("⚠️ Data adalah **nilai simulasi edukatif**, bukan hasil uji laboratorium. "
              "pH saja **tidak menjamin keamanan pangan**; tetap periksa bau, tekstur, tanggal produksi, dan suhu simpan.")


@st.cache_data
def muat(nama):
    return pd.read_csv(BASE / nama)


try:
    PRODUK, FILM, WARNA = muat("produk.csv"), muat("film.csv"), muat("warna_ph.csv").sort_values("pH")
except Exception as e:
    st.error(f"Gagal membaca file CSV ({e}). Pastikan produk.csv, film.csv, dan warna_ph.csv "
             "berada di folder yang sama dengan app.py.")
    st.stop()


def num(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def hex2rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


WARNA_RGB = np.array([hex2rgb(h) for h in WARNA["hex"]])
WARNA_PH = WARNA["pH"].astype(float).values
KRIT = [("O2", "b_O2"), ("air", "b_air"), ("UV", "b_UV"), ("antimikroba", "b_antimikroba")]


def warna_ph(ph):
    """Warna (RGB 0-1) untuk pH tertentu, interpolasi antar titik database."""
    ph = float(np.clip(ph, WARNA_PH.min(), WARNA_PH.max()))
    return tuple(float(np.interp(ph, WARNA_PH, WARNA_RGB[:, i])) / 255 for i in range(3))


def cocokkan(rgb):
    d = np.linalg.norm(WARNA_RGB - np.asarray(rgb, float), axis=1)
    i = int(d.argmin())
    return float(WARNA_PH[i]), float(d[i])


def status_segar(p, ph):
    if p["arah"] == "naik":
        if ph <= p["segar_max"]:
            return "LAYAK"
        return "TIDAK LAYAK" if ph >= p["batas_rusak"] else "WASPADA"
    if ph >= p["segar_min"]:
        return "LAYAK"
    return "TIDAK LAYAK" if ph <= p["batas_rusak"] else "WASPADA"


STATUS = {"LAYAK": ("#2e9e4f", "white", "✅",
                    "Masih dalam rentang segar. Simpan tetap dingin (0-4 °C), konsumsi sesuai tanggal, dan cek bau/tekstur."),
          "WASPADA": ("#f2c200", "#222", "⚠️",
                      "Mendekati batas. Segera masak/konsumsi hari ini, jangan disimpan lebih lama, periksa bau dan lendir. Jika ragu, jangan dimakan."),
          "TIDAK LAYAK": ("#d62839", "white", "⛔",
                          "Melewati batas kerusakan. Jangan dikonsumsi atau dijual; buang dengan aman dan bersihkan wadah.")}


def hitung_skor(p):
    w = np.array([p[b] for _, b in KRIT], float)
    out = FILM.copy()
    out["skor"] = [round(float((w * np.array([f[k] for k, _ in KRIT], float)).sum() / (w.sum() * 5) * 100), 1)
                   for _, f in FILM.iterrows()]
    return out.sort_values("skor", ascending=False).reset_index(drop=True)


def analisis(p, f):
    kon = sorted(((p[b] * f[k], k, p[b], f[k]) for k, b in KRIT), reverse=True)
    alasan = "; ".join(f"{k} (bobot kebutuhan {int(bw)}, skor film {int(s)})" for _, k, bw, s in kon[:2])
    plus = [f"{k}: skor {int(f[k])}/5" + (" (penting untuk produk ini)" if p[b] >= 4 else "")
            for k, b in KRIT if f[k] >= 4]
    minus = [f"{k}: skor {int(f[k])}/5" + (" (padahal penting untuk produk ini)" if p[b] >= 4 else "")
             for k, b in KRIT if f[k] <= 2]
    if f["biodegradasi"] >= 4:
        plus.append("biodegradasi baik")
    if f["biaya"] >= 4:
        minus.append("biaya relatif tinggi")
    aman = (f"{f['catatan']}. Nanopartikel dapat bermigrasi ke pangan; periksa batas migrasi dan "
            "regulasi (mis. BPOM) sebelum penggunaan nyata.")
    return alasan, plus or ["tidak ada skor menonjol"], minus or ["tidak ada kelemahan besar"], aman


def umur(p, suhu, f=None):
    fak = 1 + 0.05 * (f["O2"] - 1) + 0.05 * (f["antimikroba"] - 1) if f is not None else 1.0
    return float(p["umur_ref_hari"] * p["Q10"] ** ((4 - suhu) / 10) * fak)


def simpan(jenis, produk, film, hasil, detail):
    st.session_state.setdefault("riwayat", []).append(
        {"waktu": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"), "jenis": jenis,
         "produk": produk, "film": film, "hasil": hasil, "detail": detail})
    st.success("Tersimpan ke Riwayat.")


# ---------- Gambar matplotlib ----------
def gambar_penampang(f):
    o2 = int(f["O2"])
    n = o2 + 1
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.add_patch(Rectangle((0.3, 0.6), 9.4, 4.8, fc="#DCEBF2", ec="#4A6FA5", lw=1.5,
                           label=f"Matriks polimer ({f['film'].split('-')[0]})"))
    ys = np.linspace(4.8, 1.2, n)
    for r, y in enumerate(ys):
        for c in range(5):
            ax.add_patch(Circle((1 + 1.8 * c + (0.9 if r % 2 else 0), y), 0.28, color="#E07A5F",
                                label="Nanopartikel" if (r == 0 and c == 0) else None))
    px = [3.7 if r % 2 == 0 else 4.6 for r in range(n)]
    ax.plot([3.7] + px + [px[-1]], [5.9] + list(ys) + [0.1], color="#1b7f3b", lw=2.2, marker="o", ms=3,
            label="Jalur berliku molekul O$_2$")
    ax.annotate("", xy=(3.7, 5.45), xytext=(3.7, 5.95), arrowprops=dict(arrowstyle="->", color="#1b7f3b"))
    ax.text(4.0, 5.85, "O$_2$ masuk", fontsize=8, color="#1b7f3b")
    ax.text(px[-1] + 0.2, 0.1, "O$_2$ keluar (lambat)", fontsize=8, color="#1b7f3b")
    ax.set_xlim(0, 10)
    ax.set_ylim(-0.2, 6.2)
    ax.axis("off")
    ax.set_title(f"Penampang film {f['film']} - sawar O$_2$ {o2}/5 (ilustrasi)", fontsize=10)
    ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8, frameon=False)
    fig.tight_layout()
    return fig


def gambar_label(rgb, ph):
    rgb = tuple(float(np.clip(c, 0, 1)) for c in rgb)
    fig, ax = plt.subplots(figsize=(3.2, 2.2))
    ax.add_patch(FancyBboxPatch((0.05, 0.05), 0.9, 0.9, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc="white", ec="#555", lw=1.5))
    ax.add_patch(Rectangle((0.2, 0.3), 0.6, 0.4, fc=rgb, ec="#333"))
    ax.text(0.5, 0.84, "INDIKATOR KESEGARAN", ha="center", fontsize=8, weight="bold")
    ax.text(0.5, 0.15, f"pH ≈ {num(ph)}", ha="center", fontsize=10)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    return fig


def gambar_radar(top):
    kat = ["O2", "Air", "UV", "Antimikroba", "Biodegradasi", "Hemat biaya"]
    ang = np.linspace(0, 2 * np.pi, len(kat), endpoint=False).tolist()
    ang += ang[:1]
    fig = plt.figure(figsize=(5.2, 5))
    ax = fig.add_subplot(111, polar=True)
    for _, f in top.iterrows():
        v = [f["O2"], f["air"], f["UV"], f["antimikroba"], f["biodegradasi"], 6 - f["biaya"]]
        v += v[:1]
        ax.plot(ang, v, lw=2, label=f"{f['film']} ({num(f['skor'])})")
        ax.fill(ang, v, alpha=0.1)
    ax.set_xticks(ang[:-1])
    ax.set_xticklabels(kat, fontsize=8)
    ax.set_ylim(0, 5)
    ax.set_title("3 film terbaik (Hemat biaya = 6 - skor biaya)", fontsize=9)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), fontsize=8)
    return fig


def gambar_umur(p, f, suhu):
    t = np.linspace(-2, 30, 120)
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.plot(t, [umur(p, x) for x in t], label="Tanpa film", lw=2, color="#888")
    ax.plot(t, [umur(p, x, f) for x in t], label=f"Dengan {f['film']}", lw=2, color="#1b7f3b")
    ax.axvline(suhu, ls="--", color="#d62839", label=f"Suhu simulasi {num(suhu)} °C")
    ax.set_xlabel("Suhu simpan (°C)")
    ax.set_ylabel("Umur simpan (hari)")
    ax.set_title(f"Umur simpan {p['produk']} terhadap suhu")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    return fig


def tampil(fig):
    st.pyplot(fig)
    plt.close(fig)


# ---------- Navigasi ----------
MENU = ["Beranda", "Rekomendasi Kemasan", "Pindai Kesegaran", "Simulasi Umur Simpan", "Database", "Riwayat"]
st.sidebar.title("🧪 NanoPack Vision")
menu = st.sidebar.radio("Menu", MENU)
st.sidebar.caption(DISCLAIMER)

if menu == "Beranda":
    st.title("🧪 NanoPack Vision")
    st.subheader("Rekomendasi film kemasan nanokomposit, deteksi kesegaran, dan simulasi umur simpan")
    st.warning(DISCLAIMER)
    st.markdown("""
Aplikasi edukatif untuk membantu memilih **film kemasan nanokomposit** (polimer + nanopartikel) bagi produk pangan,
membaca **warna indikator antosianin** untuk memperkirakan pH, dan menghitung **umur simpan**.

**Alur pemakaian**
1. **Rekomendasi Kemasan**: pilih produk, lihat peringkat film beserta alasan, kelebihan, kekurangan, dan catatan keamanan.
2. **Pindai Kesegaran**: unggah/ambil foto label indikator atau isi pH manual, lihat status LAYAK / WASPADA / TIDAK LAYAK.
3. **Simulasi Umur Simpan**: atur suhu dan film, bandingkan umur simpan dengan dan tanpa film.
4. **Database**: telusuri dan unduh data. **Riwayat**: kumpulan hasil analisis selama sesi (hilang jika halaman ditutup).
""")

elif menu == "Rekomendasi Kemasan":
    st.header("Rekomendasi Kemasan")
    nama = st.selectbox("Pilih produk pangan", PRODUK["produk"])
    p = PRODUK[PRODUK["produk"] == nama].iloc[0]
    rank = hitung_skor(p)
    st.caption("Skor = Σ(bobot × skor film) / (Σ bobot × 5) × 100, memakai kriteria O2, air, UV, antimikroba. "
               "Biodegradasi dan biaya hanya informasi tambahan.")
    tab = rank[["film", "skor", "O2", "air", "UV", "antimikroba", "biodegradasi", "biaya"]].copy()
    tab.insert(0, "Peringkat", range(1, len(tab) + 1))
    st.dataframe(tab, hide_index=True)
    st.bar_chart(rank.set_index("film")["skor"])
    pilih = st.selectbox("Lihat detail film", rank["film"], index=0)
    f = rank[rank["film"] == pilih].iloc[0]
    alasan, plus, minus, aman = analisis(p, f)
    st.subheader(f"{pilih}: skor {num(f['skor'])}/100")
    st.markdown(f"**Alasan:** kontribusi terbesar dari {alasan}.")
    c1, c2 = st.columns(2)
    c1.success("**Kelebihan**\n\n" + "\n".join(f"- {x}" for x in plus))
    c2.error("**Kekurangan**\n\n" + "\n".join(f"- {x}" for x in minus))
    st.info(f"**Catatan keamanan:** {aman}")
    a, b = st.columns(2)
    with a:
        tampil(gambar_penampang(f))
    with b:
        tampil(gambar_radar(rank.head(3)))
    if st.button("Simpan ke Riwayat", key="s_rek"):
        simpan("Rekomendasi", nama, pilih, f"Skor {num(f['skor'])}", f"Peringkat 1: {rank['film'].iloc[0]}")

elif menu == "Pindai Kesegaran":
    st.header("Pindai Kesegaran")
    nama = st.selectbox("Produk yang diuji", PRODUK["produk"])
    p = PRODUK[PRODUK["produk"] == nama].iloc[0]
    mode = st.radio("Sumber data", ["Unggah foto", "Kamera", "Input pH manual"], horizontal=True)
    ph, rgb, info = None, None, ""
    if mode == "Input pH manual":
        ph = st.number_input("pH hasil pengukuran", 0.0, 14.0, float(p["segar_min"]), 0.1)
        rgb, info = warna_ph(ph), "pH dimasukkan manual"
    else:
        file = (st.file_uploader("Unggah foto label indikator (JPG/PNG)", type=["jpg", "jpeg", "png"])
                if mode == "Unggah foto" else st.camera_input("Ambil foto label indikator"))
        if file is None:
            st.info("Belum ada gambar. Pastikan label terlihat jelas dengan cahaya merata.")
        else:
            try:
                img = ImageOps.exif_transpose(Image.open(file)).convert("RGB")
                if min(img.size) < 10:
                    raise ValueError("gambar terlalu kecil")
                w, h = img.size
                crop = img.crop((int(w * .3), int(h * .3), int(w * .7), int(h * .7)))
                rgb = np.asarray(crop, float).reshape(-1, 3).mean(axis=0)
                ph, jarak = cocokkan(rgb)
                info = f"jarak RGB ke warna terdekat: {num(jarak, 0)}"
                st.image(crop, caption="Bagian tengah gambar yang dianalisis", width=220)
                if jarak > 100:
                    st.warning("Warna jauh dari database; periksa pencahayaan/foto atau gunakan input pH manual.")
            except Exception as e:
                st.error(f"Gambar tidak dapat dibaca ({e}). Coba file JPG/PNG lain.")
                ph = None
    if ph is not None:
        s = status_segar(p, ph)
        bg, fg, ic, saran = STATUS[s]
        c1, c2 = st.columns([1, 1])
        with c1:
            tampil(gambar_label(np.asarray(rgb) / 255 if max(rgb) > 1 else rgb, ph))
        with c2:
            st.metric("Perkiraan pH", num(ph), help=info)
            st.markdown(f"<div style='background:{bg};color:{fg};padding:14px;border-radius:10px;"
                        f"text-align:center;font-size:1.6rem;font-weight:700'>{ic} {s}</div>",
                        unsafe_allow_html=True)
            st.write(f"**Saran:** {saran}")
            st.caption(f"Rentang segar {p['produk']}: pH {num(p['segar_min'])}-{num(p['segar_max'])}; "
                       f"batas rusak {num(p['batas_rusak'])} (pH {p['arah']}). Database warna hanya "
                       "memiliki titik pH 2, 4, 6, 7, 8, 10, 12, sehingga estimasi bersifat kasar.")
        st.warning("pH saja tidak menjamin keamanan. Data simulasi edukatif, bukan hasil uji laboratorium.")
        if st.button("Simpan ke Riwayat", key="s_scan"):
            simpan("Pindai", nama, "-", s, f"pH {num(ph)} ({info})")

elif menu == "Simulasi Umur Simpan":
    st.header("Simulasi Umur Simpan")
    c1, c2 = st.columns(2)
    nama = c1.selectbox("Produk", PRODUK["produk"])
    nf = c2.selectbox("Film kemasan", FILM["film"])
    suhu = st.slider("Suhu penyimpanan (°C)", -2.0, 30.0, 4.0, 0.5)
    p = PRODUK[PRODUK["produk"] == nama].iloc[0]
    f = FILM[FILM["film"] == nf].iloc[0]
    u0, u1 = umur(p, suhu), umur(p, suhu, f)
    fak = 1 + 0.05 * (f["O2"] - 1) + 0.05 * (f["antimikroba"] - 1)
    m1, m2, m3 = st.columns(3)
    m1.metric("Tanpa film", f"{num(u0)} hari")
    m2.metric("Dengan film", f"{num(u1)} hari", f"+{num(u1 - u0)} hari")
    m3.metric("Faktor film", num(fak, 2))
    st.caption("umur = umur_ref × Q10^((4 − suhu)/10) × faktor_film; faktor_film = 1 + 0,05(O2 − 1) + 0,05(antimikroba − 1)")
    tampil(gambar_umur(p, f, suhu))
    tbl = pd.DataFrame({"Suhu (°C)": [0, 4, 10, 25],
                        "Tanpa film (hari)": [round(umur(p, x), 1) for x in (0, 4, 10, 25)],
                        "Dengan film (hari)": [round(umur(p, x, f), 1) for x in (0, 4, 10, 25)]})
    st.dataframe(tbl, hide_index=True)
    st.warning("Hasil adalah simulasi edukatif, bukan hasil uji laboratorium. Umur simpan nyata perlu diuji.")
    if st.button("Simpan ke Riwayat", key="s_umur"):
        simpan("Umur simpan", nama, nf, f"{num(u1)} hari (tanpa film {num(u0)})", f"Suhu {num(suhu)} °C")

elif menu == "Database":
    st.header("Database")
    data = {"Produk": PRODUK, "Film": FILM, "Warna-pH": WARNA}
    pilih = st.radio("Tabel", list(data), horizontal=True)
    asli = data[pilih]
    df = asli
    q = st.text_input("Cari kata kunci")
    if q.strip():
        df = df[df.astype(str).apply(lambda c: c.str.contains(q.strip(), case=False, regex=False)).any(axis=1)]
    kols = asli.select_dtypes("number").columns.tolist()
    kol = st.selectbox("Filter kolom numerik (opsional)", ["(tanpa filter)"] + kols)
    if kol != "(tanpa filter)":
        lo, hi = float(asli[kol].min()), float(asli[kol].max())
        if lo < hi:
            a, b = st.slider(f"Rentang {kol}", lo, hi, (lo, hi))
            df = df[(df[kol] >= a) & (df[kol] <= b)]
    st.write(f"{len(df)} baris ditampilkan.")
    st.dataframe(df, hide_index=True)
    st.download_button("⬇️ Unduh CSV", df.to_csv(index=False).encode("utf-8"),
                       file_name=f"{pilih.lower()}.csv", mime="text/csv")
    st.caption(DISCLAIMER)

else:
    st.header("Riwayat Analisis")
    rw = st.session_state.get("riwayat", [])
    if not rw:
        st.info("Belum ada riwayat. Gunakan tombol 'Simpan ke Riwayat' pada menu lain. Riwayat hanya bertahan selama sesi.")
    else:
        df = pd.DataFrame(rw)
        st.dataframe(df, hide_index=True)
        st.download_button("⬇️ Unduh riwayat (CSV)", df.to_csv(index=False).encode("utf-8"),
                           file_name="riwayat_nanopack.csv", mime="text/csv")
        if st.button("Hapus riwayat"):
            st.session_state["riwayat"] = []
            st.rerun()
    st.caption(DISCLAIMER)
