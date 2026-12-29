import streamlit as st
import pandas as pd
from datetime import date
from moduller_1 import dosya_kaydet, excel_indir, tablodan_sec_sil

def sayfa_taseron(c, veri_cek, sec_sant, s_list):
    s1, s2 = st.columns(2)
    with s1:
        st.subheader("🤝 Taşeron Sözleşmesi")
        with st.form("tas_form", clear_on_submit=True):
            sant = st.selectbox("Şantiye", s_list)
            ad = st.text_input("Taşeron Firma")
            kalem = st.text_input("İş Kalemi")
            tut = st.number_input("Sözleşme Tutarı (₺)", min_value=0.0, step=1000.0)
            dos = st.file_uploader("📎 Sözleşme", type=["pdf", "png", "jpg", "jpeg", "xlsx", "docx"])
            if st.form_submit_button("Kaydet") and ad and tut > 0:
                c.execute("INSERT INTO taseronlar (santiye_ad, firma_ad, is_kalemi, sozlesme_tutari) VALUES (%s,%s,%s,%s)", (sant, ad, kalem, tut))
                dosya_kaydet(c, dos, sant, "Sözleşme", f"{ad} - {kalem}")
                st.rerun()
    with s2:
        st.subheader("📝 Taşeron Hakediş Girişi")
        tdf = veri_cek("SELECT * FROM taseronlar") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM taseronlar WHERE santiye_ad=%s", (sec_sant,))
        if not tdf.empty:
            with st.form("hak_form", clear_on_submit=True):
                tmap = {f"{r['firma_ad']} ({r['santiye_ad']})": r for _, r in tdf.iterrows()}
                stas = tmap[st.selectbox("Taşeron", list(tmap.keys()))]
                hno = st.number_input("Hakediş No", min_value=1, value=1)
                htar = st.date_input("Tarih", date.today())
                brut = st.number_input("Brüt Tutar (₺)", min_value=0.0, step=500.0)
                kes = st.number_input("Kesinti (₺)", min_value=0.0, step=100.0)
                hnot = st.text_input("Açıklama")
                hdos = st.file_uploader("📎 İcmal", type=["xlsx", "xls", "pdf", "png", "jpg"])
                kasaya = st.checkbox("Net tutarı Kasaya Gider işle", value=True)
                if st.form_submit_button("Onayla") and brut > 0:
                    net = brut - kes
                    c.execute("INSERT INTO hakedisler (taseron_id, santiye_ad, firma_ad, hakedis_no, tarih, brut_tutar, kesinti_tutari, net_odenecek, aciklama) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", (int(stas["id"]), stas["santiye_ad"], stas["firma_ad"], int(hno), str(htar), brut, kes, net, hnot))
                    if kasaya and net > 0:
                        c.execute("INSERT INTO finans (santiye_ad, tarih, tur, kategori, aciklama, tutar) VALUES (%s,%s,%s,%s,%s,%s)", (stas["santiye_ad"], str(htar), "Gider (Çıktı)", "Taşeron Ödemesi", f"{stas['firma_ad']} {int(hno)}. Hakediş", net))
                    dosya_kaydet(c, hdos, stas["santiye_ad"], "Hakediş / Metraj", f"{stas['firma_ad']} - {int(hno)}. Hakediş")
                    st.rerun()
    tdf = veri_cek("SELECT * FROM taseronlar") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM taseronlar WHERE santiye_ad=%s", (sec_sant,))
    if not tdf.empty:
        ozet = []
        for _, r in tdf.iterrows():
            yap = veri_cek("SELECT SUM(brut_tutar) as t FROM hakedisler WHERE taseron_id=%s", (int(r["id"]),))["t"].iloc[0] or 0.0
            ozet.append({"id": int(r["id"]), "Şantiye": r["santiye_ad"], "Taşeron": r["firma_ad"], "İş": r["is_kalemi"], "Sözleşme": r["sozlesme_tutari"], "Yapılan": yap, "Kalan": r["sozlesme_tutari"] - yap})
        tablodan_sec_sil(c, pd.DataFrame(ozet), "taseronlar", "Seçili Taşeronu Sil", "DELETE FROM hakedisler WHERE taseron_id=%s")
        hdf = veri_cek("SELECT * FROM hakedisler ORDER BY id DESC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM hakedisler WHERE santiye_ad=%s ORDER BY id DESC", (sec_sant,))
        if not hdf.empty:
            tablodan_sec_sil(c, hdf, "hakedisler", "Seçili Hakedişi Sil")

def sayfa_personel(c, veri_cek, sec_sant, s_list):
    s1, s2 = st.columns(2)
    with s1:
        st.subheader("👷 Personel Ekle")
        with st.form("per_form", clear_on_submit=True):
            sant = st.selectbox("Şantiye", s_list)
            ad = st.text_input("Ad Soyad")
            gor = st.text_input("Görev")
            yev = st.number_input("Günlük Yevmiye (₺)", min_value=0.0, step=100.0)
            if st.form_submit_button("Kaydet") and ad and yev > 0:
                c.execute("INSERT INTO personel (santiye_ad, ad_soyad, gorev, gunluk_yevmiye, durum) VALUES (%s,%s,%s,%s,%s)", (sant, ad, gor, yev, "Aktif"))
                st.rerun()
    with s2:
        st.subheader("📅 Puantaj & Avans")
        pdf = veri_cek("SELECT * FROM personel") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM personel WHERE santiye_ad=%s", (sec_sant,))
        if not pdf.empty:
            with st.form("puan_form", clear_on_submit=True):
                pmap = {f"{r['ad_soyad']} ({r['santiye_ad']})": r for _, r in pdf.iterrows()}
                sper = pmap[st.selectbox("Personel", list(pmap.keys()))]
                tar = st.date_input("Tarih", date.today())
                gun = st.selectbox("Gün", [1.0, 0.5, 1.5, 0.0])
                avans = st.number_input("Avans (₺)", min_value=0.0, step=100.0)
                pnot = st.text_input("Not")
                if st.form_submit_button("Kaydet"):
                    c.execute("INSERT INTO puantaj (personel_id, santiye_ad, ad_soyad, tarih, calisma_gun, avans, aciklama) VALUES (%s,%s,%s,%s,%s,%s,%s)", (int(sper["id"]), sper["santiye_ad"], sper["ad_soyad"], str(tar), gun, avans, pnot))
                    if avans > 0:
                        c.execute("INSERT INTO finans (santiye_ad, tarih, tur, kategori, aciklama, tutar) VALUES (%s,%s,%s,%s,%s,%s)", (sper["santiye_ad"], str(tar), "Gider (Çıktı)", "Personel/Puantaj", f"{sper['ad_soyad']} Avans", avans))
                    st.rerun()
    pdf = veri_cek("SELECT * FROM personel") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM personel WHERE santiye_ad=%s", (sec_sant,))
        if not ddf.empty:
        excel_indir(ddf, "Gunluk_Santiye_Defteri", "📥 Şantiye Defterini İndir")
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
