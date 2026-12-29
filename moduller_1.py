import io
import psycopg2
import streamlit as st
import pandas as pd
from datetime import date

def dosya_kaydet(c, dosya, santiye, kategori, baslik):
    if dosya is not None:
        veri = psycopg2.Binary(dosya.getvalue())
        c.execute("INSERT INTO belgeler (santiye_ad, tarih, kategori, baslik, dosya_adi, dosya_verisi) VALUES (%s,%s,%s,%s,%s,%s)",
                  (santiye, str(date.today()), kategori, baslik, dosya.name, veri))

def excel_indir(df, ad, etiket):
    if not df.empty:
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as w:
            df.to_excel(w, index=False, sheet_name="Rapor")
        st.download_button(etiket, buf.getvalue(), f"{ad}_{date.today()}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

def sayfa_ozet(veri_cek, sec_sant):
    f_df = veri_cek("SELECT * FROM finans") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM finans WHERE santiye_ad=%s", (sec_sant,))
    c_df = veri_cek("SELECT * FROM cek_senet WHERE durum='Bekliyor'") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM cek_senet WHERE durum='Bekliyor' AND santiye_ad=%s", (sec_sant,))
    ah_df = veri_cek("SELECT * FROM ana_hakedisler") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM ana_hakedisler WHERE santiye_ad=%s", (sec_sant,))
    gelir = f_df[f_df["tur"] == "Gelir (Girdi)"]["tutar"].sum() if not f_df.empty else 0.0
    gider = f_df[f_df["tur"] == "Gider (Çıktı)"]["tutar"].sum() if not f_df.empty else 0.0
    borc = c_df[c_df["tur"] == "Verilen (Borç)"]["tutar"].sum() if not c_df.empty else 0.0
    ana_hak = ah_df["brut_tutar"].sum() if not ah_df.empty else 0.0
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Toplam Kasa Geliri", f"{gelir:,.2f} ₺")
    m2.metric("Toplam Kasa Gideri", f"{gider:,.2f} ₺")
    m3.metric("Net Kasa Bakiyesi", f"{gelir - gider:,.2f} ₺")
    m4.metric("İşverene Kesilen Hakediş", f"{ana_hak:,.2f} ₺", delta=f"Bekleyen Çek: -{borc:,.0f} ₺")
    st.divider()
    g1, g2 = st.columns(2)
    with g1:
        st.markdown("**📊 Kategoriye Göre Harcamalar**")
        gid = f_df[f_df["tur"] == "Gider (Çıktı)"] if not f_df.empty else pd.DataFrame()
        if not gid.empty:
            st.bar_chart(gid.groupby("kategori")["tutar"].sum())
        else:
            st.info("Henüz gider kaydı yok.")
    with g2:
        st.markdown("**⏰ Yaklaşan Çek / Senet Vadeleri**")
        if not c_df.empty:
            st.dataframe(c_df[["vade_tarihi", "santiye_ad", "tur", "karsi_taraf", "tutar"]].sort_values("vade_tarihi"), use_container_width=True)
        else:
            st.info("Bekleyen vadeli evrak yok.")

def sayfa_finans(c, veri_cek, sec_sant, s_list):
    df = veri_cek("SELECT * FROM finans ORDER BY tarih DESC, id DESC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM finans WHERE santiye_ad=%s ORDER BY tarih DESC, id DESC", (sec_sant,))
    with st.form("finans_form", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        sant = c1.selectbox("Şantiye", s_list)
        tar = c2.date_input("Tarih", date.today())
        tur = c3.selectbox("İşlem Türü", ["Gider (Çıktı)", "Gelir (Girdi)"])
        kat = c4.selectbox("Kategori", ["Malzeme (Beton/Demir)", "Taşeron Ödemesi", "Personel/Puantaj", "Hakediş Tahsilatı", "Genel Gider/Nakliye", "Diğer"])
        a1, a2, a3 = st.columns([2, 1, 2])
        ack = a1.text_input("Açıklama")
        tut = a2.number_input("Tutar (₺)", min_value=0.0, step=100.0)
        dos = a3.file_uploader("📎 Fatura / Dekont", type=["png", "jpg", "jpeg", "pdf", "xlsx", "xls"])
        if st.form_submit_button("Hareketi Kaydet") and tut > 0:
            c.execute("INSERT INTO finans (santiye_ad, tarih, tur, kategori, aciklama, tutar) VALUES (%s,%s,%s,%s,%s,%s)", (sant, str(tar), tur, kat, ack, tut))
            dosya_kaydet(c, dos, sant, "Fatura / Dekont", f"{kat} - {ack} ({tut:,.0f} ₺)")
            st.rerun()
    if not df.empty:
        excel_indir(df, "Kasa_Raporu", "📥 Kasa Tablosunu İndir")
        st.dataframe(df, use_container_width=True)
        with st.expander("🗑️ Kasa Kaydı Sil"):
            f_map = {f"ID:{r['id']} | {r['tarih']} - {r['kategori']} ({r['aciklama']}) : {r['tutar']:,.2f} ₺": int(r["id"]) for _, r in df.iterrows()}
            sil_id = f_map[st.selectbox("Silinecek Kasa Hareketi", list(f_map.keys()))]
            if st.button("Seçili Kasa Kaydını Sil", type="primary"):
                c.execute("DELETE FROM finans WHERE id=%s", (sil_id,))
                st.rerun()

def sayfa_ana_hak(c, veri_cek, sec_sant, s_list):
    st.subheader("🏛️ İşverene Kesilen Ana Hakedişler")
    with st.form("ana_hak_form", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        sant = c1.selectbox("Şantiye", s_list)
        isv = c2.text_input("İşveren / Kurum Adı")
        no = c3.number_input("Hakediş No", min_value=1, value=1)
        tar = c4.date_input("Tarih", date.today())
        c5, c6, c7, c8 = st.columns([1.5, 1.5, 2, 2])
        brut = c5.number_input("Brüt Hakediş (₺)", min_value=0.0, step=1000.0)
        kes = c6.number_input("Kesintiler (₺)", min_value=0.0, step=500.0)
        not_txt = c7.text_input("Açıklama")
        dos = c8.file_uploader("📎 Hakediş İcmali", type=["pdf", "xlsx", "xls", "png", "jpg"])
        kasaya = st.checkbox("Net tutarı Kasa Geliri olarak işle", value=True)
        if st.form_submit_button("Ana Hakedişi Kaydet") and brut > 0:
            net = brut - kes
            c.execute("INSERT INTO ana_hakedisler (santiye_ad, isveren_ad, hakedis_no, tarih, brut_tutar, kesinti_tutari, net_tahsilat, aciklama) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", (sant, isv, int(no), str(tar), brut, kes, net, not_txt))
            if kasaya and net > 0:
                c.execute("INSERT INTO finans (santiye_ad, tarih, tur, kategori, aciklama, tutar) VALUES (%s,%s,%s,%s,%s,%s)", (sant, str(tar), "Gelir (Girdi)", "Hakediş Tahsilatı", f"{isv} - {int(no)}. Ana Hakediş", net))
            dosya_kaydet(c, dos, sant, "Hakediş / Metraj", f"Ana Hakediş No:{int(no)} - {isv}")
            st.rerun()
    df = veri_cek("SELECT * FROM ana_hakedisler ORDER BY tarih DESC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM ana_hakedisler WHERE santiye_ad=%s ORDER BY tarih DESC", (sec_sant,))
    if not df.empty:
        excel_indir(df, "Isveren_Ana_Hakedisler", "📥 Ana Hakedişleri İndir")
        st.dataframe(df, use_container_width=True)
        with st.expander("🗑️ Ana Hakediş Kaydı Sil"):
            ah_map = {f"ID:{r['id']} | {r['santiye_ad']} - {r['isveren_ad']} ({r['hakedis_no']}. Hakediş - {r['brut_tutar']:,.2f} ₺)": int(r["id"]) for _, r in df.iterrows()}
            sil_ah = ah_map[st.selectbox("Silinecek Ana Hakediş", list(ah_map.keys()))]
            if st.button("Seçili Ana Hakedişi Sil", type="primary"):
                c.execute("DELETE FROM ana_hakedisler WHERE id=%s", (sil_ah,))
                st.rerun()

def sayfa_cek(c, veri_cek, sec_sant, s_list):
    st.subheader("📅 Yeni Çek / Senet / Vadeli Fatura")
    with st.form("cek_form", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        sant = c1.selectbox("Şantiye", s_list)
        vade = c2.date_input("Vade Tarihi", date.today())
        tur = c3.selectbox("Yön", ["Verilen (Borç)", "Alınan (Alacak)"])
        tip = c4.selectbox("Evrak Tipi", ["Çek", "Senet", "Vadeli Fatura"])
        c5, c6, c7, c8 = st.columns([2, 1, 2, 2])
        taraf = c5.text_input("Firma / Kişi Adı")
        tut = c6.number_input("Tutar (₺)", min_value=0.0, step=500.0)
        ack = c7.text_input("Banka / Çek No / Not")
        dos = c8.file_uploader("📎 Çek / Senet Görseli", type=["png", "jpg", "jpeg", "pdf"])
        if st.form_submit_button("Evrakı Kaydet") and tut > 0:
            c.execute("INSERT INTO cek_senet (santiye_ad, vade_tarihi, tur, evrak_tipi, karsi_taraf, tutar, durum, aciklama) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", (sant, str(vade), tur, tip, taraf, tut, "Bekliyor", ack))
            dosya_kaydet(c, dos, sant, "Çek / Senet", f"{tip} - {taraf} (Vade: {vade})")
            st.rerun()
    df = veri_cek("SELECT * FROM cek_senet ORDER BY vade_tarihi ASC") if sec_sant == "Tüm Şantiyeler" else veri_cek("SELECT * FROM cek_senet WHERE santiye_ad=%s ORDER BY vade_tarihi ASC", (sec_sant,))
    if not df.empty:
        st.dataframe(df, use_container_width=True)
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            with st.expander("✅ Çek / Senet Tahsil veya Ödendi İşaretle"):
                bek = df[df["durum"] == "Bekliyor"]
                if not bek.empty:
                    sec = {f"ID:{r['id']} | {r['vade_tarihi']} - {r['karsi_taraf']} ({r['tutar']:,.2f} ₺)": r for _, r in bek.iterrows()}
                    ev = sec[st.selectbox("Evrak Seçin", list(sec.keys()))]
                    if st.button("Tamamlandı Olarak İşaretle"):
                        c.execute("UPDATE cek_senet SET durum='Tamamlandı' WHERE id=%s", (int(ev["id"]),))
                        ktur = "Gider (Çıktı)" if ev["tur"] == "Verilen (Borç)" else "Gelir (Girdi)"
                        c.execute("INSERT INTO finans (santiye_ad, tarih, tur, kategori, aciklama, tutar) VALUES (%s,%s,%s,%s,%s,%s)", (ev["santiye_ad"], str(date.today()), ktur, "Çek/Senet Ödemesi", f"{ev['karsi_taraf']} ({ev['evrak_tipi']})", float(ev["tutar"])))
                        st.rerun()
        with col_c2:
            with st.expander("🗑️ Çek / Senet Kaydı Sil"):
                c_map = {f"ID:{r['id']} | {r['vade_tarihi']} - {r['karsi_taraf']} ({r['tutar']:,.2f} ₺)": int(r["id"]) for _, r in df.iterrows()}
                sil_c = c_map[st.selectbox("Silinecek Çek / Senet", list(c_map.keys()))]
                if st.button("Seçili Evrakı Sil", type="primary"):
                    c.execute("DELETE FROM cek_senet WHERE id=%s", (sil_c,))
                    st.rerun()
