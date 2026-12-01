# omp-collab

让 Google Antigravity 在同一台电脑上查询 OMP Desktop 的会话、派发任务并收回结果。例如，让 Antigravity 请 OMP 只读检查当前分支，OMP 报告发现，Antigravity 核对证据再回复。连接中断时用同一个任务标记找回会话，避免重复派单。

## 安装

1. [下载 ZIP](https://github.com/Charlie-chulong/omp-collab/archive/refs/heads/main.zip) 并解压。把包含 `SKILL.md` 和 `scripts/` 的那一层目录命名为 `omp-collab`，放到 `~/.gemini/config/skills/`。Windows 可在资源管理器地址栏打开 `%USERPROFILE%\.gemini\config\skills`。若已有同名技能，先保留副本再替换。
2. 启动本机 OMP Desktop。在 Antigravity 输入 `/omp-collab`，可以先说：「只看 OMP Desktop 当前有哪些未归档的会话，不要新开会话。」也可以直接用自然语言描述需要 OMP 帮忙的任务。

安装后应能直接找到 `~/.gemini/config/skills/omp-collab/SKILL.md`；中间不要再嵌套一层解压目录。[Antigravity 官方技能说明](https://antigravity.google/docs/skills)列出了全局路径和加载方式。

## 运行条件与边界

- **在线使用**：需要已安装的 OMP Desktop 及其自带 `omp-desktop` 命令。在线命令以 Windows 上的 OMP Desktop 0.7.5 为基准，不需要独立 OMP CLI、Relay 或新的 MCP 服务。自动向已有会话续接需要不打断当前回合的入口；没有这个入口时在 Desktop 中发送。
- **新建任务**：使用 GPT‑6.2 Sol（`openai-codex/gpt-6.2-sol`）和 `xhigh`。模型目录没有这组配置就报告不可用。工具审批按用户的设置选择，派发任务不授权部署或修改其他会话。
- **离线查询**：需要 Python 3.10+，无第三方依赖。辅助脚本只读取默认本机档案中指定会话的元数据和首尾文本。离线状态可能过时；自定义档案请优先使用 Desktop 的在线入口。

更多用法见 [SKILL.md](SKILL.md)。本仓库只包含技能及辅助脚本，不包含本机配置、会话数据或凭据。代码和文档采用 [MIT 许可证](LICENSE)。
