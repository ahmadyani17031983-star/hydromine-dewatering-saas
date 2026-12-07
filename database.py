import hashlib
import os
import pandas as pd
from sqlalchemy import create_engine, text
import streamlit as st

try:
  DB_URI = st.secrets["DEWATERING_DB_URI"]
  SUPERADMIN_USER = st.secrets.get("SUPERADMIN_USER", "superadmin")
  SUPERADMIN_PASS = st.secrets.get("SUPERADMIN_PASS", "ahmad747admin")
except Exception:
  DB_URI = os.getenv(
    "DEWATERING_DB_URI",
    "mysql+pymysql://root:uwa1hizan2elang3@localhost/db_dewatering",
)

  SUPERADMIN_USER = "superadmin"
  SUPERADMIN_PASS = "ahmad747admin"

engine = create_engine(DB_URI, pool_pre_ping=True)


def hash_password(pwd: str) -> str:
  return hashlib.sha256(pwd.encode("utf-8")).hexdigest()


def pastikan_kolom_kode_klien(conn, nama_tabel):
  cols = [
      r[0]
      for r in conn.execute(text(f"SHOW COLUMNS FROM {nama_tabel}")).fetchall()
  ]
  if "kode_klien" not in cols:
    conn.execute(
        text(
            f"ALTER TABLE {nama_tabel} ADD COLUMN kode_klien VARCHAR(40)"
            " DEFAULT 'DEMO_MINE'"
        )
    )


