import hashlib
import psycopg2
import streamlit as st
import pandas as pd
from moduller_1 import sayfa_ozet, sayfa_finans, sayfa_ana_hak, sayfa_cek
from moduller_2 import sayfa_taseron, sayfa_personel
from moduller_3 import sayfa_stok, sayfa_defter, sayfa_dosya, sayfa_kullanicilar

st.set_page_config(page_title="Şantiye Yönetim Sistemi", layout="wide")

def get_connection():
    sunucu = "aws-0-eu-central-1" + ".pooler." + "supabase.com"
    conn = psycopg2.connect(
        host=sunucu,
        port="5432",
        dbname="postgres",
        user=st.secrets["DB_USER"],
        password=st.secrets["DB_PASS"]
    )
    conn.autocommit = True
    return conn

if "db_conn" not in st.session_state or st.session_state.db_conn.closed:
    st.session_state.db_conn = get_connection()

def get_cursor():
    try:
        if st.session_state.db_conn.closed:
            st.session_state.db_conn = get_connection()
        cur = st.session_state.db_conn.cursor()
        cur.execute("SELECT 1")
        return cur
    except Exception:
        st.session_state.db_conn = get_connection()
        return st.session_state.db_conn.cursor()

c = get_cursor()

c.execute("CREATE TABLE IF NOT EXISTS santiyeler (id SERIAL PRIMARY KEY, ad TEXT UNIQUE, konum TEXT, durum TEXT)")
c.execute("CREATE TABLE IF NOT EXISTS kullanicilar (id SERIAL PRIMARY KEY, kullanici_adi TEXT UNIQUE, sifre TEXT, ad_soyad TEXT, santiye_ad TEXT)")
c.execute("CREATE TABLE IF NOT EXISTS finans (id SERIAL PRIMARY KEY, santiye_ad TEXT, tarih TEXT, tur TEXT, kategori TEXT, aciklama TEXT, tutar REAL)")
c.execute("CREATE TABLE IF NOT EXISTS taseronlar (id SERIAL PRIMARY KEY, santiye_ad TEXT, firma_ad TEXT, is_kalemi TEXT, sozlesme_tutari REAL)")
c.execute("CREATE TABLE IF NOT EXISTS hakedisler (id SERIAL PRIMARY KEY, taseron_id INTEGER, santiye_ad TEXT, firma_ad TEXT, hakedis_no INTEGER, tarih TEXT, brut_tutar REAL, kesinti_tutari REAL, net_odenecek REAL, aciklama TEXT)")
c.execute("CREATE TABLE IF NOT EXISTS ana_hakedisler (id SERIAL PRIMARY KEY, santiye_ad TEXT, isveren_ad TEXT, hakedis_no INTEGER, tarih TEXT, brut_tutar REAL, kesinti_tutari REAL, net_tahsilat REAL, aciklama TEXT)")
c.execute("CREATE TABLE IF NOT EXISTS personel (id SERIAL PRIMARY KEY, santiye_ad TEXT, ad_soyad TEXT, gorev TEXT, gunluk_yevmiye REAL, durum TEXT)")
c.execute("CREATE TABLE IF NOT EXISTS puantaj (id SERIAL PRIMARY KEY, personel_id INTEGER, santiye_ad TEXT, ad_soyad TEXT, tarih TEXT, calisma_gun REAL, avans REAL, aciklama TEXT)")
c.execute("CREATE TABLE IF NOT EXISTS stok (id SERIAL PRIMARY KEY, santiye_ad TEXT, tarih TEXT, malzeme_ad TEXT, birim TEXT, hareket_tur TEXT, miktar REAL, birim_fiyat REAL, aciklama TEXT)")
c.execute("CREATE TABLE IF NOT EXISTS cek_senet (id SERIAL PRIMARY KEY, santiye_ad TEXT, vade_tarihi TEXT, tur TEXT, evrak_tipi TEXT, karsi_taraf TEXT, tutar REAL, durum TEXT, aciklama TEXT)")
c.execute("CREATE TABLE IF NOT EXISTS santiye_defteri (id SERIAL PRIMARY KEY, santiye_ad TEXT, tarih TEXT, hava_durumu TEXT, calisan_sayisi INTEGER, yapilan_imalat TEXT, sorunlar TEXT)")
c.execute("CREATE TABLE IF NOT EXISTS belgeler (id SERIAL PRIMARY KEY, santiye_ad TEXT, tarih TEXT, kategori TEXT, baslik TEXT, dosya_adi TEXT, dosya_verisi BYTEA)")

