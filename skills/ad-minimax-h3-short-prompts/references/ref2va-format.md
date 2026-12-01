# H3 全能参考格式、标记与示例

## 素材绑定

| 标记 | 用法 |
| --- | --- |
| `<Subject N>` | 要在成片中保留或迁移的可见对象，可为人物、道具、场景、风格或动作。可由多份素材共同提供。 |
| `<Picture N>` | 输入图。仅作外观来源时写在主体定义中。作为具体首帧、尾帧或构图依据时单独说明其镜头职责。 |
| `<Video N>` | 输入视频。说明用于直接编辑、续接，还是仅借镜头结构、运镜或节奏。 |
| `<Audio N>` | 输入音频或已启用的同步音轨。说明直接用原信号、取其中一段，还是仅借音色、节奏或音效质感。 |
| `(S1)`、`(S2)` | 按本段实际发声顺序编号并复用，与主体编号各自独立。画外说话保留同一编号并标注画外。 |
| `<d>[Chinese] …</d>` | 保留原语言台词。段内跨切点的连续台词与被片段末尾截断的声音按官方指南明确连续关系。 |

每个编号在段内保持同一含义。项目的资产名与图号用于接线表，投喂时按本段真实附件重新对应。海螺官网说明列出图片最多 9 张、视频最多 3 段、音频最多 3 段，合计最多 12 份，音频应搭配图片或视频。具体入口的限制以实际界面或文档为准。

## 六段式

1. `subject_definitions` 用主体名称和编号绑定附件，仅补必要的取用范围，例如造型版本、九宫格目标格或关键帧职责。参考图已提供的视觉细节以附件为准。
2. `summary` 写任务及目标动作。普通参考生成用 `[reference generation]`，另借音色可组合 `[reference generation + audio reference]`。真正依赖具体帧时加入 `keyframe completion`，直接编辑或续接源视频时分别使用 `video editing` 或 `video continuation`，直接使用原音轨时使用 `audio reuse`。
3. `retention_analysis` 写每项素材和实际适用镜头。画面关系取 `fully_preserved`、`partially_preserved`、`attribute_transfer` 或 `weak_reference`。音频关系取 `fully_copy`、`partially_copy`、`reference` 或 `weak_reference`。关系值描述目标中已经指定的取用范围。
4. `detailed_description` 直接从 `[Shot 1]` 开始，无需时码。后续写 `[Shot 2] At 00:04.000, ...`，切点从本段零秒累计。逐镜写景别、机位、运镜、动作、必要站位与视线、台词和音效。参考图提供画风、人物妆造、环境和道具外观。只有影响调度或剧情的状态和变化写入镜头。
5. `overall_soundscape` 写跨镜环境声和总体声音变化。台词留在逐镜段落。
6. `non_diegetic_music` 写画外配乐。无配乐时写 `N/A`。

## 角色音色接线

| 入口 | 已有角色 WAV 的写法 |
| --- | --- |
| Ref2VA 六段式 | 按实际附件顺序编号。在 `subject_definitions` 写 `<Audio 1>` 为 `<Subject 2> (S1)` 提供音色。角色仅有声音且本段无视觉主体定义时，用稳定的角色声音描述和 `(S1)`。在 `summary` 用 `[reference generation + audio reference]`，在 `retention_analysis` 写 `<Audio 1>: reference`，逐镜注明该角色以样本音色说目标段的新台词。画外音与心声按表演方式标注，保留该说话人的编号。 |
| 海螺网页版 | 挂载该角色 WAV，按界面插入的实际标签写「音频一只参考云若的音色，云若以此音色说下面的新台词」。逐镜写清说话人及对应台词。 |
| 支持素材标记的 ComfyUI WebUI MCP | 将 WAV 上传到对应项目素材库一次，后续复用返回的素材 ID。在 `generate_video` 的 `audio_ids` 中传入本段音频 ID，按段内附件顺序排列。在用于提交的提示词里，用 `{{asset:<实际素材ID>}}` 标记原 `<Audio N>` 引用位置，由 WebUI 映射成实际音频编号。图片与音频分别编号。 |

音色参考只取角色音色，表演和台词跟随目标段。只有明确要求保留源声音信号时，才用 `audio reuse` 和相应的复制关系。未取得 WAV 的预排稿在提示词外列明待采样角色、来源片段和预计槽位。实际投喂只引用真实附件。

## 10 秒六段式示例

绑定图一为云若人物板，图二为大殿布局，音频一为音色。镜头一占前 4 秒，镜头二从第 4 秒接到片段结束。

```text
subject_definitions:
<Subject 1> is Yunruo from <Picture 1>.
<Subject 2> is the hall from <Picture 2>.
<Audio 1> provides the voice timbre for <Subject 1> (S1).

summary:
[reference generation + audio reference] <Subject 1> hears a knock inside <Subject 2> and asks who is outside.

retention_analysis:
<Subject 1> ([Shot 1], [Shot 2]): fully_preserved.
<Subject 2> ([Shot 1], [Shot 2]): fully_preserved.
<Audio 1>: reference - apply the timbre to the new spoken line.

detailed_description:
[Shot 1] Medium shot. <Subject 1> sits at screen right. One knock sounds. She looks toward the door on the left.
[Shot 2] At 00:04.000, cut to her close-up on the same side of the axis. <Subject 1> (S1) keeps her gaze off-screen left and asks in the timbre of <Audio 1>, <d>[Chinese] 门外是谁?</d> She waits.

overall_soundscape:
Quiet indoor room tone continues across the cut. The knock is brief and clear.

non_diegetic_music:
N/A
```

## 同场中文网页版

先将文中的图一、图二和音频一对应到实际附件标签，单段设为 10 秒。下面是自然语言写法，中文六段式则直接沿用上例的段落和标签，只翻译描述。

```text
图一为云若，图二为大殿。音频一只取云若的音色，由她说本段新台词。

中景。云若坐在画面右侧。敲门声响起，她抬眼望向左侧门口。

第4秒在轴线同侧切近景。云若望着画外左侧，轻声问：“门外是谁？”说完静候。

室内环境底声跨镜延续，敲门短促清楚。中文对白口型同步，无字幕、文字叠层或背景音乐。
```

参考 [MiniMax 官方 Ref2VA 指南](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/docs/VIDEO_PROMPT_WRITING_GUIDE_ref_en.md)、[模型卡](https://huggingface.co/MiniMaxAI/MiniMax-H3)与[海螺 H3 页面](https://hailuoai.video/tools/minimax-h3)。
