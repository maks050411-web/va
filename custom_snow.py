import ctypes
import math
import os
import random
import threading
import time

try:
    from ctypes import wintypes
except Exception:
    wintypes = None

from base_plugin import BasePlugin
from ui.settings import Divider, Header, Selector, Switch, Text

__id__ = "custom_snow"
__name__ = "Custom Snow"
__description__ = "Snow particles and configurable contour glow for exDesktop on Windows."
__author__ = "@mraniv & @anivplugins · PC adaptation: @FLYXSE"
__version__ = "1.1.0"
__icon__ = "LittleGirl56/9"
__app_version__ = ">=7.0.0"
__sdk_version__ = ">=1.4.0"
__category__ = ["appearance"]

IS_WINDOWS = os.name == "nt"

PARTICLE_COUNTS = list(range(20, 321, 20))
OPACITY_VALUES = list(range(10, 101, 10))
SPEED_VALUES = tuple("%.1f" % (0.2 + 0.2 * i) for i in range(15))
GLOW_WIDTHS = (1, 2, 3, 4, 6, 8)
GLOW_ALPHAS = (25, 50, 75, 100)
BORDER_COLORS = (
    ("Белый", "White", (255, 255, 255)),
    ("Красный", "Red", (255, 80, 80)),
    ("Зелёный", "Green", (80, 255, 140)),
    ("Синий", "Blue", (80, 150, 255)),
    ("Голубой", "Cyan", (80, 230, 255)),
    ("Фиолетовый", "Purple", (180, 100, 255)),
    ("Розовый", "Pink", (255, 100, 200)),
    ("Жёлтый", "Yellow", (255, 220, 80)),
    ("Оранжевый", "Orange", (255, 150, 60)),
)

FX = 0
SAKURA = 1
MATRIX = 2
RAIN = 3
LEAF = 4

MATRIX_GLYPHS = "アイウエオカキクケコ0123456789ABCDEF"


def tr(ru, en):
    try:
        lang = int(ctypes.windll.kernel32.GetUserDefaultUILanguage())
        if (lang & 0x3FF) in (0x19, 0x42, 0x23):
            return ru
    except Exception:
        pass
    try:
        import locale

        name = (locale.getlocale()[0] or "").lower()
        if name.startswith(("ru", "uk", "be")):
            return ru
    except Exception:
        pass
    return en


def clamp(value, low, high):
    return max(low, min(high, value))


def parse_float(value, default):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


