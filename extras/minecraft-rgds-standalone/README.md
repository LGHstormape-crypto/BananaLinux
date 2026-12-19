# Minecraft RG DS Plus 独立启动（不装 PortMaster）

适用：BananaOS，Anbernic RG DS Plus。

这组脚本让 [minecraft-rg-ds-plus](https://github.com/nettoiwa/minecraft-rg-ds-plus) 在 BananaOS 上直接启动。Ports 列表里的 `.sh` 由系统 `run-port` 执行，不必先打开 PortMaster。

本目录只放启动脚本和两份配置。**不包含 Minecraft 游戏本体**（`1.7.10.jar`、assets、libraries），也不包含 Java / Weston 运行库和 gptokeyb2。

已在 RG DS Plus、BananaOS 0.8.1 上按这套方案实机跑通。

## 卡上需要已有的内容

把原移植包里的游戏目录放到：

```text
roms/ports/minecraftjava/
```

运行库放到这个移植自己的目录，不要再放到 `PortMaster/libs`：

```text
roms/ports/minecraftjava/runtime/weston_pkg_0.2.squashfs
roms/ports/minecraftjava/runtime/zulu8.86.0.25-ca-jdk8.0.452-linux.squashfs
roms/ports/minecraftjava/runtime/gptokeyb2
roms/ports/minecraftjava/runtime/libinterpose.aarch64.so
```

运行库文件名不要带 `.aarch64`。校验值：

| 文件 | 字节 | SHA256 |
| --- | ---: | --- |
| `weston_pkg_0.2.squashfs` | 55398400 | `0bccaeebc11296bb1fe4278c9677cb82965c5a04bcd63745fa09d78228bc1a93` |
| `zulu8.86.0.25-ca-jdk8.0.452-linux.squashfs` | 55029760 | `eed3079f525775aa568ad1646cac8fe7e5131a852ce791fb9a1982a82c065d07` |

`gptokeyb2` 和 `libinterpose.aarch64.so` 来自 PortMaster 发行包，只作为按键映射程序使用。

## 覆盖启动文件

把本目录里的这些文件拷到卡上：

| 本目录 | 卡上位置 |
| --- | --- |
| `Minecraft RG DS Plus Edition.sh` | `roms/ports/Minecraft RG DS Plus Edition.sh` |
| `minecraftjava/1.7.10.start` | `roms/ports/minecraftjava/1.7.10.start` |
| `minecraftjava/standalone-env.sh` | `roms/ports/minecraftjava/standalone-env.sh` |
| `minecraftjava/conf/rgds-touch.conf` | `roms/ports/minecraftjava/conf/rgds-touch.conf` |
| `minecraftjava/config/splash.properties` | `roms/ports/minecraftjava/.minecraft/rgds-forge/config/splash.properties` |

`rgds-touch.conf` 写成 `panel=on`，下屏才会开。`splash.properties` 写成 `enabled=false`，避开 Forge 加载画面的 GL 崩溃。

回到 BananaOS，刷新游戏列表，打开 **Minecraft RG DS Plus Edition**。

## 启动时做了什么

- 自己识别 BananaOS、RG DS Plus、aarch64 和内存。
- 从 `minecraftjava/runtime/` 挂载 Weston 和 Java 8。
- 直接启动 `gptokeyb2`。
- 把屏幕尺寸固定为 1024×768。Westonpack 的 `westonwrap.sh` 仍会读取 PortMaster 的 `control.txt`；机器上没有 PortMaster 时，脚本会临时写一份，退出后删掉。
- 退出时卸载运行库，并把 BananaOS 的性能档恢复回去。

启动失败时，查看卡上的：

```text
roms/ports/minecraftjava/log.txt
```
