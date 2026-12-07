from datetime import date
import database as db
import engineering as eng
import streamlit as st


def render_logsheet(kode_klien, pump_options, sump_options, user_name):
  st.subheader("Input Logsheet Operasional Pompa (Per Shift)")
  if not pump_options or not sump_options:
    st.warning("⚠️ Unit pompa atau lokasi sump belum terdaftar untuk perusahaan ini. Tambahkan terlebih dahulu di menu **Manajemen Aset**.")
    return

  with st.form("form_logsheet", clear_on_submit=True):
    col1, col2, col3 = st.columns(3)
    with col1:
      tgl = st.date_input("Tanggal Operasi", value=date.today())
      shift = st.selectbox(
          "Shift Kerja", list(("Shift 1 (Siang)", "Shift 2 (Malam)"))
      )
      selected_pump = st.selectbox("Unit Pompa", list(pump_options.keys()))
      selected_sump = st.selectbox("Lokasi Sump", list(sump_options.keys()))
    with col2:
      operator = st.text_input("Nama Operator (Pumpman)", value=user_name)
      hm_start = st.number_input(
          "HM Awal", min_value=0.0, step=0.1, format="%.1f"
      )
      hm_end = st.number_input(
          "HM Akhir", min_value=0.0, step=0.1, format="%.1f"
      )
      debit = st.number_input(
          "Debit Rata-rata (m³/jam)", min_value=0.0, value=450.0, step=10.0
      )
    with col3:
      standby = st.number_input(
          "Standby Hours (Jam)",
          min_value=0.0,
          max_value=12.0,
          value=0.0,
          step=0.5,
      )
      breakdown = st.number_input(
          "Breakdown Hours (Jam)",
          min_value=0.0,
          max_value=12.0,
          value=0.0,
          step=0.5,
      )
      solar = st.number_input(
          "Pengisian Solar (Liter)", min_value=0.0, value=0.0, step=10.0
      )
      catatan = st.text_input("Catatan Lapangan", placeholder="Opsional")

    if st.form_submit_button("💾 Simpan Logsheet ke Database", use_container_width=True):
      running = round(hm_end - hm_start, 2)
      if running <= 0:
        st.error("HM Akhir harus lebih besar dari HM Awal!")
      else:
        db.insert_logsheet({
            "kode_klien": kode_klien,
            "tgl": tgl,
            "shift": shift,
            "pump_id": pump_options[selected_pump],
            "sump_id": sump_options[selected_sump],
            "operator": operator if operator else "-",
            "hm_start": hm_start,
            "hm_end": hm_end,
            "running": running,
            "standby": standby,
            "breakdown": breakdown,
            "debit": debit,
            "solar": solar,
            "catatan": catatan,
        })
        st.toast(f"Logsheet {shift} berhasil disimpan!", icon="✅")
        st.rerun()


def render_environment(kode_klien, sump_options):
  st.subheader(
      "🌧️ Monitoring Curah Hujan, Elevasi Sump & Baku Mutu Settling Pond"
  )
  c_form, c_calc = st.columns((1.2, 1))
  with c_form:
    if not sump_options:
      st.warning("⚠️ Lokasi sump belum terdaftar. Tambahkan di menu **Manajemen Aset**.")
    else:
      with st.form("form_env", clear_on_submit=True):
        st.markdown("**Input Data Harian Lapangan**")
        e_tgl = st.date_input("Tanggal Pengukuran", value=date.today())
        e_sump = st.selectbox("Lokasi Sump / Outlet", list(sump_options.keys()))
        ec1, ec2 = st.columns(2)
        with ec1:
          hujan = st.number_input("Curah Hujan (mm)", min_value=0.0, step=1.0)
          ph = st.number_input(
              "pH Air Outlet (6-9)",
              min_value=0.0,
              max_value=14.0,
              value=7.2,
              step=0.1,
          )
          tawas = st.number_input("Pemakaian Tawas (kg)", min_value=0.0, step=5.0)
        with ec2:
          elevasi = st.number_input(
              "Elevasi Air Sump (mdpl)", value=-46.0, step=0.5
          )
          tss = st.number_input(
              "TSS Outlet (mg/L - Maks 400)", min_value=0.0, value=150.0, step=10.0
          )
          kapur = st.number_input("Pemakaian Kapur (kg)", min_value=0.0, step=5.0)
        if st.form_submit_button("💾 Simpan Data Lingkungan", use_container_width=True):
          if ph < 6.0 or ph > 9.0 or tss > 400:
            st.warning(
                "⚠️ PERINGATAN BAKU MUTU: Nilai pH atau TSS melewati ambang batas!"
            )
          db.insert_env_log({
              "kode_klien": kode_klien,
              "tgl": e_tgl,
              "sump_id": sump_options[e_sump],
              "hujan": hujan,
              "elevasi": elevasi,
              "ph": ph,
              "tss": tss,
              "tawas": tawas,
              "kapur": kapur,
          })
          st.toast("Data lingkungan disimpan!", icon="✅")
          st.rerun()

  with c_calc:
    st.markdown("**Simulasi Air Limpasan, Waktu Kering & Dosis Kimia**")
    sim_luas = st.number_input(
        "Luas Catchment Area (Hektar)", min_value=1.0, value=65.5
    )
    sim_hujan = st.number_input(
        "Simulasi Curah Hujan (mm)", min_value=0.0, value=40.0
    )
    sim_c = st.slider("Koefisien Limpasan (C)", 0.5, 0.95, 0.80)
    sim_tss = st.number_input("TSS Air Masuk (mg/L)", min_value=0.0, value=650.0)
    sim_debit = st.number_input(
        "Total Debit Pompa Outlet (m³/jam)", min_value=10.0, value=500.0
    )

    vol_air, waktu_kering, dosis_tawas = eng.hitung_hidrologi_dan_kimia(
        sim_luas, sim_hujan, sim_c, sim_tss, sim_debit
    )
    st.info(
        f"💧 **Estimasi Air Masuk:** `{vol_air:,.1f} m³` | ⏱️ **Waktu"
        f" Pengeringan:** `{waktu_kering} Jam`"
    )
    st.warning(f"🧪 **Rekomendasi Dosis Tawas:** `{dosis_tawas} kg/jam`")

  st.divider()
  st.dataframe(db.get_env_logs(kode_klien), use_container_width=True, hide_index=True)


