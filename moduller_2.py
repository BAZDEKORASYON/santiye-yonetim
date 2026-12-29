import streamlit as st
import pandas as pd
from datetime import date
from moduller_1 import dosya_kaydet, excel_indir

def sayfa_taseron(c, veri_cek, sec_sant, s_list):
    s1, s2 = st.columns(2)
    with s1:
        st.subheader("🤝 Taşeron Sözleşmesi")
        with st.form("tas_form", clear_on_submit=True):
            sant = st.selectbox("Şantiye", s_list)
            ad = st.text_input("Taşeron Firma")
            kalem = st.text_input("İş Kalemi")
            tut = st.number_input("Sözleşme Tutarı (₺)", min_value=0.0, step=1000.0)
            dos = st.file_uploader("📎 Sözleşme Dosyası", type=["pdf", "png", "jpg", "jpeg", "xlsx", "docx"])
            if st.form_submit_button("Kaydet") and ad and tut > 0:
                c.execute("INSERT INTO taseronlar (santiye_ad, firma_ad, is_kalemi, sozlesme_tutari) VALUES (%s,%s,%s,%s)", (sant, ad, kalem, tut))
                dosya_kaydet(c, dos, sant, "Sözleşme", f"{ad} - {kalem} Sözleşmesi")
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
                hdos = st.file_uploader("📎 Hakediş İcmali", type=["xlsx", "xls", "pdf", "png", "jpg"])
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
            ozet.append({"Şantiye": r["santiye_ad"], "Taşeron": r["firma_ad"], "İş": r["is_kalemi"], "Sözleşme": r["sozlesme_tutari"], "Yapılan": yap, "Kalan": r["sozlesme_tutari"] - yap})
        st.dataframe(pd.DataFrame(ozet), use_container_width=True)
        with st.expander("🗑️ Taşeron veya Hatalı Hakediş Sil"):
            cs1, cs2 = st.columns(2)
            with cs1:
                t_sil_map = {f"ID:{r['id']} | {r['firma_ad']} - {r['is_kalemi']} ({r['santiye_ad']})": int(r["id"]) for _, r in tdf.iterrows()}
                sil_tid = t_sil_map[st.selectbox("Silinecek Taşeron Sözleşmesi", list(t_sil_map.keys()))]
                if st.button("Taşeronu ve Hakedişlerini Sil", type="primary"):
                    c.execute("DELETE FROM hakedisler WHERE taseron_id=%s", (sil_tid,))
                    c.execute("DELETE FROM taseronlar WHERE id=%s", (sil_tid,))
                    st.rerun()
            with cs2:
                hdf = veri_cek("SELECT * FROM hakedisler ORDER BY id DESC LIMIT 30") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM hakedisler WHERE santiye_ad=%s ORDER BY id DESC LIMIT 30", (sec_sant,))
                if not hdf.empty:
                    h_sil_map = {f"ID:{r['id']} | {r['firma_ad']} ({r['hakedis_no']}. Hakediş - {r['brut_tutar']:,.0f} ₺)": int(r["id"]) for _, r in hdf.iterrows()}
                    sil_hid = h_sil_map[st.selectbox("Silinecek Taşeron Hakedişi", list(h_sil_map.keys()))]
                    if st.button("Seçili Hakedişi Sil"):
                        c.execute("DELETE FROM hakedisler WHERE id=%s", (sil_hid,))
                        st.rerun()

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
    if not pdf.empty:
        poz = []
        for _, r in pdf.iterrows():
            s = veri_cek("SELECT SUM(calisma_gun) as g, SUM(avans) as a FROM puantaj WHERE personel_id=%s", (int(r["id"]),))
            tg, ta = s["g"].iloc[0] or 0.0, s["a"].iloc[0] or 0.0
            poz.append({"Şantiye": r["santiye_ad"], "Ad Soyad": r["ad_soyad"], "Görev": r["gorev"], "Yevmiye": r["gunluk_yevmiye"], "Gün": tg, "Hak Ediş": tg * r["gunluk_yevmiye"], "Avans": ta, "Net Kalan": (tg * r["gunluk_yevmiye"]) - ta})
        st.dataframe(pd.DataFrame(poz), use_container_width=True)
        if st.session_state.kullanici_rol == "Yönetici":
            with st.expander("🗑️ Personel veya Hatalı Puantaj Kaydı Sil"):
                cs1, cs2 = st.columns(2)
                with cs1:
                    per_sec = {f"ID:{r['id']} | {r['ad_soyad']} ({r['santiye_ad']})": int(r["id"]) for _, r in pdf.iterrows()}
                    sil_per_id = per_sec[st.selectbox("Silinecek Personel", list(per_sec.keys()))]
                    if st.button("Personeli ve Puantajlarını Sil", type="primary"):
                        c.execute("DELETE FROM puantaj WHERE personel_id=%s", (sil_per_id,))
                        c.execute("DELETE FROM personel WHERE id=%s", (sil_per_id,))
                        st.rerun()
                with cs2:
                    puan_df = veri_cek("SELECT * FROM puantaj ORDER BY id DESC LIMIT 30") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM puantaj WHERE santiye_ad=%s ORDER BY id DESC LIMIT 30", (sec_sant,))
                    if not puan_df.empty:
                        pu_sec = {f"ID:{r['id']} | {r['tarih']} - {r['ad_soyad']} ({r['calisma_gun']} Gün / {r['avans']} ₺)": int(r["id"]) for _, r in puan_df.iterrows()}
                        sil_pu_id = pu_sec[st.selectbox("Silinecek Puantaj Satırı", list(pu_sec.keys()))]
                        if st.button("Puantaj Satırını Sil"):
                            c.execute("DELETE FROM puantaj WHERE id=%s", (sil_pu_id,))
                            st.rerun()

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
        dos = c8.file_uploader("📎 İrsaliye Görseli", type=["png", "jpg", "jpeg", "pdf"])
        if st.form_submit_button("Stok İşle") and mal and mik > 0:
            c.execute("INSERT INTO stok (santiye_ad, tarih, malzeme_ad, birim, hareket_tur, miktar, birim_fiyat, aciklama) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", (sant, str(tar), mal.strip().title(), bir, tur, mik, 0.0, snot))
            dosya_kaydet(c, dos, sant, "İrsaliye / Malzeme", f"{mal} ({mik} {bir}) - {snot}")
            st.rerun()
    sdf = veri_cek("SELECT * FROM stok ORDER BY id DESC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM stok WHERE santiye_ad=%s ORDER BY id DESC", (sec_sant,))
    if not sdf.empty:
        sdf["net"] = sdf.apply(lambda x: x["miktar"] if x["hareket_tur"] == "Giriş (İrsaliye)" else -x["miktar"], axis=1)
        oz = sdf.groupby(["santiye_ad", "malzeme_ad", "birim"])["net"].sum().reset_index()
        oz.columns = ["Şantiye", "Malzeme", "Birim", "Kalan Mevcut"]
        st.dataframe(oz, use_container_width=True)
        if st.session_state.kullanici_rol == "Yönetici":
            with st.expander("🗑️ Hatalı Stok / İrsaliye Hareketi Sil"):
                st_map = {f"ID:{r['id']} | {r['tarih']} - {r['malzeme_ad']} ({r['hareket_tur']}: {r['miktar']} {r['birim']})": int(r["id"]) for _, r in sdf.iterrows()}
                sil_st = st_map[st.selectbox("Silinecek Stok Hareketi", list(st_map.keys()))]
                if st.button("Seçili Stok Hareketini Sil", type="primary"):
                    c.execute("DELETE FROM stok WHERE id=%s", (sil_st,))
                    st.rerun()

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
        foto = st.file_uploader("📸 Sahadan Fotoğraf", type=["png", "jpg", "jpeg"])
        if st.form_submit_button("Günlük Raporu Kaydet") and imalat:
            c.execute("INSERT INTO santiye_defteri (santiye_ad, tarih, hava_durumu, calisan_sayisi, yapilan_imalat, sorunlar) VALUES (%s,%s,%s,%s,%s,%s)", (sant, str(tar), hava, int(sayi), imalat, sorun))
            dosya_kaydet(c, foto, sant, "Saha Fotoğrafı", f"Günlük Rapor ({tar}) - {imalat[:40]}")
            st.rerun()
    ddf = veri_cek("SELECT * FROM santiye_defteri ORDER BY tarih DESC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM santiye_defteri WHERE santiye_ad=%s ORDER BY tarih DESC", (sec_sant,))
    if not ddf.empty:
        excel_indir(ddf, "Gunluk_Santiye_Defteri", "📥 Şantiye Defterini İndir")
        st.dataframe(ddf, use_container_width=True)
        if st.session_state.kullanici_rol == "Yönetici":
            with st.expander("🗑️ Şantiye Defteri Kaydı Sil"):
                d_map = {f"ID:{r['id']} | {r['tarih']} - {r['santiye_ad']} ({r['yapilan_imalat'][:35]}...)": int(r["id"]) for _, r in ddf.iterrows()}
                sil_d = d_map[st.selectbox("Silinecek Günlük Rapor", list(d_map.keys()))]
                if st.button("Seçili Raporu Sil", type="primary"):
                    c.execute("DELETE FROM santiye_defteri WHERE id=%s", (sil_d,))
                    st.rerun()

