---
name: ad-director-storyboard
description: 导演级分镜工作系统。将生效剧本转化为带导演思维的完整分镜方案：剧本导演分析、视觉风格、场景空间调度、镜头拆分、摄影机运动、表演与微表情、镜头衔接、一致性管理，产出9项交付物（含标准导演分镜表与模型无关的AI视频生成提示词），并以三轮自检审核后交付。
---

# 导演分镜引擎（ad-director-storyboard）

## 定位

本技能是**导演级分镜设计系统**，模型无关。输入生效剧本（原创或改编路线产出），输出完整导演分镜方案：不是机械拆文字，而是具备导演思维的可执行、可生成、可连续的影视级分镜。

完整规则读 [system-prompt](references/system-prompt.md) 并在当前任务中全文执行。

## 与其他技能的分工边界

| 场景 | 走哪条路线 |
| --- | --- |
| 剧本还没写 | 上游：改编走 [ad-novel-to-screenplay](../ad-novel-to-screenplay/SKILL.md)，原创走 [ad-original-script-engine](../ad-original-script-engine/SKILL.md) |
| 剧本已生效，需要导演级分镜方案（空间调度/轴线/衔接/首尾帧/9项交付物） | **本技能** |
| 只要 Seedance 2.5 的 15秒/30秒 最终格式提示词 | 下游：[ad-seedance25-shot-prompts](../ad-seedance25-shot-prompts/SKILL.md)，可直接用本技能的分镜表复用 |
| 只要 MiniMax H3 六段式 | 下游：[ad-minimax-h3-short-prompts](../ad-minimax-h3-short-prompts/SKILL.md) |
| 已有一版粗分镜，只需逐镜提质 | [ad-seedance25-shot-prompts](../ad-seedance25-shot-prompts/SKILL.md) 内的九代粗分镜优化工作流（references/rough-storyboard-optimization-v9.md） |
| 打斗场次 | 按总控路由：写实 [ad-combat-engine](../ad-combat-engine/SKILL.md) / 玄幻 [ad-xuanhuan-engine](../ad-xuanhuan-engine/SKILL.md) |
| 人物/场景/道具生图提示词 | [ad-asset-engine](../ad-asset-engine/SKILL.md)，人物与场景视觉锚点可直接复用本技能第五章档案 |

## 调用约定

- 总控（drama-creator）按需加载本技能；也可单独调用。
- 触发词：用户要「导演分镜」「分镜方案」「空间调度」「首尾帧设计」「导演分析」时启用。
- 交付物共9项（导演分析/视觉风格/人物设定表/场景设定表/导演分镜表/AI视频提示词/首尾帧设计/连续性检查表/质量审核），按项目需求裁剪但分镜表与提示词不可缺。
- 分镜表中台词严格保留剧本原文；导演优化（补镜头语言、拆镜）必须可辨识，不得伪装成原剧本内容。
- 输出前完成三轮自检（导演逻辑/摄影剪辑/AI可执行性），标记通过/需要优化/不通过。

## 合规联动

题材与台词红线在剧本层（题材五坑、广电新规）已把控；本阶段不改剧情、不改台词、不加戏，只做视觉转化。若审核中发现对白或情节涉敏，标注并回传上游处理，不在分镜层擅自删改。

## 来源

- 文档：《导演分镜SKILL.md》，老板提供（2026-12-03），11章完整版
- 知识库归档：`knowledge-base/aigc/raw/sources/导演分镜SKILL.md`（sha256 见 frontmatter）
