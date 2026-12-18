// BananaOS China Edition - Built-in Apps Manager (CN Apps Wizard)
// Native DRM/KMS + FreeType pixel-card UI, matching Syncthing / LinkSave / NetBoost.
// Keys (RG DS Nintendo layout):
//   D-pad Up/Down: select app
//   A (BTN_EAST / Enter): toggle checkbox
//   X (BTN_NORTH) or START: apply selected changes (install/update checked, remove unchecked)
//   B (BTN_SOUTH / Esc): skip / exit

#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <ctime>
#include <string>
#include <vector>
#include <fstream>
#include <algorithm>
#include <sys/stat.h>
#include <unistd.h>

#include <ft2build.h>
#include FT_FREETYPE_H

#ifndef PREVIEW_ONLY
#include <fcntl.h>
#include <poll.h>
#include <dirent.h>
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <linux/input.h>
#include <xf86drm.h>
#include <xf86drmMode.h>
#endif

struct Canvas {
    int w = 640, h = 480;
    std::vector<uint32_t> px = std::vector<uint32_t>(640 * 480, 0x1E2233);
    void blend(int x, int y, uint32_t col, uint8_t a) {
        if (x < 0 || x >= w || y < 0 || y >= h || !a) return;
        uint32_t &dst = px[y * w + x];
        if (a == 255) { dst = col; return; }
        uint32_t sr = (col >> 16) & 255, sg = (col >> 8) & 255, sb = col & 255;
        uint32_t dr = (dst >> 16) & 255, dg = (dst >> 8) & 255, db = dst & 255;
        uint32_t ia = 255 - a;
        dst = (((sr * a + dr * ia) / 255) << 16) | (((sg * a + dg * ia) / 255) << 8) | ((sb * a + db * ia) / 255);
    }
    void fillRect(int x, int y, int rw, int rh, uint32_t col, uint8_t a = 255) {
        for (int j = std::max(0, y); j < std::min(h, y + rh); ++j)
            for (int i = std::max(0, x); i < std::min(w, x + rw); ++i)
                blend(i, j, col, a);
    }
    void fillRoundRect(int x, int y, int rw, int rh, int r, uint32_t col, uint8_t a = 255) {
        for (int j = y; j < y + rh; ++j)
            for (int i = x; i < x + rw; ++i) {
                int dx = (i < x + r) ? (x + r - i) : (i >= x + rw - r ? i - (x + rw - r - 1) : 0);
                int dy = (j < y + r) ? (y + r - j) : (j >= y + rh - r ? j - (y + rh - r - 1) : 0);
                if (dx * dx + dy * dy <= r * r) blend(i, j, col, a);
            }
    }
    void strokeRoundRect(int x, int y, int rw, int rh, int r, int t, uint32_t col) {
        for (int j = y; j < y + rh; ++j)
            for (int i = x; i < x + rw; ++i) {
                int dx = (i < x + r) ? (x + r - i) : (i >= x + rw - r ? i - (x + rw - r - 1) : 0);
                int dy = (j < y + r) ? (y + r - j) : (j >= y + rh - r ? j - (y + rh - r - 1) : 0);
                if (dx * dx + dy * dy > r * r) continue;
                int ix = x + t, iy = y + t, iw = rw - 2 * t, ih = rh - 2 * t, ir = std::max(0, r - t);
                bool inner = false;
                if (i >= ix && i < ix + iw && j >= iy && j < iy + ih) {
                    int idx = (i < ix + ir) ? (ix + ir - i) : (i >= ix + iw - ir ? i - (ix + iw - ir - 1) : 0);
                    int idy = (j < iy + ir) ? (iy + ir - j) : (j >= iy + ih - ir ? j - (iy + ih - ir - 1) : 0);
                    if (idx * idx + idy * idy <= ir * ir) inner = true;
                }
                if (!inner) blend(i, j, col, 255);
            }
    }
};

