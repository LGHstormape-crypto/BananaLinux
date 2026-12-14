#!/usr/bin/env python3
"""GBAds 遮罩切换 - GBA bezel selector for BananaOS (RG DS Plus).

Single screen (bottom panel, DSI-1). The frame around the UI *is* the
selected bezel: changing the selection repaints from a pre-baked composite,
so switching is instant.

Arrows/dpad = move, A/Enter = apply, B/Esc = exit, tap a cell to select.
Pill top-right (or dpad up from the first row) opens the package importer,
which lists GBAds packages found in the share root (/data/*.zip) and installs
them with unzip.
"""
import ctypes
import datetime
import glob
import json
import os
import select
import shutil
import struct
import subprocess
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
BEVELS = os.path.join(HERE, "bevels")
LOG_PATH = "/data/home/bezel_switch.log"
TARGET_DIR = "/data/store/apps/gbads/overlays"
CFG_PATH = "/data/home/bezelswitch.json"
VERSION_FILE = os.path.join(HERE, "VERSION")
FILES_LIST = os.path.join(HERE, "files.txt")
SCAN_DIR = "/data"
PACKAGE_APP = "bezelswitch"

os.environ["SDL_KMSDRM_FIRST"] = "DSI-1"

_logf = open(LOG_PATH, "a", buffering=1)


def log(*args):
    msg = " ".join(str(a) for a in args)
    _logf.write("%s %s\n" % (datetime.datetime.now().strftime("%H:%M:%S"), msg))
    print(msg, flush=True)


def read_asset(name):
    p = os.path.join(ASSETS, name)
    if os.path.exists(p):
        return open(p, "rb").read()
    return zlib.decompress(open(p + ".z", "rb").read())

def read_version():
    try:
        return open(VERSION_FILE, encoding="utf-8").read().strip() or "0.0.0"
    except OSError:
        return "0.0.0"


APP_VERSION = read_version()

sdl = ctypes.CDLL("libSDL2-2.0.so.0")
ttf = ctypes.CDLL("libSDL2_ttf-2.0.so.0")
c_int = ctypes.c_int
c_void_p = ctypes.c_void_p
c_uint32 = ctypes.c_uint32
c_uint8 = ctypes.c_uint8


class SDL_Rect(ctypes.Structure):
    _fields_ = [("x", c_int), ("y", c_int), ("w", c_int), ("h", c_int)]


class SDL_Color(ctypes.Structure):
    _fields_ = [("r", c_uint8), ("g", c_uint8), ("b", c_uint8), ("a", c_uint8)]


class SDL_PixelFormat(ctypes.Structure):
    _fields_ = [("format", c_uint32), ("palette", c_void_p), ("BitsPerPixel", c_uint8),
                ("BytesPerPixel", c_uint8), ("padding", ctypes.c_uint16),
                ("Rmask", c_uint32), ("Gmask", c_uint32), ("Bmask", c_uint32), ("Amask", c_uint32)]


class SDL_Surface(ctypes.Structure):
    _fields_ = [("flags", c_uint32), ("format", c_void_p), ("w", c_int), ("h", c_int),
                ("pitch", c_int), ("pixels", c_void_p)]


SDL_SURF_P = ctypes.POINTER(SDL_Surface)

sdl.SDL_Init.argtypes = [c_uint32]
sdl.SDL_Init.restype = c_int
sdl.SDL_GetError.restype = ctypes.c_char_p
sdl.SDL_CreateWindow.argtypes = [ctypes.c_char_p, c_int, c_int, c_int, c_int, c_uint32]
sdl.SDL_CreateWindow.restype = c_void_p
sdl.SDL_GetWindowSurface.argtypes = [c_void_p]
sdl.SDL_GetWindowSurface.restype = c_void_p
sdl.SDL_UpdateWindowSurface.argtypes = [c_void_p]
sdl.SDL_ConvertPixels.argtypes = [c_int, c_int, c_uint32, ctypes.c_char_p, c_int,
                                  c_uint32, c_void_p, c_int]
