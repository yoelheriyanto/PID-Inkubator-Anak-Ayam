"""Menjalankan eksperimen terukur P, PI, PD, PID dan gangguan pintu.

Hasil disimpan ke data/ dalam CSV dan PNG untuk dilampirkan pada laporan.
"""
from __future__ import annotations
import csv
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sim import IncubatorSimulation
from metrics import calculate_metrics


OUTPUT_DIR = "data"
SETPOINT_C = 34.0
DURATION_S = 600.0
DT = 0.1
MODES = ["P", "PI", "PD", "PID"]


def run_case(mode: str, disturbance: bool = False, duration: float = DURATION_S):
    sim = IncubatorSimulation()
    sim.set_target(SETPOINT_C)
    sim.set_mode(mode)
    steps = int(duration / DT)
    door_opened = False
    for _ in range(steps):
        if disturbance:
            # Pintu dibuka dari detik 240 hingga 260 sebagai gangguan termal.
            sim.incubator.door_open = 240.0 <= sim.elapsed < 260.0
            if sim.incubator.door_open:
                door_opened = True
        sim.step(DT, time_scale=1.0)
    rows = list(sim.samples)
    metrics = calculate_metrics([row[0] for row in rows], [row[2] for row in rows],
                                sim.setpoint_c, initial_temperature=rows[0][2])
    return rows, metrics


def recovery_after_door(rows, close_time: float = 260.0, setpoint: float = SETPOINT_C,
                        tolerance: float = 0.02):
    initial_temperature = rows[0][2] if rows else setpoint
    band = abs(setpoint - initial_temperature) * tolerance
    post = [row for row in rows if row[0] >= close_time]
    if not post:
        return None
    last_outside = None
    for row in post:
        if abs(row[2] - setpoint) > band:
            last_outside = row[0]
    if last_outside is None:
        return 0.0
    if last_outside >= post[-1][0] - 1e-9:
        return None
    return last_outside - close_time


def write_csv(path, rows, gains):
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["time_s", "setpoint_c", "temperature_c", "heater_output_pct",
                         "ambient_temperature_c", "door_open", "P_term", "I_term", "D_term",
                         "kp", "ki", "kd"])
        for row in rows:
            writer.writerow([*(f"{v:.5f}" if isinstance(v, float) else v for v in row), *gains])


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    results = {}
    summary = []
    for mode in MODES:
        rows, metrics = run_case(mode, disturbance=False)
        results[mode] = rows
        sim_gains = {"P": (12.0, 0.0, 0.0), "PI": (12.0, 0.15, 0.0),
                     "PD": (12.0, 0.0, 10.0), "PID": (12.0, 0.15, 10.0)}[mode]
        write_csv(os.path.join(OUTPUT_DIR, f"pengujian_{mode}.csv"), rows, sim_gains)
        summary.append({"mode": mode, "kp": sim_gains[0], "ki": sim_gains[1],
                        "kd": sim_gains[2], "rise_time_s": metrics["rise_time"],
                        "settling_time_s": metrics["settling_time"],
                        "overshoot_pct": metrics["overshoot"],
                        "steady_state_error_c": metrics["steady_state_error"],
                        "peak_temperature_c": metrics["peak_temperature"],
                        "final_temperature_c": rows[-1][2]})

    # Grafik perbandingan step response.
    fig, ax = plt.subplots(figsize=(10.5, 5.6))
    for mode, rows in results.items():
        ax.plot([r[0] for r in rows], [r[2] for r in rows], label=mode, linewidth=2)
    ax.axhline(SETPOINT_C, linestyle="--", linewidth=1.7, label="Setpoint 34 °C")
    ax.set_title("Perbandingan Respons Suhu untuk P, PI, PD, dan PID")
    ax.set_xlabel("Waktu simulasi (detik)")
    ax.set_ylabel("Temperatur ruang (°C)")
    ax.set_xlim(0, DURATION_S)
    ax.grid(True, alpha=0.25)
    ax.legend(ncol=3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, "grafik_perbandingan_respons.png"), dpi=180)
    plt.close(fig)

    # Uji gangguan pintu dengan controller PID.
    door_rows, door_metrics = run_case("PID", disturbance=True, duration=480.0)
    gains = (12.0, 0.15, 10.0)
    write_csv(os.path.join(OUTPUT_DIR, "pengujian_gangguan_pintu_PID.csv"), door_rows, gains)
    recovery_s = recovery_after_door(door_rows)
    fig, ax = plt.subplots(figsize=(10.5, 5.6))
    ax.plot([r[0] for r in door_rows], [r[2] for r in door_rows],
            label="Temperatur aktual", linewidth=2)
    ax.axhline(SETPOINT_C, linestyle="--", linewidth=1.7, label="Setpoint 34 °C")
    ax.axvspan(240, 260, alpha=0.18, label="Pintu dibuka")
    ax.set_title("Respons PID terhadap Gangguan Pintu Terbuka")
    ax.set_xlabel("Waktu simulasi (detik)")
    ax.set_ylabel("Temperatur ruang (°C)")
    ax.grid(True, alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, "grafik_gangguan_pintu.png"), dpi=180)
    plt.close(fig)

    with open(os.path.join(OUTPUT_DIR, "ringkasan_pengujian.csv"), "w", newline="",
              encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(summary[0].keys()) + ["door_recovery_s"])
        writer.writeheader()
        for row in summary:
            row["door_recovery_s"] = recovery_s if row["mode"] == "PID" else ""
            writer.writerow(row)

    print("Mode | Rise time | Settling | Overshoot | Error tunak | Suhu akhir")
    for row in summary:
        print(f"{row['mode']:>3} | {row['rise_time_s']} | {row['settling_time_s']} | "
              f"{row['overshoot_pct']:.3f}% | {row['steady_state_error_c']:.3f} C | "
              f"{row['final_temperature_c']:.3f} C")
    print(f"PID recovery after door close (2% band): {recovery_s} s")


if __name__ == "__main__":
    main()