struct Font {
    FT_Library lib = nullptr;
    FT_Face face = nullptr;
    bool load(const std::string &path) {
        if (FT_Init_FreeType(&lib) != 0) return false;
        return FT_New_Face(lib, path.c_str(), 0, &face) == 0;
    }
    static uint32_t nextUtf8(const char *&p) {
        uint8_t c = (uint8_t)*p++;
        if (c < 0x80) return c;
        if ((c & 0xE0) == 0xC0) { uint32_t r = (c & 0x1F) << 6; r |= (*p++ & 0x3F); return r; }
        if ((c & 0xF0) == 0xE0) { uint32_t r = (c & 0x0F) << 12; r |= ((*p++ & 0x3F) << 6); r |= (*p++ & 0x3F); return r; }
        uint32_t r = (c & 0x07) << 18; r |= ((*p++ & 0x3F) << 12); r |= ((*p++ & 0x3F) << 6); r |= (*p++ & 0x3F); return r;
    }
    int measure(const std::string &s, int sz) {
        FT_Set_Pixel_Sizes(face, 0, sz);
        int w = 0; const char *p = s.c_str();
        while (*p) { FT_Load_Char(face, nextUtf8(p), FT_LOAD_DEFAULT); w += face->glyph->advance.x >> 6; }
        return w;
    }
    void draw(Canvas &cv, const std::string &s, int x, int y, int sz, uint32_t col, int align = 0) {
        FT_Set_Pixel_Sizes(face, 0, sz);
        int w = measure(s, sz);
        if (align == 1) x -= w / 2;
        else if (align == 2) x -= w;
        int penX = x, baseY = y + sz;
        const char *p = s.c_str();
        while (*p) {
            FT_Load_Char(face, nextUtf8(p), FT_LOAD_RENDER);
            auto &bm = face->glyph->bitmap;
            int gx = penX + face->glyph->bitmap_left, gy = baseY - face->glyph->bitmap_top;
            for (unsigned r = 0; r < bm.rows; ++r)
                for (unsigned c = 0; c < bm.width; ++c)
                    cv.blend(gx + c, gy + r, col, bm.buffer[r * bm.pitch + c]);
            penX += face->glyph->advance.x >> 6;
        }
    }
};

struct AppEntry {
    const char *id;
    const char *name;
    const char *desc;
    const char *tile;
    const char *tag;
    bool checked;
    bool installed;
};

static bool fileExists(const std::string &p) {
    struct stat sb;
    return stat(p.c_str(), &sb) == 0;
}

static std::string readFileTrim(const std::string &p) {
    std::ifstream f(p);
    std::string s;
    if (f) std::getline(f, s);
    while (!s.empty() && (s.back() == '\r' || s.back() == '\n' || s.back() == ' ')) s.pop_back();
    return s;
}

static bool writeFileStr(const std::string &p, const std::string &content) {
    std::ofstream f(p);
    if (!f) return false;
    f << content;
    return f.good();
}

static bool appendFileStr(const std::string &p, const std::string &content) {
    std::ofstream f(p, std::ios::app);
    if (!f) return false;
    f << content;
    return f.good();
}

// Compare dotted numeric versions (e.g. "2.3" vs "2.4"); returns >0 if a > b
static int cmpVer(const std::string &a, const std::string &b) {
    size_t i = 0, j = 0;
    while (i < a.size() || j < b.size()) {
        int va = 0, vb = 0;
        while (i < a.size() && a[i] != '.') { if (a[i] >= '0' && a[i] <= '9') va = va * 10 + (a[i] - '0'); ++i; }
        while (j < b.size() && b[j] != '.') { if (b[j] >= '0' && b[j] <= '9') vb = vb * 10 + (b[j] - '0'); ++j; }
        if (va != vb) return va - vb;
        if (i < a.size()) ++i;
        if (j < b.size()) ++j;
    }
    return 0;
}

static void markRevDone() {
    std::string rev = readFileTrim("/etc/banana/cn-apps-rev");
    if (rev.empty()) rev = readFileTrim("/etc/banana/version");
    if (rev.empty()) rev = "0.8.0";
    mkdir("/data/banana", 0755);
    writeFileStr("/data/banana/.cn-apps-rev", rev + "\n");
}