def init_dewatering_db():
  with engine.begin() as conn:
    conn.execute(text("""
            CREATE TABLE IF NOT EXISTS tb_klien_dewatering (
                kode_klien VARCHAR(40) PRIMARY KEY,
                nama_perusahaan VARCHAR(100),
                tagline VARCHAR(150),
                paket_layanan VARCHAR(30),
                status_aktif VARCHAR(20),
                tanggal_expired VARCHAR(20),
                logo_b64 LONGTEXT
            )
        """))
    conn.execute(text("""
            CREATE TABLE IF NOT EXISTS tb_dewatering_users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(60) UNIQUE,
                password VARCHAR(100),
                nama_lengkap VARCHAR(100),
                role VARCHAR(40),
                kode_klien VARCHAR(40)
            )
        """))
    conn.execute(text("""
            CREATE TABLE IF NOT EXISTS master_sites (
                site_id INT AUTO_INCREMENT PRIMARY KEY,
                kode_klien VARCHAR(40) DEFAULT 'DEMO_MINE',
                site_code VARCHAR(30),
                site_name VARCHAR(100),
                client_name VARCHAR(100)
            )
        """))
    conn.execute(text("""
            CREATE TABLE IF NOT EXISTS master_pumps (
                pump_id INT AUTO_INCREMENT PRIMARY KEY,
                kode_klien VARCHAR(40) DEFAULT 'DEMO_MINE',
                site_id INT,
                unit_code VARCHAR(30),
                pump_model VARCHAR(100),
                max_capacity_m3h DOUBLE,
                fuel_tank_cap_liter DOUBLE,
                status VARCHAR(20)
            )
        """))
    conn.execute(text("""
            CREATE TABLE IF NOT EXISTS master_sumps (
                sump_id INT AUTO_INCREMENT PRIMARY KEY,
                kode_klien VARCHAR(40) DEFAULT 'DEMO_MINE',
                site_id INT,
                sump_name VARCHAR(100),
                catchment_area_ha DOUBLE,
                warning_level_mdpl DOUBLE,
                critical_level_mdpl DOUBLE
            )
        """))
    conn.execute(text("""
            CREATE TABLE IF NOT EXISTS pump_logsheets (
                log_id INT AUTO_INCREMENT PRIMARY KEY,
                kode_klien VARCHAR(40) DEFAULT 'DEMO_MINE',
                log_date DATE,
                shift VARCHAR(30),
                pump_id INT,
                sump_id INT,
                operator_name VARCHAR(100),
                hm_start DOUBLE,
                hm_end DOUBLE,
                running_hours DOUBLE,
                standby_hours DOUBLE,
                breakdown_hours DOUBLE,
                avg_flowrate_m3h DOUBLE,
                fuel_refill_liter DOUBLE,
                notes TEXT
            )
        """))
    conn.execute(text("""
            CREATE TABLE IF NOT EXISTS rainfall_water_logs (
                env_id INT AUTO_INCREMENT PRIMARY KEY,
                kode_klien VARCHAR(40) DEFAULT 'DEMO_MINE',
                record_date DATE,
                sump_id INT,
                rainfall_mm DOUBLE,
                water_elevation_mdpl DOUBLE,
                outlet_ph DOUBLE,
                outlet_tss_mgl DOUBLE,
                alum_dosing_kg DOUBLE,
                lime_dosing_kg DOUBLE
            )
        """))

    for tbl in [
        "master_sites",
        "master_pumps",
        "master_sumps",
        "pump_logsheets",
        "rainfall_water_logs",
    ]:
      pastikan_kolom_kode_klien(conn, tbl)

    if (
        conn.execute(
            text(
                "SELECT COUNT(*) FROM tb_dewatering_users WHERE role = 'Super"
                " Admin'"
            )
        ).scalar()
        == 0
    ):
      conn.execute(
          text(
              "INSERT IGNORE INTO tb_dewatering_users (username, password,"
              " nama_lengkap, role, kode_klien) VALUES (:u, :p, 'Ahmad Yani,"
              " S.T. (Super Admin)', 'Super Admin', 'ALL')"
          ),
          {
              "u": SUPERADMIN_USER.lower(),
              "p": hash_password(SUPERADMIN_PASS),
          },
      )

    if (
        conn.execute(
            text(
                "SELECT COUNT(*) FROM tb_klien_dewatering WHERE kode_klien ="
                " 'DEMO_MINE'"
            )
        ).scalar()
        == 0
    ):
      conn.execute(text("""
                INSERT INTO tb_klien_dewatering VALUES
                ('DEMO_MINE', 'PT. HYDRO MINE NUSANTARA (DEMO)', 'Enterprise Mine Dewatering & Hydrology Control',
                 'Berlangganan', 'AKTIF', '2030-12-31', '')
            """))
      conn.execute(
          text("""
                    INSERT IGNORE INTO tb_dewatering_users (username, password, nama_lengkap, role, kode_klien) VALUES
                    ('operator_demo', :p1, 'Budi (Pumpman Demo)', 'Operator Lapangan', 'DEMO_MINE'),
                    ('engineer_demo', :p2, 'Rizky, S.T. (Engineer Demo)', 'Dewatering Engineer', 'DEMO_MINE'),
                    ('manager_demo', :p3, 'Hendra Wijaya (PM Demo)', 'Project Manager', 'DEMO_MINE')
                """),
          {
              "p1": hash_password("demo123"),
              "p2": hash_password("demo123"),
              "p3": hash_password("demo123"),
          },
      )
      conn.execute(
          text(
              "INSERT INTO master_sites (kode_klien, site_code, site_name,"
              " client_name) VALUES ('DEMO_MINE', 'SITE-01', 'Pit Utama"
              " Nickel Dewatering', 'PT. Tambang Nusantara')"
          )
      )
      site_demo_id = conn.execute(
          text(
              "SELECT site_id FROM master_sites WHERE kode_klien = 'DEMO_MINE'"
              " LIMIT 1"
          )
      ).scalar()
      conn.execute(
          text(
              "INSERT INTO master_pumps (kode_klien, site_id, unit_code,"
              " pump_model, max_capacity_m3h, fuel_tank_cap_liter, status)"
              " VALUES ('DEMO_MINE', :sid, 'PMP-01', 'Multiflo MF-420', 450.0,"
              " 1200.0, 'Active'), ('DEMO_MINE', :sid, 'PMP-02', 'Sykes HH150',"
              " 380.0, 1000.0, 'Active')"
          ),
          {"sid": site_demo_id},
      )
      conn.execute(
          text(
              "INSERT INTO master_sumps (kode_klien, site_id, sump_name,"
              " catchment_area_ha, warning_level_mdpl, critical_level_mdpl)"
              " VALUES ('DEMO_MINE', :sid, 'Sump Pit Selatan', 65.5, -42.0,"
              " -39.0), ('DEMO_MINE', :sid, 'Settling Pond 01', 25.0, -15.0,"
              " -13.0)"
          ),
          {"sid": site_demo_id},
      )


init_dewatering_db()
# --- MASTER DATA TERISOLASI PER KODE_KLIEN ---
def get_sites(kode_klien="DEMO_MINE"):
  return pd.read_sql(
      text(
          "SELECT site_id, site_code, site_name, client_name FROM master_sites"
          " WHERE kode_klien = :k"
      ),
      engine,
      params={"k": kode_klien},
  )


def get_pumps(kode_klien="DEMO_MINE"):
  return pd.read_sql(
      text(
          "SELECT pump_id, unit_code, pump_model, max_capacity_m3h, status FROM"
          " master_pumps WHERE kode_klien = :k"
      ),
      engine,
      params={"k": kode_klien},
  )


def get_sumps(kode_klien="DEMO_MINE"):
  return pd.read_sql(
      text(
          "SELECT sump_id, sump_name, catchment_area_ha, warning_level_mdpl,"
          " critical_level_mdpl FROM master_sumps WHERE kode_klien = :k"
      ),
      engine,
      params={"k": kode_klien},
  )


