"""Fungsi gambar untuk panel, grafik respons, dan ilustrasi inkubator."""
from __future__ import annotations
import math
import pygame
from config import COLORS


def draw_panel(surface, rect, title, font):
    pygame.draw.rect(surface, COLORS["panel"], rect, border_radius=13)
    pygame.draw.rect(surface, COLORS["border"], rect, 1, border_radius=13)
    label = font.render(title, True, COLORS["text"])
    surface.blit(label, (rect.x + 17, rect.y + 13))


def draw_graph(surface, rect, samples, setpoint, elapsed):
    draw_panel(surface, rect, "RESPONS SUHU INKUBATOR", pygame.font.SysFont("segoeui", 17, bold=True))
    plot = pygame.Rect(rect.x + 52, rect.y + 55, rect.w - 72, rect.h - 91)
    pygame.draw.rect(surface, (13, 22, 36), plot, border_radius=5)
    y_min, y_max = 24.0, 42.0
    x_window = 300.0
    x_start = max(0.0, elapsed - x_window)

    for temp in range(24, 43, 3):
        y = plot.bottom - (temp - y_min) / (y_max - y_min) * plot.h
        pygame.draw.line(surface, COLORS["grid"], (plot.x, int(y)), (plot.right, int(y)), 1)
        txt = pygame.font.SysFont("segoeui", 11).render(f"{temp}°", True, COLORS["muted"])
        surface.blit(txt, (rect.x + 8, int(y) - 7))
    for sec in range(0, 301, 60):
        x = plot.x + sec / x_window * plot.w
        pygame.draw.line(surface, COLORS["grid"], (int(x), plot.y), (int(x), plot.bottom), 1)
        txt = pygame.font.SysFont("segoeui", 11).render(f"{sec}s", True, COLORS["muted"])
        surface.blit(txt, (int(x) - 12, plot.bottom + 7))

    def map_point(t, temp):
        x = plot.x + (t - x_start) / x_window * plot.w
        y = plot.bottom - (temp - y_min) / (y_max - y_min) * plot.h
        return int(x), int(y)

    target_y = map_point(x_start, setpoint)[1]
    dash_x = plot.x
    while dash_x < plot.right:
        pygame.draw.line(surface, COLORS["orange"], (dash_x, target_y),
                         (min(dash_x + 8, plot.right), target_y), 2)
        dash_x += 14

    visible = [row for row in samples if x_start <= row[0] <= elapsed]
    points = [map_point(row[0], row[2]) for row in visible]
    if len(points) >= 2:
        pygame.draw.lines(surface, COLORS["cyan"], False, points, 3)
    elif points:
        pygame.draw.circle(surface, COLORS["cyan"], points[0], 4)

    legend_y = rect.y + 34
    pygame.draw.line(surface, COLORS["cyan"], (rect.x + 300, legend_y + 5),
                     (rect.x + 322, legend_y + 5), 3)
    surface.blit(pygame.font.SysFont("segoeui", 11).render("Suhu aktual", True,
                 COLORS["muted"]), (rect.x + 328, legend_y - 2))
    pygame.draw.line(surface, COLORS["orange"], (rect.x + 420, legend_y + 5),
                     (rect.x + 442, legend_y + 5), 2)
    surface.blit(pygame.font.SysFont("segoeui", 11).render("Setpoint", True,
                 COLORS["muted"]), (rect.x + 448, legend_y - 2))


def _draw_chick(surface, x, y, scale=1.0):
    yellow = (246, 207, 91)
    dark = (85, 70, 45)
    pygame.draw.ellipse(surface, yellow, (x, y, int(54*scale), int(43*scale)))
    pygame.draw.circle(surface, yellow, (int(x + 39*scale), int(y + 8*scale)), int(16*scale))
    pygame.draw.circle(surface, dark, (int(x + 44*scale), int(y + 5*scale)), max(2, int(2.5*scale)))
    pygame.draw.polygon(surface, (232, 137, 64), [
        (int(x + 53*scale), int(y + 9*scale)),
        (int(x + 65*scale), int(y + 13*scale)),
        (int(x + 53*scale), int(y + 17*scale))])
    pygame.draw.line(surface, (183, 125, 53), (int(x + 18*scale), int(y + 39*scale)),
                     (int(x + 17*scale), int(y + 48*scale)), max(1, int(2*scale)))
    pygame.draw.line(surface, (183, 125, 53), (int(x + 37*scale), int(y + 39*scale)),
                     (int(x + 38*scale), int(y + 48*scale)), max(1, int(2*scale)))


def draw_incubator(surface, rect, temperature, heater_pct, door_open, ambient):
    draw_panel(surface, rect, "VISUALISASI RUANG INKUBATOR", pygame.font.SysFont("segoeui", 17, bold=True))
    chamber = pygame.Rect(rect.x + 22, rect.y + 49, 425, rect.h - 70)
    pygame.draw.rect(surface, (31, 48, 66), chamber, border_radius=12)
    pygame.draw.rect(surface, COLORS["cyan"], chamber, 2, border_radius=12)
    # elemen pemanas di bagian atas
    heater_color = (255, 118, 65) if heater_pct > 4 else (94, 105, 120)
    pygame.draw.rect(surface, heater_color, (chamber.x + 120, chamber.y + 20, 180, 10), border_radius=5)
    for i in range(7):
        xx = chamber.x + 135 + i * 23
        pygame.draw.arc(surface, (255, 197, 107) if heater_pct > 4 else COLORS["muted"],
                        (xx, chamber.y + 25, 18, 19), math.pi, math.tau, 2)
    # alas dan anak ayam
    pygame.draw.rect(surface, (105, 88, 64), (chamber.x + 8, chamber.bottom - 31,
                                              chamber.w - 16, 19), border_radius=5)
    _draw_chick(surface, chamber.x + 92, chamber.y + 100, 0.85)
    _draw_chick(surface, chamber.x + 190, chamber.y + 108, 0.76)
    door_color = COLORS["red"] if door_open else COLORS["green"]
    pygame.draw.rect(surface, door_color, (chamber.right - 15, chamber.y + 50, 5, 94), border_radius=2)
    door_label = "PINTU TERBUKA" if door_open else "PINTU TERTUTUP"
    label = pygame.font.SysFont("segoeui", 11, bold=True).render(door_label, True, door_color)
    surface.blit(label, (chamber.x + 12, chamber.y + 9))

    # Panel termometer dan indikator di samping ilustrasi
    info_x = rect.x + 480
    text_font = pygame.font.SysFont("segoeui", 13)
    big_font = pygame.font.SysFont("segoeui", 34, bold=True)
    surface.blit(text_font.render("SUHU RUANG", True, COLORS["muted"]), (info_x, rect.y + 58))
    temp_color = COLORS["red"] if temperature >= 37 else COLORS["cyan"]
    surface.blit(big_font.render(f"{temperature:.1f} °C", True, temp_color), (info_x, rect.y + 77))
    surface.blit(text_font.render(f"Pemanas: {heater_pct:.1f}%", True, COLORS["text"]),
                 (info_x, rect.y + 130))
    surface.blit(text_font.render(f"Lingkungan: {ambient:.1f} °C", True, COLORS["muted"]),
                 (info_x, rect.y + 154))
    bar = pygame.Rect(info_x, rect.y + 180, 220, 9)
    pygame.draw.rect(surface, COLORS["panel_alt"], bar, border_radius=5)
    pygame.draw.rect(surface, heater_color,
                     (bar.x, bar.y, int(bar.w * max(0, min(100, heater_pct)) / 100), bar.h),
                     border_radius=5)
