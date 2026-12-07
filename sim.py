"""Penghubung controller PID, model termal inkubator, dan data simulasi."""
from __future__ import annotations
from collections import deque
from config import IncubatorParameters, SimulationParameters
from incubator import ChickIncubator
from pid import PIDController
from metrics import calculate_metrics


class IncubatorSimulation:
    def __init__(self) -> None:
        self.incubator_params = IncubatorParameters()
        self.sim_params = SimulationParameters()
        self.incubator = ChickIncubator(self.incubator_params)
        self.pid = PIDController(output_min=self.sim_params.output_min,
                                 output_max=self.sim_params.output_max,
                                 derivative_cutoff_hz=self.sim_params.derivative_cutoff_hz)
        self.setpoint_c = self.sim_params.target_temperature_default_c
        self.elapsed = 0.0
        self.paused = False
        self._physics_accumulator = 0.0
        self._controller_accumulator = 0.0
        self._sample_accumulator = 0.0
        self._last_output = 0.0
        self._response_start_time = 0.0
        self._response_initial_temperature = self.incubator.temperature_c
        # t, setpoint, actual, heater%, ambient, door flag, P, I, D
        self.samples: deque[tuple[float, float, float, float, float, int, float, float, float]] = deque()
        self.reset()

    @property
    def mode(self) -> str:
        if self.pid.ki == 0 and self.pid.kd == 0:
            return "P"
        if self.pid.kd == 0:
            return "PI"
        if self.pid.ki == 0:
            return "PD"
        return "PID"

    def set_mode(self, mode: str) -> None:
        mode_gains = {
            "P": (12.0, 0.0, 0.0),
            "PI": (12.0, 0.15, 0.0),
            "PD": (12.0, 0.0, 10.0),
            "PID": (12.0, 0.15, 10.0),
        }
        if mode not in mode_gains:
            raise ValueError(f"Mode tidak dikenal: {mode}")
        self.pid.set_gains(*mode_gains[mode])
        self.pid.reset()
        self._last_output = 0.0
        self._start_response_measurement()

    def set_gains(self, kp: float, ki: float, kd: float) -> None:
        new_gains = (max(0.0, float(kp)), max(0.0, float(ki)), max(0.0, float(kd)))
        old_gains = (self.pid.kp, self.pid.ki, self.pid.kd)
        if any(abs(new - old) > 1e-6 for new, old in zip(new_gains, old_gains)):
            self.pid.set_gains(*new_gains)
            self._start_response_measurement()

    def set_target(self, temperature_c: float) -> None:
        new_target = max(self.sim_params.target_temperature_min_c,
                         min(self.sim_params.target_temperature_max_c,
                             float(temperature_c)))
        if abs(new_target - self.setpoint_c) > 1e-6:
            self.setpoint_c = new_target
            self._start_response_measurement()

    def _start_response_measurement(self) -> None:
        """Mulai pengukuran respons dari kondisi aktual saat kontrol diubah."""
        self._response_start_time = self.elapsed
        self._response_initial_temperature = self.incubator.temperature_c

    def toggle_door(self) -> None:
        self.incubator.door_open = not self.incubator.door_open

    def reset(self) -> None:
        self.incubator.reset()
        self.elapsed = 0.0
        self._physics_accumulator = 0.0
        self._controller_accumulator = 0.0
        self._sample_accumulator = 0.0
        self._last_output = 0.0
        self.pid.reset()
        self._response_start_time = self.elapsed
        self._response_initial_temperature = self.incubator.temperature_c
        self.samples.clear()
        self.samples.append((0.0, self.setpoint_c, self.incubator.temperature_c,
                             0.0, self.incubator_params.ambient_temperature_c,
                             0, 0.0, 0.0, 0.0))

    def step(self, wall_dt: float, time_scale: float | None = None) -> None:
        if self.paused:
            return
        scale = self.sim_params.time_scale if time_scale is None else max(0.1, float(time_scale))
        remaining = min(max(wall_dt, 0.0) * scale, 0.5)
        h = self.sim_params.physics_dt_s
        self._physics_accumulator += remaining
        while self._physics_accumulator >= h:
            self._controller_accumulator += h
            if self._controller_accumulator + 1e-12 >= self.sim_params.controller_period_s:
                self._last_output = self.pid.update(
                    self.setpoint_c, self.incubator.temperature_c,
                    self.sim_params.controller_period_s
                )
                self._controller_accumulator -= self.sim_params.controller_period_s
            self.incubator.step(self._last_output, h)
            self.elapsed += h
            self._physics_accumulator -= h
            self._sample_accumulator += h
            if self._sample_accumulator + 1e-12 >= self.sim_params.sample_period_s:
                self.samples.append((self.elapsed, self.setpoint_c,
                                     self.incubator.temperature_c,
                                     self.incubator.state.heater_output_pct,
                                     self.incubator_params.ambient_temperature_c,
                                     int(self.incubator.door_open),
                                     self.pid.last_p, self.pid.last_i, self.pid.last_d))
                self._sample_accumulator = 0.0
        while self.samples and self.elapsed - self.samples[0][0] > self.sim_params.history_seconds:
            self.samples.popleft()

    def get_metrics(self) -> dict:
        # Metrik hanya menghitung respons sejak perubahan mode atau setpoint
        # terakhir, bukan mencampur beberapa eksperimen dalam satu grafik.
        data = [row for row in self.samples
                if row[0] >= self._response_start_time - 1e-9]
        if len(data) < 2:
            return calculate_metrics([], [], self.setpoint_c)
        return calculate_metrics([row[0] for row in data], [row[2] for row in data],
                                 self.setpoint_c,
                                 initial_temperature=self._response_initial_temperature)

    def export_csv(self, filepath: str) -> None:
        import csv
        with open(filepath, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(["time_s", "setpoint_c", "temperature_c", "heater_output_pct",
                             "ambient_temperature_c", "door_open", "P_term", "I_term", "D_term",
                             "kp", "ki", "kd"])
            for row in self.samples:
                writer.writerow([*(f"{value:.5f}" if isinstance(value, float) else value for value in row),
                                 self.pid.kp, self.pid.ki, self.pid.kd])
