"""Komponen interaksi Pygame: tombol dan slider."""
from __future__ import annotations
import pygame
from config import COLORS


class Button:
    def __init__(self, rect, label, action, accent=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action
        self.accent = accent or COLORS["blue"]
        self.hover = False

    def draw(self, surface, font, active=False):
        fill = self.accent if active else COLORS["panel_alt"]
        if self.hover:
            fill = tuple(min(255, int(channel * 1.12)) for channel in fill)
        pygame.draw.rect(surface, fill, self.rect, border_radius=8)
        pygame.draw.rect(surface, self.accent if active else COLORS["border"],
                         self.rect, 2 if active else 1, border_radius=8)
        rendered = font.render(self.label, True, COLORS["text"])
        surface.blit(rendered, rendered.get_rect(center=self.rect.center))

    def handle(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.action()
                return True
        return False


class Slider:
    def __init__(self, rect, label, minimum, maximum, value, formatter=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.minimum = float(minimum)
        self.maximum = float(maximum)
        self.value = float(value)
        self.formatter = formatter or (lambda value: f"{value:.2f}")
        self.dragging = False

    def _set_from_x(self, x):
        left = self.rect.x + 5
        right = self.rect.right - 5
        ratio = max(0.0, min(1.0, (x - left) / max(1, right - left)))
        self.value = self.minimum + ratio * (self.maximum - self.minimum)

    def draw(self, surface, font, small_font):
        title = font.render(self.label, True, COLORS["text"])
        value = small_font.render(self.formatter(self.value), True, COLORS["cyan"])
        surface.blit(title, (self.rect.x, self.rect.y))
        surface.blit(value, (self.rect.right - value.get_width(), self.rect.y + 1))
        track = pygame.Rect(self.rect.x, self.rect.y + 27, self.rect.w, 7)
        pygame.draw.rect(surface, COLORS["panel_alt"], track, border_radius=5)
        ratio = (self.value - self.minimum) / max(1e-9, self.maximum - self.minimum)
        fill = pygame.Rect(track.x, track.y, int(track.w * ratio), track.h)
        pygame.draw.rect(surface, COLORS["blue"], fill, border_radius=5)
        knob_x = track.x + int(track.w * ratio)
        pygame.draw.circle(surface, COLORS["text"], (knob_x, track.centery), 7)
        pygame.draw.circle(surface, COLORS["cyan"], (knob_x, track.centery), 4)

    def handle(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            hit = pygame.Rect(self.rect.x - 5, self.rect.y + 17, self.rect.w + 10, 27)
            if hit.collidepoint(event.pos):
                self.dragging = True
                self._set_from_x(event.pos[0])
                return True
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self._set_from_x(event.pos[0])
            return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        return False
