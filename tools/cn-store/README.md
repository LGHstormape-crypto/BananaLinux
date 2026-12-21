# 国区商店同步

在默认分支 main 的 Actions → China Edition store sync 中手动运行，默认只预览。每天北京时间 04:17 定时检查，GitHub 可能延迟调度。仅在出现变化时向 china-edition 提交审核，不合并、不发布固件。已有待审同步 PR 时暂停提交新 PR。

本地可在 main 下执行 `python3 tools/cn-store/sync.py /path/to/china-edition`。目标目录需为单独的国区检出，追加 `--apply` 才写入文件。运行 `python3 tools/cn-store/test_sync.py` 可执行模拟测试。

首次以脚本的 INITIAL 上游快照为基线，保留当时的国区差异。以后使用随 PR 合并的 store/.cn-upstream。按应用 ID 和字段合并，列表视为整体。同一字段有冲突、上游下架时保留国区值并报告。CFM 由国区独立维护，BFM 排除。仅同步目录及条目引用的 PNG，不删除旧图。合并前请核对下载来源、安装路径、启动命令、冲突报告和设备兼容性。仅报告冲突的 PR 也会更新基线，合并表示接受此次保留决定。

仓库需允许 Actions 创建 PR。如果此项受限，运行摘要中会提供已推送分支的比较链接。可在 Settings → Actions → General → Workflow permissions 检查 Allow GitHub Actions to create and approve pull requests。脚本不执行批准操作。