def insert_pump(kode_klien, site_id, unit_code, pump_model, max_cap, fuel_cap):
  query = text("""
        INSERT INTO master_pumps (kode_klien, site_id, unit_code, pump_model, max_capacity_m3h, fuel_tank_cap_liter, status)
        VALUES (:kode_klien, :site_id, :unit_code, :pump_model, :max_cap, :fuel_cap, 'Active')
    """)
  with engine.begin() as conn:
    conn.execute(
        query,
        {
            "kode_klien": kode_klien,
            "site_id": site_id,
            "unit_code": unit_code,
            "pump_model": pump_model,
            "max_cap": max_cap,
            "fuel_cap": fuel_cap,
        },
    )


def insert_sump(kode_klien, site_id, sump_name, area_ha, warn_lvl, crit_lvl):
  query = text("""
        INSERT INTO master_sumps (kode_klien, site_id, sump_name, catchment_area_ha, warning_level_mdpl, critical_level_mdpl)
        VALUES (:kode_klien, :site_id, :sump_name, :area_ha, :warn_lvl, :crit_lvl)
    """)
  with engine.begin() as conn:
    conn.execute(
        query,
        {
            "kode_klien": kode_klien,
            "site_id": site_id,
            "sump_name": sump_name,
            "area_ha": area_ha,
            "warn_lvl": warn_lvl,
            "crit_lvl": crit_lvl,
        },
    )


def insert_site(kode_klien, site_code, site_name, client_name):
  with engine.begin() as conn:
    conn.execute(
        text(
            "INSERT INTO master_sites (kode_klien, site_code, site_name,"
            " client_name) VALUES (:k, :sc, :sn, :cn)"
        ),
        {"k": kode_klien, "sc": site_code, "sn": site_name, "cn": client_name},
    )


# --- OPERASIONAL POMPA ---
def insert_logsheet(data_dict):
  if "kode_klien" not in data_dict:
    data_dict["kode_klien"] = "DEMO_MINE"
  query = text("""
        INSERT INTO pump_logsheets 
        (kode_klien, log_date, shift, pump_id, sump_id, operator_name, hm_start, hm_end, 
         running_hours, standby_hours, breakdown_hours, avg_flowrate_m3h, fuel_refill_liter, notes)
        VALUES (:kode_klien, :tgl, :shift, :pump_id, :sump_id, :operator, :hm_start, :hm_end, 
                :running, :standby, :breakdown, :debit, :solar, :catatan)
    """)
  with engine.begin() as conn:
    conn.execute(query, data_dict)


def get_all_logsheets(kode_klien="DEMO_MINE"):
  query = text("""
        SELECT l.log_id AS ID, l.log_date AS Tanggal, l.shift AS Shift, p.unit_code AS Unit, 
               s.sump_name AS Sump, l.running_hours AS `Jam Jalan`, 
               l.breakdown_hours AS `Jam Rusak`, l.avg_flowrate_m3h AS `Debit (m3/j)`,
               l.fuel_refill_liter AS `Solar (L)`, l.operator_name AS Operator
        FROM pump_logsheets l
        JOIN master_pumps p ON l.pump_id = p.pump_id
        JOIN master_sumps s ON l.sump_id = s.sump_id
        WHERE l.kode_klien = :k
        ORDER BY l.log_id DESC
    """)
  return pd.read_sql(query, engine, params={"k": kode_klien})


# --- HIDROLOGI & KUALITAS AIR ---
def insert_env_log(data_dict):
  if "kode_klien" not in data_dict:
    data_dict["kode_klien"] = "DEMO_MINE"
  query = text("""
        INSERT INTO rainfall_water_logs 
        (kode_klien, record_date, sump_id, rainfall_mm, water_elevation_mdpl, outlet_ph, outlet_tss_mgl, alum_dosing_kg, lime_dosing_kg)
        VALUES (:kode_klien, :tgl, :sump_id, :hujan, :elevasi, :ph, :tss, :tawas, :kapur)
    """)
  with engine.begin() as conn:
    conn.execute(query, data_dict)


def get_env_logs(kode_klien="DEMO_MINE"):
  query = text("""
        SELECT r.record_date AS Tanggal, s.sump_name AS Sump, r.rainfall_mm AS `Hujan (mm)`,
               r.water_elevation_mdpl AS `Elevasi (mdpl)`, r.outlet_ph AS `pH`, 
               r.outlet_tss_mgl AS `TSS (mg/L)`, r.alum_dosing_kg AS `Tawas (kg)`, r.lime_dosing_kg AS `Kapur (kg)`
        FROM rainfall_water_logs r
        JOIN master_sumps s ON r.sump_id = s.sump_id
        WHERE r.kode_klien = :k
        ORDER BY r.env_id DESC
    """)
  return pd.read_sql(query, engine, params={"k": kode_klien})
