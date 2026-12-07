"""Konfigurasi model termal dan simulasi inkubator anak ayam (brooder)."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class IncubatorParameters:
    ambient_temperature_c: float = 26.0
    initial_temperature_c: float = 26.0
    heater_power_w: float = 200.0
    thermal_capacity_j_per_c: float = 1200.0
    heat_loss_w_per_c: float = 10.0
    door_heat_loss_multiplier: float = 3.5
    door_extra_loss_w: float = 0.0
    safety_cutoff_c: float = 38.0

    @property
    def thermal_time_constant_s(self) -> float:
        return self.thermal_capacity_j_per_c / self.heat_loss_w_per_c

    @property
    def maximum_steady_temperature_c(self) -> float:
        return self.ambient_temperature_c + self.heater_power_w / self.heat_loss_w_per_c


@dataclass
class SimulationParameters:
    target_temperature_default_c: float = 34.0
    target_temperature_min_c: float = 28.0
    target_temperature_max_c: float = 37.0
    physics_dt_s: float = 0.1
    controller_period_s: float = 0.5
    sample_period_s: float = 0.5
    history_seconds: float = 600.0
    output_min: float = 0.0
    output_max: float = 100.0
    derivative_cutoff_hz: float = 0.08
    time_scale: float = 8.0


COLORS = {
    "background": (12, 19, 31),
    "panel": (21, 31, 47),
    "panel_alt": (30, 43, 62),
    "border": (53, 70, 94),
    "grid": (39, 54, 74),
    "text": (235, 242, 250),
    "muted": (151, 168, 190),
    "cyan": (73, 210, 220),
    "blue": (91, 151, 245),
    "orange": (255, 174, 91),
    "green": (105, 211, 151),
    "red": (245, 105, 112),
    "yellow": (241, 210, 105),
    "purple": (179, 143, 247),
}
