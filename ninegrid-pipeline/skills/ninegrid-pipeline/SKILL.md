---
name: ninegrid-pipeline
description: 从剧本/设定到成片的四步视频流水线(九宫格分镜图 → H3 官方提示词+本地快速管道出样片 → sd25-pe 改写 SD 标准+LibTV 生成 480P+本地超分 → FableCut 剪辑)。只要用户提到九宫格、分镜图、角色 Sheet、写视频提示词、快速管道、先出效果看看、改写成 sd 标准、sd2.5/Seedance、libtv 生成、超分到 720、把素材剪成片,或丢来一份剧本 docx/分镜脚本让你「做视频/出片/生成漫剧或科普短片」,即使没说"流水线"三个字也要用本 skill。它编排 h3-prompt-writing、sd25-pe、libtv-cli、fablecut-edit、style-reverse 五个 skill,并自带防静态画面、读音锁、关键帧锁定等实测配方与一份配置驱动的脚本。
---

# 九宫格流水线:剧本 → 分镜图 → 样片 → SD 素材 → 成片

把一份剧本变成成片的固定四步。每一步的产物是下一步的输入,每一步都有"用户看过才继续"的闸门——
因为这个项目里所有返工都来自同一件事:**前置产物没确认就往后赶**。

```
剧本/设定 ─①→ 白底角色 Sheet ─→ 九宫格分镜板 ─→ 裁成单格          闸门:用户确认 Sheet 与分镜板
          ─②→ H3 提示词(h3-prompt-writing) ─→ 本地快速管道 ─→ 体检   闸门:样片给用户看,点头再批量
          ─③→ SD 标准提示词(sd25-pe) ─→ LibTV SD2.5 Flash 480P
                ─→ 体检 ─→ 本地超分 720                              闸门:花积分前报条数与预算
          ─④→ style-reverse 逆向参考片 ─→ FableCut 剪辑(fablecut-edit) → 成片
```

两条素材线的关系:②是本地零成本的"快速管道",用来尽快让用户看到效果、验证分镜/台词/节拍设计成不成立;
③是正式素材线(实测 480P+超分 ≈ 原生 720 九成画质,每条省一半积分)。②的提示词是节拍设计的底稿,
③在它的**复制品**上改写,不回头改原文件。

## 按你所处的步骤读

| 步骤 | 读这份 | 脚本 | 调用的外部 skill |
|---|---|---|---|
| 新 task 起步(目录与配置) | `references/project-layout.md` | `new_task.py` | — |
| ① 分镜图(或板与单格已给) | `references/step1-storyboard.md` `step2` 的"改分镜格"小节 | `split_grid.py` `ingest_cells.py` | — |
| ② H3 提示词 + 快速管道 | `references/step2-h3-fast-pipeline.md` | `audit_polyphones.py` `gen_prompts.py` `run_h3_batch.py` `qc_clip.py` `qc_frames.py` | `h3-prompt-writing` |
| ③ SD 标准 + LibTV + 超分 | `references/step3-sd25-libtv-sr.md` | `gen_prompts.py` `libtv_batch.py` `freeze_check.py` `sr_batch.py` | `sd25-pe` `libtv-cli` |
| ④ 剪辑 | `references/step4-edit.md` | `conform_masters.py` `fc_build.py` `finalize_export.py` `qc_export.py` `check_dialogue.py` | `style-reverse` `fablecut-edit` |
| 写任何提示词之前 | `references/static-prevention.md`(防静态画面) | `freeze_check.py` | — |
| 第一次搭项目 / 改配置 | `references/pipeline-config.md` | — | — |
| 动手方式有疑问 | `references/lessons.md`(用户纠偏实录) | — | — |

## 目录约定:参考共享,产出隔离

