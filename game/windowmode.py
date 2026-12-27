"""Fullscreen as an ordinary borderless window that covers the monitor. pygame.FULLSCREEN is never used, so the monitor's
video mode is left alone and alt-tab behaves like it does for any other window."""
import ctypes
import sys
import time
from ctypes import wintypes

import pygame

from engine.logging import Log, LOG_INFO, LOG_WARNINGS
from engine.scenes.splashscene import EngineSplashScreenScene
from engine.systems.renderer import RenderingSystem
from engine.tools.platform import IsHeadless, IsPlatformWeb
from game.save import save

SETTLE = 0.3            # Seconds after a switch in which the pointer "moves" without anybody touching the mouse
_applied = False        # Whether the saved setting has been used yet
_changedAt = -99.0


class _MonitorInfo(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


def _User32():
    user32 = ctypes.WinDLL("user32")            # Our own copy, so these signatures don't leak into anyone else's
    user32.MonitorFromWindow.argtypes, user32.MonitorFromWindow.restype = [wintypes.HWND, wintypes.DWORD], wintypes.HMONITOR
    user32.GetMonitorInfoW.argtypes, user32.GetMonitorInfoW.restype = [wintypes.HMONITOR, ctypes.c_void_p], wintypes.BOOL
    user32.IsZoomed.argtypes, user32.IsZoomed.restype = [wintypes.HWND], wintypes.BOOL
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    return user32


def Monitor():
    """(whole monitor, part not under the taskbar) as Rects, for the monitor the window is mostly on.
    pygame knows the monitors' sizes but not where they are, so ask Windows. It answers in the same units SDL positions
    windows with, whatever the display scaling."""
    hwnd = pygame.display.get_wm_info().get("window")
    if sys.platform == "win32" and hwnd:
        user32, info = _User32(), _MonitorInfo(cbSize=ctypes.sizeof(_MonitorInfo))
        if user32.GetMonitorInfoW(user32.MonitorFromWindow(hwnd, 2), ctypes.byref(info)):       # 2: nearest
            return tuple(pygame.Rect(r.left, r.top, r.right - r.left, r.bottom - r.top) for r in (info.rcMonitor, info.rcWork))
    desktop = pygame.Rect((0, 0), pygame.display.get_desktop_sizes()[0])
    return desktop, desktop


def _Unmaximize():
    """Resizing a maximized window leaves Windows thinking it is still maximized."""
    hwnd = pygame.display.get_wm_info().get("window")
    if sys.platform == "win32" and hwnd and _User32().IsZoomed(hwnd):
        _User32().ShowWindow(hwnd, 9)       # SW_RESTORE


def _SetMode(size, flags, vsync):
    try:
        return pygame.display.set_mode(size, flags, vsync=vsync)
    except pygame.error as error:
        Log(f"No vsync for this window: {error}", LOG_WARNINGS)
        return pygame.display.set_mode(size, flags)


def SetFullscreen(engine, enabled):
    global _changedAt, _applied
    _applied = True
    monitor, desk = Monitor()       # Before anything moves
    if enabled:
        _Unmaximize()
        area, flags = monitor, pygame.NOFRAME
    else:
        area, flags = pygame.Rect((0, 0), engine._game.windowSize), pygame.RESIZABLE
        area.center = desk.center
        area.top = max(area.top, desk.top + 32)         # Keep the title bar in reach on small screens
    engine.display = _SetMode(area.size, flags, 1 if engine._game.vsync else 0)
    try:
        pygame.display.set_window_position(area.topleft)
    except pygame.error as error:       # Wayland places its own windows
        Log(f"Could not place the window: {error}", LOG_WARNINGS)
    if RenderingSystem.instance and RenderingSystem.instance.game:
        RenderingSystem.instance.InitializeScreenData()
    _changedAt = time.perf_counter()
    Log(f"Borderless fullscreen {'on' if enabled else 'off'}: {area}", LOG_INFO)


def ApplySaved(engine):
    """The engine always opens a normal window. The first scene to start turns it into whatever the player chose."""
    global _applied
    if _applied or IsHeadless() or IsPlatformWeb():
        return
    _applied = True
    if save["fullscreen"]:
        SetFullscreen(engine, True)


def Settling():
    return time.perf_counter() - _changedAt < SETTLE


class SplashScene(EngineSplashScreenScene):
    """The engine's splash, already in the right kind of window."""
    def Init(self):
        ApplySaved(self.game)
        super().Init()