if IS_WINDOWS:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    LRESULT = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(
        LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
    )
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    WS_POPUP = 0x80000000
    WS_EX_LAYERED = 0x00080000
    WS_EX_TRANSPARENT = 0x00000020
    WS_EX_TOOLWINDOW = 0x00000080
    WS_EX_TOPMOST = 0x00000008
    WS_EX_NOACTIVATE = 0x08000000
    GWL_EXSTYLE = -20
    DWMWA_EXTENDED_FRAME_BOUNDS = 9
    ULW_ALPHA = 0x00000002
    AC_SRC_OVER = 0
    AC_SRC_ALPHA = 1
    SW_SHOWNOACTIVATE = 4
    SW_HIDE = 0
    SWP_NOACTIVATE = 0x0010
    SWP_NOOWNERZORDER = 0x0200
    WM_MOUSEACTIVATE = 0x0021
    MA_NOACTIVATE = 3
    WM_CLOSE = 0x0010
    WM_DESTROY = 0x0002
    WM_QUIT = 0x0012
    IDC_ARROW = 32512
    DIB_RGB_COLORS = 0
    BI_RGB = 0

    class WNDCLASSEXW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.UINT),
            ("style", wintypes.UINT),
            ("lpfnWndProc", WNDPROC),
            ("cbClsExtra", ctypes.c_int),
            ("cbWndExtra", ctypes.c_int),
            ("hInstance", wintypes.HINSTANCE),
            ("hIcon", wintypes.HICON),
            ("hCursor", wintypes.HANDLE),
            ("hbrBackground", wintypes.HBRUSH),
            ("lpszMenuName", wintypes.LPCWSTR),
            ("lpszClassName", wintypes.LPCWSTR),
            ("hIconSm", wintypes.HICON),
        ]

    class BLENDFUNCTION(ctypes.Structure):
        _fields_ = [
            ("BlendOp", ctypes.c_ubyte),
            ("BlendFlags", ctypes.c_ubyte),
            ("SourceConstantAlpha", ctypes.c_ubyte),
            ("AlphaFormat", ctypes.c_ubyte),
        ]

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", wintypes.DWORD),
            ("biWidth", wintypes.LONG),
            ("biHeight", wintypes.LONG),
            ("biPlanes", wintypes.WORD),
            ("biBitCount", wintypes.WORD),
            ("biCompression", wintypes.DWORD),
            ("biSizeImage", wintypes.DWORD),
            ("biXPelsPerMeter", wintypes.LONG),
            ("biYPelsPerMeter", wintypes.LONG),
            ("biClrUsed", wintypes.DWORD),
            ("biClrImportant", wintypes.DWORD),
        ]

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 1)]

    def _setup_win32():
        user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
        user32.RegisterClassExW.restype = wintypes.ATOM
        user32.UnregisterClassW.argtypes = [wintypes.LPCWSTR, wintypes.HINSTANCE]
        user32.CreateWindowExW.argtypes = [
            wintypes.DWORD,
            wintypes.LPCWSTR,
            wintypes.LPCWSTR,
            wintypes.DWORD,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            wintypes.HWND,
            wintypes.HMENU,
            wintypes.HINSTANCE,
            wintypes.LPVOID,
        ]
        user32.CreateWindowExW.restype = wintypes.HWND
        user32.DefWindowProcW.argtypes = [
            wintypes.HWND,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM,
        ]
        user32.DefWindowProcW.restype = LRESULT
        user32.DestroyWindow.argtypes = [wintypes.HWND]
        user32.DestroyWindow.restype = wintypes.BOOL
        user32.PeekMessageW.argtypes = [
            ctypes.POINTER(wintypes.MSG),
            wintypes.HWND,
            wintypes.UINT,
            wintypes.UINT,
            wintypes.UINT,
        ]
        user32.PeekMessageW.restype = wintypes.BOOL
        user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
        user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
        user32.DispatchMessageW.restype = LRESULT
        user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.SetWindowPos.argtypes = [
            wintypes.HWND,
            wintypes.HWND,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            wintypes.UINT,
        ]
        user32.SetWindowPos.restype = wintypes.BOOL
        user32.GetDC.argtypes = [wintypes.HWND]
        user32.GetDC.restype = wintypes.HDC
        user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
        user32.LoadCursorW.argtypes = [wintypes.HINSTANCE, ctypes.c_void_p]
        user32.LoadCursorW.restype = wintypes.HANDLE
        user32.UpdateLayeredWindow.argtypes = [
            wintypes.HWND,
            wintypes.HDC,
            ctypes.POINTER(wintypes.POINT),
            ctypes.POINTER(wintypes.SIZE),
            wintypes.HDC,
            ctypes.POINTER(wintypes.POINT),
            wintypes.DWORD,
            ctypes.POINTER(BLENDFUNCTION),
            wintypes.DWORD,
        ]
        user32.UpdateLayeredWindow.restype = wintypes.BOOL
        user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
        user32.EnumWindows.restype = wintypes.BOOL
        user32.GetWindowThreadProcessId.argtypes = [
            wintypes.HWND,
            ctypes.POINTER(wintypes.DWORD),
        ]
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        user32.IsWindow.argtypes = [wintypes.HWND]
        user32.IsWindow.restype = wintypes.BOOL
        user32.IsWindowVisible.argtypes = [wintypes.HWND]
        user32.IsWindowVisible.restype = wintypes.BOOL
        user32.IsIconic.argtypes = [wintypes.HWND]
        user32.IsIconic.restype = wintypes.BOOL
        user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        user32.GetWindowRect.restype = wintypes.BOOL
        gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
        gdi32.CreateCompatibleDC.restype = wintypes.HDC
        gdi32.CreateDIBSection.argtypes = [
            wintypes.HDC,
            ctypes.POINTER(BITMAPINFO),
            wintypes.UINT,
            ctypes.POINTER(ctypes.c_void_p),
            wintypes.HANDLE,
            wintypes.DWORD,
        ]
        gdi32.CreateDIBSection.restype = wintypes.HBITMAP
        gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HANDLE]
        gdi32.SelectObject.restype = wintypes.HANDLE
        gdi32.DeleteObject.argtypes = [wintypes.HANDLE]
        gdi32.DeleteDC.argtypes = [wintypes.HDC]
        kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        kernel32.GetModuleHandleW.restype = wintypes.HINSTANCE
        kernel32.GetCurrentProcessId.argtypes = []
        kernel32.GetCurrentProcessId.restype = wintypes.DWORD
        try:
            user32.GetDpiForWindow.argtypes = [wintypes.HWND]
            user32.GetDpiForWindow.restype = wintypes.UINT
        except Exception:
            pass

    _setup_win32()

    _DWM = None

    def _visible_window_rect(hwnd):
        global _DWM
        if not hwnd:
            return None
        if _DWM is None:
            try:
                dwm = ctypes.WinDLL("dwmapi", use_last_error=True)
                dwm.DwmGetWindowAttribute.argtypes = [
                    wintypes.HWND,
                    wintypes.DWORD,
                    ctypes.POINTER(wintypes.RECT),
                    wintypes.DWORD,
                ]
                dwm.DwmGetWindowAttribute.restype = ctypes.c_long
                _DWM = dwm
            except Exception:
                _DWM = False
        if _DWM:
            rect = wintypes.RECT()
            try:
                result = _DWM.DwmGetWindowAttribute(
                    hwnd,
                    DWMWA_EXTENDED_FRAME_BOUNDS,
                    ctypes.byref(rect),
                    ctypes.sizeof(rect),
                )
                if result == 0 and rect.right > rect.left and rect.bottom > rect.top:
                    return rect
            except Exception:
                pass
        rect = wintypes.RECT()
        if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return rect
        return None