sdl.SDL_UpperBlit.argtypes = [SDL_SURF_P, c_void_p, SDL_SURF_P, ctypes.POINTER(SDL_Rect)]
sdl.SDL_UpperBlit.restype = c_int
sdl.SDL_FreeSurface.argtypes = [SDL_SURF_P]
sdl.SDL_Quit.restype = None

ttf.TTF_Init.restype = c_int
ttf.TTF_OpenFont.argtypes = [ctypes.c_char_p, c_int]
ttf.TTF_OpenFont.restype = c_void_p
ttf.TTF_RenderUTF8_Blended.argtypes = [c_void_p, ctypes.c_char_p, SDL_Color]
ttf.TTF_RenderUTF8_Blended.restype = SDL_SURF_P
ttf.TTF_SizeUTF8.argtypes = [c_void_p, ctypes.c_char_p, ctypes.POINTER(c_int), ctypes.POINTER(c_int)]
ttf.TTF_SizeUTF8.restype = c_int

FMT_RGB24 = 0x17101803
W, H = 1024, 768

FONT_CANDIDATES = [
    ("/usr/share/banana/rnds/fonts/fusion-pixel-12px-proportional-zh_hans.ttf", "pixel"),
    ("/data/store/apps/bilinana/assets/fonts/wqy-microhei.ttc", "wqy"),
]


def sdl_err():
    e = sdl.SDL_GetError()
    return (e.decode() if e else "").strip()


def init_sdl():
    if sdl.SDL_Init(0x20) != 0:
        log("SDL_Init failed:", sdl_err())
        sys.exit(3)
    win = sdl.SDL_CreateWindow(b"GBAds", 0x1FFF0000, 0x1FFF0000, W, H, 0)
    if not win:
        log("CreateWindow failed:", sdl_err())
        sys.exit(4)
    surf = sdl.SDL_GetWindowSurface(win)
    if not surf:
        log("GetWindowSurface failed:", sdl_err())
        sys.exit(5)
    s = SDL_Surface.from_address(surf)
    pf = SDL_PixelFormat.from_address(s.format)
    log("surface %dx%d pitch=%d bpp=%d fmt=%s" % (s.w, s.h, s.pitch, pf.BytesPerPixel, hex(pf.format)))
    return win, surf, s, pf.format


class Fonts:
    """TTF text for runtime strings (package list)."""

    def __init__(self):
        self.ok = False
        self.hands = {}
        if ttf.TTF_Init() != 0:
            log("TTF_Init failed")
            return
        for path, tag in FONT_CANDIDATES:
            if not os.path.exists(path):
                continue
            f = ttf.TTF_OpenFont(path.encode(), 22)
            if not f:
                log("font open failed", path)
                continue
            self.path = path
            self.hands[22] = f
            for size in (14, 16, 18, 20, 24):
                h2 = ttf.TTF_OpenFont(path.encode(), size)
                if h2:
                    self.hands[size] = h2
            self.ok = True
            log("font ok", path, sorted(self.hands))
            return
        log("no usable font")

    def draw(self, dst, x, y, text, rgb, size=22):
        if not self.ok:
            return
        f = self.hands.get(size) or self.hands.get(22)
        if not f:
            return
        s = ttf.TTF_RenderUTF8_Blended(f, text.encode("utf-8"), SDL_Color(rgb[0], rgb[1], rgb[2], 255))
        if not s:
            return
        rect = SDL_Rect(x, y, s.contents.w, s.contents.h)
        sdl.SDL_UpperBlit(s, None, dst, ctypes.byref(rect))
        sdl.SDL_FreeSurface(s)

    def measure(self, text, size=22):
        if not self.ok:
            return 0
        f = self.hands.get(size) or self.hands.get(22)
        if not f:
            return 0
        w = ctypes.c_int(0)
        h = ctypes.c_int(0)
        if ttf.TTF_SizeUTF8(f, text.encode("utf-8"), ctypes.byref(w), ctypes.byref(h)) != 0:
            return 0
        return w.value


def human_size(n):
    if n >= 1 << 20:
        return "%.1f MB" % (n / float(1 << 20))
    return "%.0f KB" % (n / 1024.0)


def ver_key(v):
    out = []
    for part in str(v).replace("-", ".").split("."):
        try:
            out.append(int(part))
        except ValueError:
            out.append(0)
    return tuple(out)


