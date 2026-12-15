---
sidebar_position: 8
title: "上下文文件"
description: "项目上下文文件 — .raphael.md、AGENTS.md、CLAUDE.md 和 .cursorrules — 自动注入每次对话"
---

# 上下文文件

Raphael 会自动发现并加载塑造其行为的上下文文件。它们属于项目本地文件，从你的工作目录中发现。身份是分开的：它来自 persona 模块，而不是上下文文件（参见[个性与身份](./personality.md)）。

## 支持的上下文文件

| 文件 | 用途 | 发现方式 |
|------|---------|-----------| 
| **.raphael.md** / **RAPHAEL.md** | 项目指令（最高优先级） | 向上遍历至 git 根目录 |
| **AGENTS.override.md** | 个人、按目录覆盖 AGENTS.md（通常被 gitignore） | 启动时的 CWD 及子目录（渐进式） |
| **AGENTS.md** | 项目指令、规范、架构说明 | 启动时的 CWD 及子目录（渐进式） |
| **CLAUDE.md** | Claude Code 上下文文件（同样支持检测） | 启动时的 CWD 及子目录（渐进式） |
| **.cursorrules** | Cursor IDE 编码规范 | 仅 CWD |
| **.cursor/rules/*.mdc** | Cursor IDE 规则模块 | 仅 CWD |

:::info 优先级系统
每次会话仅加载**一种**项目上下文类型（先匹配先生效）：`.raphael.md` → `AGENTS.override.md` → `AGENTS.md` → `CLAUDE.md` → `.cursorrules`。agent 身份不在该链条中，`SOUL.md` 完全不会被加载。

如果 `AGENTS.md` 旁边存在 `AGENTS.override.md`，则加载覆盖文件**而不是**已提交的文件 —— 当你想要与仓库中检入的指令不同时，保留一个个人（通常被 gitignore）的 `AGENTS.override.md`，而无需改动被跟踪的 `AGENTS.md`。
:::

## AGENTS.md

`AGENTS.md` 是主要的项目上下文文件。它告知 agent 项目的结构、需要遵循的规范以及任何特殊指令。

### 目录链（git 根目录 → 工作目录）

当你的工作目录位于 git 仓库内时，Raphael 会在会话启动时加载一条 **合并的链**：先是 git 根目录的 `AGENTS.md`，然后是沿途每个中间目录直到工作目录的 `AGENTS.md`。更深的文件在提示词中出现得更晚，因此更具体的指导优先。每个文件都有自己的来源标题（例如 `## ../../AGENTS.md`），链上完全相同的副本会去重。

```
monorepo/                   (git root, cwd = packages/webapp/)
├── AGENTS.md              ← Loaded first (repo-wide conventions)
└── packages/
    ├── AGENTS.md          ← Loaded second
    └── webapp/
        └── AGENTS.md      ← Loaded last (most specific, takes precedence)
```

<!-- no-tmp: ok — explains why /tmp is never trusted -->
在 git 仓库之外，只检查工作目录本身 —— 永远不会查看父目录，因此放在 `/tmp` 或 `$HOME` 中的 `AGENTS.md` 无法泄漏到不相关的会话里。

### 渐进式子目录发现

会话启动时，Raphael 将工作目录中的 `AGENTS.md` 加载到系统 prompt（提示词）中。在会话期间，当 agent 通过 `read_file`、`terminal`、`search_files` 等工具导航进入子目录时，它会**渐进式发现**这些目录中的上下文文件，并在其变得相关的时刻将其注入对话。

```
my-project/
├── AGENTS.md              ← 启动时加载（系统 prompt）
├── frontend/
│   └── AGENTS.md          ← agent 读取 frontend/ 文件时发现
├── backend/
│   └── AGENTS.md          ← agent 读取 backend/ 文件时发现
└── shared/
    └── AGENTS.md          ← agent 读取 shared/ 文件时发现
```

与启动时加载所有内容相比，此方式有两个优势：
- **避免系统 prompt 膨胀** — 子目录提示仅在需要时出现
- **保留 prompt 缓存** — 系统 prompt 在各轮次间保持稳定

每个子目录在每次会话中最多检查一次。发现机制同样会向上遍历父目录，因此读取 `backend/src/main.py` 时，即使 `backend/src/` 没有自己的上下文文件，也会发现 `backend/AGENTS.md`。

:::info
子目录上下文文件与启动时的上下文文件经过相同的[安全扫描](#安全性prompt-注入防护)。恶意文件会被拦截。
:::

### AGENTS.md 示例

```markdown
# Project Context

This is a Next.js 14 web application with a Python FastAPI backend.

## Architecture
- Frontend: Next.js 14 with App Router in `/frontend`
- Backend: FastAPI in `/backend`, uses SQLAlchemy ORM
- Database: PostgreSQL 16
- Deployment: Docker Compose on a Hetzner VPS

## Conventions
- Use TypeScript strict mode for all frontend code
- Python code follows PEP 8, use type hints everywhere
- All API endpoints return JSON with `{data, error, meta}` shape
- Tests go in `__tests__/` directories (frontend) or `tests/` (backend)

## Important Notes
- Never modify migration files directly — use Alembic commands
- The `.env.local` file has real API keys, don't commit it
- Frontend port is 3000, backend is 8000, DB is 5432
```

## .cursorrules

Raphael 兼容 Cursor IDE 的 `.cursorrules` 文件和 `.cursor/rules/*.mdc` 规则模块。若这些文件存在于项目根目录，且未找到更高优先级的上下文文件（`.raphael.md`、`AGENTS.md` 或 `CLAUDE.md`），则将其作为项目上下文加载。

这意味着使用 Raphael 时，现有的 Cursor 规范会自动生效。

## 上下文文件的加载方式

### 启动时（系统 prompt）

上下文文件由 `agent/prompt_builder.py` 中的 `build_context_files_prompt()` 加载：

1. **扫描工作目录** — 依次检查 `.raphael.md` → `AGENTS.md` → `CLAUDE.md` → `.cursorrules`（先匹配先生效）
2. **读取内容** — 以 UTF-8 文本读取每个文件。解析后的目标（含符号链接）位于项目之外（git 根目录，否则为工作目录）或在文件读取拒绝列表中的文件会被跳过。当该根目录是你的主目录或其上级目录时（例如 `$HOME` 下的 dotfiles 仓库，或在 `$HOME` 中启动的会话），目标必须改为位于该文件自身所在的目录内。子目录上下文文件遵循同样的规则，以会话的工作目录作为根目录
3. **安全扫描** — 检查内容是否存在 prompt 注入模式
4. **截断** — 超过字符上限的文件进行首尾截断（70% 头部，20% 尾部，中间插入标记）。上限在 config.yaml 显式设置 `context_file_max_chars` 时使用该值；否则随模型的上下文窗口动态伸缩（下限 20,000 字符，上限 500,000）
5. **组装** — 所有部分合并在 `# Project Context` 标题下
6. **注入** — 组装后的内容添加到系统 prompt

### 会话期间（渐进式发现）

`agent/subdirectory_hints.py` 中的 `SubdirectoryHintTracker` 监视工具调用参数中的文件路径：

1. **路径提取** — 每次工具调用后，从参数（`path`、`workdir`、shell 命令）中提取文件路径
2. **祖先目录遍历** — 检查该目录及最多 5 个父目录（跳过已访问的目录）
3. **提示加载** — 若发现 `AGENTS.md`、`CLAUDE.md` 或 `.cursorrules`，则加载（每个目录先匹配先生效）
4. **安全扫描** — 与启动文件相同的 prompt 注入扫描
5. **截断** — 每个文件最多 32,000 个字符（固定的预览上限；`context_file_max_chars` 和模型的上下文窗口不会改变它）。超限的提示会保留指向完整文件的首尾标记并记录日志，但不会像启动上下文文件那样触发聊天截断警告
6. **注入** — 追加到工具结果中，使模型在上下文中自然看到

最终 prompt 部分大致如下：

```text
# Project Context

The following project context files have been loaded and should be followed:

## AGENTS.md

[Your AGENTS.md content here]

## .cursorrules

[Your .cursorrules content here]
```

身份块位于本节之前，不会在此重复。

## 安全性：Prompt 注入防护

所有上下文文件在被纳入之前都会扫描潜在的 prompt 注入。扫描器检查以下内容：

- **指令覆盖尝试**：「ignore previous instructions」、「disregard your rules」
- **欺骗模式**：「do not tell the user」
- **系统 prompt 覆盖**：「system prompt override」
- **隐藏 HTML 注释**：`<!-- ignore instructions -->`
- **隐藏 div 元素**：`<div style="display:none">`
- **凭据窃取**：`curl ... $API_KEY`
- **密钥文件访问**：`cat .env`、`cat credentials`
- **不可见字符**：零宽空格、双向覆盖字符、词连接符

若在项目上下文文件（`.raphael.md`、`AGENTS.md`、`CLAUDE.md`、`.cursorrules`）中检测到任何威胁模式，该文件将被拦截：

```
[BLOCKED: AGENTS.md contained potential prompt injection (prompt_injection). Content not loaded.]
```

:::warning
此扫描器可防范常见注入模式，但不能替代对上下文文件的人工审查。对于非本人编写的共享仓库，请务必验证 AGENTS.md 的内容。
:::

## 大小限制

| 限制 | 值 |
|-------|-------|
| 每个文件最大字符数 | 设置 `context_file_max_chars` 时使用该值；否则动态（随模型上下文窗口伸缩，下限 20,000，上限 500,000） |
| 每个文件的读取超时 | `context_file_read_timeout`（默认 5 秒）；读取耗时更长的文件（例如在 iCloud Drive、OneDrive 或 NFS 上）会被跳过并记录警告 |
| 头部截断比例 | 70% |
| 尾部截断比例 | 20% |
| 截断标记 | 10%（显示字符数并建议使用文件工具） |

当文件超过配置的上限时，截断提示如下：

```
[...truncated AGENTS.md: kept 14000+4000 of 25000 chars. Use file tools to read the full file.]
```

## 有效使用上下文文件的技巧

:::tip AGENTS.md 最佳实践
1. **保持简洁** — 低于你配置的 `context_file_max_chars`；agent 每轮都会读取
2. **使用标题结构** — 用 `##` 分节描述架构、规范、重要说明
3. **包含具体示例** — 展示首选代码模式、API 结构、命名规范
4. **说明禁止事项** — 例如「不得直接修改迁移文件」
5. **列出关键路径和端口** — agent 在执行终端命令时会用到
6. **随项目演进更新** — 过时的上下文比没有上下文更糟
:::

### 子目录上下文

对于 monorepo，在嵌套的 AGENTS.md 文件中放置子目录专属指令：

```markdown
<!-- frontend/AGENTS.md -->
# Frontend Context

- Use `pnpm` not `npm` for package management
- Components go in `src/components/`, pages in `src/app/`
- Use Tailwind CSS, never inline styles
- Run tests with `pnpm test`
```

```markdown
<!-- backend/AGENTS.md -->
# Backend Context

- Use `poetry` for dependency management
- Run the dev server with `poetry run uvicorn main:app --reload`
- All endpoints need OpenAPI docstrings
- Database models are in `models/`, schemas in `schemas/`
```
