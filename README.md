# AI Drama Creator

中文 AI 漫剧创作技能包：从短篇、网文或长篇小说出发，完成正式剧本、视觉资产提取与 Seedance 或 MiniMax H3 分镜提示词；打斗场景自动使用通用或玄幻打戏知识推理。

## 技能组成

| 技能 | 用途 |
| --- | --- |
| [drama-creator](skills/drama-creator/SKILL.md) | 总控入口，串联剧本 → 资产 → 分镜，并自动路由打戏 |
| [ad-novel-to-screenplay](skills/ad-novel-to-screenplay/SKILL.md) | 小说改编，按实际篇幅组织阅读、分集与正式剧本 |
| [ad-asset-engine](skills/ad-asset-engine/SKILL.md) | 人物、场景、道具及群体资产，生图提示词与素材接线单 |
| [ad-seedance25-shot-prompts](skills/ad-seedance25-shot-prompts/SKILL.md) | 输出15秒／30秒六区块分镜提示词，声音单列，事件按连续整数秒排程 |
| [ad-storyboard-grid](skills/ad-storyboard-grid/SKILL.md) | 编写火柴人或线稿宫格生图提示词，按请求交付 PNG 和镜号对照 |
| [sd25-pe](skills/sd25-pe/SKILL.md) | 火山方舟官方 Seedance 2.5 通用提示词调优，可独立调用 |
| [ad-minimax-h3-short-prompts](skills/ad-minimax-h3-short-prompts/SKILL.md) | 海螺 H3 中文全能参考及 Ref2VA 六段式分镜 |
| [ad-combat-engine](skills/ad-combat-engine/SKILL.md) | 写实、武侠与物理动作的发力、攻防反馈、机位设计 |
| [ad-xuanhuan-engine](skills/ad-xuanhuan-engine/SKILL.md) | 玄幻术法、飞剑、法阵、法相、巨兽与大场面设计 |

自研专业技能以 `ad-` 开头，总控入口为 `drama-creator`。第三方技能 `sd25-pe` 保留官方调用名。总控使用的专业技能与总控处于同一父目录。

## 克隆安装

首次安装时，将仓库克隆到本地，再把技能链接到 Codex 技能目录。

```bash
mkdir -p ~/.agents/skills ~/.codex/skills
git clone https://github.com/mrhuangyong/ai-drama-creator.git ~/.agents/skills/ai-drama-creator
cd ~/.agents/skills/ai-drama-creator
for skill in skills/drama-creator skills/ad-* skills/sd25-pe; do
  ln -s "$PWD/$skill" "$HOME/.codex/skills/${skill##*/}"
done
```

如果目标目录已有同名技能，先检查并备份旧版本，再建立对应链接。安装后重新打开会话，使用 `$drama-creator` 启动工作流。

调优已有的 Seedance 15 秒／30 秒分镜稿时，使用 `$ad-seedance25-shot-prompts` 并附上原段落及接线单。通用提示词调优可用 `$sd25-pe`。

已按上述方式安装时，更新只需拉取仓库，软链接会指向更新后的技能文件。

```bash
git -C ~/.agents/skills/ai-drama-creator pull --ff-only
```

已安装旧版时，为新技能补建一次链接。

```bash
ln -s "$HOME/.agents/skills/ai-drama-creator/skills/sd25-pe" "$HOME/.codex/skills/sd25-pe"
ln -s "$HOME/.agents/skills/ai-drama-creator/skills/ad-storyboard-grid" "$HOME/.codex/skills/ad-storyboard-grid"
```

## 使用示例

全流程：

```text
使用 $drama-creator，将我提供的小说改编成AI漫剧，完成剧本、资产提取和 Seedance 30 秒版分镜提示词。
画风沿用3D国漫CG，保留原著人物、主线和结局。
```

从已有成果继续：

```text
使用 $drama-creator，读取已有八集剧本，从资产提取继续，最后输出 Seedance 15 秒版分镜提示词。
```

只处理一个环节：

```text
使用 $ad-asset-engine，为这个剧本提取人物、场景和道具，输出生图提示词与素材接线单。
```

未明确指定或沿用项目模型时，总控先询问选 Seedance 还是 MiniMax H3。

提取资产且需要交付生图提示词或新图时，沿用项目已确认的画风。未指定画风时可选 3D 国漫、真人写实、2D 动漫或自定义。通过总控提取资产时，未指定画幅也可以一起选横版 16:9、竖版 9:16 或自定比例。等待答复时可以先整理清单。

选择 Seedance 且没有明确指定分镜时长时会先询问15秒、30秒或两版；用户答复前可读取材料、写剧本和提资产，不先排依赖时长的镜头。单集剧本可长于30秒，最终拆成多个已确认时长的片段。

使用 MiniMax H3 时，若尚未指定分镜提示词语言，技能会询问中文或英文，并默认采用当前对话语言。

MiniMax H3 全能参考示例

```text
使用 $drama-creator，按 MiniMax H3 全能参考把这集剧本转为海螺网页中文版。用接线单核对素材，按 H3 的单段时长安排镜头。
```

## 工作流与交付约定

1. **剧本**：按实际阅读覆盖整理来源、人物、剧情与分集，再写场景、动作和对白；不把章节摘要当剧本，不为短篇硬凑集数。
2. **打戏推理与资产**：识别真实攻击、格挡、闪避或施法对抗，按戏型读取打戏规则，梳理必要武器与状态后提取资产；持剑聊天或威胁台词不会自动扩写成战斗。
3. **分镜提示词**：以生效剧本、资产及动作设计排程。Seedance 逐段交付六区块 `css` 代码块，单列声音，按连续整数秒写事件和每段结束状态，并按内部计时稿核对镜头时长和语音预算。
4. **宫格预演图（按需）**：用 `$ad-storyboard-grid` 绘制火柴人或线稿宫格。宫格如需供 Seedance 参考，则在排镜后绘制、在提示词调优前加入接线单。

人物设定图顶部居中只写角色本名，音色说明与英文标签留在图外。图片尚未生成时，引用仍为待绑定占位，不会冒称已经上传或锁定。

通用打戏与玄幻打戏推理保持原文强弱、胜负与伤亡结果；不强迫每场三轮反杀或双方受伤。混合场面共享人物、武器、空间与伤势状态，最后统一由分镜技能排镜和检查语音时长。

默认交付 Markdown 剧本、资产清单及生图提示词、接线单、分集分镜文件与完整合集。用户要求实际生成宫格图时，交付 PNG 和镜号对照。原小说在本地处理。

## 本地检查

Python 3.9及以上，无需额外Python依赖：

```bash
python3 scripts/check.py
```

检查包括技能命名、总控引用、相对链接和本地测试。检查器验证文本结构、时长或配置；原著覆盖、动作因果、角色一致性和实际出片效果仍需人工核对，不能用测试通过代替成片验证。

## 来源

资产与打戏技能由所提供的“漫剧老李 V7.5.0-SLIM”规则改造成本地独立版，保留原知识库和来源标记；详见 [来源说明](THIRD_PARTY_NOTICES.md)。本仓库不包含课程视频、原始小说、PDF课件或真实项目媒体素材。