def scan_packages():
    """GBAds packages dropped in the share root (/data/*.zip)."""
    found = []
    for path in sorted(glob.glob(os.path.join(SCAN_DIR, "*.zip"))):
        try:
            with zipfile.ZipFile(path) as z:
                names = z.namelist()
                if "package.json" not in names:
                    continue
                meta = json.loads(z.read("package.json").decode("utf-8"))
                if meta.get("app") != PACKAGE_APP:
                    continue
                if not any(n.startswith("store/") for n in names):
                    log("skip (no store/)", path)
                    continue
                found.append({"path": path,
                              "name": meta.get("name") or "GBAds遮罩切换",
                              "version": str(meta.get("version") or "?"),
                              "size": os.path.getsize(path),
                              "mtime": os.path.getmtime(path)})
        except Exception as exc:
            log("scan skip", path, exc)
    found.sort(key=lambda d: ver_key(d["version"]), reverse=True)
    log("scan:", [(d["name"], d["version"]) for d in found])
    return found


def self_clean():
    """Remove files under the app dir that the current package does not ship."""
    if not os.path.exists(FILES_LIST):
        return
    allowed = set()
    with open(FILES_LIST, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                allowed.add(os.path.normpath(line))
    if not allowed:
        return
    base = os.path.normpath(HERE)
    removed = 0
    for root, _dirs, files in os.walk(base):
        for fn in files:
            full = os.path.normpath(os.path.join(root, fn))
            rel = os.path.relpath(full, base)
            if rel in allowed:
                continue
            try:
                os.remove(full)
                removed += 1
                log("clean", rel)
            except OSError as exc:
                log("clean skip", rel, exc)
    if removed:
        log("self_clean removed", removed)


def blend_rgba(canvas, x0, y0, img, iw, ih):
    for y in range(ih):
        dy = y0 + y
        if dy < 0 or dy >= H:
            continue
        srow = y * iw * 4
        crow = dy * W * 3
        for x in range(iw):
            dx = x0 + x
            if dx < 0 or dx >= W:
                continue
            a = img[srow + x * 4 + 3]
            if not a:
                continue
            p = crow + dx * 3
            if a == 255:
                canvas[p:p + 3] = img[srow + x * 4:srow + x * 4 + 3]
            else:
                ia = 255 - a
                for k in range(3):
                    canvas[p + k] = (canvas[p + k] * ia + img[srow + x * 4 + k] * a) // 255


EV_SYN, EV_KEY, EV_ABS = 0, 1, 3
EVFMT = "llHHi"
EVSIZE = struct.calcsize(EVFMT)

KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT = 103, 108, 105, 106
KEY_ENTER, KEY_ESC, KEY_BACKSPACE, KEY_SPACE = 28, 1, 158, 57
BTN_SOUTH, BTN_EAST = 304, 305
BTN_TOUCH = 330
DPAD_BTN = {544: "up", 545: "down", 546: "left", 547: "right"}
ABS_MT_X, ABS_MT_Y, ABS_X, ABS_Y = 53, 54, 0, 1


def open_devices():
    fds = []
    for name in sorted(os.listdir("/dev/input")):
        if not name.startswith("event"):
            continue
        try:
            fds.append(os.open("/dev/input/" + name, os.O_RDONLY | os.O_NONBLOCK))
        except OSError:
            pass
    log("input fds:", fds)
    return fds


class Assets:
    def __init__(self):
        with open(os.path.join(ASSETS, "manifest.json"), encoding="utf-8") as f:
            self.man = json.load(f)
        self.items = self.man["items"]
        self.hole = self.man["hole"]
        self.hole_x, self.hole_y = self.hole["x"], self.hole["y"]
        self.screens = [read_asset("screen_%d.rgb" % i)
                        for i in range(len(self.items))]
        self.success = [read_asset("success_%d.rgb" % i)
                        for i in range(len(self.items))]
        self.ui_bg = read_asset(self.man["ui"]["bg"]["file"])
        self.imp_bg = read_asset(self.man["ui"]["import_bg"]["file"])
        cur = self.man["ui"]["cursor"]
        self.cursor = read_asset(cur["file"])
        self.cw, self.ch = cur["w"], cur["h"]
        ic = self.man["ui"]["import_cursor"]
        self.icursor = read_asset(ic["file"])
        self.icw, self.ich = ic["w"], ic["h"]
        pc = self.man["ui"]["pill"]
        self.pcursor = read_asset(pc["cursor"])
        self.pcw, self.pch = pc["w"], pc["h"]
        self.pill = pc["rect"]
        self.pill_img = open(os.path.join(ASSETS, pc.get("file", "pill.rgba")), "rb").read()
        self.pill_on = open(os.path.join(ASSETS, pc.get("on", "pill_on.rgba")), "rb").read()
        self.pill_on_w = pc.get("on_w", pc["rect"][2])
        self.pill_on_h = pc.get("on_h", pc["rect"][3])
        self.pill_on_pad = pc.get("on_pad", 0)
        self.rows = self.man["ui"]["import_rows"]
        log("assets ok:", len(self.items))


class App:
    def __init__(self, win, surf, s, fmt, assets, fonts):
        self.win, self.surf, self.s, self.fmt = win, surf, s, fmt
        self.a = assets
        self.fonts = fonts
        self.dst = ctypes.cast(self.surf, SDL_SURF_P)
        self.sel = 0
        self.state = "select"
        self.touch = {}
        self.tap_pending = False
        self.pkgs = []
        self.pkg_sel = 0
        self.toast = ""
        self.confirm = False
        self.load_cfg()

    # ---- config -------------------------------------------------------
    def load_cfg(self):
        try:
            with open(CFG_PATH, encoding="utf-8") as f:
                cfg = json.load(f)
            n = len(self.a.items)
            self.sel = max(0, min(n - 1 + 1, int(cfg.get("sel", 0))))
        except Exception:
            self.sel = 0

    def save_cfg(self):
        try:
            with open(CFG_PATH, "w", encoding="utf-8") as f:
                json.dump({"sel": self.sel}, f)
        except OSError as exc:
            log("save cfg failed", exc)

    # ---- geometry -----------------------------------------------------
    def _item_sel(self):
        return min(self.sel, max(0, len(self.a.items) - 1))

    def _screen(self):
        return self.a.screens[self._item_sel()]

    def _success(self):
        return self.a.success[self._item_sel()]

    def cell_rect(self, i):
        if i >= len(self.a.items):
            x, y, w, h = self.a.pill
            return (self.a.hole["x"] + x, self.a.hole["y"] + y, w, h)
        c = self.a.items[i]["cell"]
        return (self.a.hole["x"] + c[0], self.a.hole["y"] + c[1], c[2], c[3])

    def row_rect(self, i):
        x, y, w, h = self.a.rows[i]
        return (self.a.hole["x"] + x, self.a.hole["y"] + y, w, h)

    def t(self, hx, hy, text, rgb, size=22):
        self.fonts.draw(self.dst, self.a.hole["x"] + hx, self.a.hole["y"] + hy, text, rgb, size)

    # ---- paint --------------------------------------------------------
    def paint(self):
        try:
            self._paint()
        except Exception:
            import traceback
            log("PAINT-ERR", traceback.format_exc().splitlines()[-1])
            try:
                with open("/data/home/bezel_err.log", "a", encoding="utf-8") as f:
                    f.write(traceback.format_exc() + "\n")
            except OSError:
                pass

    def _paint(self):
        if self.state == "select":
            canvas = bytearray(self._screen())
            x, y, w, h = self.cell_rect(self.sel)
            if self.sel >= len(self.a.items):
                blend_rgba(canvas, x - self.a.pill_on_pad, y - self.a.pill_on_pad,
                           self.a.pill_on, self.a.pill_on_w, self.a.pill_on_h)
            else:
                px = x - (self.a.cw - w) // 2
                py = y - (self.a.ch - h) // 2
                blend_rgba(canvas, px, py, self.a.cursor, self.a.cw, self.a.ch)
            self.commit(canvas)
            if self.toast:
                self.fonts.draw(self.dst, 40, 700, self.toast, (150, 230, 190), 20)
            sdl.SDL_UpdateWindowSurface(self.win)
            self.shot_surface()
        elif self.state == "success":
            self.commit(bytearray(self._success()))
            self.paint_success_name()
            sdl.SDL_UpdateWindowSurface(self.win)
            self.shot_surface()
        else:
            canvas = bytearray(self._screen())
            self.paste_hole(canvas, self.a.imp_bg)
            if self.pkgs:
                idx = min(self.pkg_sel, len(self.pkgs) - 1)
                x, y, w, h = self.row_rect(min(idx, len(self.a.rows) - 1))
                blend_rgba(canvas, x - 6, y - 6, self.a.icursor, self.a.icw, self.a.ich)
            self.commit(canvas)
            self.paint_import_text()

    def paste_hole(self, canvas, img):
        """Copy a 960x640 hole-sized RGB image into the full frame."""
        hx, hy = self.a.hole["x"], self.a.hole["y"]
        hw, hh = self.a.hole["w"], self.a.hole["h"]
        row = hw * 3
        for y in range(hh):
            src = y * row
            dst = ((hy + y) * W + hx) * 3
            canvas[dst:dst + row] = img[src:src + row]

    def commit(self, canvas):
        sdl.SDL_ConvertPixels(W, H, FMT_RGB24, bytes(canvas), W * 3, self.fmt, self.s.pixels, self.s.pitch)

    def shot_surface(self):
        """Debug: dump the real window surface (incl. TTF text) as BGRA."""
        if os.environ.get("BZL_SHOT") != "1":
            return
        try:
            buf = (ctypes.c_ubyte * (self.s.h * self.s.pitch)).from_address(self.s.pixels)
            with open("/data/home/shot.bgra", "wb") as f:
                f.write(bytes(buf))
        except Exception as exc:
            log("shot failed", exc)

    def paint_success_name(self):
        if self.sel >= len(self.a.items):
            return
        name = self.a.items[self.sel]["name"]
        label = "\u5df2\u5199\u5165\uff1a"
        lw = self.fonts.measure(label, 24)
        x = self.a.hole["x"] + 48 + (lw or 120) + 22
        y = self.a.hole["y"] + 209
        self.fonts.draw(self.dst, x, y, name, (126, 226, 178), 24)

    def paint_import_text(self):
        if not self.pkgs:
            self.t(56, 190, "共享根目录中未找到本应用的安装包", (222, 120, 120), 20)
            self.t(56, 226, "请将安装包放入共享根目录后重新进入本页", (150, 160, 172), 16)
        for i, pkg in enumerate(self.pkgs[:len(self.a.rows)]):
            row_y = self.a.rows[i][1]
            self.t(56, row_y + 11, "%s   v%s" % (pkg["name"], pkg["version"]), (228, 234, 242), 20)
            stamp = datetime.datetime.fromtimestamp(pkg["mtime"]).strftime("%m-%d %H:%M")
            self.t(56, row_y + 40, "%s  ·  %s" % (human_size(pkg["size"]), stamp), (150, 160, 172), 14)
        if self.toast:
            self.t(40, 556, self.toast, (150, 230, 190) if self.toast.startswith("安装完成") else (240, 200, 120), 18)
        sdl.SDL_UpdateWindowSurface(self.win)
        self.shot_surface()

    # ---- actions ------------------------------------------------------
    def apply(self):
        it = self.a.items[self.sel]
        src = os.path.join(BEVELS, "bevel_%d.png" % self.sel)
        if not os.path.exists(src):
            log("apply missing", src)
            self.state = "success"
            return
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        bak = os.path.join(TARGET_DIR, "backup_" + ts)
        try:
            os.makedirs(bak, exist_ok=True)
            for name in ("top.png", "bottom.png"):
                p = os.path.join(TARGET_DIR, name)
                if os.path.exists(p):
                    shutil.copy2(p, os.path.join(bak, name))
                shutil.copy2(src, os.path.join(TARGET_DIR, name))
        except OSError as exc:
            log("APPLY-FAIL", exc)
            self.toast = "\u5199\u5165\u5931\u8d25\uff1a%s" % exc
            self.paint()
            return
        log("APPLIED", it["id"], "backup", bak)
        self.toast = ""
        self.state = "success"

    def open_import(self):
        self.pkgs = scan_packages()
        self.pkg_sel = 0
        self.toast = ""
        self.confirm = False
        self.state = "import"
        self.paint()

    def install(self):
        if not self.pkgs:
            return
        pkg = self.pkgs[min(self.pkg_sel, len(self.pkgs) - 1)]
        newer = ver_key(pkg["version"]) > ver_key(APP_VERSION)
        if not newer and not self.confirm:
            self.confirm = True
            self.toast = "所选版本 v%s，当前已安装 v%s；再次按 A 可覆盖安装" % (pkg["version"], APP_VERSION)
            self.paint()
            return
        self.toast = "正在安装：v%s" % pkg["version"]
        self.paint()
        try:
            rc = subprocess.call(["unzip", "-o", "-q", pkg["path"], "-d", "/data"])
        except Exception as exc:
            log("unzip failed", exc)
            rc = -1
        log("install", pkg["path"], "rc", rc)
        if rc == 0:
            self.toast = "安装完成：v%s，重新启动本应用后生效" % pkg["version"]
        else:
            self.toast = "安装失败：解压返回 %d，请确认安装包是否完整" % rc
        self.confirm = False
        self.pkgs = scan_packages()
        self.paint()

    # ---- navigation ---------------------------------------------------
    def move(self, dx, dy):
        n = len(self.a.items)
        if self.sel >= n:
            if dy > 0:
                self.sel = n - 1
            elif dx:
                self.sel = 0 if dx < 0 else 1
            self.paint()
            return
        col, row = self.sel % 2, self.sel // 2
        if dy < 0 and row == 0:
            self.sel = n
            self.paint()
            self.save_cfg()
            return
        rows = (n + 1) // 2
        col = min(max(0, col + dx), 1)
        row = min(max(0, row + dy), rows - 1)
        idx = min(n - 1, row * 2 + col)
        if idx != self.sel:
            self.sel = idx
            self.paint()
            self.save_cfg()
            log("select", self.sel, self.a.items[self.sel]["id"])

    def move_import(self, dy):
        if not self.pkgs:
            return
        n = min(len(self.pkgs), len(self.a.rows))
        self.pkg_sel = max(0, min(n - 1, self.pkg_sel + dy))
        self.confirm = False
        self.paint()

    def tap(self, x, y):
        log("tap", x, y)
        if self.state == "success":
            self.state = "select"
            self.paint()
            return
        if self.state == "import":
            for i in range(min(len(self.pkgs), len(self.a.rows))):
                rx, ry, rw, rh = self.row_rect(i)
                if rx <= x < rx + rw and ry <= y < ry + rh:
                    if i != self.pkg_sel:
                        self.pkg_sel = i
                        self.confirm = False
                        self.paint()
                    else:
                        self.install()
                    return
            if y > 700:
                self.state = "select"
                self.paint()
            return
        px, py, pw, ph = self.cell_rect(len(self.a.items))
        if px <= x < px + pw and py <= y < py + ph:
            self.open_import()
            return
        for i in range(len(self.a.items)):
            cx, cy, cw_, chh = self.cell_rect(i)
            if cx <= x < cx + cw_ and cy <= y < cy + chh:
                if i != self.sel:
                    self.sel = i
                    self.paint()
                    self.save_cfg()
                return

    def run(self):
        fds = open_devices()
        self.paint()
        log("loop start sel=%d v=%s" % (self.sel, APP_VERSION))
        while True:
            r, _, _ = select.select(fds, [], [], 0.5)
            for fd in r:
                try:
                    data = os.read(fd, EVSIZE * 64)
                except OSError:
                    continue
                for off in range(0, len(data) - EVSIZE + 1, EVSIZE):
                    _sec, _usec, typ, code, value = struct.unpack_from(EVFMT, data, off)
                    if typ == EV_ABS:
                        self.touch[code] = value
                    elif typ == EV_KEY:
                        if code == BTN_TOUCH:
                            if value == 1:
                                self.tap_pending = True
                            elif self.tap_pending:
                                tx = self.touch.get(ABS_MT_X, self.touch.get(ABS_X, 512))
                                ty = self.touch.get(ABS_MT_Y, self.touch.get(ABS_Y, 384))
                                self.tap_pending = False
                                self.tap(tx, ty)
                        elif value == 1:
                            self.on_key(code)

    def on_key(self, code):
        if code in (KEY_ESC, KEY_BACKSPACE, BTN_SOUTH):
            if self.state == "select":
                log("exit")
                self.save_cfg()
                sdl.SDL_Quit()
                sys.exit(0)
            self.state = "select"
            self.toast = ""
            self.paint()
        elif code in (KEY_ENTER, KEY_SPACE, BTN_EAST):
            if self.state == "select":
                if self.sel >= len(self.a.items):
                    self.open_import()
                else:
                    self.apply()
            elif self.state == "import":
                self.install()
            else:
                self.state = "select"
            self.paint()
        elif code == KEY_UP or DPAD_BTN.get(code) == "up":
            if self.state == "import":
                self.move_import(-1)
            else:
                self.move(0, -1)
        elif code == KEY_DOWN or DPAD_BTN.get(code) == "down":
            if self.state == "import":
                self.move_import(1)
            else:
                self.move(0, 1)
        elif code == KEY_LEFT or DPAD_BTN.get(code) == "left":
            if self.state == "select":
                self.move(-1, 0)
        elif code == KEY_RIGHT or DPAD_BTN.get(code) == "right":
            if self.state == "select":
                self.move(1, 0)
        else:
            log("key", code)


def ensure_gamelist():
    """Idempotently register this app in the shelf gamelist (add or refresh)."""
    import xml.etree.ElementTree as ET

    path = "/data/store/tiles/gamelist.xml"
    entry = "./GBAds\u906e\u7f69\u5207\u6362.sh"
    legacy = ("./BezelSwitch.sh",)
    old_tile = "/data/store/tiles/BezelSwitch.sh"
    meta = [
        ("name", "GBAds\u906e\u7f69\u5207\u6362"),
        ("desc", "GBA 遮罩选择器。提供 8 套遮罩（哑光黑 / 珊瑚粉 / 金属蓝 / 象牙白 × 银标 / 无标），支持外框实时预览；写入前自动备份原有 top/bottom。"),
        ("image", "./images/bezelswitch-cover.png"),
        ("releasedate", "20261213T210000"),
        ("developer", "\u6c50 / BananaOS \u7ba1\u7406\u5668"),
        ("publisher", "\u6c50"),
        ("genre", "Utility"),
        ("players", "1"),
    ]
    if os.path.exists(old_tile):
        try:
            os.remove(old_tile)
            log("legacy tile removed")
        except Exception as exc:
            log("legacy tile skip:", exc)
    if not os.path.exists(path):
        return
    try:
        tree = ET.parse(path)
        root = tree.getroot()
        changed = False
        for g in list(root.findall("game")):
            if (g.findtext("path") or "").strip() in legacy:
                root.remove(g)
                changed = True
        mine = []
        for g in list(root.findall("game")):
            if (g.findtext("path") or "").strip() == entry:
                mine.append(g)
        while len(mine) > 1:
            root.remove(mine.pop())
            changed = True
        if not mine:
            g = ET.SubElement(root, "game")
            e = ET.SubElement(g, "path")
            e.text = entry
            mine = [g]
            changed = True
            log("gamelist entry added")
        else:
            log("gamelist entry present")
        for tag, text in meta:
            for g in mine:
                cur = g.findtext(tag)
                if cur == text:
                    continue
                el = g.find(tag)
                if el is None:
                    el = ET.SubElement(g, tag)
                el.text = text
                changed = True
        if changed:
            bak = path + ".bak_bezelswitch"
            if not os.path.exists(bak):
                shutil.copy2(path, bak)
            tree.write(path, encoding="utf-8", xml_declaration=True)
            log("gamelist written")
    except Exception as exc:
        log("gamelist skip:", exc)


def main():
    log("=== start v%s" % APP_VERSION)
    ensure_gamelist()
    self_clean()
    a = Assets()
    win, surf, s, fmt = init_sdl()
    fonts = Fonts()
    app = App(win, surf, s, fmt, a, fonts)
    try:
        app.run()
    finally:
        sdl.SDL_Quit()
        log("=== end")


if __name__ == "__main__":
    main()
