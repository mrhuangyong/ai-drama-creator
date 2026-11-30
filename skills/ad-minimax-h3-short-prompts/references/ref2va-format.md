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

1. `subject_definitions` 定义附件、主体与适用范围。仅用于说明出处的图片或视频写进对应主体的定义。
2. `summary` 写任务及目标动作。普通参考生成用 `[reference generation]`，另借音色可组合 `[reference generation + audio reference]`。真正依赖具体帧时加入 `keyframe completion`，直接编辑或续接源视频时分别使用 `video editing` 或 `video continuation`，直接使用原音轨时使用 `audio reuse`。
3. `retention_analysis` 写每项素材和实际适用镜头。画面关系取 `fully_preserved`、`partially_preserved`、`attribute_transfer` 或 `weak_reference`。音频关系取 `fully_copy`、`partially_copy`、`reference` 或 `weak_reference`。关系值描述目标中已经指定的取用范围。
4. `detailed_description` 先定画风。第一镜写 `[Shot 1]`，无需时码。后续写 `[Shot 2] At 00:04.000, ...`，切点从本段零秒累计。每个主体首次清楚入画时写本镜可见特征、位置和动作。把台词、当前镜头需要的音效和视线写在对应镜头。
5. `overall_soundscape` 写跨镜环境声和总体声音变化。台词留在逐镜段落。
6. `non_diegetic_music` 写画外配乐。无配乐时写 `N/A`。

## 10 秒六段式示例

绑定图一为云若人物板，图二为大殿布局，音频一为音色。镜头一占前 4 秒，镜头二从第 4 秒接到片段结束。

```text
subject_definitions:
<Subject 1> takes her face, hairstyle, and red robe from <Picture 1>.
<Subject 2> is the crystal hall in <Picture 2>. Retain the door and couch layout.
<Audio 1> provides the voice timbre for <Subject 1> (S1).

summary:
[reference generation + audio reference] <Subject 1> hears a knock inside <Subject 2> and asks who is outside.

retention_analysis:
<Subject 1> ([Shot 1], [Shot 2]): fully_preserved - retain her face, hairstyle, and robe.
<Subject 2> ([Shot 1], [Shot 2]): fully_preserved - retain the hall layout.
<Audio 1>: reference - apply the timbre to the new spoken line.

detailed_description:
Stylized Chinese fantasy CG under cool moonlight. The frame stays free of subtitles and overlays.
[Shot 1] From beside the east pillar, frame <Subject 1> seated at screen right with both hands folded in her lap. The closed door of <Subject 2> is in the left background. One knock sounds outside. She lifts her eyes toward the door.
[Shot 2] At 00:04.000, cut to a close-up from the pillar side. Still seated, <Subject 1> looks toward the door off-screen left. Using the timbre of <Audio 1>, <Subject 1> (S1) asks, <d>[Chinese] 门外是谁？</d> She waits. The door stays closed.

overall_soundscape:
Quiet indoor room tone continues across the cut. The knock is brief and clear.

non_diegetic_music:
N/A
```

## 同场中文网页版

先将文中的图一、图二和音频一对应到实际附件标签，单段设为 10 秒。下面是自然语言写法，中文六段式则直接沿用上例的段落和标签，只翻译描述。

```text
图一参考云若的脸、发型和红嫁衣。图二参考大殿的殿门与玉榻布局。音频一只取云若的音色，由她说本段新台词。

架空仙侠3D国漫，冷蓝月光照进大殿。开场从东侧玉柱旁斜拍。云若坐在画面右侧玉榻上，双手叠在膝上。紧闭的殿门在画面左侧后景。门外响一声敲门，她抬眼望向门。

第4秒切到近景，摄影机仍在玉柱一侧。云若坐在原位，看向画外左侧的殿门，轻声问：“门外是谁？”她说完静候，门保持关闭直到片段结束。

室内环境底声跨镜延续，敲门短促清楚。中文对白口型同步，无字幕、文字叠层或背景音乐。
```

参考 [MiniMax 官方 Ref2VA 指南](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/docs/VIDEO_PROMPT_WRITING_GUIDE_ref_en.md)、[模型卡](https://huggingface.co/MiniMaxAI/MiniMax-H3)与[海螺 H3 页面](https://hailuoai.video/tools/minimax-h3)。
