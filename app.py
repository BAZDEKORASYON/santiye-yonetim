import hashlib
import psycopg2
import streamlit as st
import pandas as pd
from moduller_3 import yonetici_paneli_calistir, sef_paneli_calistir

st.set_page_config(page_title="Şantiye Yönetim Sistemi", layout="wide")

@st.cache_resource
def init_db_conn():
    sunucu = "aws-0-eu-central-1" + ".pooler." + "supabase.com"
    conn = psycopg2.connect(host=sunucu, port="5432", dbname="postgres", user=st.secrets["DB_USER"], password=st.secrets["DB_PASS"])
    conn.autocommit = True
    return conn

def get_cursor():
    conn = init_db_conn()
    try:
        if conn.closed:
            st.cache_resource.clear()
            conn = init_db_conn()
        return conn.cursor()
    except Exception:
        st.cache_resource.clear()
        return init_db_conn().cursor()

c = get_cursor()

if "tablolar_hazir" not in st.session_state:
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
    c.execute("CREATE TABLE IF NOT EXISTS belgeler (id SERIAL PRIMARY KEY, santiye_ad TEXT, tarih TEXT, kategori TEXT, baslik TEXT, dosya_adi TEXT, dosya_verisi BYTEA, tutar REAL DEFAULT 0)")
    c.execute("ALTER TABLE belgeler ADD COLUMN IF NOT EXISTS tutar REAL DEFAULT 0")
    c.execute("CREATE INDEX IF NOT EXISTS idx_hak_tas ON hakedisler(taseron_id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_puan_per ON puantaj(personel_id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_fin_sant ON finans(santiye_ad)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_stok_sant ON stok(santiye_ad)")
    st.session_state.tablolar_hazir = True

@st.cache_data(ttl=60, show_spinner=False)
def _onbellekli_sorgu(sorgu, params_tuple):
    conn = init_db_conn()
    try:
        return pd.read_sql_query(sorgu, conn, params=params_tuple)
    except Exception:
        st.cache_resource.clear()
        return pd.read_sql_query(sorgu, init_db_conn(), params=params_tuple)

def veri_cek(sorgu, params=None):
    p_tuple = tuple(params) if params is not None else None
    return _onbellekli_sorgu(sorgu, p_tuple).copy()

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
    c1, c2, c3 = st.columns((1, 1.2, 1))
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
    canli_takip = True
    if st.session_state.kullanici_rol == "Şantiye Şefi":
        st.info(f"📍 Yetkili Şantiye: **{st.session_state.yetkili_santiye}**")
    else:
        canli_takip = st.toggle("🔄 Canlı Veri Akışı (1 dk)", value=True)
    if st.button("🔃 Verileri Şimdi Yenile", use_container_width=True):
        st.cache_data.clear()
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
        dur = st.selectbox("Durum", ("Devam Ediyor", "Planlama", "Tamamlandı"))
        if st.button("Şantiyeyi Kaydet") and sad:
            try:
                c.execute("INSERT INTO santiyeler (ad, konum, durum) VALUES (%s,%s,%s)", (sad, kon, dur))
                st.cache_data.clear()
                st.rerun()
            except Exception:
                st.error("Bu şantiye zaten var.")
        if not sant_df.empty:
            with st.expander("🗑️ Şantiye Sil"):
                sil_sant = st.selectbox("Şantiye Seç", sant_df["ad"].tolist())
                if st.button("Şantiyeyi Sil", type="primary"):
                    c.execute("DELETE FROM santiyeler WHERE ad=%s", (sil_sant,))
                    st.cache_data.clear()
                    st.rerun()

if sant_df.empty:
    st.info("👈 Başlamak için sol menüden ilk şantiyenizi ekleyin.")
elif st.session_state.kullanici_rol == "Yönetici":
    yonetici_paneli_calistir(get_cursor, veri_cek, sant_df["ad"].tolist(), canli_takip)
else:
    sef_paneli_calistir(c, veri_cek, st.session_state.yetkili_santiye)

