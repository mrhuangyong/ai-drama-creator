# 来源说明

本技能包包含以下创作与改造来源：

- `ad-novel-to-screenplay`：根据用户提供的短剧创作课件、拆文案例与剧本格式要求整理的小说改编技能。
- `ad-seedance25-shot-prompts`：根据用户提供的 Seedance 提示词材料、15秒／30秒要求及自然语言分镜案例整理。其[内置调优规则](skills/ad-seedance25-shot-prompts/references/sd25-prompt-optimization.md)参考了下列官方技能的素材绑定、关键帧、宫格、动作和声音规则，按本包分镜格式适配。
- `sd25-pe`：来自火山方舟的 Seedance 2.5 Prompt Optimizer 0.1.1，经官方索引 SHA-256 校验。包内副本移除了首次调用时执行的自动更新节，调优正文沿用上游。见[官方指南](https://ai.volcengine.com/docs/ark-aihub/2646944?lang=zh#skill)和[上游发布包](https://arkdocs.tos-cn-beijing.volces.com/skills/artifacts/video-generation/sd25-pe/0.1.1/sd25-pe-0.1.1.zip)。
- `ad-asset-engine`：以用户提供的“漫剧老李 V7.5.0-SLIM”资产规则为基础，补齐独立接收、素材状态、人物四格与顶部姓名、场景母版／九宫格、道具与群体、素材接线及本地检查。
- `ad-combat-engine` 与 `ad-xuanhuan-engine`：以用户提供的“漫剧老李 V7.5.0-SLIM”打戏规则为基础，保留动作、摄影、元素与尺度知识，内置所需补充库，移除外部总控依赖；两个技能均可单独使用。
- `drama-creator`：为本地六技能包新增的工作流入口、阶段交接和打戏路由。

规则库中保留的历史案例、测试记录和旧编号属于来源资料，不表示本仓库验证了同样的成片效果或实现了旧检查器。第三方材料的权利归原权利人所有，本文件仅记录来源，不额外授予其许可。
