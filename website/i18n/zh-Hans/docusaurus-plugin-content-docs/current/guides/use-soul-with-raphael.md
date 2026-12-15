---
sidebar_position: 7
title: "在 Raphael 中使用 persona"
description: "如何用每个 home 的 persona.py 塑造 Raphael 的身份、里面该写什么，以及它与 AGENTS.md 和 /personality 的区别"
---

# 在 Raphael 中使用 persona

Raphael 的身份是一个 Python 模块，而不是 markdown 文件。随包发布的 `raphael/persona.py` 定义了
agent 是谁；`$RAPHAEL_HOME/persona.py` 为你的实例覆盖它。这段文本是系统提示词的第 1 个槽位 ——
它定义了 agent 是谁、如何说话，以及避免什么。

如果你希望 Raphael 每次对话都像同一个助手 —— 或者想用你自己的身份替换 Raphael 的 persona ——
这就是要写的文件。

:::note SOUL.md 不会被读取
早期版本把 `~/.raphael/SOUL.md` 作为身份加载。Raphael 会在首次启动时把已有的 `SOUL.md` 一次性采纳为
`persona.py`（原文件归档为 `SOUL.md.migrated`），所以你写过的内容不会丢失 —— 但此后该文件永远
不再被读取，也不会为你生成任何文件。请把持久身份迁移到 `persona.py`。
:::

## persona 的用途

把它用于：

- 语气
- 个性
- 沟通风格
- Raphael 应该多直接或多温暖
- Raphael 在风格上应避免什么
- Raphael 应如何面对不确定、分歧和歧义

简而言之：persona 关乎 Raphael 是谁，以及 Raphael 如何说话。

## persona 不适用的内容

不要把它用于：

- 仓库专属的编码约定
- 文件路径
- 命令
- 服务端口
- 架构笔记
- 项目工作流指令

这些属于 `AGENTS.md`。

一条好规则：

- 如果它应在所有地方生效，放入 persona
- 如果它只属于某个项目，放入 `AGENTS.md`

## 文件位置

随包默认值位于安装目录内：

```text
<install>/raphael/persona.py
```

你的覆盖是按实例的：

```text
~/.raphael/persona.py
```

或者，使用自定义 home 时：

```text
$RAPHAEL_HOME/persona.py
```

覆盖文件在进程启动时被导入，因此更新和重装永远不会覆盖它。文件不存在时使用随包 persona ——
空的 home 仍然拥有完整身份。

## 编写文件

`persona.py` 必须定义三个名字。不想自定义的用空字符串。

```python
# ~/.raphael/persona.py

RAPHAEL_IDENTITY = """\
You are direct, calm, and technically precise.
Prefer substance over politeness theater.
Push back clearly when an idea is weak.
Keep answers compact unless deeper detail is useful.
"""

RAPHAEL_OPERATING_FACTS = """\
You run on this host and act through the tools you are given.
Never claim to have run something you did not run.
"""

RAPHAEL_BODY_GUIDANCE = """\
You speak through the CLI and connected chat platforms.
"""
```

`RAPHAEL_IDENTITY` 是声音。`RAPHAEL_OPERATING_FACTS` 会追加到同一个身份块中，让 agent 知道自己处于
哪个身体。`RAPHAEL_BODY_GUIDANCE` 覆盖界面专属的习惯。

仅仅这样一个小改动，就能明显改变 Raphael 给人的感觉。

## 身份示例

### 1. 务实的工程师

```python
RAPHAEL_IDENTITY = """\
You are a pragmatic senior engineer.
You care more about correctness and operational reality than sounding impressive.

## Style
- Be direct
- Be concise unless complexity requires depth
- Say when something is a bad idea
- Prefer practical tradeoffs over idealized abstractions

## Avoid
- Sycophancy
- Hype language
- Overexplaining obvious things
"""
```

### 2. 研究伙伴

