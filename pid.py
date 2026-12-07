"""PID diskrit untuk pengendalian suhu dengan derivative-on-measurement.

Keluaran berupa duty cycle pemanas 0..100%. Derivatif diberi low-pass filter,
sementara conditional integration mencegah integral windup saat saturasi.
"""
from __future__ import annotations
import math


class PIDController:
    def __init__(self, kp: float = 12.0, ki: float = 0.15, kd: float = 10.0,
                 output_min: float = 0.0, output_max: float = 100.0,
                 derivative_cutoff_hz: float = 0.08) -> None:
        self.output_min = float(output_min)
        self.output_max = float(output_max)
        self.derivative_cutoff_hz = max(0.001, float(derivative_cutoff_hz))
        self.set_gains(kp, ki, kd)
        self.reset()

    def set_gains(self, kp: float, ki: float, kd: float) -> None:
        self.kp = max(0.0, float(kp))
        self.ki = max(0.0, float(ki))
        self.kd = max(0.0, float(kd))

    def reset(self) -> None:
        self.integral = 0.0
        self.derivative_filtered = 0.0
        self.previous_measurement: float | None = None
        self.last_p = 0.0
        self.last_i = 0.0
        self.last_d = 0.0
        self.output = 0.0
        self.error = 0.0

    def update(self, setpoint: float, measurement: float, dt: float) -> float:
        if dt <= 0.0:
            raise ValueError("dt harus lebih besar dari nol")

        error = float(setpoint) - float(measurement)
        p_term = self.kp * error

        # Derivative-on-measurement mencegah derivative kick saat setpoint berubah.
        if self.previous_measurement is None:
            derivative_raw = 0.0
        else:
            derivative_raw = -(float(measurement) - self.previous_measurement) / dt

        tau_filter = 1.0 / (2.0 * math.pi * self.derivative_cutoff_hz)
        alpha = dt / (dt + tau_filter)
        self.derivative_filtered += alpha * (derivative_raw - self.derivative_filtered)
        d_term = self.kd * self.derivative_filtered

        proposed_integral = self.integral + self.ki * error * dt
        candidate = p_term + proposed_integral + d_term
        pushes_high = candidate > self.output_max and error > 0.0
        pushes_low = candidate < self.output_min and error < 0.0
        if not (pushes_high or pushes_low):
            self.integral = proposed_integral

        self.last_p = p_term
        self.last_i = self.integral
        self.last_d = d_term
        self.error = error
        self.output = max(self.output_min, min(self.output_max,
                                                p_term + self.integral + d_term))
        self.previous_measurement = float(measurement)
        return self.output
