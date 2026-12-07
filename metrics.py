"""Metrik respons transien pengendalian temperatur.

Definisi yang digunakan:
- Rise time: selang waktu dari 10% ke 90% perubahan setpoint.
- Overshoot: deviasi puncak melewati setpoint, dibagi besar perubahan setpoint.
- Settling time: waktu pertama sistem masuk dan selanjutnya tetap berada
  dalam pita toleransi terhadap besar perubahan setpoint.
- Error akhir: selisih absolut setpoint dengan rata-rata 10% sampel terakhir.
"""
from __future__ import annotations
from typing import Sequence


def calculate_metrics(times: Sequence[float], temperatures: Sequence[float],
                      setpoint: float, initial_temperature: float | None = None,
                      tolerance_fraction: float = 0.02) -> dict[str, float | None]:
    if (not times or len(times) != len(temperatures) or setpoint <= 0
            or tolerance_fraction <= 0):
        return {"rise_time": None, "overshoot": 0.0, "settling_time": None,
                "steady_state_error": None, "peak_temperature": None}

    start_time = float(times[0])
    initial = float(temperatures[0] if initial_temperature is None else initial_temperature)
    step = float(setpoint) - initial
    step_size = abs(step)

    # Jika tidak ada perubahan setpoint yang berarti, metrik transien tidak relevan.
    if step_size < 1e-9:
        tail_count = max(1, min(len(temperatures), int(len(temperatures) * 0.1)))
        tail_mean = sum(temperatures[-tail_count:]) / tail_count
        return {"rise_time": None, "overshoot": 0.0,
                "settling_time": 0.0 if abs(tail_mean - setpoint) <= 1e-9 else None,
                "steady_state_error": abs(setpoint - tail_mean),
                "peak_temperature": max(temperatures) if step >= 0 else min(temperatures)}

    # Gunakan arah perubahan agar rumus berlaku untuk pemanasan maupun pendinginan.
    direction = 1.0 if step > 0 else -1.0
    progress = [(float(value) - initial) * direction for value in temperatures]
    threshold_10 = 0.1 * step_size
    threshold_90 = 0.9 * step_size

    t10 = t90 = None
    for t, travelled in zip(times, progress):
        if t10 is None and travelled >= threshold_10:
            t10 = float(t) - start_time
        if t90 is None and travelled >= threshold_90:
            t90 = float(t) - start_time
    rise_time = (t90 - t10) if t10 is not None and t90 is not None else None

    # Overshoot dinormalisasi terhadap amplitudo perubahan setpoint, bukan
    # terhadap nilai suhu absolut. Ini adalah definisi standar overshoot step.
    peak_excursion = max(0.0, max((float(value) - setpoint) * direction
                                  for value in temperatures))
    overshoot = peak_excursion / step_size * 100.0

    # Settling band 2% dari amplitudo step. Sistem dianggap stabil pada sampel
    # pertama yang diikuti oleh seluruh sampel tersisa di dalam band.
    band = step_size * tolerance_fraction
    settling_time = None
    for index, (t, value) in enumerate(zip(times, temperatures)):
        if all(abs(float(later) - setpoint) <= band
                for later in temperatures[index:]):
            settling_time = float(t) - start_time
            break

    tail_count = max(1, min(len(temperatures), int(len(temperatures) * 0.1)))
    tail_mean = sum(float(value) for value in temperatures[-tail_count:]) / tail_count
    peak_temperature = (max(temperatures) if direction > 0 else min(temperatures))

    return {"rise_time": rise_time, "overshoot": overshoot,
            "settling_time": settling_time,
            "steady_state_error": abs(setpoint - tail_mean),
            "peak_temperature": float(peak_temperature)}
