"""Model termal sederhana ruang pemanas anak ayam (brooder)."""
from __future__ import annotations
from dataclasses import dataclass
from config import IncubatorParameters


@dataclass
class ThermalState:
    temperature_c: float
    heater_output_pct: float = 0.0
    heater_power_actual_w: float = 0.0
    heat_loss_w: float = 0.0


class ChickIncubator:
    """Model energi lumped-capacitance untuk temperatur udara ruang brooder.

    C_th*dT/dt = P_heater - H*(T-T_ambient) - Q_disturbance.
    Ketika pintu terbuka, koefisien kehilangan panas meningkat.
    """
    def __init__(self, params: IncubatorParameters | None = None) -> None:
        self.params = params or IncubatorParameters()
        self.state = ThermalState(self.params.initial_temperature_c)
        self.door_open = False

    @property
    def temperature_c(self) -> float:
        return self.state.temperature_c

    def reset(self) -> None:
        self.state = ThermalState(self.params.initial_temperature_c)
        self.door_open = False

    def step(self, heater_output_pct: float, dt: float) -> None:
        if dt <= 0.0:
            raise ValueError("dt harus lebih besar dari nol")
        output = max(0.0, min(100.0, float(heater_output_pct)))
        # Pemutus suhu tinggi independen dari PID sebagai lapisan keselamatan simulasi.
        if self.state.temperature_c >= self.params.safety_cutoff_c:
            output = 0.0

        heater_power = self.params.heater_power_w * output / 100.0
        heat_loss_coeff = self.params.heat_loss_w_per_c
        extra_loss = 0.0
        if self.door_open:
            heat_loss_coeff *= self.params.door_heat_loss_multiplier
            extra_loss = self.params.door_extra_loss_w

        heat_loss = heat_loss_coeff * (self.state.temperature_c -
                                       self.params.ambient_temperature_c) + extra_loss
        net_power = heater_power - heat_loss
        delta_temperature = net_power / self.params.thermal_capacity_j_per_c * dt
        self.state.temperature_c += delta_temperature
        self.state.heater_output_pct = output
        self.state.heater_power_actual_w = heater_power
        self.state.heat_loss_w = heat_loss
        self.state.temperature_c = max(-5.0, min(60.0, self.state.temperature_c))
