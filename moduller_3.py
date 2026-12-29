import streamlit as st
from datetime import date
from moduller_1 import dosya_kaydet, excel_indir, tablodan_sec_sil

def sayfa_stok(c, veri_cek, sec_sant, s_list):
    with st.form("stok_form", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        sant = c1.selectbox("Şantiye", s_list)
        tar = c2.date_input("Tarih", date.today())
        tur = c3.selectbox("Hareket", ["Giriş (İrsaliye)", "Çıkış (Kullanım)"])
        mal = c4.text_input("Malzeme Adı")
        c5, c6, c7, c8 = st.columns(4)
        bir = c5.selectbox("Birim", ["Ton", "m3", "Adet", "Torba", "Metre", "Kg"])
        mik = c6.number_input("Miktar", min_value=0.0, step=1.0)
        snot = c7.text_input("İrsaliye / Not")
        dos = c8.file_uploader("📎 İrsaliye", type=["png", "jpg", "jpeg", "pdf"])
        if st.form_submit_button("Stok İşle") and mal and mik > 0:
            c.execute("INSERT INTO stok (santiye_ad, tarih, malzeme_ad, birim, hareket_tur, miktar, birim_fiyat, aciklama) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", (sant, str(tar), mal.strip().title(), bir, tur, mik, 0.0, snot))
            dosya_kaydet(c, dos, sant, "İrsaliye / Malzeme", f"{mal} ({mik} {bir}) - {snot}")
            st.rerun()
    sdf = veri_cek("SELECT * FROM stok ORDER BY id DESC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM stok WHERE santiye_ad=%s ORDER BY id DESC", (sec_sant,))
    if not sdf.empty:
        sdf["net"] = sdf.apply(lambda x: x["miktar"] if x["hareket_tur"] == "Giriş (İrsaliye)" else -x["miktar"], axis=1)
        oz = sdf.groupby(["santiye_ad", "malzeme_ad", "birim"])["net"].sum().reset_index()
        oz.columns = ["Şantiye", "Malzeme", "Birim", "Kalan Mevcut"]
        st.dataframe(oz, use_container_width=True, hide_index=True)
        st.markdown("**📋 İrsaliye / Stok Geçmişi (Silmek için satırı seçin)**")
        tablodan_sec_sil(c, sdf.drop(columns=["net"]), "stok", "Seçili İrsaliye / Stok Kaydını Sil")

def sayfa_defter(c, veri_cek, sec_sant, s_list):
    st.subheader("📒 Günlük Saha Raporu / Şantiye Defteri")
    with st.form("defter_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        sant = c1.selectbox("Şantiye", s_list)
        tar = c2.date_input("Tarih", date.today())
        hava = c3.selectbox("Hava Durumu", ["Açık / Güneşli", "Parçalı Bulutlu", "Yağmurlu (Engel)", "Yağmurlu (Devam)", "Karlı / Don"])
        sayi = st.number_input("Sahadaki Toplam Personel Sayısı", min_value=0, step=1)
        imalat = st.text_area("Bugün Yapılan İmalatlar")
        sorun = st.text_input("Varsa Aksaklık / Talep / İSG Notu")
        foto = st.file_uploader("📸 Fotoğraf", type=["png", "jpg", "jpeg"])
        if st.form_submit_button("Günlük Raporu Kaydet") and imalat:
            c.execute("INSERT INTO santiye_defteri (santiye_ad, tarih, hava_durumu, calisan_sayisi, yapilan_imalat, sorunlar) VALUES (%s,%s,%s,%s,%s,%s)", (sant, str(tar), hava, int(sayi), imalat, sorun))
            dosya_kaydet(c, foto, sant, "Saha Fotoğrafı", f"Günlük Rapor ({tar}) - {imalat[:40]}")
            st.rerun()
    ddf = veri_cek("SELECT * FROM santiye_defteri ORDER BY tarih DESC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM santiye_defteri WHERE santiye_ad=%s ORDER BY tarih DESC", (sec_sant,))
    if not ddf.empty:
        excel_indir(ddf, "Gunluk_Santiye_Defteri", "📥 Şantiye Defterini İndir")
        st.caption("💡 Silmek istediğiniz rapor satırının solundaki kutucuğu işaretleyin.")
        tablodan_sec_sil(c, ddf, "santiye_defteri", "Seçili Raporu Sil")

def sayfa_dosya(c, veri_cek, sec_sant, s_list):
    st.subheader("📁 Şantiye Evrak ve Dosya Arşivi")
    with st.expander("➕ Yeni Dosya / Belge Yükle", expanded=True):
        with st.form("belge_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            sant = c1.selectbox("Şantiye", s_list)
            kat = c2.selectbox("Belge Türü", ["Çek / Senet", "Fatura / Dekont", "Hakediş / Metraj", "Sözleşme", "Proje / Çizim", "İrsaliye / Malzeme", "Saha Fotoğrafı", "Diğer"])
            bas = c3.text_input("Belge Açıklaması")
            dos = st.file_uploader("Dosya Seçin", type=["png", "jpg", "jpeg", "pdf", "xlsx", "xls", "docx", "dwg", "zip", "rar"])
            if st.form_submit_button("Arşive Kaydet") and dos and bas:
                dosya_kaydet(c, dos, sant, kat, bas)
                st.rerun()
    bdf = veri_cek("SELECT id, tarih, santiye_ad, kategori, baslik, dosya_adi FROM belgeler ORDER BY id DESC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT id, tarih, santiye_ad, kategori, baslik, dosya_adi FROM belgeler WHERE santiye_ad=%s ORDER BY id DESC", (sec_sant,))
    if not bdf.empty:
        kf = st.selectbox("Kategori Filtresi", ["Tümü"] + bdf["kategori"].unique().tolist())
        if kf != "Tümü":
            bdf = bdf[bdf["kategori"] == kf]
        st.caption("💡 Önizlemek veya silmek istediğiniz belgenin solundaki kutucuğu işaretleyin.")
        secim = st.dataframe(bdf, use_container_width=True, on_select="rerun", selection_mode="single-row", hide_index=True)
        if secim and secim.selection.rows:
            sb = bdf.iloc[secim.selection.rows[0]]
            c.execute("SELECT dosya_verisi FROM belgeler WHERE id=%s", (int(sb["id"]),))
            res = c.fetchone()
            if res and res[0]:
                bdata = bytes(res[0])
                ci, cs = st.columns([2, 1])
                ci.download_button(f"📥 {sb['dosya_adi']} İndir", bdata, sb["dosya_adi"], use_container_width=True)
                if cs.button("🗑️ Seçili Belgeyi Sil", type="primary", use_container_width=True):
                    c.execute("DELETE FROM belgeler WHERE id=%s", (int(sb["id"]),))
                    st.rerun()
                if sb["dosya_adi"].split(".")[-1].lower() in ["png", "jpg", "jpeg"]:
                    st.image(bdata, caption=sb["baslik"], width=500)

def sayfa_kullanicilar(c, veri_cek, s_list):
    st.subheader("🔐 Şantiye Şefi Yetkilendirme ve Şifre Yönetimi")
    st.info("Buradan eklediğiniz her şantiye şefi sadece atandığı şantiyenin saha verilerini görebilir; finans, çek ve hakedişleri göremez.")
    with st.form("yeni_sef_form", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        k_adi = c1.text_input("Kullanıcı Adı (Örn: sef_siltas)")
        k_sifre = c2.text_input("Özel Şifre")
        k_ad = c3.text_input("Şefin Adı Soyadı")
        k_sant = c4.selectbox("Yetkili Olduğu Şantiye", s_list)
        if st.form_submit_button("Şefi Kaydet") and k_adi and k_sifre:
            try:
                c.execute("INSERT INTO kullanicilar (kullanici_adi, sifre, ad_soyad, santiye_ad) VALUES (%s,%s,%s,%s)",
                          (k_adi.strip(), k_sifre.strip(), k_ad.strip(), k_sant))
                st.success(f"{k_adi} kullanıcısı {k_sant} şantiyesine atandı!")
                st.rerun()
            except Exception:
                st.error("Bu kullanıcı adı zaten mevcut!")
    k_df = veri_cek("SELECT id, kullanici_adi, sifre, ad_soyad, santiye_ad FROM kullanicilar ORDER BY id DESC")
    if not k_df.empty:
        st.caption("💡 Yetkisini iptal etmek veya silmek istediğiniz şefin solundaki kutucuğu işaretleyin.")
        tablodan_sec_sil(c, k_df, "kullanicilar", "Seçili Şefin Yetkisini Sil")
