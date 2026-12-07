import math


def hitung_tdh_dan_pipa(
    debit_m3h,
    static_head_m,
    panjang_pipa_m,
    diameter_pipa_inch,
    c_hazen=140,
    efisiensi_pompa=0.70,
):
  """Menghitung Friction Loss (Hazen-Williams), Total Dynamic Head (TDH),

  Kecepatan Aliran, dan Kebutuhan Daya Pompa (kW).
  """
  if debit_m3h <= 0 or diameter_pipa_inch <= 0:
    return 0.0, 0.0, 0.0, 0.0

  q_m3s = debit_m3h / 3600.0
  d_m = diameter_pipa_inch * 0.0254
  luas_penampang = 0.25 * math.pi * (d_m**2)
  kecepatan_aliran = q_m3s / luas_penampang

  # Rumus Hazen-Williams untuk Friction Loss (hf) dalam meter
  hf = (
      10.67
      * panjang_pipa_m
      * (q_m3s**1.852)
      / ((c_hazen**1.852) * (d_m**4.87))
  )

  # Minor Loss (belokan/elbow, valve, fitting) sekitar 10% dari friction loss
  minor_loss = 0.10 * hf
  tdh = static_head_m + hf + minor_loss

  # Kebutuhan Daya Hidrolik & Poros Pompa (kW)
  eta = max(efisiensi_pompa, 0.30)
  daya_kw = (1000.0 * 9.81 * q_m3s * tdh) / (1000.0 * eta)

  return round(hf, 2), round(tdh, 2), round(kecepatan_aliran, 2), round(daya_kw, 1)


def hitung_hidrologi_dan_kimia(
    luas_ha, curah_hujan_mm, koef_limpasan, tss_aktual, debit_outlet_m3h
):
  """Menghitung volume limpasan hujan ke sump, estimasi waktu pengeringan (jam),

  serta kebutuhan dosis tawas (Alum) untuk Settling Pond.
  """
  volume_limpasan_m3 = (
      (luas_ha * 10000.0) * (curah_hujan_mm / 1000.0) * koef_limpasan
  )

  waktu_kering_jam = (
      volume_limpasan_m3 / debit_outlet_m3h if debit_outlet_m3h > 0 else 0.0
  )

  if tss_aktual <= 400:
    dosis_ppm = 0.0
  elif tss_aktual <= 1000:
    dosis_ppm = 40.0
  else:
    dosis_ppm = 75.0

  kebutuhan_tawas_kg_jam = (debit_outlet_m3h * dosis_ppm) / 1000.0
  return (
      round(volume_limpasan_m3, 1),
      round(waktu_kering_jam, 1),
      round(kebutuhan_tawas_kg_jam, 2),
  )