人给的锚(**角色三视图 Sheet / 角色音色 / 对标参考视频**)放 `D:\AI\task\refs\`(只读共享库,每个角色带 `角色卡.json` 自描述);
每个 task 的分镜、提示词、渲染、成片放自己的目录。新 task 一条命令起步(自动读角色卡、验文件、写配置):

```bash
python -I $S/new_task.py --name "task2 口腔护理进阶" --chars K=kunkun X=xiaoyu --dry-run
```

结构、`pipeline.json` 里哪类路径走共享哪类走隔离、怎么加角色,见 `references/project-layout.md`。

## 一份配置驱动全部脚本

每个项目一份 `pipeline.json`(放在项目根或 `edit/` 下),记录素材路径、逐条内容、两条线的参数。
脚本都只认它,所以换项目只改配置不改代码。`examples/task1_pipeline.json` 是在本机完整跑通的实例
(SD 线 10 条提示词与实跑成稿逐字一致;H3 线有三处有意修正、未重渲验证,见 `references/pipeline-config.md`)。

```bash
S=<本 skill 目录>/scripts     # 当前为 D:/AI/.zcode/skills/ninegrid-pipeline/scripts;一律 python -I 运行
python -I $S/audit_polyphones.py --config pipeline.json --apply    # ② 全台词多音字审计(读音锁)
python -I $S/gen_prompts.py         --config pipeline.json --target both   # ②③ 生成提示词 + 体检
python -I $S/run_h3_batch.py       --config pipeline.json --steps 4 [--dry-run]   # ② 本地快速管道
python -I $S/qc_clip.py             --config pipeline.json --clip c01a --video <成片> --asr <asr.json>
python -I $S/qc_frames.py           sheet <成片> <出图前缀> 0 10 0.25    # ②③④ 4fps 大格联络表;tile 模式出指定时刻全分辨率帧
python -I $S/freeze_check.py        <成片或目录>                             # ②③ 静态体检
python -I $S/libtv_batch.py         --config pipeline.json [--dry-run]          # ③ LibTV 批量(先 libtv project use 绑画布)
python -I $S/sr_batch.py            --config pipeline.json [--dry-run]          # ③ 超分队列
python -I $S/conform_masters.py     --plan <plan.py> --src <720P 目录> --suffix _sr720 --out <母版目录>   # ④ 分段变速合成母版 + 时间线映射
python -I $S/fc_build.py            --plan <plan.py> --masters <母版目录> --project <p_xxx> --prefix t3 [--end-card x.png --pool 旧工程.json]   # ④ 一次写进 FableCut 工程
python -I $S/finalize_export.py     <导出.mp4> <成片.mp4>                    # ④ 真峰值限制到 -1.5 dBTP + 体检报告
python -I $S/check_dialogue.py      --plan <plan.py> --asr <成片ASR.json> --map <timeline_map.json>   # ④ 台词回验 + 字幕时间核对
python -I $S/split_grid.py          <分镜板.png> --prefix A --out-dir <单格目录>  # ① 只给板:裁格
python -I $S/ingest_cells.py        --boards <板> --cells <给定单格> --out-boards <task>/work/boards --out-cells <task>/work/cells
                                                                        # ① 板与单格已给:收进 task 并逐格校验
