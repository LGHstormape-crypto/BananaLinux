<p align="center">
  <img src="docs/img/readme/banner.png" width="100%" alt="BananaOS on an RG DS Plus, showing play statistics above the system library">
</p>

# BananaOS（国内中文维护分支）

> **语言切换**：**简体中文** | [繁體中文](README.zh-hant.md) | [English](README.en.md)

本仓库 Fork 自 [Bananalinux/BananaLinux](https://github.com/Bananalinux/BananaLinux)，面向中文玩家持续维护 **BananaOS**（适用于 Anbernic RG DS / RG DS Plus 的轻量级双屏 Linux 系统）的 **简体中文（`zh-cn`）** 与 **繁體中文（`zh-hant`）** 界面翻译，并提供 **中国区特供版** 与 **可选增强外挂包**。

## 快速下载导航

| 分类 | 适用人群 | 包含内容 | 下载入口 |
| :--- | :--- | :--- | :--- |
| **【中国区特供】** | **推荐大多数国内玩家** | 基于 **v0.7.0**，内置上万条中文 ROM 封面自动刮削、拼音输入法、商店与 PortMaster 国内加速、国内 OTA、Syncthing / LinkSave 存档同步、NDS 暖色着色器 | [v0.7.0-bananaosCN（Latest）](https://github.com/zjz1012/BananaLinux/releases/tag/v0.7.0-bananaosCN)（`.img.gz` 与 `.update.tar`） |
| **【纯净汉化】** | 仅需官方原版 + 完整中文 | 同步官方 **v0.7.0** 原版功能，仅合入完整简/繁双中文翻译 | [v0.7.0-zh.1](https://github.com/zjz1012/BananaLinux/releases/tag/v0.7.0-zh.1)（`.img.gz` 完整镜像与 `.update.tar` 升级包） |
| **【增强外挂】** | 使用官方系统、按需加装功能 | 零系统分区改动，解压到 TF 卡即用（PortMaster 加速 / 32 位兼容 / Syncthing / 拼音输入法 / LinkSave / NDS 暖色与原色着色器 / PC 管理器） | [extras-v1](https://github.com/zjz1012/BananaLinux/releases/tag/extras-v1) |

> [!TIP]
> 新刷机请下载对应机型的完整镜像（`.img.gz`）；已有旧版 BananaOS 可直接下载增量升级包（`.update.tar`）离线升级。如遇开机或系统异常，请参考 [docs/FIRST-BOOT.md](docs/FIRST-BOOT.md) 收集日志。
> 原版英文说明请查看 [README.en.md](README.en.md)。

---

## 汉化维护信息

- **汉化、补充与维护**：Majirefy、Zhimiao
- **语言文件位置**：
  - 简体中文：[`ui/assets/lang/zh-cn.tsv`](ui/assets/lang/zh-cn.tsv)（已同步至 `0.7.0` 全量词条）
  - 繁體中文：[`ui/assets/lang/zh-hant.tsv`](ui/assets/lang/zh-hant.tsv)（已同步至 `0.7.0` 全量词条）

## 当前更新内容（v0.7.0）

- **中国区特供版 [`v0.7.0-bananaosCN`](https://github.com/zjz1012/BananaLinux/releases/tag/v0.7.0-bananaosCN) 发布**：基于上游 `0.7.0` 完整整合中文 ROM 封面自动刮削、内置拼音输入法、商店与 PortMaster 国内镜像加速、国内区 OTA、Syncthing 与 LinkSave 双存档同步（均收入「应用」栏）以及 NDS 暖色 4 倍子像素着色器；
- **纯净汉化版 [`v0.7.0-zh.1`](https://github.com/zjz1012/BananaLinux/releases/tag/v0.7.0-zh.1) 同步发布**：与官方原版功能完全一致，单系统内置 **简体中文（3,291 条）** 与 **繁體中文（3,256 条）**，零缺字校验；
- **10 项可选 `/data` 增强外挂与社区补丁**：官方系统用户可按需单独加装，零系统分区改动，详见下方「可选增强外挂」。

## 官方 v0.7.0 主要功能更新

- **新增模拟器与商店应用**：内置 **PPSSPP 1.20.4** 独立版（PSP）与 **FinalBurn Neo**（街机 / Neo Geo / CPS-1/2/3）；商店上架 B 站客户端 **Bilinana**、**PokeDaisy 1.7.0**，RG DS 同步支持 **EasyPSP**；mGBA / BananaGBA 统一 128 KB 存档防丢档；
- **按机种 / 单游戏独立配置与设置重构**：可针对每个机种或单个游戏分别设定模拟器、双屏布局、着色器、边框、画面大小（默认 / 适应 / 像素完美 / 全屏）、色彩校正与按键；设置菜单常用项前置；
- **家长控制与全新主题**：新增 PIN 码展台模式与每日游玩时长限制；新增 **Glass（浅色/深色）**、**Plaza（浅色/深色）** 主题；首页新增「随机游戏」；商店支持 3DS / DSi 风格与深色模式；列表支持触控拖拽；
- **网络、文件共享与系统稳定性**：家庭服务器新增 **RomM** 支持；新增沙盒隔离的 **SFTP** 文件共享；新增更新后 120 秒启动试运行自动回滚机制；合盖休眠彻底暂停 PortMaster 游戏；支持非 UTF-8 编码的 NDS 压缩包。

## 可选增强外挂（中国区社区适配）

本仓库 [`extras/`](extras/README.md) 目录、[extras-v1 发布页](https://github.com/zjz1012/BananaLinux/releases/tag/extras-v1) 及社区仓库收录了十项可选 `/data` 外挂与补丁（**零内核/系统分区改动，按需安装即可使用**）：

- **国内网络检测与代理接入（外挂）**（作者：**Zhimiao**，推荐国内玩家）：[zjz1012/bananaos-net-boost](https://github.com/zjz1012/bananaos-net-boost) · [直接下载 net-boost-full.zip](https://github.com/zjz1012/bananaos-net-boost/releases/latest/download/net-boost-full.zip)（解决商店加载慢/下载失败、PortMaster 闪退与超时、在线更新拉不动三类问题；支持接入局域网 Clash/软路由并在断开时自动回退 GitHub 镜像/直连，自带像素风连通性检测界面，可一键还原）；

- **PortMaster 国内防闪退与加速**（作者：**LQ**，推荐所有玩家）：[`extras/portmaster-optimize/`](extras/portmaster-optimize/README.md)（解决国内网络打开 PortMaster 闪退及下载超时）；
- **armhf（32 位）游戏兼容环境**（作者：**LQ**，进阶折腾向）：[`extras/armhf-compat/`](extras/armhf-compat/README.md)（已打包完整 Ubuntu 24.04 armhf 32 位运行库，支持运行 32 位 ARM 移植游戏）；
- **Syncthing 跨设备同步存档**（制作人：**Zhimiao**，纯 `/data` 外挂版，带像素风图形开关）：[`extras/syncthing/`](extras/syncthing/README.md)（内置官方 ARM64 版 Syncthing，浏览器打开 `掌机IP:8384` 即可多设备同步游戏存档）；
- **完整拼音输入法热加载外挂**（核心作者：**LQ**，图形开关与版本安全锁：**Zhimiao**，适用 0.6.0 / 0.6.0.1）：[`extras/pinyin-loader/`](extras/pinyin-loader/README.md)（免刷机、免 SSH，Ports 内打开像素风开关一键启用/恢复原版，内置版本校验防升级黑屏）；
- **LinkSave 游戏内存档同步**（上游：[luguiyi/LinkSave](https://github.com/luguiyi/LinkSave)，BananaOS 外挂与像素界面：**Zhimiao**）：[`extras/linksave/`](extras/linksave/README.md)（基于 WebDAV 跨设备同步游戏内存档，按 ROM 哈希区分，支持冲突选择覆盖方向）；
- **NDS 暖色 4 倍子像素着色器**（原着色器：GammaOS `4xLCD Subpixel Warm`，移植：**Zhimiao**，适用 0.6.0 及以上含 0.7.0 / 0.8.0）：[4xlcd-subpixel-warm.zip](https://github.com/zjz1012/BananaLinux/releases/download/extras-v1/4xlcd-subpixel-warm.zip)（解压至 `/data/banana/shaders/`，SuperDrastic 与 BananaDS 均支持）；
- **NDS 原色 4 倍子像素着色器**（作者：**LQ**，中性色温原色版，适用 0.6.0 及以上含 0.7.0 / 0.8.0，已内置于中国区特供版）：[4xlcd-subpixel-original.zip](https://github.com/zjz1012/BananaLinux/releases/download/extras-v1/4xlcd-subpixel-original.zip)（解压至 `/data/banana/shaders/`，SuperDrastic 与 BananaDS 均支持）；
- **BananaOS 管理器（Windows PC 端工具）**（作者：**香香猛男**）：[BananaOS-Manager-win64.zip](https://github.com/zjz1012/BananaLinux/releases/download/extras-v1/BananaOS-Manager-win64.zip)（Windows 64 位电脑端图形管理工具，解压后直接运行 `BananaOS管理器.exe`）；
- **GBAds 遮罩切换器（轻量化优化版）**（原开发者：**香香猛男**，实现与优化：**Zhimiao**，适用 RG DS Plus，已内置于中国区特供版）：[bezelswitch-addon.zip](https://github.com/zjz1012/BananaLinux/releases/download/extras-v1/bezelswitch-addon.zip)（内置 8 套 1024×768 GBA DS 边框遮罩与实时预览界面，瘦身至 4.1 MB，解压至 TF 卡根目录后在「应用」栏打开）；
- **DraStic / SuperDrastic 中文补丁包**（作者：**xboo1985**，适用 BananaOS 0.7.0）：[xboo1985/DraStic_CN_BananaOS](https://github.com/xboo1985/DraStic_CN_BananaOS)（菜单、选项、按键页与金手指名称全中文，带六档倍速，支持一键安装与一键还原）；
- **Banana Player 简体中文汉化补丁**（作者：**xboo1985**）：[xboo1985/banana-player-zh](https://github.com/xboo1985/banana-player-zh)（双屏媒体播放器 Banana Player 的简体中文汉化，含 576 条词条表与预编译 aarch64 二进制）；
- **BananaFileManager 浏览器文件服务器**（作者：**LQ / acggxx**）：[acggxx/BananaFileManager](https://github.com/acggxx/BananaFileManager)（纯 Python 3 零依赖单文件，同 Wi-Fi 下通过浏览器 `http://IP:8080/` 无线传文件，支持双卡目录、断点续传与打包下载）。

## 问题反馈与协作

如果你在使用过程中发现**漏翻、误译、排版过长或术语不统一**，欢迎直接在 [Issues](https://github.com/zjz1012/BananaLinux/issues) 中提交反馈（附带截图或英文原文更佳），也可以直接发起 Pull Request 共同完善。

## 社区贡献者与致谢

感谢 [JorreFog](https://github.com/JorreFog) 及所有 BananaLinux 贡献者打造了优秀的双屏掌机系统，也感谢以下中文社区开发者共同完善汉化、外挂与生态：

<table>
  <tr>
    <td align="center"><a href="https://github.com/zjz1012"><img src=".github/contributors/zjz1012.svg" width="56" height="56" alt="Zhimiao" /><br /><sub><b>Zhimiao</b></sub></a><br /><sub>汉化 / 特供版 / 外挂</sub></td>
    <td align="center"><a href="https://github.com/Majirefy"><img src=".github/contributors/Majirefy.svg" width="56" height="56" alt="Majirefy" /><br /><sub><b>Majirefy</b></sub></a><br /><sub>汉化维护 / 原生应用</sub></td>
    <td align="center"><a href="https://github.com/acggxx"><img src=".github/contributors/acggxx.svg" width="56" height="56" alt="LQ (acggxx)" /><br /><sub><b>LQ (acggxx)</b></sub></a><br /><sub>PortMaster / 拼音 / 文件服务</sub></td>
    <td align="center"><a href="https://github.com/xboo1985"><img src=".github/contributors/xboo1985.svg" width="56" height="56" alt="xboo1985" /><br /><sub><b>xboo1985</b></sub></a><br /><sub>DraStic / 播放器汉化</sub></td>
    <td align="center"><a href="https://github.com/luguiyi"><img src=".github/contributors/luguiyi.svg" width="56" height="56" alt="luguiyi" /><br /><sub><b>luguiyi</b></sub></a><br /><sub>LinkSave 上游</sub></td>
  </tr>
</table>

本仓库遵循原项目的开源协议。
