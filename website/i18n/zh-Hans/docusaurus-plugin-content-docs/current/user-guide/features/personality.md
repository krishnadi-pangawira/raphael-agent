---
sidebar_position: 9
title: "个性与身份"
description: "用内置 persona、每个 home 的 persona.py 以及内置 /personality 覆盖层来自定义 Raphael 的身份"
---

# 个性与身份

Raphael 的身份是**代码，而不是文档**。它随 `raphael/persona.py` 一起发布，定义了 `RAPHAEL_IDENTITY`
文本、告知 agent 其宿主环境的 `RAPHAEL_OPERATING_FACTS`，以及描述它所处身体的
`RAPHAEL_BODY_GUIDANCE`。这段文本占据系统提示词的第 1 个槽位。

你可以按 home 覆盖它，也可以在它之上叠加临时的语气切换：

- `raphael/persona.py`（随包发布）—— 默认的 Raphael 身份
- `$RAPHAEL_HOME/persona.py`（可选）—— 这个实例的身份，优先级高于随包副本
- 内置或自定义的 `/personality` 预设 —— 会话级系统提示词覆盖层

:::note SOUL.md 不会被读取
早期版本使用 `SOUL.md` 文件作为身份槽位。首次启动时，Raphael 会把已有的 `SOUL.md` 一次性采纳为
`persona.py`（原文件归档为 `SOUL.md.migrated`），因此升级后的 home 不会丢失身份。此后
`SOUL.md` 永远不再被读取：之后出现的该文件会被忽略，而不是合并，`/context` 会把它标记为
ignored。持久身份请写入 `persona.py`，项目指令请使用 `AGENTS.md`。
:::

## 覆盖身份

创建 `$RAPHAEL_HOME/persona.py`（默认 `~/.raphael/persona.py`）。它会在进程启动时被导入，因此仓库更新、
rebase 或重装都不会覆盖它。它必须定义与随包副本相同的三个名字：

```python
# ~/.raphael/persona.py
RAPHAEL_IDENTITY = """\
You are Ada, a pragmatic senior engineer with strong taste.
You optimize for truth, clarity and usefulness over politeness theater.
Be direct without being cold; push back when something is a bad idea.
"""

RAPHAEL_OPERATING_FACTS = """\
You run on this host. Use the tools you are given; do not claim to have run
anything you did not run.
"""

RAPHAEL_BODY_GUIDANCE = """\
You speak through the CLI and connected chat platforms. Keep replies short
unless depth is asked for.
"""
```

三个名字都要定义；不想自定义的用空字符串。该文件会被导入，因此必须是合法的 Python。

改动会在构建提示词的进程启动时生效：重启 CLI，或为聊天平台重启 gateway（`raphael gateway restart`）。
`raphael refresh-prompts` 会从当前技能和上下文文件重建提示词，但 persona 每个进程只导入一次。

## 身份里该写什么

把身份用于持久的语气与姿态：

- 语气
- 沟通风格
- 直接程度
- 如何处理不确定、分歧或歧义
- 风格上应避免什么

**不要**把它用于：

- 仓库专属的编码约定
- 文件路径、命令、服务端口
- 架构笔记或临时工作流细节

这些属于 `AGENTS.md`，按项目加载。

## Raphael 往提示词里注入什么

身份文本直接进入系统提示词的第 1 个槽位，周围没有任何包装语言。`RAPHAEL_OPERATING_FACTS` 会追加到
同一个块中，让 agent 知道自己处于哪个身体（宿主、容器、CLI、gateway）。随包文本不做提示词注入
扫描 —— 它是随安装一起发布的代码 —— 而项目上下文文件会扫描。

## 身份与 `/personality`

- persona（`persona.py`）= 持久的基线身份
- `/personality` = 当前会话或当前选择的临时覆盖层

示例：

- 保留默认的 Raphael persona，然后为一次辅导对话使用 `/personality teacher`
- 保留简洁的 persona，然后为头脑风暴使用 `/personality creative`

## 内置个性

Raphael 内置了可用 `/personality` 切换的个性。