def veri_cek(sorgu, params=None):
    try:
        if st.session_state.db_conn.closed:
            st.session_state.db_conn = get_connection()
        return pd.read_sql_query(sorgu, st.session_state.db_conn, params=params)
    except Exception:
        st.session_state.db_conn = get_connection()
        return pd.read_sql_query(sorgu, st.session_state.db_conn, params=params)

def token_uret(k_adi):
    gizli = st.secrets["ADMIN_PASS"]
    return hashlib.sha256(f"{k_adi}:{gizli}".encode()).hexdigest()[:24]

if "giris_yapildi" not in st.session_state:
    st.session_state.giris_yapildi = False
    st.session_state.kullanici_rol = None
    st.session_state.kullanici_ad = None
    st.session_state.yetkili_santiye = None

if not st.session_state.giris_yapildi and "u" in st.query_params and "t" in st.query_params:
    u_param = st.query_params["u"]
    t_param = st.query_params["t"]
    if t_param == token_uret(u_param):
        if u_param == st.secrets["ADMIN_USER"]:
            st.session_state.giris_yapildi = True
            st.session_state.kullanici_rol = "Yönetici"
            st.session_state.kullanici_ad = "Şirket Yöneticisi"
            st.session_state.yetkili_santiye = "TÜMÜ"
        else:
            sef_df = veri_cek("SELECT * FROM kullanicilar WHERE kullanici_adi=%s", (u_param,))
            if not sef_df.empty:
                st.session_state.giris_yapildi = True
                st.session_state.kullanici_rol = "Şantiye Şefi"
                st.session_state.kullanici_ad = sef_df["ad_soyad"].iloc[0] or u_param
                st.session_state.yetkili_santiye = sef_df["santiye_ad"].iloc[0]

if not st.session_state.giris_yapildi:
    c1, c2, c3 = st.columns([1, 1.2, 1])
    with c2:
        st.markdown("## 🏗️ Şantiye Yönetim Sistemi")
        st.info("Devam etmek için kullanıcı bilgilerinizi girin.")
        with st.form("login_form"):
            k_adi = st.text_input("Kullanıcı Adı")
            k_sifre = st.text_input("Şifre", type="password")
            if st.form_submit_button("Giriş Yap", use_container_width=True):
                k_adi_temiz = k_adi.strip()
                k_sifre_temiz = k_sifre.strip()
                if k_adi_temiz == st.secrets["ADMIN_USER"] and k_sifre_temiz == st.secrets["ADMIN_PASS"]:
                    st.session_state.giris_yapildi = True
                    st.session_state.kullanici_rol = "Yönetici"
                    st.session_state.kullanici_ad = "Şirket Yöneticisi"
                    st.session_state.yetkili_santiye = "TÜMÜ"
                    st.query_params["u"] = k_adi_temiz
                    st.query_params["t"] = token_uret(k_adi_temiz)
                    st.rerun()
                else:
                    sef_df = veri_cek("SELECT * FROM kullanicilar WHERE kullanici_adi=%s AND sifre=%s", (k_adi_temiz, k_sifre_temiz))
                    if not sef_df.empty:
                        st.session_state.giris_yapildi = True
                        st.session_state.kullanici_rol = "Şantiye Şefi"
                        st.session_state.kullanici_ad = sef_df["ad_soyad"].iloc[0] or k_adi_temiz
                        st.session_state.yetkili_santiye = sef_df["santiye_ad"].iloc[0]
                        st.query_params["u"] = k_adi_temiz
                        st.query_params["t"] = token_uret(k_adi_temiz)
                        st.rerun()
                    else:
                        st.error("Hatalı kullanıcı adı veya şifre!")
    st.stop()

st.title("🏗️ Kapsamlı Şantiye Yönetim Sistemi")
sant_df = veri_cek("SELECT * FROM santiyeler")

