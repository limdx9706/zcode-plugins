# ninegrid-pipeline

从剧本到成片的四步短视频流水线：**九宫格分镜 → 本地 H3 快速出样片 → Seedance 2.5（LibTV）480P + 本地超分 → FableCut 剪辑**。

每一步的产物是下一步的输入，每一步都有"用户看过才继续"的闸门——这个项目里所有返工都来自同一件事：前置产物没确认就往后赶。

## 它做什么

| 步 | 做什么 | 产物 |
|---|---|---|
| ① | 剧本 → 白底角色 Sheet → 九宫格分镜板 → 裁成单格 | `images/`、`prompts_h3/` |
| ② | 写 H3 官方提示词 → 本地快速管道出样片（零成本，验证分镜/台词/节拍） | `h3/pass1/...` |
| ③ | 提示词改写成 SD 标准 → LibTV Seedance 2.5 Flash 480P → 本地超分 720 | `sd/`、`sd/sr720/` |
| ④ | 逆参考片风格 → FableCut 工程剪成片（字幕/音效/贴纸/配乐/结尾卡全图层） | 成片 + QC 报告 |

自带：防静态画面配方、读音锁、关键帧锁定、逐帧接缝体检（`seam_check.py`）、台词回验（`check_dialogue.py`）、成片体检（`qc_export.py`），以及一份 `pipeline.json` 驱动的脚本套件。

## 安装

把它作为插件市场添加一次，然后安装本插件：

```
limdx9706/zcode-plugins
```

## 依赖

- **本机 H3**：ComfyUI（必须用 venv 启动）+ H3 工作流
- **LibTV CLI**：`libtv` 已登录（`libtv status`），用于 Seedance 2.5 Flash 480P
- **ffmpeg / ffprobe**：在 PATH
- **FableCut**：本机编辑器服务（默认 `http://localhost:7777`）
- **Python**：带 torch 的环境跑本地超分（RealESRGAN）

## 说明

- 脚本里的 `D:/AI/...` 路径是作者机器上的示例，按自己的目录改 `pipeline.json` 的 `project.root` 即可。
- 花积分的只有第③步（Seedance 480P）。跑之前先 `--dry-run` 看条数与预算。
- 本插件不含任何凭证；`libtv` / FableCut 的登录态都在本机各自的配置目录里。

## License

MIT