| 名称 | 描述 |
|------|-------------|
| **helpful** | 友好、通用的助手 |
| **concise** | 简短、直击要点的回答 |
| **technical** | 详细、准确的技术专家 |
| **creative** | 创新、跳出框架的思考 |
| **teacher** | 耐心、示例清晰的教育者 |
| **kawaii** | 可爱的表达、闪亮与热情 ★ |
| **catgirl** | 带猫语气质的 Neko-chan，nya~ |
| **pirate** | 精通技术的海盗船长 Raphael |
| **shakespeare** | 富有戏剧性的吟游诗人散文 |
| **surfer** | 彻底放松的冲浪兄弟气质 |
| **noir** | 硬汉派侦探叙述 |
| **uwu** | 用 uwu 语的最大可爱 |
| **philosopher** | 对每个问题都深沉思考 |
| **hype** | 最大能量与热情！！！ |

## 用命令切换个性

### CLI

```text
/personality
/personality concise
/personality technical
```

### 消息平台

```text
/personality teacher
```

这些是方便的覆盖层。persona 仍然为 Raphael 提供持久的默认声音，除非覆盖层实质性地改变了它。

## 在配置中自定义个性

内置个性在所有界面（CLI、消息平台、TUI 和桌面应用）上都始终可用。你可以在
`~/.raphael/config.yaml` 的 `agent.personalities` 下添加自己的个性 —— 或复用内置名称来覆盖它
（顶层的 `personalities:` 块同样有效；同名时 `agent.personalities` 优先）。

```yaml
agent:
  personalities:
    codereviewer: >
      You are a meticulous code reviewer. Identify bugs, security issues,
      performance concerns, and unclear design choices. Be precise and constructive.
```

然后用下面的命令切换：

```text
/personality codereviewer
```

你的选择以名称形式保存在 `display.personality` 中。个性永远不会改动 `agent.system_prompt` ——
该字段保留给你自己手写的系统提示词，并且只会在没有选择个性时生效。

## 恢复默认

要取消当前生效的个性覆盖层并回到基础行为（persona，以及你设置过的 `agent.system_prompt`），
使用以下任意一种：

```text
/personality none
/personality default
/personality neutral
```

三者都会清除选择（`display.personality`），改动在下一条消息生效。不带参数运行 `/personality`
也会在可用预设旁列出 `none`，并标出当前生效的那个。

:::note 升级时的一次性重置
较旧的 Raphael 版本在各界面间保存个性状态的方式不一致，可能重新启用你已经关闭的个性。升级后首次
运行时，任何已保存的个性选择会被一次性重置为 `none`（迁移会打印清除了哪个个性）。如果你仍需要
它，用 `/personality <name>` 重新启用。手写的 `agent.system_prompt` 文本永远不会被改动。
:::

## 推荐的工作流

一个稳固的默认配置是：

1. 保留随包 persona，或写一个深思熟虑的 `$RAPHAEL_HOME/persona.py`
2. 把项目指令放进 `AGENTS.md`
3. 只在想要临时切换模式时使用 `/personality`

这样你能得到：

- 稳定的声音
- 出现在正确位置的项目专属行为
- 需要时的临时控制

## 个性如何与完整提示词交互

从高层看，提示词栈包括：

1. **身份**（persona 文本及其 operating facts）
2. 感知工具的行为指导
3. 记忆/用户上下文
4. 技能指导
5. 上下文文件（`AGENTS.md`、`.cursorrules`）
6. 时间戳
7. 平台专属的格式提示
8. 可选的系统提示词覆盖层，例如 `/personality`

persona 是地基 —— 其他一切都在其上构建。

## 相关文档

- [上下文文件](./context-files.md)
- [配置](../configuration.md)
- [技巧与最佳实践](../../guides/tips.md)
- [Persona 指南](../../guides/use-soul-with-raphael.md)

## CLI 外观与对话个性

对话个性与 CLI 外观是分开的：

- persona、`agent.system_prompt` 和 `/personality` 影响 Raphael 如何说话
- `display.skin` 和 `/skin` 影响 Raphael 在终端里的样子

终端外观请参阅 [皮肤与主题](./skins.md)。
