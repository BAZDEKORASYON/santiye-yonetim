import psycopg2
import streamlit as st
import pandas as pd
from datetime import date
from moduller_1 import dosya_kaydet, excel_indir, tablodan_sec_sil, akilli_metin_girdisi, sayfa_ozet, sayfa_finans, sayfa_ana_hak, sayfa_cek
from moduller_2 import sayfa_taseron, sayfa_personel

def sayfa_stok(c, veri_cek, sec_sant, s_list, rol="Yönetici"):
    mevcut_df = veri_cek("SELECT DISTINCT malzeme_ad, birim FROM stok ORDER BY malzeme_ad")
    malzeme_listesi = mevcut_df["malzeme_ad"].dropna().tolist() if not mevcut_df.empty else list()
    birim_sozluk = dict(zip(mevcut_df["malzeme_ad"], mevcut_df["birim"])) if not mevcut_df.empty else dict()
    bugun = date.today()
    max_tar = bugun if rol == "Şantiye Şefi" else None

    st.subheader("🧱 Malzeme Bağlantı ve Gelen İrsaliye Takibi" if rol == "Yönetici" else "🧱 Gelen İrsaliye Girişi")

    col_m1, col_m2 = st.columns(2)
    secenekler = ["— Geçmişten Malzeme Seçin —"] + malzeme_listesi
    secilen_mal = col_m1.selectbox("Kayıtlı Malzeme (Otomatik Algılama)", secenekler, key=f"mal_sec_{rol}")
    yeni_mal = col_m2.text_input("veya Yeni Malzeme Adı Yazın", value="", placeholder="Örn: Nervürlü Demir...", key=f"yeni_mal_{rol}")

    if yeni_mal.strip():
        aktif_malzeme = yeni_mal.strip().title()
        varsayilan_birim = "Ton"
    elif secilen_mal != "— Geçmişten Malzeme Seçin —":
        aktif_malzeme = secilen_mal
        varsayilan_birim = birim_sozluk.get(secilen_mal, "Ton")
    else:
        aktif_malzeme = ""
        varsayilan_birim = "Ton"

    with st.form("stok_form", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        sant = c1.selectbox("Şantiye", s_list)
        tar = c2.date_input("Tarih", bugun, max_value=max_tar)
        if rol == "Yönetici":
            tur = c3.selectbox("İşlem Türü", ("Bağlantı (Merkez Alımı)", "Gelen İrsaliye"))
        else:
            tur = "Gelen İrsaliye"
            c3.text_input("İşlem Türü", value="Gelen İrsaliye", disabled=True)
        birimler = ("Ton", "m3", "Adet", "Torba", "Metre", "Kg")
        bir_idx = birimler.index(varsayilan_birim) if varsayilan_birim in birimler else 0
        bir = c4.selectbox("Birim", birimler, index=bir_idx)

        c5, c6, c7 = st.columns(3)
        mik = c5.number_input("Miktar", min_value=0.0, value=None, placeholder="Miktar...", step=1.0)
        snot = c6.text_input("İrsaliye No / Firma / Açıklama", value="", placeholder="İrsaliye no...")
        dos = c7.file_uploader("📎 İrsaliye / Bağlantı Evrakı", type=("png", "jpg", "jpeg", "pdf"))

        if st.form_submit_button("Kaydet") and aktif_malzeme and mik and mik > 0:
            if rol == "Şantiye Şefi" and tar > bugun:
                st.error("🚫 Şantiye şefi ileriye dönük tarihli irsaliye giremez!")
            else:
                c.execute("INSERT INTO stok (santiye_ad, tarih, malzeme_ad, birim, hareket_tur, miktar, birim_fiyat, aciklama) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", (sant, str(tar), aktif_malzeme, bir, tur, float(mik), 0.0, snot))
                dosya_kaydet(c, dos, sant, "İrsaliye / Malzeme", f"{tur} - {aktif_malzeme} ({mik} {bir}) - {snot}")
                st.cache_data.clear()
                st.rerun()

    sdf = veri_cek("SELECT * FROM stok ORDER BY tarih DESC, id DESC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM stok WHERE santiye_ad=%s ORDER BY tarih DESC, id DESC", (sec_sant,))
    if not sdf.empty:
        if rol == "Yönetici":
            ozet_dict = dict()
            for _, r in sdf.iterrows():
                s_ad, m_ad, b_ad = str(r["santiye_ad"]), str(r["malzeme_ad"]), str(r["birim"])
                anahtar = f"{s_ad}|||{m_ad}|||{b_ad}"
                if anahtar not in ozet_dict:
                    ozet_dict[anahtar] = {"Şantiye": s_ad, "Malzeme": m_ad, "Birim": b_ad, "Toplam Bağlantı": 0.0, "Gelen İrsaliye": 0.0}
                m_val = float(r["miktar"] or 0.0)
                if r["hareket_tur"] in ("Bağlantı (Merkez Alımı)", "Giriş (İrsaliye)"):
                    ozet_dict[anahtar]["Toplam Bağlantı"] += m_val
                else:
                    ozet_dict[anahtar]["Gelen İrsaliye"] += m_val
            oz_list = list()
            for v in ozet_dict.values():
                v["Kalan Bağlantı"] = v["Toplam Bağlantı"] - v["Gelen İrsaliye"]
                oz_list.append(v)
            oz = pd.DataFrame(oz_list)
            st.markdown("**📊 Şantiye Bağlantı ve Gelen İrsaliye Durumu**")
            st.dataframe(oz, use_container_width=True, hide_index=True)
            excel_indir(oz, "Baglanti_Stok_Durumu", "📥 Bağlantı Durumunu Excel İndir")
            tablodan_sec_sil(c, sdf, "stok", "Seçili Kaydı Sil")
        else:
            sef_sdf = sdf[sdf["hareket_tur"].isin(("Gelen İrsaliye", "Çıkış (Kullanım)"))].copy()
            if not sef_sdf.empty:
                sef_oz = sef_sdf.groupby(["malzeme_ad", "birim"])["miktar"].sum().reset_index()
                sef_oz.columns = ["Malzeme", "Birim", "Toplam Gelen Miktar"]
                st.dataframe(sef_oz, use_container_width=True, hide_index=True)
                tablodan_sec_sil(c, sef_sdf[["id", "tarih", "malzeme_ad", "birim", "miktar", "aciklama"]], "stok", "Seçili İrsaliyeyi Sil")
def sayfa_defter(c, veri_cek, sec_sant, s_list, rol="Yönetici"):
    st.subheader("📒 Günlük Saha Raporu / Şantiye Defteri")
    bugun = date.today()
    max_tar = bugun if rol == "Şantiye Şefi" else None
    with st.form("defter_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        sant = c1.selectbox("Şantiye", s_list)
        tar = c2.date_input("Tarih", bugun, max_value=max_tar)
        hava = c3.selectbox("Hava Durumu", ("Açık / Güneşli", "Parçalı Bulutlu", "Yağmurlu (Engel)", "Yağmurlu (Devam)", "Karlı / Don"))
        sayi = st.number_input("Sahadaki Toplam Personel Sayısı", min_value=0, value=None, placeholder="Kişi sayısı...", step=1)
        imalat = st.text_area("Bugün Yapılan İmalatlar", value="", placeholder="Yapılan işleri yazın...")
        sorun = st.text_input("Varsa Aksaklık / Talep / İSG Notu", value="", placeholder="Opsiyonel...")
        foto = st.file_uploader("📸 Fotoğraf", type=("png", "jpg", "jpeg"))
        if st.form_submit_button("Günlük Raporu Kaydet") and imalat.strip():
            if rol == "Şantiye Şefi" and tar > bugun:
                st.error("🚫 Şantiye şefi ileriye dönük tarihli şantiye defteri giremez!")
            else:
                c.execute("INSERT INTO santiye_defteri (santiye_ad, tarih, hava_durumu, calisan_sayisi, yapilan_imalat, sorunlar) VALUES (%s,%s,%s,%s,%s,%s)", (sant, str(tar), hava, int(sayi or 0), imalat.strip(), sorun.strip()))
                dosya_kaydet(c, foto, sant, "Saha Fotoğrafı", f"Günlük Rapor ({tar}) - {imalat[:40]}")
                st.cache_data.clear()
                st.rerun()
    ddf = veri_cek("SELECT * FROM santiye_defteri ORDER BY tarih DESC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM santiye_defteri WHERE santiye_ad=%s ORDER BY tarih DESC", (sec_sant,))
    if not ddf.empty:
        excel_indir(ddf, "Gunluk_Santiye_Defteri", "📥 Şantiye Defterini İndir")
        tablodan_sec_sil(c, ddf, "santiye_defteri", "Seçili Raporu Sil")

def sayfa_dosya(c, veri_cek, sec_sant, s_list, rol="Yönetici"):
    st.subheader("📁 Şantiye Evrak ve Dosya Arşivi")
    bdf = veri_cek("SELECT id, tarih, santiye_ad, kategori, baslik, tutar, dosya_adi FROM belgeler ORDER BY id DESC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT id, tarih, santiye_ad, kategori, baslik, tutar, dosya_adi FROM belgeler WHERE santiye_ad=%s ORDER BY id DESC", (sec_sant,))
    gecmis_basliklar = [str(b).split(" (")[0] for b in bdf["baslik"].dropna().tolist()] if not bdf.empty else list()

    with st.expander("➕ Yeni Dosya / Belge Yükle", expanded=True):
        with st.form("belge_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            sant = c1.selectbox("Şantiye", s_list)
            kat = c2.selectbox("Belge Türü", ("Hakediş / Metraj", "Fatura / Dekont", "Çek / Senet", "Sözleşme", "Proje / Çizim", "İrsaliye / Malzeme", "Saha Fotoğrafı", "Diğer"))
            evrak_tutar = c3.number_input("Tutar / Miktar (₺)", min_value=0.0, value=None, placeholder="Tutar (Opsiyonel)...", step=100.0)
            bas = akilli_metin_girdisi("Belge Açıklaması", gecmis_basliklar, "belge_bas", placeholder="Belge adı...")
            dos = st.file_uploader("Dosya Seçin", type=("png", "jpg", "jpeg", "pdf", "xlsx", "xls", "docx", "dwg", "zip", "rar"))
            if st.form_submit_button("Arşive Kaydet") and dos and bas:
                t_val = float(evrak_tutar or 0.0)
                tam_baslik = f"{bas} ({t_val:,.2f} ₺)" if t_val > 0 else bas
                veri = psycopg2.Binary(dos.getvalue())
                c.execute("INSERT INTO belgeler (santiye_ad, tarih, kategori, baslik, dosya_adi, dosya_verisi, tutar) VALUES (%s,%s,%s,%s,%s,%s,%s)", (sant, str(date.today()), kat, tam_baslik, dos.name, veri, t_val))
                st.cache_data.clear()
                st.rerun()

    if not bdf.empty:
        kf = st.selectbox("Kategori Filtresi", ["Tümü"] + bdf["kategori"].unique().tolist())
        if kf != "Tümü":
            bdf = bdf[bdf["kategori"] == kf]
        st.caption("💡 İndirmek veya toplu silmek istediğiniz belgelerin solundaki kutucukları işaretleyin.")
        secim = st.dataframe(bdf, use_container_width=True, on_select="rerun", selection_mode="multi-row", hide_index=True, key=f"tbl_belgeler_{len(bdf)}")
        if secim and secim.selection.rows:
            secili_satirlar = list(secim.selection.rows)
            secili_idler = [int(bdf.iloc[i]["id"]) for i in secili_satirlar]
            adet = len(secili_idler)

            if adet > 1:
                if st.button(f"🗑️ Seçili {adet} Belgeyi Toplu Sil", type="primary", use_container_width=True, key=f"sil_belge_toplu_{adet}"):
                    c.execute("DELETE FROM belgeler WHERE id = ANY(%s)", (secili_idler,))
                    st.cache_data.clear()
                    st.rerun()
            else:
                sb = bdf.iloc[secili_satirlar[0]]
                c.execute("SELECT dosya_verisi FROM belgeler WHERE id=%s", (int(sb["id"]),))
                res = c.fetchone()
                if res:
                    bdata = bytes(list(res).pop(0))
                    ci, cs = st.columns(2)
                    ci.download_button(f"📥 {sb['dosya_adi']} İndir", bdata, sb["dosya_adi"], use_container_width=True)
                    if cs.button("🗑️ Seçili Belgeyi Sil", type="primary", use_container_width=True, key=f"sil_belge_tek_{int(sb['id'])}"):
                        c.execute("DELETE FROM belgeler WHERE id=%s", (int(sb["id"]),))
                        st.cache_data.clear()
                        st.rerun()
                    if sb["dosya_adi"].split(".").pop(-1).lower() in ("png", "jpg", "jpeg"):
                        st.image(bdata, caption=sb["baslik"], width=500)

def sayfa_kullanicilar(c, veri_cek, s_list):
    st.subheader("🔐 Şantiye Şefi Yetkilendirme ve Şifre Yönetimi")
    with st.form("yeni_sef_form", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        k_adi = c1.text_input("Kullanıcı Adı", value="", placeholder="Örn: sef_siltas")
        k_sifre = c2.text_input("Özel Şifre", value="", placeholder="Şifre...")
        k_ad = c3.text_input("Şefin Adı Soyadı", value="", placeholder="Ad Soyad...")
        k_sant = c4.selectbox("Yetkili Olduğu Şantiye", s_list)
        if st.form_submit_button("Şefi Kaydet") and k_adi.strip() and k_sifre.strip():
            try:
                c.execute("INSERT INTO kullanicilar (kullanici_adi, sifre, ad_soyad, santiye_ad) VALUES (%s,%s,%s,%s)", (k_adi.strip(), k_sifre.strip(), k_ad.strip(), k_sant))
                st.cache_data.clear()
                st.rerun()
            except Exception:
                st.error("Bu kullanıcı adı zaten mevcut!")
    k_df = veri_cek("SELECT id, kullanici_adi, sifre, ad_soyad, santiye_ad FROM kullanicilar ORDER BY id DESC")
    if not k_df.empty:
        tablodan_sec_sil(c, k_df, "kullanicilar", "Seçili Şefin Yetkisini Sil")

def yonetici_paneli_calistir(get_cursor_fn, veri_cek, s_list, canli_takip):
    sec_sant = st.selectbox("🔍 Yönetilecek Şantiye", ["Tüm Şantiyeler"] + s_list)
    st.divider()
    @st.fragment(run_every=60 if canli_takip else None)
    def _ic_panel():
        cur = get_cursor_fn()
        t1, t2, t3, t4, t5, t6, t7, t8, t9, t10 = st.tabs(("📊 Yönetici Özeti", "💰 Kasa & Finans", "🏛️ İşveren Ana Hakediş", "📅 Çek / Senet", "📑 Taşeron Hakediş", "👷 Personel & Puantaj", "🧱 Malzeme & Stok", "📒 Şantiye Defteri", "📁 Evrak Arşivi", "🔐 Kullanıcı & Yetki"))
        with t1: sayfa_ozet(veri_cek, sec_sant)
        with t2: sayfa_finans(cur, veri_cek, sec_sant, s_list)
        with t3: sayfa_ana_hak(cur, veri_cek, sec_sant, s_list)
        with t4: sayfa_cek(cur, veri_cek, sec_sant, s_list)
        with t5: sayfa_taseron(cur, veri_cek, sec_sant, s_list)
        with t6: sayfa_personel(cur, veri_cek, sec_sant, s_list, "Yönetici")
        with t7: sayfa_stok(cur, veri_cek, sec_sant, s_list, "Yönetici")
        with t8: sayfa_defter(cur, veri_cek, sec_sant, s_list, "Yönetici")
        with t9: sayfa_dosya(cur, veri_cek, sec_sant, s_list, "Yönetici")
        with t10: sayfa_kullanicilar(cur, veri_cek, s_list)
    _ic_panel()

def sef_paneli_calistir(c, veri_cek, sec_sant):
    s_list = [sec_sant]
    st.subheader(f"📍 {sec_sant} Şantiyesi Saha Paneli")
    t6, t7, t8, t9 = st.tabs(("👷 Personel & Puantaj", "🧱 Malzeme & Stok", "📒 Şantiye Defteri", "📁 Evrak Arşivi"))
    with t6: sayfa_personel(c, veri_cek, sec_sant, s_list, "Şantiye Şefi")
    with t7: sayfa_stok(c, veri_cek, sec_sant, s_list, "Şantiye Şefi")
    with t8: sayfa_defter(c, veri_cek, sec_sant, s_list, "Şantiye Şefi")
    with t9: sayfa_dosya(c, veri_cek, sec_sant, s_list, "Şantiye Şefi")
