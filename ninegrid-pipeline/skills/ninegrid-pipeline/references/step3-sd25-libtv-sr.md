# 步骤③ SD 标准提示词 + LibTV 生成 + 本地超分

正式素材线。Seedance 2.5 Flash 生成一条 10 秒 480P 约 1–2 分钟、130 积分;720P 直出 280 积分。
实测 **480P + 本地超分** 能到原生 720 约九成画质(差距只在发丝边缘),所以默认走 480P + 超分,每条省 150 积分。

这一步**花积分**,动手前把条数和预算报给用户,等授权。

## 改写:先调 `sd25-pe`,在复制品上改

用 Skill 工具加载 `sd25-pe`(它每个会话首次触发会自升级一次,失败不阻塞)。它只产出 Prompt,不调生成接口。
用户确认过的工作方式:**"把我们现有的提示词复制一份出来,改写成 sd 标准""是在不影响原来文件的复制品上面改的对吧"**——
所以步骤②的 H3 提示词和配置原样保留,SD 版本生成到另一个目录。

### H3 → SD 的映射(已实跑验证)

| H3 版 | SD 版 |
|---|---|
| `<Picture 1..5>` + AddGuide 关键帧 | **多关键帧顺序控制**:`以@图片1至@图片5的顺序作为关键帧。@图片1作为首帧……@图片5作为尾帧` |
| `[Shot N] At 00:06.40` | **阶段制**:`阶段三(约第6-7秒):……`整数约秒,不写精确时间码 |
| `says in an off-screen voiceover: <d>[Chinese] X</d>` | `小雨在画面外用普通话旁白:{X}` —— 逐阶段绑定说话人,`{}` 内只放台词 |
| `<Audio 1>` = S1 | `@音频N用于X的音色参考,只提供音色与语气,不采用音频中的台词内容` |
| 声音事件写在英文句子里 | `<音效>` 标记 + 来源;另写"全程无背景音乐;画面不显示字幕" |
| 台词里的读音锁替身 | **逐字保留** |
| — | 参数分离:画幅、时长、分辨率由接口设置,不写进 Prompt |

### SD 六段结构

`【生成目标】【参考素材职责】【主体与关系】【事件脚本】【保持一致】【声音】`。
完整成稿见 `examples/sd25_prompt_example_c05a.txt`(含置顶的相机主约束),结构由 `gen_prompts.py --target sd` 生成。

- **【生成目标】**:一句话讲这条片。无人物镜头的相机主约束写在这里的**最前面**。
- **【参考素材职责】**:`@图片1–5` = 单格节拍序;`@图片6…` = 身份 Sheet;`@音频1…` = 音色锚(按出声顺序)。
- **【事件脚本】**:`开始时 / 阶段N / 结束时`,每阶段一个主要状态变化 + 可观察的结束状态。

### 三条硬规则

1. **提示词里画内出现的每个角色,都要挂他的身份 Sheet。** 哪怕 H3 版靠关键帧像素锁没配。
   c05a 两次翻车:只挂了小雨的 Sheet,困困没有身份锚 → 先是画出第三个金发小孩,加了"全程只有小雨和困困"的数量锁后
   变成**双小雨**;补上困困 Sheet 才过。SD 是语义锚,扛不住没有参考的人物。
   (两条线的 Sheet 列表可以不同,用 `clip.sd.sheets` 覆盖。)
2. **参数分离。** `16:9 / 10s / 480p / 开声音` 由 `libtv node create --set` 传,Prompt 里不写"生成一段 N 秒视频"。
3. **读音锁替身逐字保留**;画面不显示字幕(字幕后期按剧本原文烧)。

```bash
python -I $S/gen_prompts.py --config pipeline.json --target sd      # 生成 + 体检 + asset_map.json
```

体检会拦:画内角色缺 Sheet、参考数量超限(图 ≤10、音 ≤5)、读音锁替身丢失、素材文件不存在。
`asset_map.json` 记录 `@图片N / @音频N → 本地路径`,是上传顺序的唯一依据。

## 生成:`libtv_batch.py`

**新 task 第一次跑之前先绑画布**,否则上传第一步就失败("缺少项目:请使用 -p/--project 传入项目唯一ID"):

```bash
libtv project create "task3 一秒的事 横屏科普" -d "16:9 …"     # 建画布(免费),输出里取 uuid
libtv project list --name "task3"                               # create 的输出不好解析时,按名字查 uuid
libtv project use <画布UUID>                                    # 在 task 根目录执行 → 写 .libtv/project.json
libtv status                                                    # auth.loggedIn = true 才继续
```

画布绑在**命令执行的目录**(`.libtv/project.json`),批量脚本内部已切到 `project.root`。
画布链接可以给用户:`https://www.liblib.tv/canvas?projectId=<UUID>`。

```bash
python -I $S/libtv_batch.py --config pipeline.json --dry-run     # 看条数与预算
python -I $S/libtv_batch.py --config pipeline.json --clips c01a  # 先一条,给用户看
python -I $S/libtv_batch.py --config pipeline.json              # 授权后全量
```