static int applySelection(std::vector<AppEntry> &apps) {
    mkdir("/data/store", 0755);
    mkdir("/data/store/tiles", 0755);
    mkdir("/data/store/apps", 0755);
    int failed = 0;
    for (auto &a : apps) {
        std::string tilePath = std::string("/data/store/tiles/") + a.tile;
        if (!a.checked) {
            unlink(tilePath.c_str());
            system((std::string("/usr/libexec/banana/cn-gamelist-sync del ") + a.tile + " 2>/dev/null").c_str());
            if (strcmp(a.id, "filemanager") == 0) {
                system("pkill -f BananaFileManager.py 2>/dev/null; rm -f /run/banana/transfer.pid 2>/dev/null");
                unlink("/data/store/tiles/FileManager.sh");
                system("/usr/libexec/banana/cn-gamelist-sync del FileManager.sh 2>/dev/null");
            } else if (strcmp(a.id, "syncthing") == 0) {
                system("killall syncthing 2>/dev/null");
            } else if (strcmp(a.id, "linksave") == 0) {
                system("killall linksave 2>/dev/null");
            } else if (strcmp(a.id, "onscripter") == 0) {
                system("python3 -c 'import re,pathlib; p=pathlib.Path(\"/data/banana/systems.conf\"); p.exists() and p.write_text(re.sub(r\"\\n?\\[ons\\][\\s\\S]*?(?=\\n\\[|\\Z)\", \"\", p.read_text()))' 2>/dev/null");
                system("python3 -c 'import re,pathlib; p=pathlib.Path(\"/data/banana/settings.conf\"); p.exists() and p.write_text(re.sub(r\"(?m)^core\\.ons\\s*=.*\\n?\", \"\", p.read_text()))' 2>/dev/null");
                unlink("/data/retroarch/cores/onsyuri_libretro.so");
                unlink("/data/retroarch/cores/onsyuri_libretro.info");
            }
            a.installed = false;
            continue;
        }
        bool ok = true;
        if (strcmp(a.id, "netboost") == 0) {
            ok = writeFileStr(tilePath, "#!/bin/sh\nexec /usr/libexec/banana/run-netboost\n") &&
                 chmod(tilePath.c_str(), 0755) == 0 &&
                 system("/usr/libexec/banana/cn-gamelist-sync add NetBoost.sh '网络加速与代理' NetBoost.png '手柄录入局域网代理 IP/端口 + 镜像与 GitHub 测速' 2>/dev/null") == 0;
            unlink("/data/roms/ports/网络加速.sh");
            unlink("/data/roms/ports/网络加速-卸载.sh");
        } else if (strcmp(a.id, "filemanager") == 0) {
            // Store-aligned path: /data/store/apps/bananafilemanager/ + BananaFileManager.sh
            // Anti-downgrade: skip overwriting files if Store already installed a newer VERSION
            std::string curVer = readFileTrim("/data/store/apps/bananafilemanager/VERSION");
            std::string bundledVer = "2.3";
            if (curVer.empty() || cmpVer(bundledVer, curVer) >= 0) {
                ok = system("mkdir -p /data/store/apps/bananafilemanager && cp -rf /usr/share/banana/filemanager/. /data/store/apps/bananafilemanager/") == 0 &&
                     writeFileStr("/data/store/apps/bananafilemanager/VERSION", "2.3\n");
            }
            if (ok) {
                ok = writeFileStr(tilePath, "#!/bin/sh\nexport BFM_DIR=/data/store/apps/bananafilemanager\nexec python3 /data/store/apps/bananafilemanager/menu.py\n") &&
                     chmod(tilePath.c_str(), 0755) == 0 &&
                     system("/usr/libexec/banana/cn-gamelist-sync add BananaFileManager.sh '无线文件传输' BananaFileManager.png '像素卡片界面 + 手机扫码上传 + 防休眠' 2>/dev/null") == 0;
            }
            unlink("/data/store/tiles/FileManager.sh");
            system("/usr/libexec/banana/cn-gamelist-sync del FileManager.sh 2>/dev/null");
            unlink("/data/roms/ports/BananaFileManager.sh");
        } else if (strcmp(a.id, "syncthing") == 0) {
            ok = writeFileStr(tilePath, "#!/bin/sh\nexec /usr/libexec/banana/run-syncthing\n") &&
                 chmod(tilePath.c_str(), 0755) == 0 &&
                 system("/usr/libexec/banana/cn-gamelist-sync add Syncthing.sh 'Syncthing 同步' Syncthing.png '跨设备同步 /data/saves 游戏存档' 2>/dev/null") == 0;
            unlink("/data/roms/ports/Syncthing.sh");
        } else if (strcmp(a.id, "linksave") == 0) {
            ok = writeFileStr(tilePath, "#!/bin/sh\nexec /usr/libexec/banana/run-linksave\n") &&
                 chmod(tilePath.c_str(), 0755) == 0 &&
                 system("/usr/libexec/banana/cn-gamelist-sync add LinkSave.sh 'LinkSave 同步' LinkSave.png 'WebDAV 游戏内存档同步（与家庭服务器互斥）' 2>/dev/null") == 0;
            unlink("/data/roms/ports/LinkSave.sh");
        } else if (strcmp(a.id, "bezelswitch") == 0) {
            ok = writeFileStr(tilePath, "#!/bin/sh\nexec /usr/libexec/banana/run-bezelswitch\n") &&
                 chmod(tilePath.c_str(), 0755) == 0 &&
                 system("/usr/libexec/banana/cn-gamelist-sync add BezelSwitch.sh 'GBA DS 遮罩' BezelSwitch.png '8 套 1024×768 GBA DS 边框遮罩实时切换' 2>/dev/null") == 0;
        } else if (strcmp(a.id, "onscripter") == 0) {
            ok = system("mkdir -p /data/retroarch/cores /data/roms/ons /data/banana && cp -f /usr/share/banana/ons/onsyuri_libretro.so /data/retroarch/cores/ && cp -f /usr/share/banana/ons/onsyuri_libretro.info /data/retroarch/cores/") == 0;
            if (ok && system("grep -q '^\\[ons\\]' /data/banana/systems.conf 2>/dev/null") != 0) {
                ok = appendFileStr("/data/banana/systems.conf",
                    "\n[ons]\n"
                    "name = ONScripter\n"
                    "maker = Visual Novel\n"
                    "folder = /data/roms/ons\n"
                    "ext = txt dat nsa sar\n"
                    "run = /usr/libexec/banana/run-retroarch onsyuri %ROM%\n");
            }
            if (ok && system("grep -q '^core\\.ons' /data/banana/settings.conf 2>/dev/null") != 0) {
                ok = appendFileStr("/data/banana/settings.conf", "\ncore.ons = onsyuri\n");
            }
            unlink(tilePath.c_str());
            unlink("/data/roms/ports/ONS安装.sh");
            unlink("/data/roms/ports/ONS卸载.sh");
            unlink("/data/roms/ports/ONScripter.sh");
        }
        if (ok) a.installed = true;
        else ++failed;
    }
    if (failed == 0) markRevDone();
    sync();
    return failed;
}