def _load_font(size, bold=False):
    from PIL import ImageFont

    names = ("seguisym.ttf", "segoeui.ttf", "arial.ttf") if not bold else (
        "segoeuib.ttf",
        "arialbd.ttf",
    )
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            continue
    try:
        return ImageFont.load_default(size)
    except Exception:
        return ImageFont.load_default()


class SnowOverlay:
    def __init__(self, host):
        self.host = host
        self._class_name = "CustomSnow_%x" % id(self)
        self._commands = []
        self._command_lock = threading.Lock()
        self._thread = None
        self._stop = False
        self._hwnd = None
        self._tg_hwnd = None
        self._tg_rect = None
        self._tg_rect_at = 0.0
        self._wndproc = WNDPROC(self._on_message) if IS_WINDOWS else None
        self._class_atom = None

        self._lock = threading.RLock()
        self.cfg = {
            "enabled": True,
            "mode": SAKURA,
            "count": 100,
            "opacity": 100,
            "speed": 1.0,
            "rot": 1.0,
            "glow_enabled": True,
            "glow_color": BORDER_COLORS[4][2],
            "glow_width": 3,
            "glow_alpha": 75,
        }

        self._scale = 1.0
        self._win_x = -10000
        self._win_y = -10000
        self._w = 1
        self._h = 1
        self._visible = False
        self._frame = None
        self._dib = None
        self._dc = None
        self._bits = None
        self._last_bounds = 0.0
        self._next_frame = 0.0
        self._particles = []
        self._rng = random.Random(20240101)
        self._border_image = None
        self._border_key = None

    def start(self):
        if not IS_WINDOWS:
            self.host.logger.warning("Custom Snow is Windows-only")
            return
        if self._thread is not None:
            return
        self._stop = False
        self._thread = threading.Thread(
            target=self._run, name="custom-snow", daemon=True
        )
        self._thread.start()

    def stop(self):
        if self._thread is None:
            return
        self.command("stop")
        self._thread.join(timeout=3.0)
        self._thread = None

    def command(self, name, data=None):
        with self._command_lock:
            self._commands.append((name, data or {}))

    def set_config(self, config):
        with self._command_lock:
            self._commands.append(("config", dict(config)))

    def _run(self):
        try:
            self._create_window()
            while not self._stop:
                while True:
                    msg = wintypes.MSG()
                    if not user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                        break
                    if msg.message == WM_QUIT:
                        self._stop = True
                        break
                    user32.TranslateMessage(ctypes.byref(msg))
                    user32.DispatchMessageW(ctypes.byref(msg))
                if self._stop or self._hwnd is None:
                    break
                self._drain_commands()
                try:
                    self._sync_bounds()
                    now = time.monotonic()
                    if now >= self._next_frame:
                        self._next_frame = now + 1.0 / 60.0
                        self._render(now)
                        self._blit()
                except Exception:
                    self.host.logger.exception("custom snow frame failed")
                time.sleep(0.004)
        except Exception:
            self.host.logger.exception("custom snow thread failed")
        finally:
            self._destroy_window()

    def _drain_commands(self):
        with self._command_lock:
            pending = self._commands
            self._commands = []
        for name, data in pending:
            try:
                self._command(name, data)
            except Exception:
                self.host.logger.exception("custom snow command %s failed", name)

    def _command(self, name, data):
        if name == "stop":
            self._stop = True
            return
        if name != "config":
            return
        with self._lock:
            for key in (
                "enabled",
                "mode",
                "count",
                "opacity",
                "speed",
                "rot",
                "glow_enabled",
                "glow_width",
                "glow_alpha",
            ):
                if key in data:
                    self.cfg[key] = data[key]
            if "glow_color" in data:
                color = data["glow_color"]
                if isinstance(color, (tuple, list)) and len(color) == 3:
                    self.cfg["glow_color"] = tuple(
                        int(clamp(int(value), 0, 255)) for value in color
                    )
            self.cfg["enabled"] = bool(self.cfg["enabled"])
            self.cfg["glow_enabled"] = bool(self.cfg["glow_enabled"])
            self.cfg["mode"] = int(clamp(int(self.cfg["mode"]), 0, 4))
            self.cfg["count"] = int(clamp(int(self.cfg["count"]), 5, 400))
            self.cfg["opacity"] = int(clamp(int(self.cfg["opacity"]), 5, 100))
            self.cfg["speed"] = clamp(float(self.cfg["speed"]), 0.1, 5.0)
            self.cfg["rot"] = clamp(float(self.cfg["rot"]), 0.0, 5.0)
            self.cfg["glow_width"] = int(clamp(int(self.cfg["glow_width"]), 1, 12))
            self.cfg["glow_alpha"] = int(clamp(int(self.cfg["glow_alpha"]), 5, 100))
            self._border_key = None
        if not self.cfg.get("enabled"):
            self._particles = []
        else:
            self._spawn_all()

    def _tg_window(self):
        if not IS_WINDOWS or self._hwnd is None:
            return None
        try:
            pid = int(kernel32.GetCurrentProcessId())
        except Exception:
            return None
        best = [None, 0]

        def callback(hwnd, _lparam):
            try:
                if not hwnd or int(hwnd) == int(self._hwnd):
                    return True
                if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                    return True
                window_pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(window_pid))
                if int(window_pid.value) != pid:
                    return True
                if user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW:
                    return True
                rect = wintypes.RECT()
                if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                    return True
                width = int(rect.right - rect.left)
                height = int(rect.bottom - rect.top)
                if width < 320 or height < 240:
                    return True
                area = width * height
                if area > best[1]:
                    best[0] = hwnd
                    best[1] = area
            except Exception:
                pass
            return True

        try:
            user32.EnumWindows(WNDENUMPROC(callback), 0)
        except Exception:
            return None
        return best[0]

    def _frame_rect(self):
        now = time.monotonic()
        if now - self._tg_rect_at < 0.25:
            return self._tg_rect
        self._tg_rect_at = now
        hwnd = self._tg_hwnd
        try:
            if hwnd and (
                not user32.IsWindow(hwnd)
                or not user32.IsWindowVisible(hwnd)
                or user32.IsIconic(hwnd)
            ):
                hwnd = None
        except Exception:
            hwnd = None
        if hwnd is None:
            hwnd = self._tg_window()
            self._tg_hwnd = hwnd
        self._tg_rect = None
        if hwnd is None:
            return None
        rect = _visible_window_rect(hwnd)
        if rect is None or rect.right <= rect.left or rect.bottom <= rect.top:
            return None
        self._tg_rect = rect
        return rect

    def _sync_bounds(self):
        rect = self._frame_rect()
        with self._lock:
            active = bool(self.cfg.get("enabled") or self.cfg.get("glow_enabled"))
        if rect is None or not active:
            if self._visible:
                user32.ShowWindow(self._hwnd, SW_HIDE)
                self._visible = False
            return
        width = int(rect.right - rect.left)
        height = int(rect.bottom - rect.top)
        if width < 2 or height < 2:
            return
        resized = width != self._w or height != self._h
        moved = rect.left != self._win_x or rect.top != self._win_y
        if resized:
            self._w, self._h = width, height
            self._make_dib()
            self._resize_particles()
        if resized or moved:
            self._win_x = int(rect.left)
            self._win_y = int(rect.top)
            if self._visible:
                user32.SetWindowPos(
                    self._hwnd,
                    None,
                    self._win_x,
                    self._win_y,
                    self._w,
                    self._h,
                    SWP_NOACTIVATE | SWP_NOOWNERZORDER,
                )
        if not self._visible:
            user32.SetWindowPos(
                self._hwnd,
                None,
                self._win_x,
                self._win_y,
                self._w,
                self._h,
                SWP_NOACTIVATE | SWP_NOOWNERZORDER,
            )
            user32.ShowWindow(self._hwnd, SW_SHOWNOACTIVATE)
            self._visible = True

    def _create_window(self):
        instance = kernel32.GetModuleHandleW(None)
        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.lpfnWndProc = self._wndproc
        wc.hInstance = instance
        wc.hCursor = user32.LoadCursorW(None, ctypes.c_void_p(IDC_ARROW))
        wc.lpszClassName = self._class_name
        self._class_atom = user32.RegisterClassExW(ctypes.byref(wc))
        if not self._class_atom:
            raise OSError(ctypes.get_last_error(), "RegisterClassExW failed")
        self._hwnd = user32.CreateWindowExW(
            WS_EX_LAYERED
            | WS_EX_TOOLWINDOW
            | WS_EX_TOPMOST
            | WS_EX_NOACTIVATE
            | WS_EX_TRANSPARENT,
            self._class_name,
            "CustomSnow",
            WS_POPUP,
            0,
            0,
            8,
            8,
            None,
            None,
            instance,
            None,
        )
        if not self._hwnd:
            raise OSError(ctypes.get_last_error(), "CreateWindowExW failed")
        try:
            self._scale = clamp(user32.GetDpiForWindow(self._hwnd) / 96.0, 1.0, 3.0)
        except Exception:
            self._scale = 1.0
        self._make_dib()
        self._spawn_all()
        self.host.logger.info("Custom Snow overlay created")

    def _destroy_window(self):
        if self._hwnd is not None:
            try:
                user32.DestroyWindow(self._hwnd)
            except Exception:
                pass
            self._hwnd = None
        if self._class_atom:
            try:
                user32.UnregisterClassW(
                    self._class_name, kernel32.GetModuleHandleW(None)
                )
            except Exception:
                pass
            self._class_atom = None
        self._drop_dib()
        self._visible = False
        self._border_image = None
        self._border_key = None

    def _make_dib(self):
        self._drop_dib()
        screen = user32.GetDC(None)
        try:
            self._dc = gdi32.CreateCompatibleDC(screen)
            bmi = BITMAPINFO()
            bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
            bmi.bmiHeader.biWidth = self._w
            bmi.bmiHeader.biHeight = -self._h
            bmi.bmiHeader.biPlanes = 1
            bmi.bmiHeader.biBitCount = 32
            bmi.bmiHeader.biCompression = BI_RGB
            bits = ctypes.c_void_p()
            self._dib = gdi32.CreateDIBSection(
                screen, ctypes.byref(bmi), DIB_RGB_COLORS, ctypes.byref(bits), None, 0
            )
            if not self._dib:
                raise OSError(ctypes.get_last_error(), "CreateDIBSection failed")
            gdi32.SelectObject(self._dc, self._dib)
            self._bits = bits
        finally:
            user32.ReleaseDC(None, screen)

    def _drop_dib(self):
        if self._dc:
            gdi32.DeleteDC(self._dc)
            self._dc = None
        if self._dib:
            gdi32.DeleteObject(self._dib)
            self._dib = None
        self._bits = None

    def _blit(self):
        from PIL import Image, ImageChops

        if self._frame is None or not self._bits or not self._dc:
            return
        expected = self._w * self._h * 4
        red, green, blue, alpha = self._frame.split()
        premultiplied = Image.merge(
            "RGBA",
            (
                ImageChops.multiply(blue, alpha),
                ImageChops.multiply(green, alpha),
                ImageChops.multiply(red, alpha),
                alpha,
            ),
        )
        data = premultiplied.tobytes()
        if len(data) != expected:
            self._make_dib()
            return
        try:
            ctypes.memmove(self._bits, data, len(data))
        except Exception:
            self._make_dib()
            return
        screen = user32.GetDC(None)
        try:
            dst = wintypes.POINT(self._win_x, self._win_y)
            size = wintypes.SIZE(self._w, self._h)
            src = wintypes.POINT(0, 0)
            blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
            user32.UpdateLayeredWindow(
                self._hwnd,
                screen,
                ctypes.byref(dst),
                ctypes.byref(size),
                self._dc,
                ctypes.byref(src),
                0,
                ctypes.byref(blend),
                ULW_ALPHA,
            )
        finally:
            user32.ReleaseDC(None, screen)

    def _on_message(self, hwnd, msg, wparam, lparam):
        if msg == WM_MOUSEACTIVATE:
            return MA_NOACTIVATE
        if msg in (WM_CLOSE, WM_DESTROY):
            return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    def _spawn_all(self):
        with self._lock:
            limit = int(self.cfg["count"])
        needed = limit - len(self._particles)
        if needed > 0:
            for _ in range(needed):
                self._particles.append(self._spawn_one())
        elif needed < 0:
            self._particles = self._particles[:limit]

    def _spawn_one(self):
        mode = int(self.cfg["mode"])
        w = max(1, self._w)
        h = max(1, self._h)
        particle = {
            "x": self._rng.random() * w,
            "y": self._rng.random() * h,
            "size": 3.0 + self._rng.random() * 6.0,
            "vy": 0.4 + self._rng.random() * 1.6,
            "angle": self._rng.random() * math.tau,
            "spin": (self._rng.random() - 0.5) * 4.0,
            "vx": (self._rng.random() - 0.5) * 0.5,
            "alpha": self._rng.random(),
            "hue": self._rng.random(),
            "glyph": self._rng.choice(MATRIX_GLYPHS),
        }
        if mode == RAIN:
            particle["size"] = 1.5 + self._rng.random() * 1.5
            particle["vy"] = 6.0 + self._rng.random() * 10.0
        elif mode == MATRIX:
            particle["size"] = 5.0
            particle["vy"] = 2.0 + self._rng.random() * 3.0
            particle["y"] = -self._rng.random() * h
        elif mode in (SAKURA, LEAF):
            particle["vy"] = 0.5 + self._rng.random() * 1.2
        return particle

    def _resize_particles(self):
        with self._lock:
            if not self._particles:
                return
            self._particles = []
        self._spawn_all()

    def _get_border(self, width, height, cfg):
        from PIL import Image, ImageDraw, ImageFilter

        color = tuple(cfg["glow_color"])
        line = max(1, int(round(cfg["glow_width"] * self._scale)))
        alpha = int(255 * cfg["glow_alpha"] / 100)
        key = (width, height, color, line, alpha, self._scale)
        if key == self._border_key:
            return self._border_image
        radius = max(4, int(12 * self._scale))
        inset = line + max(2, int(4 * self._scale))
        box = [inset, inset, width - inset - 1, height - inset - 1]
        if box[2] <= box[0] or box[3] <= box[1]:
            box = [line, line, width - line - 1, height - line - 1]
        layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)
        for extra, factor in ((line * 2 + 4, 0.25), (line + 3, 0.45), (line + 1, 0.7)):
            draw.rounded_rectangle(
                box,
                radius=radius,
                outline=color + (int(alpha * factor),),
                width=max(1, line + extra),
            )
        layer = layer.filter(ImageFilter.GaussianBlur(max(2, int(line * 1.5))))
        draw = ImageDraw.Draw(layer)
        draw.rounded_rectangle(
            box, radius=radius, outline=color + (alpha,), width=line
        )
        self._border_image = layer
        self._border_key = key
        return layer

    def _render(self, now):
        from PIL import Image, ImageDraw

        width, height = max(1, self._w), max(1, self._h)
        if self._frame is None or self._frame.size != (width, height):
            self._frame = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(self._frame)
        draw.rectangle([0, 0, width, height], fill=(0, 0, 0, 0))

        with self._lock:
            cfg = {
                "enabled": bool(self.cfg.get("enabled")),
                "mode": int(self.cfg.get("mode", SAKURA)),
                "opacity": int(self.cfg.get("opacity", 100)),
                "speed": float(self.cfg.get("speed", 1.0)),
                "rot": float(self.cfg.get("rot", 1.0)),
                "count": int(self.cfg.get("count", 100)),
                "glow_enabled": bool(self.cfg.get("glow_enabled")),
                "glow_color": tuple(self.cfg.get("glow_color", BORDER_COLORS[4][2])),
                "glow_width": int(self.cfg.get("glow_width", 3)),
                "glow_alpha": int(self.cfg.get("glow_alpha", 75)),
            }

        if cfg["enabled"]:
            if not self._particles or len(self._particles) < cfg["count"]:
                self._spawn_all()
            particles = self._particles
            base = max(40, int(255 * cfg["opacity"] / 100))
            dt = 1.0 / 60.0
            mode = cfg["mode"]
            font_size = max(9, int(round(13 * self._scale)))
            if mode == MATRIX:
                font = _load_font(font_size, True)
            elif mode in (SAKURA, LEAF):
                font = None
            else:
                font = _load_font(font_size)

            for particle in particles:
                p = particle
                if mode == MATRIX:
                    mode_vy = 1.0
                    p["vy"] = 2.0 + (0.5 + p["hue"] * 1.5) * cfg["speed"]
                elif mode == RAIN:
                    mode_vy = 4.0
                else:
                    mode_vy = 1.0
                p["y"] += p["vy"] * mode_vy * cfg["speed"] * dt * 60
                p["x"] += p["vx"] * cfg["speed"] * dt * 60
                p["angle"] += p["spin"] * cfg["rot"] * dt * 60 * 0.3

                size = p["size"] * self._scale
                x, y = p["x"], p["y"]
                alpha = base * (0.5 + 0.5 * p["alpha"])
                color = self._color(mode, p)
                fill = color + (int(alpha),)

                if mode == MATRIX:
                    if x < 0 or x > width:
                        p["x"] = self._rng.random() * width
                    if y >= height + 30:
                        p["y"] = -20
                        p["x"] = self._rng.random() * width
                    draw.text((x, y), p["glyph"], font=font, fill=fill)
                    continue

                if y >= height + 40:
                    p["y"] = -20
                    p["x"] = self._rng.random() * width
                if x < -40:
                    p["x"] = width + 30
                elif x > width + 40:
                    p["x"] = -30

                if mode == RAIN:
                    length = max(3.0, size * 7.0)
                    x1 = x + math.sin(p["angle"]) * length
                    y1 = y + length
                    draw.line(
                        [x, y, x1, y1], fill=fill, width=max(1, int(size))
                    )
                    continue
                if mode == LEAF:
                    bx = x + math.cos(p["angle"]) * size * 0.8
                    by = y + math.sin(p["angle"]) * size * 0.8
                    draw.ellipse(
                        [x - size, y - size / 2, x + size, y + size / 2], fill=fill
                    )
                    draw.ellipse(
                        [
                            bx - size / 2,
                            by - size / 2,
                            bx + size / 2,
                            by + size / 2,
                        ],
                        fill=color + (int(alpha * 0.7),),
                    )
                    draw.line(
                        [x, y, bx, by],
                        fill=color + (int(alpha * 0.8),),
                        width=max(1, int(size / 2)),
                    )
                    continue
                if mode == SAKURA:
                    draw.ellipse(
                        [x - size, y - size, x + size, y + size], fill=fill
                    )
                    draw.ellipse(
                        [
                            x - size * 0.4,
                            y - size * 0.4,
                            x + size * 0.4,
                            y + size * 0.4,
                        ],
                        fill=color + (int(alpha * 0.6),),
                    )
                    continue
                for i in range(6):
                    angle = p["angle"] + i * math.tau / 6
                    tip_x = x + math.cos(angle) * size
                    tip_y = y + math.sin(angle) * size
                    draw.line(
                        [x, y, tip_x, tip_y],
                        fill=fill,
                        width=max(1, int(size * 0.35)),
                    )

        if cfg["glow_enabled"]:
            border = self._get_border(width, height, cfg)
            if border is not None:
                self._frame.alpha_composite(border)

    def _color(self, mode, particle):
        if mode == MATRIX:
            intensity = 120 + int(120 * particle["alpha"])
            return (140, 255, intensity)
        if mode == RAIN:
            return (190, 205, 235)
        if mode == SAKURA:
            return (255, 183, 197)
        if mode == LEAF:
            colors = (
                (200, 110, 40),
                (230, 160, 50),
                (160, 90, 40),
                (110, 80, 60),
            )
            return colors[int(particle["hue"] * len(colors)) % len(colors)]
        return (255, 255, 255)