def sayfa_dosya(c, veri_cek, sec_sant, s_list):
    st.subheader("📁 Şantiye Evrak, Çek Görseli, PDF ve Excel Arşivi")
    with st.expander("➕ Yeni Dosya / Belge Yükle", expanded=True):
        with st.form("belge_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            sant = c1.selectbox("Şantiye", s_list)
            kat = c2.selectbox("Belge Türü", ["Çek / Senet", "Fatura / Dekont", "Hakediş / Metraj", "Sözleşme", "Proje / Çizim", "İrsaliye / Malzeme", "Saha Fotoğrafı", "Diğer"])
            bas = c3.text_input("Belge Açıklaması")
            dos = st.file_uploader("Dosya Seçin (Maks. 20 MB)", type=["png", "jpg", "jpeg", "pdf", "xlsx", "xls", "docx", "dwg", "zip", "rar"])
            if st.form_submit_button("Arşive Kaydet"):
                if dos and bas:
                    dosya_kaydet(c, dos, sant, kat, bas)
                    st.success("Dosya kaydedildi!")
                    st.rerun()
                else:
                    st.warning("Açıklama girip dosya seçin.")
    bdf = veri_cek("SELECT id, tarih, santiye_ad, kategori, baslik, dosya_adi FROM belgeler ORDER BY id DESC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT id, tarih, santiye_ad, kategori, baslik, dosya_adi FROM belgeler WHERE santiye_ad=%s ORDER BY id DESC", (sec_sant,))
    if not bdf.empty:
        kf = st.selectbox("Kategori Filtresi", ["Tümü"] + bdf["kategori"].unique().tolist())
        if kf != "Tümü":
            bdf = bdf[bdf["kategori"] == kf]
        st.dataframe(bdf, use_container_width=True)
        st.divider()
        smap = {f"ID:{r['id']} | {r['tarih']} - {r['baslik']} ({r['dosya_adi']})": r for _, r in bdf.iterrows()}
        sb = smap[st.selectbox("Görüntülenecek / İndirilecek Belge", list(smap.keys()))]
        c.execute("SELECT dosya_verisi FROM belgeler WHERE id=%s", (int(sb["id"]),))
        res = c.fetchone()
        if res and res[0]:
            bdata = bytes(res[0])
            ci, cs = st.columns([2, 1])
            ci.download_button(f"📥 {sb['dosya_adi']} İndir", bdata, sb["dosya_adi"], use_container_width=True)
            if st.session_state.kullanici_rol == "Yönetici":
                if cs.button("🗑️ Belgeyi Sil", use_container_width=True):
                    c.execute("DELETE FROM belgeler WHERE id=%s", (int(sb["id"]),))
                    st.rerun()
            if sb["dosya_adi"].split(".")[-1].lower() in ["png", "jpg", "jpeg"]:
                st.image(bdata, caption=sb["baslik"], width=500)
    else:
        st.info("Henüz yüklenmiş belge yok.")
