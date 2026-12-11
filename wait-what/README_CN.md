# wait-what（说人话）

上一条回复没讲明白时，把话重讲一遍：先补上缺的背景，再按随附 `GLOSSARY.md`（说人话词表）里的
统一叫法，用当前会话的语言重新表述。触发方式：用户说「说人话」，或表示没听懂、没看懂。

改自 [mattpocock/skills](https://github.com/mattpocock/skills) 的
`skills/productivity/wait-what`。本版按当前会话的语言重讲（原版用 ASD-STE100 简化技术英语），
自带中文词表作为工作仓库没有 `GLOSSARY.md` 时的缺省来源，允许模型自主调用，并附带
`agents/openai.yaml` 接口元数据。

## 文件清单

| 文件 | 作用 |
| --- | --- |
| `skills/wait-what/SKILL.md` | 技能本体：重讲指令与触发条件 |
| `skills/wait-what/GLOSSARY.md` | 说人话词表：一个概念一个叫法，含术语、关系、澄清过的歧义 |
| `skills/wait-what/agents/openai.yaml` | OpenAI 兼容客户端的接口元数据 |

## 安装

从 `limdx-plugins` 市场（本仓库）安装 `wait-what`，或把 `skills/wait-what/` 拷进技能目录
（`~/.zcode/skills/` 或 `~/.agents/skills/`）。

## 用法

输入 `/wait-what`，或直接对智能体说：说人话 / 没听懂，重讲一遍。