class CustomSnowPlugin(BasePlugin):
    def __init__(self):
        super().__init__()
        self._overlay = None
        self._cfg = {
            "enabled": True,
            "mode": SAKURA,
            "count": 100,
            "opacity": 100,
            "speed": 1.0,
            "rot": 1.0,
            "glow_enabled": True,
            "glow_color": BORDER_COLORS[4][2],
            "glow_width": 3,
            "glow_alpha": 75,
        }

    def on_plugin_load(self):
        self._reload_config()
        if IS_WINDOWS:
            self._overlay = SnowOverlay(self)
            self._overlay.start()
            self._overlay.set_config(self._cfg)
        else:
            self.log("Custom Snow overlay is Windows-only")
        self.log("Custom Snow loaded for exDesktop")

    def on_plugin_unload(self):
        if self._overlay is not None:
            self._overlay.stop()
            self._overlay = None

    def _reload_config(self):
        self._cfg["enabled"] = bool(self.get_setting("always_enable", True))
        mode_index = clamp(int(self.get_setting("particle_mode", 1)), 0, 4)
        self._cfg["mode"] = mode_index
        count_index = clamp(
            int(self.get_setting("particle_count", 4)),
            0,
            len(PARTICLE_COUNTS) - 1,
        )
        self._cfg["count"] = PARTICLE_COUNTS[count_index]
        alpha_index = clamp(
            int(self.get_setting("particle_alpha", 9)),
            0,
            len(OPACITY_VALUES) - 1,
        )
        self._cfg["opacity"] = OPACITY_VALUES[alpha_index]
        self._cfg["speed"] = parse_float(
            SPEED_VALUES[
                clamp(int(self.get_setting("particle_speed", 8)), 0, len(SPEED_VALUES) - 1)
            ],
            1.0,
        )
        self._cfg["rot"] = parse_float(
            SPEED_VALUES[
                clamp(int(self.get_setting("rotation_speed", 8)), 0, len(SPEED_VALUES) - 1)
            ],
            1.0,
        )
        self._cfg["glow_enabled"] = bool(self.get_setting("glow_enabled", True))
        color_index = clamp(
            int(self.get_setting("glow_color", 4)), 0, len(BORDER_COLORS) - 1
        )
        self._cfg["glow_color"] = BORDER_COLORS[color_index][2]
        width_index = clamp(
            int(self.get_setting("glow_width", 2)), 0, len(GLOW_WIDTHS) - 1
        )
        self._cfg["glow_width"] = GLOW_WIDTHS[width_index]
        glow_alpha_index = clamp(
            int(self.get_setting("glow_alpha", 2)), 0, len(GLOW_ALPHAS) - 1
        )
        self._cfg["glow_alpha"] = GLOW_ALPHAS[glow_alpha_index]

    def _push(self):
        if self._overlay is not None:
            self._overlay.set_config(self._cfg)

    def create_settings(self):
        modes = tr(
            "Снежинки, Сакура, Матрица, Дождик, Осенний листопад",
            "Snowflakes, Sakura, Matrix, Rain, Autumn Leaves",
        ).split(", ")
        color_names = [tr(ru, en) for ru, en, _ in BORDER_COLORS]
        return [
            Header(text=tr("Пользовательский снег", "Custom Snow")),
            Switch(
                key="always_enable",
                text=tr("Включить частицы", "Enable particles"),
                default=self.get_setting("always_enable", True),
                on_change=self._on_enabled,
            ),
            Divider(),
            Selector(
                key="particle_mode",
                text=tr("Вид частиц", "Particle type"),
                items=modes,
                default=clamp(int(self.get_setting("particle_mode", 1)), 0, 4),
                on_change=self._on_mode,
            ),
            Header(text=tr("Настройка частиц", "Particle Settings")),
            Selector(
                key="particle_count",
                text=tr("Количество частиц", "Particle count"),
                items=["%d" % value for value in PARTICLE_COUNTS],
                default=clamp(
                    int(self.get_setting("particle_count", 4)),
                    0,
                    len(PARTICLE_COUNTS) - 1,
                ),
                on_change=self._on_count,
            ),
            Selector(
                key="particle_alpha",
                text=tr("Прозрачность частиц", "Particle opacity"),
                items=["%d%%" % value for value in OPACITY_VALUES],
                default=clamp(
                    int(self.get_setting("particle_alpha", 9)),
                    0,
                    len(OPACITY_VALUES) - 1,
                ),
                on_change=self._on_alpha,
            ),
            Selector(
                key="particle_speed",
                text=tr("Скорость падения частиц", "Fall speed"),
                items=["%sx" % value for value in SPEED_VALUES],
                default=clamp(
                    int(self.get_setting("particle_speed", 8)),
                    0,
                    len(SPEED_VALUES) - 1,
                ),
                on_change=self._on_speed,
            ),
            Selector(
                key="rotation_speed",
                text=tr("Скорость вращения", "Rotation speed"),
                items=["%sx" % value for value in SPEED_VALUES],
                default=clamp(
                    int(self.get_setting("rotation_speed", 8)),
                    0,
                    len(SPEED_VALUES) - 1,
                ),
                on_change=self._on_rot,
            ),
            Divider(),
            Header(text=tr("Подсветка контура", "Contour glow")),
            Switch(
                key="glow_enabled",
                text=tr("Включить обводку", "Enable contour glow"),
                default=self.get_setting("glow_enabled", True),
                on_change=self._on_glow_enabled,
            ),
            Selector(
                key="glow_color",
                text=tr("Цвет обводки", "Glow color"),
                items=color_names,
                default=clamp(
                    int(self.get_setting("glow_color", 4)),
                    0,
                    len(BORDER_COLORS) - 1,
                ),
                on_change=self._on_glow_color,
            ),
            Selector(
                key="glow_width",
                text=tr("Толщина обводки", "Glow width"),
                items=["%d px" % value for value in GLOW_WIDTHS],
                default=clamp(
                    int(self.get_setting("glow_width", 2)), 0, len(GLOW_WIDTHS) - 1
                ),
                on_change=self._on_glow_width,
            ),
            Selector(
                key="glow_alpha",
                text=tr("Интенсивность свечения", "Glow intensity"),
                items=["%d%%" % value for value in GLOW_ALPHAS],
                default=clamp(
                    int(self.get_setting("glow_alpha", 2)), 0, len(GLOW_ALPHAS) - 1
                ),
                on_change=self._on_glow_alpha,
            ),
            Divider(),
            Text(
                text="@mraniv & @anivplugins",
                subtext=tr("автор, нажмите чтобы подписаться", "author, tap to subscribe"),
                icon="msg_info",
                on_click=self._open_author_channel,
            ),
            Divider(
                text=tr(
                    "Частицы и обводка рисуются прозрачным окном поверх Telegram; клики проходят сквозь. Не работает в полноэкранных видео и плеере.",
                    "Particles and contour glow are drawn by a transparent overlay above Telegram; clicks pass through. Not shown over fullscreen video or player.",
                )
            ),
        ]

    def _on_enabled(self, value):
        self._cfg["enabled"] = bool(value)
        self._push()

    def _on_mode(self, value):
        self._cfg["mode"] = clamp(int(value), 0, 4)
        self._push()

    def _on_count(self, value):
        self._cfg["count"] = PARTICLE_COUNTS[
            clamp(int(value), 0, len(PARTICLE_COUNTS) - 1)
        ]
        self._push()

    def _on_alpha(self, value):
        self._cfg["opacity"] = OPACITY_VALUES[
            clamp(int(value), 0, len(OPACITY_VALUES) - 1)
        ]
        self._push()

    def _on_speed(self, value):
        self._cfg["speed"] = parse_float(
            SPEED_VALUES[
                clamp(int(value), 0, len(SPEED_VALUES) - 1)
            ],
            1.0,
        )
        self._push()

    def _on_rot(self, value):
        self._cfg["rot"] = parse_float(
            SPEED_VALUES[
                clamp(int(value), 0, len(SPEED_VALUES) - 1)
            ],
            1.0,
        )
        self._push()

    def _on_glow_enabled(self, value):
        self._cfg["glow_enabled"] = bool(value)
        self._push()

    def _on_glow_color(self, value):
        index = clamp(int(value), 0, len(BORDER_COLORS) - 1)
        self._cfg["glow_color"] = BORDER_COLORS[index][2]
        self._push()

    def _on_glow_width(self, value):
        index = clamp(int(value), 0, len(GLOW_WIDTHS) - 1)
        self._cfg["glow_width"] = GLOW_WIDTHS[index]
        self._push()

    def _on_glow_alpha(self, value):
        index = clamp(int(value), 0, len(GLOW_ALPHAS) - 1)
        self._cfg["glow_alpha"] = GLOW_ALPHAS[index]
        self._push()

    def _open_author_channel(self, view=None):
        try:
            import _extera

            _extera.open_url("https://t.me/anivplugins")
        except Exception:
            pass
