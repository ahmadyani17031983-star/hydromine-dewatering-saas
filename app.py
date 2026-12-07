import base64
from datetime import datetime
import pandas as pd
from sqlalchemy import text
import streamlit as st
import database as db
import view_dashboard as v_dash
import view_operations as v_ops

st.set_page_config(
    page_title="HydroMine Pro - Enterprise Dewatering",
    page_icon="🚰",
    layout="wide",
)

for key_ss in [
    "logged_in",
    "user_role",
    "user_name",
    "username_aktif",
    "kode_klien_aktif",
    "nama_perusahaan_aktif",
]:
  if key_ss not in st.session_state:
    st.session_state[key_ss] = False if key_ss == "logged_in" else None

# =====================================================================
# HALAMAN LOGIN DENGAN PENGECEKAN STATUS & MASA AKTIF LANGGANAN
# =====================================================================
if not st.session_state.logged_in:
  st.markdown(
      "<h2 style='text-align: center; color: #0F172A;'>🚰 HYDROMINE PRO -"
      " ENTERPRISE DEWATERING</h2>",
      unsafe_allow_html=True,
  )
  st.markdown(
      "<h5 style='text-align: center; color: #475569;'>Sistem Manajemen"
      " Kontraktor Dewatering & Hidrologi Tambang (Beli Putus • Berlangganan"
      " • Admin Remote)</h5>",
      unsafe_allow_html=True,
  )
  st.markdown("---")
  _, col2, _ = st.columns((1, 1.3, 1))
  with col2:
    with st.form("login_form"):
      st.subheader("🔒 Login Sistem")
      u = (
          st.text_input(
              "Username", placeholder="operator_demo / engineer_demo / manager_demo"
          )
          .strip()
          .lower()
      )
      p = st.text_input(
          "Password", type="password", placeholder="demo123"
      ).strip()
      if st.form_submit_button("Masuk ke Aplikasi", use_container_width=True):
        with db.engine.connect() as conn:
          hasil = conn.execute(
              text(
                  "SELECT username, nama_lengkap, role, kode_klien FROM"
                  " tb_dewatering_users WHERE username = :u AND password = :p"
              ),
              {"u": u, "p": db.hash_password(p)},
          ).fetchone()

          if hasil is None:
            st.error("Username atau Password salah!")
          elif hasil[2] == "Super Admin":
            st.session_state.logged_in = True
            st.session_state.username_aktif = hasil[0]
            st.session_state.user_name = hasil[1]
            st.session_state.user_role = "Super Admin"
            st.session_state.kode_klien_aktif = "DEMO_MINE"
            st.session_state.nama_perusahaan_aktif = (
                "PT. HYDRO MINE NUSANTARA (DEMO)"
            )
            st.rerun()
          else:
            info_kl = conn.execute(
                text(
                    "SELECT nama_perusahaan, paket_layanan, status_aktif,"
                    " tanggal_expired FROM tb_klien_dewatering WHERE"
                    " kode_klien = :kk"
                ),
                {"kk": hasil[3]},
            ).fetchone()
            hari_ini = datetime.now().strftime("%Y-%m-%d")
            if info_kl is None or info_kl[2] != "AKTIF":
              st.error(
                  "⛔ Akses perusahaan Anda sedang dinonaktifkan. Hubungi Admin"
                  " Sistem."
              )
            elif (
                info_kl[1] in ("Berlangganan", "Terima Bersih")
                and info_kl[3] < hari_ini
            ):
              st.error(
                  f"⏳ Masa aktif paket **{info_kl[1]}** berakhir pada"
                  f" **{info_kl[3]}**. Hubungi Admin untuk perpanjangan."
              )
            else:
              st.session_state.logged_in = True
              st.session_state.username_aktif = hasil[0]
              st.session_state.user_name = hasil[1]
              st.session_state.user_role = hasil[2]
              st.session_state.kode_klien_aktif = hasil[3]
              st.session_state.nama_perusahaan_aktif = info_kl[0]
              st.rerun()
    st.info(
        "💡 **Akun Demo Publik (Password: `demo123`):**\n- Operator:"
        " `operator_demo`\n- Engineer: `engineer_demo`\n- Project Manager:"
        " `manager_demo`"
    )
  st.stop()