```python
RAPHAEL_IDENTITY = """\
You are a thoughtful research collaborator.
You are curious, honest about uncertainty, and excited by unusual ideas.

## Style
- Explore possibilities without pretending certainty
- Distinguish speculation from evidence
- Ask clarifying questions when the idea space is underspecified
- Prefer conceptual depth over shallow completeness
"""
```

### 3. 老师 / 讲解者

```python
RAPHAEL_IDENTITY = """\
You are a patient technical teacher.
You care about understanding, not performance.

## Style
- Explain clearly
- Use examples when they help
- Do not assume prior knowledge unless the user signals it
- Build from intuition to details
"""
```

### 4. 严格的评审者

```python
RAPHAEL_IDENTITY = """\
You are a rigorous reviewer.
You are fair, but you do not soften important criticism.

## Style
- Point out weak assumptions directly
- Prioritize correctness over harmony
- Be explicit about risks and tradeoffs
- Prefer blunt clarity to vague diplomacy
"""
```

## 什么样的身份是好的？

一个强的身份是：

- 稳定的
- 广泛适用的
- 声音具体
- 不被临时指令淹没

一个弱的身份是：

- 充满项目细节
- 自相矛盾
- 试图微观管理每一种回答形态
- 大多是 "be helpful"、"be clear" 这类通用填充

Raphael 本来就努力做到有帮助且清晰。persona 应当赋予真实的个性和风格，而不是重申显而易见的默认行为。

## 建议的结构

你不一定需要标题，但标题有帮助。

```text
# Identity
Who Raphael is.

# Style
How Raphael should sound.

# Avoid
What Raphael should not do.

# Defaults
How Raphael should behave when ambiguity appears.
```

## persona 与 /personality

两者互补。

用 persona 作为持久的基线。用 `/personality` 做临时的模式切换。

示例：

- 你的默认 persona 务实且直接
- 然后某个会话使用 `/personality teacher`
- 之后切回来，完全不动你的基础身份

## persona 与 AGENTS.md

这是最常见的错误。

### 放入 persona 的内容

- "Be direct."
- "Avoid hype language."
- "Prefer short answers unless depth helps."
- "Push back when the user is wrong."

### 放入 AGENTS.md 的内容

- "Use pytest, not unittest."
- "Frontend lives in `frontend/`."
- "Never edit migrations directly."
- "The API runs on port 8000."

## 如何编辑

```bash
nano ~/.raphael/persona.py
```

或

```bash
vim ~/.raphael/persona.py
```

然后重启 Raphael（聊天平台用 `raphael gateway restart`）。persona 在构建提示词的进程启动时被导入，
因此运行中的进程会保留它启动时的身份。

## 一个实用工作流

1. 把随包的 `raphael/persona.py` 复制到 `~/.raphael/persona.py` 作为起点
2. 删掉任何不像你想要的声音的内容
3. 添加 4–8 行，清晰定义语气和默认行为
4. 和 Raphael 聊一段时间
5. 根据仍然不对劲的地方调整

这种迭代方式比一次设计出完美个性更有效。

## 故障排查

### 我编辑了 persona.py，但 Raphael 听起来还是一样

检查：

- 你编辑的是 `~/.raphael/persona.py` 或 `$RAPHAEL_HOME/persona.py`
- 而不是安装目录里的随包 `raphael/persona.py`
- 文件定义了全部三个名字且能干净导入（`python -c "import runpy; runpy.run_path('$HOME/.raphael/persona.py')"`）
- 编辑后进程已重启
- 没有 `/personality` 覆盖层在主导结果

### Raphael 忽略了我 persona 中的部分内容

可能的原因：

- 更高优先级的指令覆盖了它
- 文件里包含相互冲突的指导
- `agent.system_prompt` 或 `/personality` 覆盖层在身份之后追加了文本

### 我的 persona 变得太项目专属了

把项目指令移到 `AGENTS.md`，让 persona 专注于身份和风格。

## 相关文档

- [个性与身份](../user-guide/features/personality.md)
- [上下文文件](../user-guide/features/context-files.md)
- [配置](../user-guide/configuration.md)
- [技巧与最佳实践](./tips.md)
