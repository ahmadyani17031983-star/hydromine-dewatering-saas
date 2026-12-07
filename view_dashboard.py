from datetime import date
import io
import database as db
import pandas as pd
import streamlit as st


def render_dashboard(kode_klien="DEMO_MINE"):
  st.subheader("Ringkasan Performa Operasional (KPI Kontraktor)")
  df_logs = db.get_all_logsheets(kode_klien)
  df_env = db.get_env_logs(kode_klien)

  if df_logs.empty:
    st.info(
        "Belum ada data logsheet untuk perusahaan ini. Silakan isi data"
        " terlebih dahulu pada menu Logsheet Pompa."
    )
    return

  total_running = float(df_logs["Jam Jalan"].sum())
  total_breakdown = float(df_logs["Jam Rusak"].sum())
  total_volume = float((df_logs["Jam Jalan"] * df_logs["Debit (m3/j)"]).sum())
  total_solar = float(df_logs["Solar (L)"].sum())

  # Hitung jam terjadwal berdasarkan jumlah kombinasi unik (Tanggal, Shift, Unit) x 12 jam
  shift_unik = len(df_logs[["Tanggal", "Shift", "Unit"]].drop_duplicates())
  total_scheduled_hours = shift_unik * 12.0
  pa_rate = (
      max(0.0, (total_scheduled_hours - total_breakdown) / total_scheduled_hours)
      * 100.0
      if total_scheduled_hours > 0
      else 0.0
  )
  fuel_ratio = total_solar / total_running if total_running > 0 else 0.0

  m1, m2, m3, m4 = st.columns(4)
  m1.metric(
      "Physical Availability (PA)",
      f"{pa_rate:.1f} %",
      help="Target SLA kontraktor umumnya > 85%",
  )
  m2.metric("Total Air Dipompa", f"{total_volume:,.0f} m³")
  m3.metric("Total Running Hours", f"{total_running:,.1f} Jam")
  m4.metric("Rata-rata Fuel Ratio", f"{fuel_ratio:.2f} L/Jam")

  st.divider()

  g1, g2 = st.columns(2)
  with g1:
    st.markdown("**📊 Perbandingan Jam Jalan & Jam Rusak per Unit Pompa**")
    chart_pump = df_logs.groupby("Unit")[["Jam Jalan", "Jam Rusak"]].sum()
    st.bar_chart(chart_pump)
  with g2:
    st.markdown("**🌧️ Tren Curah Hujan (mm) & TSS Outlet (mg/L)**")
    if not df_env.empty:
      chart_env = df_env.set_index("Tanggal")[["Hujan (mm)", "TSS (mg/L)"]]
      st.line_chart(chart_env)
    else:
      st.info(
          "Isi data di menu Hidrologi & Lingkungan untuk melihat grafik tren"
          " hujan."
      )

  st.divider()
  col_title, col_btn = st.columns((3, 1))
  with col_title:
    st.subheader("📋 Riwayat Logsheet Operasional")
  with col_btn:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
      df_logs.to_excel(writer, index=False, sheet_name="Logsheet_Pompa")
      df_env.to_excel(writer, index=False, sheet_name="Kualitas_Air_Hujan")

    st.download_button(
        label="📥 Download Laporan Excel",
        data=buffer.getvalue(),
        file_name=f"Laporan_Dewatering_{kode_klien}_{date.today()}.xlsx",
        mime=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
        use_container_width=True,
    )

  st.dataframe(df_logs, use_container_width=True, hide_index=True)