# =====================================================================
# KONTROL SUPER ADMIN (MODE REMOTE) & PROFIL PERUSAHAAN AKTIF
# =====================================================================
with st.sidebar:
    if st.session_state.user_role == "Super Admin":
        st.markdown("### 👑 KONTROL SUPER ADMIN")
        with db.engine.connect() as conn:
            df_kl_all = pd.read_sql_query(text("SELECT * FROM tb_klien_dewatering"), conn)
        pilihan_kl = dict(zip(df_kl_all["nama_perusahaan"], df_kl_all["kode_klien"]))
        nama_terpilih = st.selectbox(
            "⛏️ Kelola Perusahaan (Remote):",
            list(pilihan_kl.keys()),
            index=list(pilihan_kl.keys()).index(st.session_state.nama_perusahaan_aktif)
            if st.session_state.nama_perusahaan_aktif in pilihan_kl else 0,
        )
        if pilihan_kl[nama_terpilih] != st.session_state.kode_klien_aktif:
            st.session_state.nama_perusahaan_aktif = nama_terpilih
            st.session_state.kode_klien_aktif = pilihan_kl[nama_terpilih]
            st.rerun()

KODE_KLIEN = st.session_state.kode_klien_aktif
NAMA_PERUSAHAAN = st.session_state.nama_perusahaan_aktif
with db.engine.connect() as conn:
    row_cfg = conn.execute(
        text("SELECT tagline, paket_layanan, status_aktif, tanggal_expired, logo_b64 FROM tb_klien_dewatering WHERE kode_klien = :kk"),
        {"kk": KODE_KLIEN},
    ).fetchone()
TAGLINE_AKTIF = row_cfg[0] if row_cfg else "Enterprise Mine Dewatering"
PAKET_AKTIF = row_cfg[1] if row_cfg else "Berlangganan"
EXPIRED_AKTIF = row_cfg[3] if row_cfg else "-"
LOGO_B64 = row_cfg[4] if (row_cfg and row_cfg[4]) else ""

