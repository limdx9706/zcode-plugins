# `pipeline.json` 配置说明

多 task 的目录约定(哪些路径共享、哪些隔离、怎么用 `new_task.py` 一条命令起步)见 `project-layout.md`。
本文讲配置每个字段的含义。

每个项目一份。脚本只认它,所以**换项目只改配置不改代码**。`examples/task1_pipeline.json` 是在本机完整跑通的
实例(10 条片),新项目复制一份改内容即可。路径可以写绝对路径、相对项目根的路径,或用占位符
`<root>` / `<handoff_dir>` / `<work_dir>`。

## 顶层

```jsonc
{
  "project": {
    "name": "片名",
    "root": "D:/path/to/project",              // 项目根:libtv 的 .libtv 绑定、剧本都在这
    "handoff_dir": "<root>/ZCode_生成交接_…",   // 分镜图/单格/参考音所在(可省)
    "script_docx": "老伙计该退休啦-分镜脚本.docx", // 字幕唯一原文
    "work_dir": "edit/ref2v"                     // 相对 root;提示词与成片的输出根
  },
  "assets": {
    "cells_dir": "<handoff_dir>/单格",            // A01.png … E09.png;命名固定 <前缀><01..09>
                                                  // 来自 split_grid 现裁 或 ingest_cells 收进别人给的图
    "sheets":  { "K": {"label": "困困", "path": "…/Sheet_困困.png",
                       "h3": "the collectible-figure girl Kunkun, …",   // H3 版外观一句(英文)
                       "sd": "3D潮玩女孩困困(…)"} },                   // SD 版外观一句(中文)
                 "R": {"label": "接待机器人", "path": "<root>/work/refs/robot_ref.png",   // 没有官方 Sheet 的角色:
                       "h3": "…", "sd": "3D潮玩接待机器人(…)",
                       "sd_role": "外形、脸屏和配色"} },                //   从成片帧拼一张;sd_role 让模板不说"五官、发型和服装"
    "voices":  { "kunkun": {"label": "困困", "path": "…/困困音色_去背景.wav",
                            "h3": "a clean 4-second Mandarin girl vocal"} }
  },
  "pronunciation_locks": [["炸了", "榨了"], ["弹不回来", "谈不回来"]],   // [原文片段, 替身] 词组级
  "h3": { … },                                      // 本地快速管道参数,见下
  "sd": { … },                                      // LibTV 参数,见下
  "sr": { … },                                      // 超分参数,见下
  "clips": [ … ]                                    // 逐条内容
}
```

Sheet 和音色用短键(`K` / `X` / `kunkun` / `xiaoyu`)引用,全配置统一。

## 三个参数块(一般不用改)

| 块 | 关键字段 | 默认 / 说明 |
|---|---|---|
| `h3` | `w h frames fps seed` | 864×480,243 帧,24fps;12GB 卡的安全包络 |
| | `style` `clip_kind` `language` | detailed_description 的首句、summary 里的片种、`<d>[…]` 的语言标签 |
| | `comfy_tools` `comfy_base` `timeout` | `D:/AI/manju/tools/comfy_gen.py`,`http://127.0.0.1:8188`,7200s |
| | `prompt_subdir` `out_dir` | 相对 `work_dir`;输出文件名 `<clip>_<pass1|pass2>_keyframe_s<步数>_seed<种子>.mp4` |
| `sd` | `model modeType ratio resolution duration enableSound count` | Seedance 2.5 Flash / mixed2video / 16:9 / 480p / 10 / on / 1 |
| | `style` `scene` `scene_note_macro` | 【生成目标】尾句、【主体与关系】的场景句、教学镜的场景句 |
| | `node_suffix` `out_dir` `prompt_subdir` | 节点名 `<clip>_<suffix>`;重抽换 suffix |
| | `credit_per_clip` `poll_sec` `poll_max` | 只用于 `--dry-run` 报预算;轮询间隔与上限 |
| `sr` | `scale batch` `sr_video` `venv_python` | 1.5 / 4;两个路径必须是 venv 里的 |
| | `min_free_mb wait_max_min timeout_sec` | 开跑前显存空闲门槛、最多等多久、单条超时 |
| | `pattern out_subdir out_suffix tmp_dir` | 匹配哪些源文件;输出 `<源名><out_suffix>.mp4`;临时帧目录(建议 D 盘) |

## `clips[]`:每条视频

