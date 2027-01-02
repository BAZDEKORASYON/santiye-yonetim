import calendar
import streamlit as st
import pandas as pd
from datetime import date
from moduller_1 import dosya_kaydet, tablodan_sec_sil, akilli_metin_girdisi

AYLAR = {1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan", 5: "Mayıs", 6: "Haziran", 7: "Temmuz", 8: "Ağustos", 9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"}

def sayfa_taseron(c, veri_cek, sec_sant, s_list):
    tdf_all = veri_cek("SELECT * FROM taseronlar")
    gecmis_firmalar = tdf_all["firma_ad"].dropna().tolist() if not tdf_all.empty else list()
    gecmis_kalemler = tdf_all["is_kalemi"].dropna().tolist() if not tdf_all.empty else list()

    s1, s2 = st.columns(2)
    with s1:
        st.subheader("🤝 Taşeron Sözleşmesi")
        with st.form("tas_form", clear_on_submit=True):
            sant = st.selectbox("Şantiye", s_list)
            ad = akilli_metin_girdisi("Taşeron Firma", gecmis_firmalar, "tas_firma")
            kalem = akilli_metin_girdisi("İş Kalemi", gecmis_kalemler, "tas_kalem")
            tut = st.number_input("Sözleşme Tutarı (₺)", min_value=0.0, value=None, placeholder="Sözleşme tutarı...", step=1000.0)
            dos = st.file_uploader("📎 Sözleşme", type=("pdf", "png", "jpg", "jpeg", "xlsx", "docx"))
            if st.form_submit_button("Kaydet") and ad and tut and tut > 0:
                c.execute("INSERT INTO taseronlar (santiye_ad, firma_ad, is_kalemi, sozlesme_tutari) VALUES (%s,%s,%s,%s)", (sant, ad, kalem, float(tut)))
                dosya_kaydet(c, dos, sant, "Sözleşme", f"{ad} - {kalem}", float(tut))
                st.cache_data.clear()
                st.rerun()
    with s2:
        st.subheader("📝 Taşeron Hakediş Girişi")
        tdf = tdf_all if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM taseronlar WHERE santiye_ad=%s", (sec_sant,))
        if not tdf.empty:
            with st.form("hak_form", clear_on_submit=True):
                tmap = {f"{r['firma_ad']} ({r['santiye_ad']})": r for _, r in tdf.iterrows()}
                stas = tmap[st.selectbox("Taşeron", list(tmap.keys()))]
                hno = st.number_input("Hakediş No", min_value=1, value=None, placeholder="No...")
                htar = st.date_input("Tarih", date.today())
                brut = st.number_input("Brüt Tutar (₺)", min_value=0.0, value=None, placeholder="Brüt tutar...", step=500.0)
                kes = st.number_input("Kesinti (₺)", min_value=0.0, value=None, placeholder="Kesinti...", step=100.0)
                hnot = st.text_input("Açıklama", value="", placeholder="Açıklama...")
                hdos = st.file_uploader("📎 İcmal", type=("xlsx", "xls", "pdf", "png", "jpg"))
                kasaya = st.checkbox("Net tutarı Kasaya Gider işle", value=True)
                if st.form_submit_button("Onayla") and brut and brut > 0:
                    kes_val = float(kes or 0.0)
                    hno_val = int(hno or 1)
                    net = float(brut) - kes_val
                    c.execute("INSERT INTO hakedisler (taseron_id, santiye_ad, firma_ad, hakedis_no, tarih, brut_tutar, kesinti_tutari, net_odenecek, aciklama) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", (int(stas["id"]), stas["santiye_ad"], stas["firma_ad"], hno_val, str(htar), float(brut), kes_val, net, hnot))
                    if kasaya and net > 0:
                        c.execute("INSERT INTO finans (santiye_ad, tarih, tur, kategori, aciklama, tutar) VALUES (%s,%s,%s,%s,%s,%s)", (stas["santiye_ad"], str(htar), "Gider (Çıktı)", "Taşeron Ödemesi", f"{stas['firma_ad']} {hno_val}. Hakediş", net))
                    dosya_kaydet(c, hdos, stas["santiye_ad"], "Hakediş / Metraj", f"{stas['firma_ad']} - {hno_val}. Hakediş", net)
                    st.cache_data.clear()
                    st.rerun()
    tdf = tdf_all if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM taseronlar WHERE santiye_ad=%s", (sec_sant,))
    if not tdf.empty:
        ozet = list()
        for _, r in tdf.iterrows():
            yap = veri_cek("SELECT SUM(brut_tutar) as t FROM hakedisler WHERE taseron_id=%s", (int(r["id"]),))["t"].iloc[0] or 0.0
            ozet.append({"id": int(r["id"]), "Şantiye": r["santiye_ad"], "Taşeron": r["firma_ad"], "İş": r["is_kalemi"], "Sözleşme": r["sozlesme_tutari"], "Yapılan": yap, "Kalan": r["sozlesme_tutari"] - yap})
        tablodan_sec_sil(c, pd.DataFrame(ozet), "taseronlar", "Seçili Taşeronu Sil", "DELETE FROM hakedisler WHERE taseron_id=%s")
        hdf = veri_cek("SELECT * FROM hakedisler ORDER BY id DESC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM hakedisler WHERE santiye_ad=%s ORDER BY id DESC", (sec_sant,))
        if not hdf.empty:
            st.markdown("**📋 Kesilen Taşeron Hakedişleri**")
            tablodan_sec_sil(c, hdf, "hakedisler", "Seçili Hakedişi Sil")
