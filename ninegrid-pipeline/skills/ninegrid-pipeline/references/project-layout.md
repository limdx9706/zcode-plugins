# 目录布局:参考共享、产出隔离

多 task 并行时的唯一目录约定。核心一句话:**人给的和一次性做好的锚放 `refs/` 共享;每个 task 的分镜、
提示词、渲染、成片放自己的目录**。这样新 task 不必重做 Sheet/音色/对标片,也不会把两套中间产物搅在一起。

## 结构

```
D:\AI\
├─ task\
│  ├─ refs\                           跨 task 共享参考库(只读,只有三样)
│  │  ├─ README.md                    路径索引 + 来源
│  │  ├─ characters\<角色>\
│  │  │  ├─ 角色卡.json               自描述:标签、sheet/voice、H3/SD 外观描述、音色描述
│  │  │  ├─ Sheet_官方设计.png        白底三视图(H3 参考图 / SD @图片N)
│  │  │  └─ 音色_去背景.wav           demucs 去背景后的音色锚
│  │  └─ videos\<系列>\               对标片(如 oralcare 四条)
│  │
│  ├─ task1 科普解说\                 历史任务:Sheet/音色/对标片已删副本,脚本直接引用 refs
│  └─ task2 …\                        ← 新任务,用 new_task.py 生成
│     ├─ pipeline.json                 project.root = 本目录,work_dir = work
│     ├─ 剧本.docx                      字幕唯一原文
│     ├─ work\                         中间产物(可全部再生)
│     │  ├─ boards\                   九宫格分镜板原图(自出 或 ingest_cells 收进来)
│     │  ├─ cells\                    单格 A01…(split_grid 裁 或 ingest_cells 收进来,含 cells_manifest.json)
│     │  ├─ prompts_h3\  prompts_sd\  生成的提示词 + asset_map.json
│     │  ├─ h3\pass1\ pass2\          本地 H3 渲染
│     │  ├─ sd\  sd\sr720\            LibTV 480P 原片 / 超分 720 交付件
│     │  ├─ asr\                      每条片 ASR json
│     │  └─ qc\                       对照图、静态体检报告
│     └─ out\                          交付件(成片、终检清单、导出)
│
└─ (原位不动)MiniMax-H3-分镜导演-9宫格-可复用工作流模板.md 等规范与金标准
```

## 一条命令建 task

```bash
S=D:/AI/.zcode/skills/ninegrid-pipeline/scripts
python -I $S/new_task.py --name "task2 口腔护理进阶" --chars K=kunkun X=xiaoyu --dry-run
python -I $S/new_task.py --name "task2 口腔护理进阶" --chars K=kunkun X=xiaoyu
```

- `--chars K=kunkun X=xiaoyu`:`键=角色目录名`。键用于 `clips[].sheets`(如 `["K","X"]`),
  音色键自动取角色目录名(`clips[].voices` 写 `["xiaoyu"]`),与 task1 的写法一致。
- 脚本读 `refs/characters/<角色>/角色卡.json`,把 `assets.sheets / voices` 写成 **refs 的绝对路径**;
  `assets.cells_dir` 与提示词/渲染/超分目录都写成 **本 task 的 work/**。
- 会把被引用的文件逐个验存在,缺了就报错不写盘。不生成素材、不调模型。

## pipeline.json 怎么表达这个布局

关键是三类路径各走各的:

| 字段 | 写的值 | 解析成 |
|---|---|---|
| `project.root` | `D:/AI/task/task2 …` | — |
| `project.work_dir` | `work` | `<root>/work` |
| `assets.sheets.K.path` | `D:/AI/task/refs/characters/kunkun/Sheet_官方设计.png` | 绝对路径,直接用 |
| `assets.voices.xiaoyu.path` | `D:/AI/task/refs/characters/xiaoyu/音色_去背景.wav` | 同上 |
| `assets.cells_dir` | `<root>/work/cells` | 本 task |
| `h3.prompt_subdir` / `h3.out_dir` | `prompts_h3` / `h3` | **相对 `work_dir`** |
| `sd.prompt_subdir` / `sd.out_dir` | `prompts_sd` / `sd` | 相对 `work_dir` |
| `sr.out_subdir` | `sr720` | 相对 `sd.out_dir` |

规则:素材类(`sheets/voices` 指共享库、`cells_dir` 指 task)用绝对路径或 `<root>/…`;
输出类(`prompt_subdir / out_dir / out_subdir`)一律相对 `work_dir`,这样同一个配置换个 task 根目录就能复用。

## 换 / 加角色

新增角色:在 `refs/characters/` 建目录,放 **Sheet(三视图)+ 音色** 两个文件,再写 `角色卡.json`(照现有两份):

```jsonc
{ "key": "kunkun", "label": "困困",
  "sheet": "Sheet_官方设计.png", "voice": "音色_去背景.wav",
  "h3_appearance": "the collectible-figure girl Kunkun, chestnut bob and full bangs, …",  // 英文一句
  "sd_appearance": "3D潮玩女孩困困（栗色波波头齐刘海、…）",                                  // 中文一句
  "voice_h3": "a clean 4-second Mandarin girl vocal" }
```

`h3_appearance / sd_appearance` 是两条提示词线里描述身份的那一句,照现有密度写(外观 + 服饰 + 材质/配饰),
不要写成短标签——它决定模型认不认得出人。

更新某角色的 Sheet:新文件放进同一目录并把旧版改名留档(如 `Sheet_官方设计_旧20272002.png`),
再改 `角色卡.json` 的 `sheet` 字段。**已渲素材用的哪个版本必须能追溯**,否则重抽与旧素材会对不上脸。

## task1 怎么办

task1 仍是历史任务(它的分镜板/单格/成品都留在自己目录里),但 **Sheet、音色、对标片已不在 task1 留副本**:
脚本与配置里的这些引用已改成 `D:\AI\task\refs\` 的绝对路径,副本删除前逐字节校验过。
改动涉及 11 个脚本 + 2 处列表写法 + `asset_map.json` + 交接文档;示例配置与 `asset_map_example.json` 也指向 refs。
`gen_prompts` 体检与 `run_h3_batch --dry-run` 均已复验通过。

九宫格出图用的角色参考(`参考\困困造型.png`/`小雨造型.png`)与官方设定图仍在 task1——它们只服务"出分镜板"这一步,
且 refs 按约定只放三样,所以没有搬。