**逐条时长**:Seedance 2.5 取整数秒 4–15。在 clip 的 `sd.duration` 里写(不写用全局 `sd.duration`),
和 H3 的 `frames` 对齐——8 秒设计的片不要硬要 10 秒,多出来的是拖沓。实测 task3:9/8/9/10/10/10 秒六条,
生成排队 3–16 分钟一条,共 780 积分。

**没有官方 Sheet 的角色**(机器人、拟人道具):从 H3 成片里抽两张清楚的角度拼一张参考图,
注册成一张 Sheet(`assets.sheets.R`,加 `"sd_role": "外形、脸屏和配色"` 让模板不说"五官、发型和服装")。
SD 是语义锚,画内出现的人物没有参考就会被画成别人。

**换场景的片**在 `sd.scene` 里写逐条场景句(全局 `sd.scene` 只有一句,只够单场景的片)。

**SD 与 H3 的差别(task3 六条实测)**:关键帧顺序执行得比 H3 稳;**音色锁得住**(同条片两个说话人 ASR 直接分出 2 人,
H3 pass1 永远是 1 人);小偏差会有一两处(某条 1 秒镜头里背带裤丢了白点、徽章图案换了)——
按用户要求"尽量不要重新抽卡,有问题思考剪辑解决",记录后放行。

脚本做四件事:`libtv upload`(5 张单格 + Sheet + 音色)→ `libtv node create … --set model="Seedance 2.5 Flash"
--set modeType=mixed2video --set resolution=480p --set duration=10 --set enableSound=on --left <素材> … --run`
→ 轮询 `libtv node <名>`(status=2 且有 url)→ `libtv download -n <名> --watermark false`。
断点续跑三段式:本地有成片 → 跳过;画布节点已有产物 → 直接回收下载;都没有 → 上传 + 创建。

CLI 脚本化的坑,脚本里都处理了,自己写命令时留意:

- 画布绑定在**项目根目录**的 `.libtv/project.json`,命令必须在那个目录下跑(脚本内部已切 cwd);
- 子进程读输出必须显式 `encoding="utf-8"`:Windows 默认 GBK,遇中文 prompt 直接崩(第一版批量 8 条全挂,
  但服务端任务其实都成功了,靠按名探测节点零浪费回收);
- stdout 可能带尾随内容,用 `JSONDecoder.raw_decode` 取第一个 JSON 对象;
- `download` 的 `--watermark` 必填;
- 节点不存在时 `libtv node` **不报错**,返回 `{"count":0,"matches":[]}`;
- 建节点时报"已存在显示名"可能其实建成功了 → 先 probe 再决定是否重提;
- **空壳节点**:状态成功但没有可下载资源 = 生成静默失败 → 换节点名重提,别原地干等。

**命名纪律**:重抽/修正版用新节点名、新文件名,加"订正"后缀,旧文件原位保留。

## 落地即体检

```bash
python -I $S/freeze_check.py <out_dir> --pattern "*.mp4"        # 定格段 → 返回码 1
```

每条三件事:**ASR**(拼音覆盖、多余音节、说话人数)、**静态体检**、**亲自读帧**(首帧对齐首格、
关键帧状态是否到位、画内人物身份与数量)。静态问题的成因与修法见 `static-prevention.md`,
一句话:**只重抽最严重的 2–3 条,改提示词后再抽**。

```bash
python -I $S/gen_prompts.py --config pipeline.json --target sd --clips c05a          # 改好配置后重生成
python -I $S/libtv_batch.py --config pipeline.json --clips c05a --suffix sd25f480_订正 --reuse-uploaded
```

## 超分:`sr_batch.py`

```bash
python -I $S/sr_batch.py --config pipeline.json --dry-run
python -I $S/sr_batch.py --config pipeline.json                         # out_dir 下所有 480P
python -I $S/sr_batch.py --config pipeline.json --pattern "*订正*.mp4"  # 只补超分重抽的那几条
```

- 480P ×1.5 → 1280×720,`realesr-general-x4v3`,batch=4 省显存;实测约 3 秒/帧,10 秒片 12–17 分钟。
- **必须用 ComfyUI 的 venv python** 跑(spandrel/torch 只装在那里),系统 Python 会报找不到模块。
- **超分与 ComfyUI 渲染抢同一张卡**:ComfyUI 在渲时跑超分会被饿成 2 分钟/帧。脚本先 `POST /free` 卸模型,
  等队列为空、显存空闲 ≥3GB 再开始。本地渲染和超分要串行安排,不要并行。
- 批量前确认 C 盘余量;临时帧默认落 `TEMP`,可在配置的 `sr.tmp_dir` 指到 D 盘。
- 杀批量脚本不会取消 ComfyUI 已排队的任务,要清队列用 `POST /queue {"clear":true}` + `/interrupt` + `/free`。
- 输出强制 yuv420p(多数播放器才打得开),脚本内已断言。

重抽落地的素材 **QC 通过后接着送超分**,不要只交 480P。

## 交付清单

`<out_dir>/*480*.mp4`(原始)、`<out_dir>/sr720/*_sr720.mp4`(交付件,订正版优先)、每条的 ASR json、
静态体检报告。交给剪辑前把"哪条用哪个版本"列成表,附可点击链接。
