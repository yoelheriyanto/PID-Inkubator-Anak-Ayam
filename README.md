# PID Temperature Control - Inkubator Anak Ayam

Proyek simulasi pengendali PID untuk menjaga temperatur ruang pemanas anak ayam (*brooder*) pada nilai setpoint. Struktur program dipisahkan menjadi pengendali, model termal, orkestrasi simulasi, metrik, komponen UI, dan visualisasi. Pendekatan modular ini mengikuti pola pemisahan kode pada referensi PID Drone Simulation dan PID Line Follower Simulation.

> **Batas ruang lingkup:** Proyek ini memodelkan *brooder* untuk anak ayam yang baru menetas, bukan mesin penetas telur. Setpoint awal 34 °C adalah nilai demonstrasi di dalam rentang panduan brooding awal. Pada praktiknya, suhu perlu diukur pada tinggi anak ayam dan disesuaikan menurut umur, distribusi panas, ventilasi, serta perilaku anak ayam. Sediakan area lebih sejuk agar anak ayam dapat memilih zona nyaman.

## Fitur

- Simulasi suhu ruang dengan model kapasitas termal dan kehilangan panas.
- Pengendali P, PI, PD, dan PID.
- Pengaturan Kp, Ki, Kd, setpoint suhu, suhu lingkungan, dan kecepatan waktu simulasi.
- Visualisasi ruang brooder, pemanas, anak ayam, dan termometer.
- Grafik setpoint terhadap suhu aktual.
- Gangguan pintu terbuka untuk menguji pemulihan sistem.
- Pembatas output pemanas 0-100% dan pemutus suhu tinggi 38 °C.
- Metrik rise time, settling time, overshoot, dan error tunak.
- Ekspor data simulasi ke CSV dan screenshot.

## Struktur folder

```text
PID_Inkubator_Anak_Ayam/
├── main.py                 # aplikasi dan event loop Pygame
├── pid.py                  # algoritma PID diskrit
├── sim.py                  # loop kontrol dan pengelolaan eksperimen
├── incubator.py            # model termal brooder
├── config.py               # parameter sistem dan warna UI
├── metrics.py              # metrik respons transien
├── ui.py                   # tombol dan slider Pygame
├── gfx.py                  # grafik dan gambar ruang inkubator
├── run_experiments.py      # pengujian P/PI/PD/PID dan gangguan
├── test_simulation.py      # pengujian unit
├── requirements.txt
└── data/                   # CSV dan grafik hasil uji
```

## Persyaratan

- Python 3.10 atau lebih baru
- Pygame 2.5 atau lebih baru
- Matplotlib 3.7 atau lebih baru

## Instalasi pada Windows

Buka terminal pada folder proyek, kemudian jalankan:

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Menjalankan aplikasi

```powershell
python main.py
```

Pada panel kanan, pilih mode P/PI/PD/PID, atur nilai parameter dan setpoint. Tombol **BUKA PINTU** memberikan gangguan kehilangan panas. Tombol **EKSPOR CSV** menyimpan sampel data dan **SCREENSHOT** menyimpan tampilan aplikasi.

## Menjalankan pengujian dan membuat grafik laporan

```powershell
python run_experiments.py
```

Hasilnya tersimpan di folder `data/` berupa `pengujian_P.csv`, `pengujian_PI.csv`, `pengujian_PD.csv`, `pengujian_PID.csv`, CSV gangguan, ringkasan pengujian, dan grafik PNG.

## Menjalankan tes

```powershell
python -m unittest -v
```

## Model matematis

Neraca energi sederhana ruang brooder:

\[
C_{th}\frac{dT}{dt}=P_h u-H(T-T_a)-Q_d
\]

dengan:

- `C_th` = kapasitas termal efektif (J/°C)
- `P_h` = daya pemanas maksimum (W)
- `u` = duty cycle pemanas (0 sampai 1)
- `H` = koefisien kehilangan panas (W/°C)
- `T` = temperatur ruang (°C)
- `T_a` = temperatur lingkungan (°C)
- `Q_d` = tambahan kehilangan panas akibat gangguan (W)

Diskretisasi Euler maju dengan interval waktu `dt`:

\[
T_{k+1}=T_k+\frac{dt}{C_{th}}[P_h u_k-H(T_k-T_a)-Q_d]
\]

Untuk pintu terbuka, model menaikkan koefisien kehilangan panas menjadi `door_heat_loss_multiplier × H`. Model ini merupakan pendekatan orde-terpusat (lumped thermal model), bukan model CFD atau hasil kalibrasi alat fisik.

## Ringkasan hasil uji awal

Pengujian default menggunakan setpoint 34 °C, suhu awal/lingkungan 26 °C, dan durasi 600 detik. Hasil komputasi yang tersimpan pada `data/ringkasan_pengujian.csv` menunjukkan:

| Mode | Rise time (10–90%) | Settling time (pita 2%) | Overshoot | Error tunak |
|---|---:|---:|---:|---:|
| P | Tidak mencapai 90% | Belum stabil | 0.000% | 2.353 °C |
| PI | 81.0 s | 287.0 s | 3.881% | ~0.000 °C |
| PD | Tidak mencapai 90% | Belum stabil | 0.000% | 2.353 °C |
| PID | 81.5 s | 293.0 s | 4.093% | ~0.000 °C |

Metrik transien dinormalisasi terhadap amplitudo perubahan setpoint (34 − 26 = 8 °C). Dengan demikian pita settling 2% adalah ±0.16 °C, bukan 2% dari suhu absolut 34 °C. Pengukuran metrik dimulai ulang ketika mode controller atau setpoint diubah. Hasil ini hanya berlaku pada parameter model simulasi, bukan pengujian perangkat inkubator fisik.

## Catatan interpretasi

- Pengendali P dan PD tidak memiliki aksi integral sehingga dapat menyisakan error tunak pada plant dengan pemanas terbatas.
- Aksi integral pada PI/PID membantu menghilangkan error tunak, tetapi tuning berlebihan dapat memperbesar overshoot atau memperlambat pemulihan.
- Nilai parameter default merupakan hasil tuning simulasi untuk model dan setpoint yang disediakan; parameter ini belum tervalidasi terhadap perangkat inkubator nyata.
- Saat mengubah Kp/Ki/Kd atau setpoint, tunggu beberapa sampel baru sebelum membaca metrik. Untuk membandingkan eksperimen secara konsisten, gunakan Reset dan mulai setiap mode dari suhu awal yang sama.
- Pemutus suhu 38 °C adalah lapisan keselamatan perangkat lunak pada simulasi, bukan pengganti thermostat independen, fuse thermal, dan proteksi perangkat keras.

## Referensi utama proyek

- https://github.com/Asyaffa/PID-Drone-Simulation
- https://github.com/Asyaffa/PID-LF-Simulation