def render_engineering():
  st.subheader(
      "🧮 Kalkulator Engineering: Total Dynamic Head (TDH) & Pipa HDPE"
  )
  eng_c1, eng_c2 = st.columns(2)
  with eng_c1:
    target_debit = st.number_input(
        "Target Debit (m³/jam)", min_value=50.0, value=450.0, step=25.0
    )
    static_head = st.number_input(
        "Beda Tinggi / Static Head (meter)", min_value=1.0, value=45.0, step=1.0
    )
  with eng_c2:
    panjang_pipa = st.number_input(
        "Panjang Pipa HDPE (meter)", min_value=10.0, value=350.0, step=10.0
    )
    diameter_pipa = st.selectbox(
        "Diameter Pipa HDPE (Inch)", list((6, 8, 10, 12, 14, 16)), index=2
    )

  hf, tdh, velocity, daya_kw = eng.hitung_tdh_dan_pipa(
      target_debit, static_head, panjang_pipa, diameter_pipa
  )
  st.divider()
  res1, res2, res3, res4 = st.columns(4)
  res1.metric("Friction Loss Pipa (Hf)", f"{hf} meter")
  res2.metric("Total Dynamic Head (TDH)", f"{tdh} meter")
  res3.metric("Kecepatan Aliran (V)", f"{velocity} m/detik")
  res4.metric("Kebutuhan Daya Pompa", f"{daya_kw} kW")

  if velocity < 1.2:
    st.warning(
        "⚠️ Kecepatan aliran terlalu lambat (< 1.2 m/s). Risiko endapan lumpur"
        " menyumbat pipa!"
    )
  elif velocity > 3.5:
    st.error(
        "🚨 Kecepatan aliran terlalu tinggi (> 3.5 m/s). Risiko gesekan"
        " berlebih & TDH melonjak!"
    )
  else:
    st.success("✅ Desain diameter pipa optimal untuk pemompaan air tambang.")


def render_assets(kode_klien, site_options, df_pumps, df_sumps):
  st.subheader("⚙️ Manajemen Master Data Aset Kontraktor")
  col_add1, col_add2 = st.columns(2)
  with col_add1:
    with st.form("form_add_pump", clear_on_submit=True):
      st.markdown("**➕ Tambah Unit Pompa Baru**")
      p_site = st.selectbox(
          "Proyek / Site", list(site_options.keys()), key="p_site"
      )
      p_code = st.text_input("Kode Unit Pompa", placeholder="Contoh: PMP-03")
      p_model = st.text_input(
          "Model Pompa", placeholder="Contoh: Multiflo MF-390"
      )
      p_cap = st.number_input(
          "Kapasitas Maks (m³/jam)", min_value=50.0, value=400.0
      )
      p_fuel = st.number_input(
          "Kapasitas Tangki Solar (L)", min_value=100.0, value=1000.0
      )
      if st.form_submit_button("Simpan Unit Pompa", use_container_width=True):
        if p_code and p_model and site_options:
          db.insert_pump(
              kode_klien, site_options[p_site], p_code, p_model, p_cap, p_fuel
          )
          st.toast(f"Unit {p_code} ditambahkan!", icon="✅")
          st.rerun()
  with col_add2:
    with st.form("form_add_sump", clear_on_submit=True):
      st.markdown("**➕ Tambah Lokasi Sump Baru**")
      s_site = st.selectbox(
          "Proyek / Site", list(site_options.keys()), key="s_site"
      )
      s_name = st.text_input(
          "Nama Lokasi Sump", placeholder="Contoh: Sump Pit Barat"
      )
      s_area = st.number_input(
          "Luas Catchment (Hektar)", min_value=1.0, value=45.0
      )
      s_warn = st.number_input("Elevasi Waspada (mdpl)", value=-40.0)
      s_crit = st.number_input("Elevasi Kritis (mdpl)", value=-38.0)
      if st.form_submit_button("Simpan Lokasi Sump", use_container_width=True):
        if s_name and site_options:
          db.insert_sump(
              kode_klien, site_options[s_site], s_name, s_area, s_warn, s_crit
          )
          st.toast(f"Lokasi {s_name} ditambahkan!", icon="✅")
          st.rerun()
  st.divider()
  c1, c2 = st.columns(2)
  c1.dataframe(df_pumps, use_container_width=True, hide_index=True)
  c2.dataframe(df_sumps, use_container_width=True, hide_index=True)