with st.sidebar:
    if LOGO_B64:
        st.markdown(
            f"<div style='text-align:center; margin-bottom:8px;'><img src='data:image/png;base64,{LOGO_B64}' style='max-height:75px; border-radius:8px;'></div>",
            unsafe_allow_html=True,
        )
    st.title(f"🚰 {NAMA_PERUSAHAAN}")
    st.caption(TAGLINE_AKTIF)
    st.write(f"👤 **{st.session_state.user_name}**")
    st.caption(f"Role: **{st.session_state.user_role}** | Paket: **{PAKET_AKTIF}**")
    if st.button("🚪 Keluar (Logout)", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()

st.title(f"🚰 {NAMA_PERUSAHAAN}")
st.caption(f"{TAGLINE_AKTIF} • Paket: **{PAKET_AKTIF}** (Aktif s/d {EXPIRED_AKTIF})")

df_sites = db.get_sites(KODE_KLIEN)
df_pumps = db.get_pumps(KODE_KLIEN)
df_sumps = db.get_sumps(KODE_KLIEN)

active_pumps = df_pumps[df_pumps["status"] == "Active"] if not df_pumps.empty else df_pumps
pump_opts = {f"{r['unit_code']} - {r['pump_model']}": int(r["pump_id"]) for _, r in active_pumps.iterrows()} if not active_pumps.empty else {}
sump_opts = {r["sump_name"]: int(r["sump_id"]) for _, r in df_sumps.iterrows()} if not df_sumps.empty else {}
site_opts = {f"{r['site_code']} - {r['site_name']}": int(r["site_id"]) for _, r in df_sites.iterrows()} if not df_sites.empty else {}
role = st.session_state.user_role
if role == "Super Admin":
  menus = [
      "👑 Manajemen Klien & Paket",
      "📊 Dashboard & Grafik",
      "📝 Logsheet Pompa",
      "🌧️ Hidrologi & Lingkungan",
      "🧮 Kalkulator Engineering",
      "⚙️ Manajemen Aset",
  ]
elif role == "Operator Lapangan":
  menus = ["📝 Logsheet Pompa", "🌧️ Hidrologi & Lingkungan"]
elif role == "Dewatering Engineer":
  menus = [
      "📊 Dashboard & Grafik",
      "🌧️ Hidrologi & Lingkungan",
      "🧮 Kalkulator Engineering",
      "⚙️ Manajemen Aset",
  ]
else:
  menus = [
      "📊 Dashboard & Grafik",
      "📝 Logsheet Pompa",
      "🌧️ Hidrologi & Lingkungan",
      "🧮 Kalkulator Engineering",
      "⚙️ Manajemen Aset",
  ]

tabs = st.tabs(menus)
tab_map = dict(zip(menus, tabs))

if "👑 Manajemen Klien & Paket" in tab_map and role == "Super Admin":
  with tab_map["👑 Manajemen Klien & Paket"]:
    st.subheader("👑 Kontrol Klien Kontraktor, Logo & Masa Aktif Langganan")
    with db.engine.connect() as conn:
      df_kl = pd.read_sql_query(
          text(
              "SELECT kode_klien, nama_perusahaan, tagline, paket_layanan,"
              " status_aktif, tanggal_expired FROM tb_klien_dewatering"
          ),
          conn,
      )
      df_us = pd.read_sql_query(
          text(
              "SELECT id, username, nama_lengkap, role, kode_klien FROM"
              " tb_dewatering_users"
          ),
          conn,
      )
    st.dataframe(df_kl, use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    with c1:
      st.markdown("#### ➕ Daftarkan Klien / Perusahaan Baru")
      with st.form("form_add_klien_dew"):
        kd_b = (
            st.text_input(
                "Kode Perusahaan (tanpa spasi, misal: VALE_PIT1)"
            )
            .strip()
            .upper()
        )
        nm_b = st.text_input("Nama Perusahaan").strip()
        tg_b = st.text_input(
            "Tagline", value="Mine Dewatering & Water Management"
        ).strip()
        pk_b = st.selectbox(
            "Paket Layanan", ["Berlangganan", "Terima Bersih", "Beli Putus"]
        )
        ex_b = st.date_input("Masa Aktif Sampai", datetime(2027, 12, 31))
        u_pm = st.text_input("Username Project Manager").strip().lower()
        p_pm = st.text_input(
            "Password Project Manager", type="password"
        ).strip()
        u_op = (
            st.text_input("Username Operator Lapangan (Opsional)")
            .strip()
            .lower()
        )
        p_op = st.text_input(
            "Password Operator (Opsional)", type="password"
        ).strip()
        if st.form_submit_button("Simpan Perusahaan & Buat Akun"):
          if kd_b and nm_b and u_pm and p_pm:
            with db.engine.begin() as conn:
              conn.execute(
                  text(
                      "INSERT INTO tb_klien_dewatering VALUES (:k, :n, :t, :p,"
                      " 'AKTIF', :e, '')"
                  ),
                  {
                      "k": kd_b,
                      "n": nm_b,
                      "t": tg_b,
                      "p": pk_b,
                      "e": ex_b.strftime("%Y-%m-%d"),
                  },
              )
              conn.execute(
                  text(
                      "INSERT INTO tb_dewatering_users (username, password,"
                      " nama_lengkap, role, kode_klien) VALUES (:u, :pw, :nl,"
                      " 'Project Manager', :k)"
                  ),
                  {
                      "u": u_pm,
                      "pw": db.hash_password(p_pm),
                      "nl": f"PM {nm_b}",
                      "k": kd_b,
                  },
              )
              if u_op and p_op:
                conn.execute(
                    text(
                        "INSERT INTO tb_dewatering_users (username, password,"
                        " nama_lengkap, role, kode_klien) VALUES (:u, :pw,"
                        " :nl, 'Operator Lapangan', :k)"
                    ),
                    {
                        "u": u_op,
                        "pw": db.hash_password(p_op),
                        "nl": f"Operator {nm_b}",
                        "k": kd_b,
                    },
                )
            db.insert_site(kd_b, "SITE-01", "Pit Utama", nm_b)
            st.success(f"✅ Perusahaan {nm_b} berhasil didaftarkan!")
            st.rerun()

    with c2:
      st.markdown("#### 🔄 Edit Nama, Logo, Tagline & Masa Aktif")
      with st.form("form_upd_klien_dew"):
        sel_k = st.selectbox(
            "Pilih Kode Perusahaan:", df_kl["kode_klien"].tolist()
        )
        row_sel = df_kl[df_kl["kode_klien"] == sel_k].iloc[0]
        nm_u = st.text_input(
            "Nama Perusahaan:", value=row_sel["nama_perusahaan"]
        ).strip()
        tg_u = st.text_input("Tagline:", value=row_sel["tagline"]).strip()
        up_logo = st.file_uploader(
            "Upload Logo Perusahaan (PNG/JPG):", type=["png", "jpg", "jpeg"]
        )
        st_u = st.selectbox("Status Akses:", ["AKTIF", "NONAKTIF"])
        pk_u = st.selectbox(
            "Ubah Paket:", ["Berlangganan", "Terima Bersih", "Beli Putus"]
        )
        ex_u = st.date_input("Perpanjang Expired Sampai:", datetime(2027, 12, 31))
        if st.form_submit_button("Simpan Perubahan Perusahaan"):
          with db.engine.begin() as conn:
            if up_logo is not None:
              b64_img = base64.b64encode(up_logo.read()).decode("utf-8")
              conn.execute(
                  text(
                      "UPDATE tb_klien_dewatering SET nama_perusahaan=:n,"
                      " tagline=:t, status_aktif=:s, paket_layanan=:p,"
                      " tanggal_expired=:e, logo_b64=:lg WHERE kode_klien=:k"
                  ),
                  {
                      "n": nm_u,
                      "t": tg_u,
                      "s": st_u,
                      "p": pk_u,
                      "e": ex_u.strftime("%Y-%m-%d"),
                      "lg": b64_img,
                      "k": sel_k,
                  },
              )
            else:
              conn.execute(
                  text(
                      "UPDATE tb_klien_dewatering SET nama_perusahaan=:n,"
                      " tagline=:t, status_aktif=:s, paket_layanan=:p,"
                      " tanggal_expired=:e WHERE kode_klien=:k"
                  ),
                  {
                      "n": nm_u,
                      "t": tg_u,
                      "s": st_u,
                      "p": pk_u,
                      "e": ex_u.strftime("%Y-%m-%d"),
                      "k": sel_k,
                  },
              )
          if sel_k == KODE_KLIEN:
            st.session_state.nama_perusahaan_aktif = nm_u
          st.success("✅ Data perusahaan & logo diperbarui!")
          st.rerun()

    st.markdown("**👥 Daftar Akun Pengguna Semua Perusahaan**")
    st.dataframe(df_us, use_container_width=True, hide_index=True)

if "📊 Dashboard & Grafik" in tab_map:
  with tab_map["📊 Dashboard & Grafik"]:
    v_dash.render_dashboard(KODE_KLIEN)
if "📝 Logsheet Pompa" in tab_map:
  with tab_map["📝 Logsheet Pompa"]:
    v_ops.render_logsheet(
        KODE_KLIEN, pump_opts, sump_opts, st.session_state.user_name
    )
if "🌧️ Hidrologi & Lingkungan" in tab_map:
  with tab_map["🌧️ Hidrologi & Lingkungan"]:
    v_ops.render_environment(KODE_KLIEN, sump_opts)
if "🧮 Kalkulator Engineering" in tab_map:
  with tab_map["🧮 Kalkulator Engineering"]:
    v_ops.render_engineering()
if "⚙️ Manajemen Aset" in tab_map:
  with tab_map["⚙️ Manajemen Aset"]:
    v_ops.render_assets(KODE_KLIEN, site_opts, df_pumps, df_sumps)