```jsonc
{
  "name": "c01b",                        // 唯一;也是文件名、节点名的前缀
  "grid": "A",                           // 所属九宫格板
  "cells": ["A05","A06","A07","A08","A09"],          // 本条的 5 格节拍序;同板相邻两条必须共用一格(a=P01–05,b=P05–09)
  "kfs":   [["A05",0],["A06",38],["A07",96],["A08",154],["A09",197]],  // [格, 帧号];帧号 = 切点秒 × 24
  "frames": 209,                          // 可选:本条片长(H3 的 17k+5 网格:192=8.0s 209=8.7s 226=9.4s 243=10.1s);不写用 h3.frames
  "sheets": ["K","X"],                   // 默认挂哪些身份 Sheet
  "voices": ["xiaoyu"],                  // 音色锚,按出声顺序(第一个 = S1)
  "cuts": [1.6, 4.0, 6.4, 8.2],          // 各节拍切点秒(QC 抽帧用)
  "subtitle": "…剧本原文…",               // 字幕用字 = 读音审计的输入
  "expect":    "…音频用字…",              // 读音锁替换后的台词 = ASR 比对的期望
  "qc_crop": "480:320:160:80",           // 可选:关键道具区域,QC 对照图下排放大 2 倍
  "seed_override": {"4": "20261123", "25": "20261123"},   // 可选:抽卡验证过的好 seed
  "h3_prompt_file": "edit/ref2v/pass_prompts_kf/c03b_prompt.txt",  // 可选:用现成文件(相对项目根),不被生成器覆盖

  "h3": {                                // 本地快速管道的内容
    "s1": "<Subject 1> 的场景描述(英文)",
    "story": "一句话故事", "snd": "overall_soundscape 全句",
    "anchors": [["A06", 2, "该格的构图描述"], …],            // [格, 所属 Shot, 描述]
    "shots":  [[null, "The video opens from the anchored first frame: …"], [1.6, "…"], …],  // [切点秒|null, 正文]
    "dlg":   [[2, "Xiaoyu (S1)", "on", "困困，", "The shout is interrupted by the cut and <scenetrans> …"]]
                                         // [所属 Shot, 说话人, on=画内 / vo=画外 / screen=屏幕发声, 台词, 台词后的补充句]
                                         // screen:机器人等没有嘴的角色,模板写成"透过面屏发声、青眼随音节脉动",避免模型给它长嘴
  },

  "sd": {                                // SD 标准版的内容
    "teaching": false,                   // 教学镜:【主体与关系】用 scene_note_macro
    "duration": 9,                       // 可选:本条片长(Seedance 2.5 取整数秒 4–15);不写用全局 sd.duration
    "scene": "暖色潮玩厨房:…",            // 可选:逐条场景句(换场景的片必须写;全局 sd.scene 只有一句)
    "cast": ["K","X"],                   // 画内出现的角色(必须都在 sheets 里)
    "sheets": ["K","X"],                 // 可选:SD 线单独的 Sheet 列表(不写则用顶层 sheets)
    "goal": "一句话讲这条片", "first": "首帧定义 …",
    "kf": ["第二关键帧状态", "第三", "第四", "尾帧状态"],      // cells 数 − 1 条
    "beats": ["开始时：…", "阶段一(约第2秒)：… {台词}", "结束时：…"],
    "keep": "保持一致 …", "sound": "声音：<音效>…;全程无背景音乐;画面不显示字幕。"
  }
}
```

## 两条线可以不一样

`h3.sheets` / `sd.sheets`(以及 `voices`)可以各写各的,不写就用顶层默认。典型例子:c05a 的 H3 版只挂小雨就够
(困困靠关键帧像素锁),SD 版必须补困困的 Sheet,否则画成双小雨。

## 关于示例配置

`examples/task1_pipeline.json` 由 task1 当时的四个脚本(内容硬编码)机械转换而来,**SD 线 10 条提示词与实跑成稿
逐字一致**(`asset_map.json` 也一致)。H3 线相对实跑稿有三处有意修正,没有重渲验证:

1. 多 Sheet 时 `<Picture N>` 按真实顺序编号(旧生成器把两个角色都写成 `<Picture 1>`);
2. 零 Sheet 的片不再留悬空的 `<Picture 1>` 标签;
3. c01b 第 4、5 镜嘴在画外,台词由"画内"改为"画外旁白"。

实跑原稿在 `D:\AI\task\task1 科普解说\edit\ref2v\pass_prompts_kf\`。示例配置的输出目录指向 `edit/ref2v/pipeline_out/`,
运行它不会覆盖 task1 的原件。