with st.sidebar:
    st.success(f"👤 {st.session_state.kullanici_ad} ({st.session_state.kullanici_rol})")
    if st.session_state.kullanici_rol == "Şantiye Şefi":
        st.info(f"📍 Yetkili Şantiye: **{st.session_state.yetkili_santiye}**")
    else:
        canli_takip = st.toggle("🔄 Canlı Veri Akışı (10 sn)", value=True, help="Şantiyelerden girilen verileri otomatik ekrana düşürür.")
    if st.button("🔃 Verileri Şimdi Yenile", use_container_width=True):
        st.rerun()
    if st.button("🚪 Güvenli Çıkış Yap", use_container_width=True):
        st.session_state.giris_yapildi = False
        st.session_state.kullanici_rol = None
        st.query_params.clear()
        st.rerun()
    st.divider()
    if st.session_state.kullanici_rol == "Yönetici":
        st.header("🏢 Yeni Şantiye Ekle")
        sad = st.text_input("Şantiye Adı")
        kon = st.text_input("İlçe / İl")
        dur = st.selectbox("Durum", ["Devam Ediyor", "Planlama", "Tamamlandı"])
        if st.button("Şantiyeyi Kaydet") and sad:
            try:
                c.execute("INSERT INTO santiyeler (ad, konum, durum) VALUES (%s,%s,%s)", (sad, kon, dur))
                st.rerun()
            except Exception:
                st.error("Bu şantiye zaten var.")
        if not sant_df.empty:
            with st.expander("🗑️ Şantiye Sil"):
                sil_sant = st.selectbox("Şantiye Seç", sant_df["ad"].tolist())
                if st.button("Şantiyeyi Sil", type="primary"):
                    c.execute("DELETE FROM santiyeler WHERE ad=%s", (sil_sant,))
                    st.rerun()

if sant_df.empty:
    st.info("👈 Başlamak için sol menüden ilk şantiyenizi ekleyin.")
elif st.session_state.kullanici_rol == "Yönetici":
    s_list = sant_df["ad"].tolist()
    sec_sant = st.selectbox("🔍 Yönetilecek Şantiye", ["Tüm Şantiyeler"] + s_list)
    st.divider()
    @st.fragment(run_every=10 if canli_takip else None)
    def yonetici_paneli():
        cur = get_cursor()
        t1, t2, t3, t4, t5, t6, t7, t8, t9, t10 = st.tabs([
            "📊 Yönetici Özeti", "💰 Kasa & Finans", "🏛️ İşveren Ana Hakediş", "📅 Çek / Senet",
            "📑 Taşeron Hakediş", "👷 Personel & Puantaj", "🧱 Malzeme & Stok", "📒 Şantiye Defteri",
            "📁 Evrak Arşivi", "🔐 Kullanıcı & Yetki"
        ])
        with t1: sayfa_ozet(veri_cek, sec_sant)
        with t2: sayfa_finans(cur, veri_cek, sec_sant, s_list)
        with t3: sayfa_ana_hak(cur, veri_cek, sec_sant, s_list)
        with t4: sayfa_cek(cur, veri_cek, sec_sant, s_list)
        with t5: sayfa_taseron(cur, veri_cek, sec_sant, s_list)
        with t6: sayfa_personel(cur, veri_cek, sec_sant, s_list)
        with t7: sayfa_stok(cur, veri_cek, sec_sant, s_list)
        with t8: sayfa_defter(cur, veri_cek, sec_sant, s_list)
        with t9: sayfa_dosya(cur, veri_cek, sec_sant, s_list)
        with t10: sayfa_kullanicilar(cur, veri_cek, s_list)
    yonetici_paneli()
else:
    def sef_paneli():
        sec_sant = st.session_state.yetkili_santiye
        s_list = [sec_sant]
        st.subheader(f"📍 {sec_sant} Şantiyesi Saha Paneli")
        t6, t7, t8, t9 = st.tabs(["👷 Personel & Puantaj", "🧱 Malzeme & Stok", "📒 Şantiye Defteri", "📁 Evrak Arşivi"])
        with t6:
            sayfa_personel(c, veri_cek, sec_sant, s_list)
        with t7:
            sayfa_stok(c, veri_cek, sec_sant, s_list)
        with t8:
            sayfa_defter(c, veri_cek, sec_sant, s_list)
        with t9:
            sayfa_dosya(c, veri_cek, sec_sant, s_list)

    sef_paneli()