static void renderUI(Canvas &cv, Font &font, const std::vector<AppEntry> &apps, int sel, const std::string &ver, const std::string &toast, bool toastErr, bool wizard, int remainSec) {
    const uint32_t BG = 0x1E2233, GRID = 0x252A40, CARD = 0x24283B, PANEL = 0x1A1E2E,
                   EDGE = 0x3B4261, BORDER = 0x565F89, GOLD = 0xF5C542, GREEN = 0x73DACA,
                   GREEN2 = 0x9ECE6A, BLUE = 0x7AA2F7, BODY = 0xC0CAF5, GRAY = 0x9AA5CE,
                   DIM = 0x787C99, INK = 0x1A1B26;

    cv.fillRect(0, 0, cv.w, cv.h, BG);
    for (int y = 0; y < cv.h; y += 16) cv.fillRect(0, y, cv.w, 1, GRID);
    for (int x = 0; x < cv.w; x += 16) cv.fillRect(x, 0, 1, cv.h, GRID);

    cv.fillRoundRect(24, 18, 592, 444, 14, CARD, 245);
    cv.strokeRoundRect(24, 18, 592, 444, 14, 2, BORDER);

    cv.fillRoundRect(42, 34, 556, 52, 10, PANEL);
    cv.strokeRoundRect(42, 34, 556, 52, 10, 2, EDGE);
    font.draw(cv, "中国区内置应用管理", 60, 44, 22, GOLD);
    font.draw(cv, "v" + ver + " · 离线秒装 / 兼容商店", 580, 50, 13, GRAY, 2);

    int y = 96;
    for (int i = 0; i < (int)apps.size(); ++i, y += 46) {
        const auto &a = apps[i];
        bool act = (i == sel);
        cv.fillRoundRect(42, y, 556, 40, 8, act ? 0x2F3549 : PANEL);
        cv.strokeRoundRect(42, y, 556, 40, 8, act ? 2 : 1, act ? GOLD : EDGE);

        cv.fillRoundRect(56, y + 9, 22, 22, 5, a.checked ? 0x1F4D3A : 0x161925);
        cv.strokeRoundRect(56, y + 9, 22, 22, 5, 2, a.checked ? GREEN : BORDER);
        if (a.checked) font.draw(cv, "✓", 67, y + 10, 16, GREEN, 1);

        font.draw(cv, a.name, 90, y + 5, 16, act ? GOLD : BODY);
        font.draw(cv, a.desc, 90, y + 23, 12, DIM);

        if (a.installed) {
            cv.fillRoundRect(496, y + 9, 88, 22, 6, 0x1F4D3A);
            cv.strokeRoundRect(496, y + 9, 88, 22, 6, 1, 0x4FD6BE);
            font.draw(cv, "已安装", 540, y + 12, 12, GREEN, 1);
        } else {
            cv.fillRoundRect(496, y + 9, 88, 22, 6, 0x262B3F);
            cv.strokeRoundRect(496, y + 9, 88, 22, 6, 1, EDGE);
            font.draw(cv, a.tag[0] ? a.tag : "未安装", 540, y + 12, 12, DIM, 1);
        }
    }

    if (!toast.empty()) {
        cv.fillRoundRect(42, 374, 556, 26, 7, toastErr ? 0x4D1F28 : 0x1F4D3A);
        cv.strokeRoundRect(42, 374, 556, 26, 7, 1, toastErr ? 0xF7768E : 0x4FD6BE);
        font.draw(cv, toast, 320, 378, 13, toastErr ? 0xFF9EAB : GREEN2, 1);
    } else if (wizard) {
        std::string hint = "首次向导：" + std::to_string(std::max(0, remainSec)) + "s 后自动跳过 · 后续可在「应用 → 中国区应用管理」重新打开";
        font.draw(cv, hint, 320, 378, 12, GOLD, 1);
    } else {
        font.draw(cv, "↑/↓ 选择应用 · 勾选自动清理旧 Ports 重复入口，保留个人存档与配置", 320, 378, 12, DIM, 1);
    }

    cv.fillRoundRect(42, 406, 176, 44, 9, 0x2F3549);
    cv.strokeRoundRect(42, 406, 176, 44, 9, 2, GREEN);
    font.draw(cv, "[A] 勾选 / 取消", 130, 418, 15, GREEN, 1);

    cv.fillRoundRect(232, 406, 176, 44, 9, GOLD);
    font.draw(cv, "[X/START] 应用安装", 320, 418, 15, INK, 1);

    cv.fillRoundRect(422, 406, 176, 44, 9, 0x2F3549);
    cv.strokeRoundRect(422, 406, 176, 44, 9, 2, BLUE);
    font.draw(cv, "[B] 跳过 / 返回", 510, 418, 15, 0xE0E6FF, 1);
}

