"""Pengujian unit sederhana untuk model termal, PID, dan skenario simulasi."""
from __future__ import annotations
import unittest
from incubator import ChickIncubator
from pid import PIDController
from sim import IncubatorSimulation
from metrics import calculate_metrics


class TestPIDIncubator(unittest.TestCase):
    def test_pid_output_is_limited(self):
        controller = PIDController(kp=100, ki=10, kd=0)
        output = controller.update(35.0, 20.0, 0.5)
        self.assertGreaterEqual(output, 0.0)
        self.assertLessEqual(output, 100.0)

    def test_heater_increases_temperature(self):
        chamber = ChickIncubator()
        initial = chamber.temperature_c
        for _ in range(100):
            chamber.step(100.0, 0.1)
        self.assertGreater(chamber.temperature_c, initial)

    def test_open_door_cools_faster(self):
        normal = ChickIncubator()
        open_door = ChickIncubator()
        normal.state.temperature_c = 34.0
        open_door.state.temperature_c = 34.0
        open_door.door_open = True
        for _ in range(100):
            normal.step(0.0, 0.1)
            open_door.step(0.0, 0.1)
        self.assertLess(open_door.temperature_c, normal.temperature_c)

    def test_pi_tracks_setpoint(self):
        sim = IncubatorSimulation()
        sim.set_mode("PI")
        for _ in range(6000):
            sim.step(0.1, time_scale=1.0)
        self.assertLess(abs(sim.incubator.temperature_c - sim.setpoint_c), 0.15)

    def test_overshoot_uses_step_amplitude(self):
        # Step 26 -> 34 C dengan puncak 35 C: overshoot = 1/8 * 100 = 12.5%.
        result = calculate_metrics([0, 1, 2, 3], [26, 32, 35, 34], 34,
                                   initial_temperature=26)
        self.assertAlmostEqual(result["overshoot"], 12.5, places=6)

    def test_settling_band_uses_step_amplitude(self):
        # Band 2% dari step 8 C adalah 0.16 C; 33.8 C belum settle.
        result = calculate_metrics([0, 1, 2, 3], [26, 34.2, 33.8, 33.8], 34,
                                   initial_temperature=26)
        self.assertIsNone(result["settling_time"])

    def test_settling_time_after_stays_inside_band(self):
        result = calculate_metrics([0, 1, 2, 3, 4],
                                   [26, 34.3, 34.1, 34.05, 34.02], 34,
                                   initial_temperature=26)
        self.assertEqual(result["settling_time"], 2.0)

    def test_metrics_restart_when_setpoint_changes(self):
        sim = IncubatorSimulation()
        for _ in range(20):
            sim.step(0.1, time_scale=1.0)
        previous_elapsed = sim.elapsed
        previous_temperature = sim.incubator.temperature_c
        sim.set_target(35.0)
        self.assertEqual(sim._response_start_time, previous_elapsed)
        self.assertAlmostEqual(sim._response_initial_temperature, previous_temperature)

    def test_metrics_restart_when_gains_change(self):
        sim = IncubatorSimulation()
        for _ in range(20):
            sim.step(0.1, time_scale=1.0)
        previous_elapsed = sim.elapsed
        previous_temperature = sim.incubator.temperature_c
        sim.set_gains(18.0, 0.2, 12.0)
        self.assertEqual(sim._response_start_time, previous_elapsed)
        self.assertAlmostEqual(sim._response_initial_temperature, previous_temperature)

    def test_safety_cutoff_disables_heater(self):
        chamber = ChickIncubator()
        chamber.state.temperature_c = 38.1
        chamber.step(100.0, 0.1)
        self.assertEqual(chamber.state.heater_output_pct, 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