```

三个批量脚本都有 `--dry-run`:只检查环境与素材、打印计划和预算,不上传不提交不渲染。花钱、占卡之前先跑它。
剪辑方案 `plan.py` 的写法(分段表、叠化、字幕表、音效/贴纸/配乐压低、结尾卡)见 `references/step4-edit.md` 的"做法 B"。

## 十一条铁律

每条都是这个项目里真实返工换来的,细目与原话在 `references/lessons.md`。

1. **先图后视频,前置产物真出、真自检、真确认,才进下一步。** 宣称"用九宫格工作流"却拿单幅图凑合并直接渲视频,
   被用户当场叫停("按照流程不应该是先出图片再出视频吗")。Sheet、分镜板没确认就往下走,后面全部要重来。
2. **一张板拆多条视频时,相邻两条必须共用一格(a=P01–P05 / b=P05–P09,P05 渲两遍)。** 两条独立渲染不可能帧级一致,
   共用一格才有剪辑余量、状态才同源;`gen_prompts.py` 按 `grid` 分组校验"前一条末格=后一条首格"且首格钉第 0 帧,
   不满足直接失败。漏了它,接缝只能硬切,状态一有差就跳。
3. **先出 1–2 条样片给用户看,点头再批量;批量前先报时间与积分。** 用户的原话是"不需要质量高,只需要最快看效果"。
   快速管道存在的意义就是这个——不要自己闷头跑完全部再交付。
4. **主 Agent 亲自读图,道具必须放大看。** 全幅帧只能判构图与节拍;双刷头重影在全幅帧里看不出来,
   用户放大一眼抓到("你能不能以后仔细点看图")。`qc_clip.py` 的对照图就是为此而生,下排是关键道具 2 倍放大。
   ASR 拼音覆盖 1.0 只证明音节对,不等于听过——声调、音色、怪声终审靠人耳。
5. **成片落地即体检,体检包含静态画面。** 两条线都出过定格(SD 线旧版 3 条各 2.6–3.8s;H3 线 c03a 3.0s),
   而当时的 QC 只查台词和节拍,漏了。`freeze_check.py` 两三秒一条,没有理由跳过。
6. **在复制品上改,重抽加"订正"后缀,旧文件原位保留。** 用户明确要求"不要替换旧文件,起个后缀给新文件就行"。
   重抽 QC 通过后接着送超分("记得超分"),不要只交 480P 就收工。
7. **迭代一次只动一个变量;失败先调研再改;单次失败不等于必然。** 三处齐改被叫停("还原你的修改,只改 A01");
   把一次 OOM 当成判决也挨了批("实在真失败了,再走超分路线不就好了")。定性根因前做开关对照。
8. **脚本留档、断点续跑、长任务建监视器。** 批量渲染/超分挂后台跑,同时建 30 分钟一次的看护(cron),
   每轮只回一句话、脚本掉线自动重建——不要让"挂了一个小时没人知道"再发生。
9. **交付给可点击的链接和绝对路径;上下文要压缩前先写交接文档。** "你不引用一下我怎么看";压缩后执行依据只能是落盘的文档。
10. **逐句核对"谁的嘴在动"。** ASR 覆盖 1.0、定格 0 段,台词照样可能整句对在别人嘴上(task3 两次踩中,还交付过一版)。
    每条片的硬闸:4fps 逐帧读 + 每句抽 2–3 帧看口型归属;画内只留一张嘴(说话人单独一镜,其余台词画外)。
    关键帧像素 > 文字:分镜格里张嘴的人不对,先改格。
11. **上一层自检干净了才进下一层;花积分的步骤样片先行。** 用户的 /goal:"尽量把问题都在本地 H3 层解决"
    "节奏、画面都没有问题后再调用 Seedance 层""尽量不要重新抽卡,有问题思考剪辑解决"——节奏问题(长时间不换机位、
    凑满 10 秒)也算 H3 层的问题;进 SD 后先单独出 1 条、体检通过再提交其余;成片的问题靠变速/叠化/裁剪解决。

## 环境速查

| 工具 | 位置 / 命令 | 备注 |
|---|---|---|
| ComfyUI(本地 H3、Sheet 出图) | `cd /d/AI/image/ComfyUI && ./venv/Scripts/python.exe main.py --listen 127.0.0.1 --port 8188 --cache-none --disable-auto-launch` | **必须 venv**;系统 Python311 是坏的(CPU torch),双实例抢 8188 会把渲染落到坏环境上 |
| 引擎 CLI | `D:/AI/manju/tools/comfy_gen.py`(t2i / edit / h3r2v …) | 可 import:`build_h3_r2v / upload_image / upload_audio / run_graph / download` |
| 超分 | `D:/AI/manju/tools/sr_video.py <in> <out> [倍率=1.5] [batch=8]` | 依赖只在 venv 里;无 `--help`,位置参数 |
| ASR | MCP `speech_transcribe`(或 `D:/AI/manju/tools/transcribe_ref.py`) | 按输入路径缓存:同名换内容要改名再转 |
| LibTV | `libtv`(画布绑定在项目根的 `.libtv/`) | `libtv status` 看登录态;token 会过期,`libtv login web --open` 重登 |
| 本地音色克隆 | `D:/AI/voice/index-tts/.venv/Scripts/indextts2.exe synth --voice <参考音> --emotion-audio <上下文>` | 修口误字、补角色台词用;后台跑必须绝对路径 |
| 剪辑 | FableCut MCP,server `http://localhost:7777` | 启动 `D:\AI\agent-video-edit\config\launch-fablecut.cmd` |
| 去背景音 | `D:/AI/image/ComfyUI/venv/Scripts/python.exe -m demucs --two-stems=vocals --device cpu <音频>` | 提取干净音色锚 |

显存边界(RTX 5070 Ti Laptop 12GB):H3 音画同出 **864×480×243 帧**是实测安全点(约 1.0 亿像素帧);
1344×768 + 音画同出三次 OOM,不要再试。720 交付一律靠超分。

## 开工前 60 秒自检

```bash
libtv status | grep -i loggedIn                    # ③ 要用;auth 里还要有 projectUuid(没绑画布先 libtv project create + project use)
curl -s --max-time 4 http://127.0.0.1:8188/queue    # ② 要用;空 = ComfyUI 没起(必须 venv 启动)
curl -s --max-time 4 http://localhost:7777/api/project | head -c 200   # ④ 要用;没起跑 launch-fablecut.cmd,确认打开的是本 task 的工程
nvidia-smi --query-gpu=memory.used,memory.free --format=csv,noheader
python -I $S/gen_prompts.py --config pipeline.json --target both     # 素材路径、读音锁、Sheet 配齐与否一次查清
```

音色锚、身份 Sheet、单格图三样是全流程的锚,先确认它们在配置里指向的文件都存在,再谈生成。
画内每个角色都要有身份 Sheet(没有官方 Sheet 的,从成片帧拼一张);新 task 的 SD 线第一次提交前先绑 LibTV 画布。

## 实例

`examples/task1_pipeline.json`(10 条,SD 线提示词与实跑逐字一致)与 task3《一秒的事》(6 条 16:9 短剧:H3 自检修复 → SD 480P + 超分 720 →
母版合成 + FableCut 成片 48.7s,自包含包在 `D:\AI	ask	ask3 科普解说inal\`)。task3 把这条流水线从头到尾跑了一遍,
它的踩坑(说话人归属、动作做两遍、改图源图、LibTV 画布绑定、真峰值过线、结尾卡对标)都已写进上面对应的 reference。