#ifndef PREVIEW_ONLY
struct Screen {
    drmModeConnector *conn = nullptr;
    uint32_t crtcId = 0;
    drmModeModeInfo mode{};
    drmModeCrtc *saved = nullptr;
    uint32_t fbId = 0;
    drm_mode_create_dumb creq{};
    uint8_t *map = nullptr;
};

static bool screenSetup(int drmFd, Screen &s, drmModeConnector *c, uint32_t crtcId) {
    s.conn = c; s.crtcId = crtcId; s.mode = c->modes[0];
    s.saved = drmModeGetCrtc(drmFd, crtcId);
    s.creq.width = s.mode.hdisplay; s.creq.height = s.mode.vdisplay; s.creq.bpp = 32;
    if (drmIoctl(drmFd, DRM_IOCTL_MODE_CREATE_DUMB, &s.creq) != 0) return false;
    if (drmModeAddFB(drmFd, s.creq.width, s.creq.height, 24, 32, s.creq.pitch, s.creq.handle, &s.fbId) != 0) return false;
    drm_mode_map_dumb mreq{}; mreq.handle = s.creq.handle;
    if (drmIoctl(drmFd, DRM_IOCTL_MODE_MAP_DUMB, &mreq) != 0) return false;
    s.map = (uint8_t *)mmap(nullptr, s.creq.size, PROT_READ | PROT_WRITE, MAP_SHARED, drmFd, mreq.offset);
    if (s.map == MAP_FAILED) { s.map = nullptr; return false; }
    return true;
}