def sayfa_personel(c, veri_cek, sec_sant, s_list, rol="Yönetici"):
    pdf_all = veri_cek("SELECT * FROM personel")
    gecmis_gorevler = pdf_all["gorev"].dropna().tolist() if not pdf_all.empty else list()
    bugun = date.today()
    max_tar = bugun if rol == "Şantiye Şefi" else None

    s1, s2 = st.columns(2)
    with s1:
        st.subheader("👷 Personel Ekle")
        with st.form("per_form", clear_on_submit=True):
            sant = st.selectbox("Şantiye", s_list)
            ad = st.text_input("Ad Soyad", value="", placeholder="Ad Soyad...")
            gor = akilli_metin_girdisi("Görev", gecmis_gorevler, "per_gorev", placeholder="Örn: Kalıpçı...")
            yev = st.number_input("Günlük Yevmiye (₺)", min_value=0.0, value=None, placeholder="Yevmiye...", step=100.0)
            if st.form_submit_button("Kaydet") and ad.strip() and yev and yev > 0:
                c.execute("INSERT INTO personel (santiye_ad, ad_soyad, gorev, gunluk_yevmiye, durum) VALUES (%s,%s,%s,%s,%s)", (sant, ad.strip(), gor, float(yev), "Aktif"))
                st.cache_data.clear()
                st.rerun()

    with s2:
        st.subheader("📅 Puantaj & Avans")
        pdf = pdf_all if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM personel WHERE santiye_ad=%s", (sec_sant,))
        if not pdf.empty:
            mod = st.radio("Giriş Türü", ("Günlük Puantaj", "Ay Sonu Toplu Puantaj"), horizontal=True)
            pmap = {f"{r['ad_soyad']} ({r['santiye_ad']})": r for _, r in pdf.iterrows()}
            sper = pmap[st.selectbox("Personel Seçin", list(pmap.keys()))]
            pid = int(sper["id"])

            if mod == "Günlük Puantaj":
                with st.form("puan_form_gunluk", clear_on_submit=True):
                    c_g1, c_g2 = st.columns(2)
                    tar = c_g1.date_input("Tarih", bugun, max_value=max_tar)
                    gun = c_g2.selectbox("Çalışma Günü", (1.0, 0.5, 1.5, 0.0))
                    c_g3, c_g4 = st.columns(2)
                    avans = c_g3.number_input("Avans (₺)", min_value=0.0, value=None, placeholder="Avans...", step=100.0)
                    pnot = c_g4.text_input("Not", value="", placeholder="Not...")
                    if st.form_submit_button("Günlük Puantajı Kaydet"):
                        if rol == "Şantiye Şefi" and tar > bugun:
                            st.error("🚫 Şantiye şefi ileriye dönük tarihli puantaj giremez!")
                        else:
                            mevcut = veri_cek("SELECT id FROM puantaj WHERE personel_id=%s AND tarih=%s", (pid, str(tar)))
                            if not mevcut.empty:
                                st.error(f"⚠️ {sper['ad_soyad']} için {tar} tarihinde zaten puantaj girilmiş!")
                            else:
                                avans_val = float(avans or 0.0)
                                c.execute("INSERT INTO puantaj (personel_id, santiye_ad, ad_soyad, tarih, calisma_gun, avans, aciklama) VALUES (%s,%s,%s,%s,%s,%s,%s)", (pid, sper["santiye_ad"], sper["ad_soyad"], str(tar), float(gun), avans_val, pnot))
                                if avans_val > 0:
                                    c.execute("INSERT INTO finans (santiye_ad, tarih, tur, kategori, aciklama, tutar) VALUES (%s,%s,%s,%s,%s,%s)", (sper["santiye_ad"], str(tar), "Gider (Çıktı)", "Personel/Puantaj", f"{sper['ad_soyad']} Avans", avans_val))
                                st.cache_data.clear()
                                st.rerun()
            else:
                c_a1, c_a2 = st.columns(2)
                yillar = (bugun.year - 1, bugun.year) if rol == "Şantiye Şefi" else (bugun.year - 1, bugun.year, bugun.year + 1)
                sec_yil = c_a1.selectbox("Yıl", yillar, index=1)
                ay_keys = [m for m in AYLAR.keys() if not (rol == "Şantiye Şefi" and sec_yil == bugun.year and m > bugun.month)]
                sec_ay = c_a2.selectbox("Ay", ay_keys, index=len(ay_keys) - 1, format_func=lambda m: AYLAR[m])
                ay_gun_sayisi = list(calendar.monthrange(sec_yil, sec_ay)).pop(1)
                maks_izin = bugun.day if (rol == "Şantiye Şefi" and sec_yil == bugun.year and sec_ay == bugun.month) else ay_gun_sayisi
                st.info(f"📆 {AYLAR[sec_ay]} {sec_yil} ayı {ay_gun_sayisi} gün çekmektedir. Bugün itibarıyla en fazla {maks_izin} gün girebilirsiniz.")

                with st.form("puan_form_toplu", clear_on_submit=True):
                    c_t1, c_t2 = st.columns(2)
                    toplu_gun = c_t1.number_input(f"Toplam Gün (Maks {maks_izin})", min_value=0.0, value=None, placeholder=f"Maks {maks_izin}...", step=0.5)
                    toplu_avans = c_t2.number_input("Aylık Avans (₺)", min_value=0.0, value=None, placeholder="Avans...", step=100.0)
                    toplu_not = st.text_input("Not", value="", placeholder="Ay sonu toplu...")
                    if st.form_submit_button("Ay Sonu Toplu Puantajı Kaydet"):
                        if toplu_gun is None or toplu_gun <= 0:
                            st.error("Lütfen geçerli bir gün sayısı girin.")
                        elif toplu_gun > maks_izin:
                            st.error(f"🚫 İleriye dönük veya ay sınırını aşan gün giremezsiniz! (En fazla {maks_izin} gün)")
                        else:
                            ay_onek = f"{sec_yil}-{sec_ay:02d}-%"
                            ay_kayitlari = veri_cek("SELECT SUM(calisma_gun) as g FROM puantaj WHERE personel_id=%s AND tarih LIKE %s", (pid, ay_onek))
                            mevcut_ay_gun = float(ay_kayitlari["g"].iloc[0] or 0.0)
                            if mevcut_ay_gun + float(toplu_gun) > maks_izin:
                                st.error(f"🚫 Bu ayda zaten {mevcut_ay_gun:g} gün var, toplam {maks_izin} günü aşamaz!")
                            else:
                                kayit_gunu = min(ay_gun_sayisi, bugun.day) if (sec_yil == bugun.year and sec_ay == bugun.month) else ay_gun_sayisi
                                ay_son_tarih = f"{sec_yil}-{sec_ay:02d}-{kayit_gunu:02d}"
                                avans_val = float(toplu_avans or 0.0)
                                aciklama_tam = f"({AYLAR[sec_ay]} {sec_yil} Toplu) {toplu_not}".strip()
                                c.execute("INSERT INTO puantaj (personel_id, santiye_ad, ad_soyad, tarih, calisma_gun, avans, aciklama) VALUES (%s,%s,%s,%s,%s,%s,%s)", (pid, sper["santiye_ad"], sper["ad_soyad"], ay_son_tarih, float(toplu_gun), avans_val, aciklama_tam))
                                if avans_val > 0:
                                    c.execute("INSERT INTO finans (santiye_ad, tarih, tur, kategori, aciklama, tutar) VALUES (%s,%s,%s,%s,%s,%s)", (sper["santiye_ad"], ay_son_tarih, "Gider (Çıktı)", "Personel/Puantaj", f"{sper['ad_soyad']} ({AYLAR[sec_ay]} Avans)", avans_val))
                                st.cache_data.clear()
                                st.rerun()

    pdf = pdf_all if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM personel WHERE santiye_ad=%s", (sec_sant,))
    if not pdf.empty:
        poz = list()
        for _, r in pdf.iterrows():
            s = veri_cek("SELECT SUM(calisma_gun) as g, SUM(avans) as a FROM puantaj WHERE personel_id=%s", (int(r["id"]),))
            tg, ta = s["g"].iloc[0] or 0.0, s["a"].iloc[0] or 0.0
            poz.append({"id": int(r["id"]), "Şantiye": r["santiye_ad"], "Ad Soyad": r["ad_soyad"], "Görev": r["gorev"], "Yevmiye": r["gunluk_yevmiye"], "Gün": tg, "Hak Ediş": tg * r["gunluk_yevmiye"], "Avans": ta, "Net Kalan": (tg * r["gunluk_yevmiye"]) - ta})
        tablodan_sec_sil(c, pd.DataFrame(poz), "personel", "Seçili Personeli Sil", "DELETE FROM puantaj WHERE personel_id=%s")
        puan_df = veri_cek("SELECT * FROM puantaj ORDER BY id DESC LIMIT 50") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM puantaj WHERE santiye_ad=%s ORDER BY id DESC LIMIT 50", (sec_sant,))
        if not puan_df.empty:
            st.markdown("**📋 Son Puantaj / Avans Hareketleri**")
            tablodan_sec_sil(c, puan_df, "puantaj", "Seçili Puantaj Satırını Sil")
