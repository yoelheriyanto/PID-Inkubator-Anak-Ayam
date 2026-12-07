"""Aplikasi utama simulasi PID suhu inkubator anak ayam berbasis Pygame."""
from __future__ import annotations
import os
from datetime import datetime
import pygame

from config import COLORS
from sim import IncubatorSimulation
from ui import Button, Slider
from gfx import draw_graph, draw_incubator


WIDTH, HEIGHT = 1320, 730


class IncubatorDashboard:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("PID Temperature Control | Chick Incubator Simulation")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("segoeui", 16)
        self.small = pygame.font.SysFont("segoeui", 13)
        self.tiny = pygame.font.SysFont("segoeui", 11)
        self.title_font = pygame.font.SysFont("segoeui", 25, bold=True)
        self.big_font = pygame.font.SysFont("segoeui", 27, bold=True)
        self.sim = IncubatorSimulation()
        self.notice = "Pilih mode PID, atur setpoint, lalu amati respons suhu."
        self.notice_time = 4.0
        self.running = True
        self._build_controls()

    def _build_controls(self):
        self.mode_buttons = []
        for index, mode in enumerate(["P", "PI", "PD", "PID"]):
            self.mode_buttons.append(Button((858 + index * 105, 142, 96, 34), mode,
                                            lambda m=mode: self._choose_mode(m),
                                            COLORS["blue"]))
        self.kp_slider = Slider((858, 185, 405, 43), "Kp | Proporsional", 0, 30,
                                12.0, lambda x: f"{x:.2f}")
        self.ki_slider = Slider((858, 233, 405, 43), "Ki | Integral", 0, 0.50,
                                0.15, lambda x: f"{x:.3f}")
        self.kd_slider = Slider((858, 281, 405, 43), "Kd | Derivatif", 0, 40,
                                10.0, lambda x: f"{x:.2f}")
        self.target_slider = Slider((858, 329, 405, 43), "Setpoint suhu", 28, 37,
                                    34.0, lambda x: f"{x:.1f} °C")
        self.ambient_slider = Slider((858, 377, 405, 43), "Suhu lingkungan", 18, 30,
                                     26.0, lambda x: f"{x:.1f} °C")
        self.speed_slider = Slider((858, 425, 405, 43), "Kecepatan simulasi", 1, 15,
                                   8.0, lambda x: f"{x:.1f}x")
        self.action_buttons = [
            Button((858, 485, 125, 36), "PAUSE", self._toggle_pause, COLORS["orange"]),
            Button((993, 485, 125, 36), "RESET", self._reset, COLORS["blue"]),
            Button((1128, 485, 135, 36), "BUKA PINTU", self._toggle_door, COLORS["red"]),
            Button((858, 528, 194, 34), "EKSPOR CSV", self._export_csv, COLORS["green"]),
            Button((1065, 528, 198, 34), "SCREENSHOT", self._screenshot, COLORS["cyan"]),
        ]

    def _set_notice(self, message):
        self.notice = message
        self.notice_time = 3.0

    def _choose_mode(self, mode):
        self.sim.set_mode(mode)
        self.kp_slider.value = self.sim.pid.kp
        self.ki_slider.value = self.sim.pid.ki
        self.kd_slider.value = self.sim.pid.kd
        self._set_notice(f"Mode {mode} aktif. Parameter awal dapat disesuaikan.")

    def _toggle_pause(self):
        self.sim.paused = not self.sim.paused
        self.action_buttons[0].label = "LANJUT" if self.sim.paused else "PAUSE"
        self._set_notice("Simulasi dijeda" if self.sim.paused else "Simulasi dilanjutkan")

    def _reset(self):
        self.sim.reset()
        self.action_buttons[2].label = "BUKA PINTU"
        self.action_buttons[0].label = "LANJUT" if self.sim.paused else "PAUSE"
        self._set_notice("Simulasi di-reset ke suhu awal")

    def _toggle_door(self):
        self.sim.toggle_door()
        self.action_buttons[2].label = "TUTUP PINTU" if self.sim.incubator.door_open else "BUKA PINTU"
        self._set_notice("Gangguan pintu terbuka aktif" if self.sim.incubator.door_open
                         else "Pintu ditutup; kontrol PID memulihkan suhu")

    def _export_csv(self):
        os.makedirs("data", exist_ok=True)
        filename = datetime.now().strftime("data/hasil_simulasi_%Y%m%d_%H%M%S.csv")
        self.sim.export_csv(filename)
        self._set_notice(f"Data simulasi disimpan: {filename}")

    def _screenshot(self):
        os.makedirs("data", exist_ok=True)
        filename = datetime.now().strftime("data/screenshot_%Y%m%d_%H%M%S.png")
        pygame.image.save(self.screen, filename)
        self._set_notice(f"Screenshot disimpan: {filename}")

    def _sync_controls(self):
        self.sim.set_gains(self.kp_slider.value, self.ki_slider.value, self.kd_slider.value)
        self.sim.set_target(self.target_slider.value)
        self.sim.incubator_params.ambient_temperature_c = self.ambient_slider.value

    def _draw_header(self):
        self.screen.blit(self.title_font.render("PID INKUBATOR ANAK AYAM", True, COLORS["text"]),
                         (24, 15))
        self.screen.blit(self.small.render("TEMPERATURE CONTROL SIMULATION  /  CLOSED-LOOP PID",
                                           True, COLORS["muted"]), (27, 48))
        status = "PAUSED" if self.sim.paused else "RUNNING"
        color = COLORS["orange"] if self.sim.paused else COLORS["green"]
        pygame.draw.circle(self.screen, color, (1256, 31), 6)
        self.screen.blit(self.small.render(status, True, color), (1270, 23))

    def _draw_stat_card(self, rect, label, value, unit, color):
        pygame.draw.rect(self.screen, COLORS["panel"], rect, border_radius=11)
        pygame.draw.rect(self.screen, COLORS["border"], rect, 1, border_radius=11)
        self.screen.blit(self.tiny.render(label.upper(), True, COLORS["muted"]),
                         (rect.x + 13, rect.y + 10))
        self.screen.blit(self.big_font.render(value, True, color), (rect.x + 13, rect.y + 31))
        unit_surface = self.small.render(unit, True, COLORS["muted"])
        self.screen.blit(unit_surface, (rect.right - 12 - unit_surface.get_width(), rect.y + 47))

    def _draw_stats(self):
        temp = self.sim.incubator.temperature_c
        error = self.sim.setpoint_c - temp
        cards = [
            ("Suhu aktual", f"{temp:.1f}", "°C", COLORS["cyan"]),
            ("Setpoint", f"{self.sim.setpoint_c:.1f}", "°C", COLORS["blue"]),
            ("Daya pemanas", f"{self.sim.pid.output:.1f}", "%", COLORS["green"]),
            ("Error", f"{error:+.2f}", "°C", COLORS["orange"]),
        ]
        x, y, w, gap = 24, 82, 188, 12
        for index, (label, value, unit, color) in enumerate(cards):
            self._draw_stat_card(pygame.Rect(x + index * (w + gap), y, w, 91),
                                 label, value, unit, color)

    def _draw_controls(self):
        panel = pygame.Rect(836, 82, 460, 620)
        pygame.draw.rect(self.screen, COLORS["panel"], panel, border_radius=13)
        pygame.draw.rect(self.screen, COLORS["border"], panel, 1, border_radius=13)
        self.screen.blit(self.font.render("PENGATURAN KONTROL", True, COLORS["text"]),
                         (858, 102))
        self.screen.blit(self.tiny.render("PILIH JENIS CONTROLLER", True, COLORS["muted"]),
                         (858, 124))
        for button in self.mode_buttons:
            button.draw(self.screen, self.small, active=(button.label == self.sim.mode))
        for slider in [self.kp_slider, self.ki_slider, self.kd_slider,
                       self.target_slider, self.ambient_slider, self.speed_slider]:
            slider.draw(self.screen, self.small, self.tiny)
        for button in self.action_buttons:
            active = (button.label in ("TUTUP PINTU", "LANJUT"))
            button.draw(self.screen, self.small, active=active)

        # Panel ringkasan metrik
        pygame.draw.line(self.screen, COLORS["border"], (858, 575), (1273, 575), 1)
        self.screen.blit(self.font.render("METRIK RESPONS", True, COLORS["text"]), (858, 588))
        metrics = self.sim.get_metrics()
        rise = metrics.get("rise_time")
        settle = metrics.get("settling_time")
        overshoot = metrics.get("overshoot") or 0.0
        steady = metrics.get("steady_state_error")
        rows = [
            ("Rise time", "-" if rise is None else f"{rise:.1f} s"),
            ("Settling time", "Belum stabil" if settle is None else f"{settle:.1f} s"),
            ("Overshoot", f"{overshoot:.2f}%"),
            ("Error rata-rata akhir", "-" if steady is None else f"{steady:.3f} °C"),
        ]
        for i, (label, value) in enumerate(rows):
            yy = 612 + i * 20
            self.screen.blit(self.tiny.render(label, True, COLORS["muted"]), (858, yy))
            val = self.tiny.render(value, True, COLORS["cyan"])
            self.screen.blit(val, (1273 - val.get_width(), yy))

    def _draw_notice(self):
        if self.notice_time > 0:
            msg = self.small.render(self.notice, True, COLORS["yellow"])
            self.screen.blit(msg, (24, 711))

    def _handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.running = False
            return
        for button in self.mode_buttons + self.action_buttons:
            if button.handle(event):
                return
        changed = False
        for slider in [self.kp_slider, self.ki_slider, self.kd_slider,
                       self.target_slider, self.ambient_slider, self.speed_slider]:
            if slider.handle(event):
                changed = True
        if changed:
            self._sync_controls()

    def run(self):
        while self.running:
            wall_dt = min(self.clock.tick(60) / 1000.0, 0.05)
            for event in pygame.event.get():
                self._handle_event(event)
            self._sync_controls()
            self.sim.step(wall_dt, time_scale=self.speed_slider.value)
            self.screen.fill(COLORS["background"])
            self._draw_header()
            self._draw_stats()
            draw_graph(self.screen, pygame.Rect(24, 188, 790, 285),
                       list(self.sim.samples), self.sim.setpoint_c, self.sim.elapsed)
            draw_incubator(self.screen, pygame.Rect(24, 486, 790, 216),
                           self.sim.incubator.temperature_c, self.sim.incubator.state.heater_output_pct,
                           self.sim.incubator.door_open,
                           self.sim.incubator_params.ambient_temperature_c)
            self._draw_controls()
            self._draw_notice()
            if self.notice_time > 0:
                self.notice_time -= wall_dt
            pygame.display.flip()
        pygame.quit()


def main():
    IncubatorDashboard().run()


if __name__ == "__main__":
    main()