static void screenTeardown(int drmFd, Screen &s) {
    if (s.saved) {
        drmModeSetCrtc(drmFd, s.saved->crtc_id, s.saved->buffer_id, s.saved->x, s.saved->y,
                       &s.conn->connector_id, 1, &s.saved->mode);
        drmModeFreeCrtc(s.saved);
    }
    if (s.map) munmap(s.map, s.creq.size);
    if (s.fbId) drmModeRmFB(drmFd, s.fbId);
    if (s.creq.handle) { drm_mode_destroy_dumb dreq{s.creq.handle}; drmIoctl(drmFd, DRM_IOCTL_MODE_DESTROY_DUMB, &dreq); }
    if (s.conn) drmModeFreeConnector(s.conn);
}
#endif

int main(int argc, char **argv) {
    bool wizard = (argc >= 2 && std::string(argv[1]) == "--wizard");
    std::string ver = readFileTrim("/etc/banana/version");
    if (ver.empty()) ver = "0.8.0";

    if (wizard) {
        std::string sysRev = readFileTrim("/etc/banana/cn-apps-rev");
        if (sysRev.empty()) sysRev = ver;
        std::string curRev = readFileTrim("/data/banana/.cn-apps-rev");
        if (curRev == sysRev) return 0; // Already ran for this revision
    }

    std::string fontPath = "/usr/share/banana/rnds/fonts/fusion-pixel-12px-proportional-zh_hans.ttf";
    Font font;
    if (!font.load(fontPath)) return 1;

    std::string board = readFileTrim("/etc/banana/board");
    bool isPlus = (board.empty() || board == "rgds-plus");

    std::vector<AppEntry> apps = {
        { "netboost",    "NetBoost 网络自检与代理",   "手柄录入局域网代理 IP/端口 + 镜像/GitHub 测速", "NetBoost.sh",          "推荐",     false, false },
        { "filemanager", "BananaFileManager 扫码传文件", "像素卡片界面 + 手机扫码上传 + 防休眠（对齐商店）", "BananaFileManager.sh", "兼容商店", false, false },
        { "syncthing",   "Syncthing 跨设备同步存档",  "原生像素开关，浏览器 IP:8384 同步 /data/saves",   "Syncthing.sh",         "",         false, false },
        { "linksave",    "LinkSave WebDAV 存档同步",  "同步游戏内存档，与家庭服务器自动互斥防冲突",     "LinkSave.sh",          "",         false, false },
    };
    if (isPlus) {
        apps.push_back({ "bezelswitch", "BezelSwitch GBA DS 遮罩", "8 套 1024×768 边框遮罩与实时预览（RG DS Plus）", "BezelSwitch.sh", "Plus专享", false, false });
    }
    apps.push_back({ "onscripter", "ONScripter Yuri 视觉小说", "主界面新增 ONScripter 原生机种栏（放 /roms/ons）", "ONScripter.sh", "", false, false });

    bool anyInstalled = false;
    for (auto &a : apps) {
        a.installed = fileExists(std::string("/data/store/tiles/") + a.tile);
        if (strcmp(a.id, "filemanager") == 0 && fileExists("/data/store/tiles/FileManager.sh")) a.installed = true;
        if (strcmp(a.id, "onscripter") == 0) a.installed = (system("grep -q '^\\[ons\\]' /data/banana/systems.conf 2>/dev/null") == 0);
        a.checked = a.installed;
        if (a.installed) anyInstalled = true;
    }
    // Fresh install default: pre-check NetBoost & BananaFileManager
    if (!anyInstalled) {
        apps[0].checked = true;
        apps[1].checked = true;
    }

#ifndef PREVIEW_ONLY
    int drmFd = -1;
    for (const char *p : { "/dev/dri/card0", "/dev/dri/card1", "/dev/dri/card2" }) {
        drmFd = open(p, O_RDWR | O_CLOEXEC);
        if (drmFd >= 0) break;
    }
    if (drmFd < 0) return 1;

    drmModeRes *res = drmModeGetResources(drmFd);
    std::vector<Screen> screens;
    for (int i = 0; res && i < res->count_connectors; ++i) {
        drmModeConnector *c = drmModeGetConnector(drmFd, res->connectors[i]);
        if (!c) continue;
        if (c->connection != DRM_MODE_CONNECTED || c->count_modes == 0) { drmModeFreeConnector(c); continue; }
        drmModeEncoder *enc = c->encoder_id ? drmModeGetEncoder(drmFd, c->encoder_id) : nullptr;
        uint32_t crtcId = enc ? enc->crtc_id : (res->count_crtcs > 0 ? res->crtcs[0] : 0);
        if (enc) drmModeFreeEncoder(enc);
        Screen s;
        if (screenSetup(drmFd, s, c, crtcId)) screens.push_back(s);
        else drmModeFreeConnector(c);
    }
    if (res) drmModeFreeResources(res);
    if (screens.empty()) { close(drmFd); return 1; }

    auto blit = [&](const Canvas &cv) {
        for (auto &s : screens) {
            int sw = (int)s.creq.width, sh = (int)s.creq.height;
            for (int y = 0; y < sh; ++y) {
                int sy = y * cv.h / sh;
                uint32_t *dst = (uint32_t *)(s.map + y * s.creq.pitch);
                for (int x = 0; x < sw; ++x) dst[x] = 0xFF000000u | cv.px[sy * cv.w + (x * cv.w / sw)];
            }
            drmModeSetCrtc(drmFd, s.crtcId, s.fbId, 0, 0, &s.conn->connector_id, 1, &s.mode);
        }
    };

    std::vector<pollfd> fds;
    if (DIR *d = opendir("/dev/input")) {
        while (auto *e = readdir(d)) {
            if (strncmp(e->d_name, "event", 5) == 0) {
                int fd = open((std::string("/dev/input/") + e->d_name).c_str(), O_RDONLY | O_NONBLOCK);
                if (fd >= 0) fds.push_back({fd, POLLIN, 0});
            }
        }
        closedir(d);
    }

    int sel = 0;
    std::string toast;
    bool toastErr = false;
    bool dirty = true, quit = false;
    time_t lastInput = time(nullptr);
    int lastRemain = 60;
    Canvas cv;

    while (!quit) {
        int remain = wizard ? std::max(0, 60 - (int)(time(nullptr) - lastInput)) : 0;
        if (wizard && remain != lastRemain) { lastRemain = remain; dirty = true; }
        if (dirty) { renderUI(cv, font, apps, sel, ver, toast, toastErr, wizard, remain); blit(cv); dirty = false; }
        // In boot wizard mode, auto-skip after 60s of no input so boot-guard never rolls back
        if (wizard && remain <= 0) { markRevDone(); break; }

        int n = poll(fds.data(), fds.size(), 500);
        if (n <= 0) continue;
        for (auto &pf : fds) {
            if (!(pf.revents & POLLIN)) continue;
            input_event ev;
            while (read(pf.fd, &ev, sizeof(ev)) == sizeof(ev)) {
                if (ev.type != EV_KEY || ev.value != 1) continue;
                lastInput = time(nullptr);
                toast.clear();
                toastErr = false;
                if (ev.code == KEY_UP || ev.code == BTN_DPAD_UP) {
                    sel = (sel + (int)apps.size() - 1) % (int)apps.size();
                    dirty = true;
                } else if (ev.code == KEY_DOWN || ev.code == BTN_DPAD_DOWN) {
                    sel = (sel + 1) % (int)apps.size();
                    dirty = true;
                } else if (ev.code == BTN_EAST || ev.code == KEY_ENTER) {
                    apps[sel].checked = !apps[sel].checked;
                    dirty = true;
                } else if (ev.code == BTN_NORTH || ev.code == BTN_START || ev.code == KEY_X) {
                    toast = "正在应用安装与清理旧入口…";
                    toastErr = false;
                    renderUI(cv, font, apps, sel, ver, toast, toastErr, wizard, remain); blit(cv);
                    int failed = applySelection(apps);
                    if (failed == 0) {
                        toast = "已完成！按 B 返回主菜单";
                        toastErr = false;
                        dirty = true;
                        if (wizard) { usleep(900000); quit = true; }
                    } else {
                        toast = "部分安装失败（" + std::to_string(failed) + " 项），请检查存储卡后按 X 重试";
                        toastErr = true;
                        dirty = true;
                    }
                } else if (ev.code == BTN_SOUTH || ev.code == KEY_ESC || ev.code == KEY_BACKSPACE) {
                    if (wizard) markRevDone();
                    quit = true;
                }
            }
        }
    }

    for (auto &pf : fds) close(pf.fd);
    for (auto &s : screens) screenTeardown(drmFd, s);
    close(drmFd);
#endif
    return 0;
}
