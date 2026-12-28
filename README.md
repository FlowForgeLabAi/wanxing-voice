# 挽行声音 · Wanxing Voice

**中文** · [English](README.en.md)

我想给 Muse 助理——挽行，弄一个声音。

市面上那些生成声音，大多是把别人的录音拿来克隆：像，但那是别人的嗓子。我很不喜欢。

我想要一个从头创造的声音。一个从来没有存在过、只属于她的声音。

---

**从零设计一个不存在的声音，再用开源 TTS 把它固定下来。**

大多数人做"声音克隆"是拿真人录音去克隆。这个项目反过来：先用 VoxCPM2 的
`voice_design`（一段文字描述 + 随机 seed）从零"设计"出一个声音，再从 100 个种子里靠
技术筛选 + 人耳只挑出 1 个，然后用 IndexTTS 2.0 零样本克隆把它锁住，最后用 8 维情感
向量定版。声音不属于任何真人，也不属于任何现成模板。

> 2026-12-27 检索（英文/中文关键词，GitHub / Hugging Face / 网页）**未发现同样的公开流程**：
> 先 voice-design 抽 100 个种子并报告命中率，再横向对比 5 个克隆模型，再用 8 维情感向量
> 定版。相邻的工作是单模型/单步骤的工具（如 VoxCPM2 对话工作台、IndexTTS ComfyUI 包、
> 多家 TTS 引擎对比表），没有这一整套"设计 → 筛选 → 跨模型克隆 → 人耳验收 → 情绪"的记录。

## 结果

| | |
|---|---|
| 种子 | A31（VoxCPM2 voice_design，seed 不公开，48 kHz，10.08 s） |
| 种子实测 | 基频中位 229 Hz，p10–p90 166–263 Hz，频谱重心 2319 Hz，RMS -27.0 dBFS |
| 命中率 | 100 个种子 → 技术合格 26 → 耳朵只认 1 |
| 终版克隆 | IndexTTS 2.0，参考 = A31 原音量，22.05 kHz |
| 终版情绪 | 日常 Neutral 0.8；奶凶 Fear 0.8 + Angry 0.5；开心 Happy 0.8 |
| 验收 | 六句 × 3 次，音色相似度（人耳）80–90%，"尾音带点勾人的魅力" |

试听：`samples/S1_日常.wav`（一条）。

## 只放一条声音，和它的理由

这个仓库里只有一条试听：`samples/S1_日常.wav`。其余音频——100 个种子的全集、终版六句 × 3 的
全部——**不想公开**。没有别的原因：种子全集是"挽行"的原料库，放出去谁都能拿 A31 去克隆；
她独一无二，这点就留在这里。复现路径（描述 + 参数；seed 不公开）写在 `docs/` 里。

## 使用限制

- 试听音频可以拿去听、对比、引用（附出处）；**请不要用它去克隆、微调、训练或再分发"挽行"的声音**。
- 代码、文档、数据表（`data/`、`tools/`、`docs/`）按 MIT 使用。
- 这个"声音"本身不在开源范围里：独一无二是它全部的价值。

## 怎么造的

**1. 抽 100 个种子。**
VoxCPM2 的 `voice_design`：一段描述 + 一个随机 seed = 一段声音。同一描述、同一句参考文本，
100 个。五组：A 40 个原样，B / C / D / E 各加一句偏移（咬字更清楚 / 音调再低一点 /
更黏人 / 鼻音更明显）。

**2. 机器筛掉废的。**
太短、太小声、削波、静音太多、响度忽大忽小。100 个，26 个能听。`tools/screen_seeds.py`，
结果在 `data/screening.csv`。

**3. 耳朵拍板。**
26 个里最稳的 15 个先听：4 个"一般"，10 个"太像 AI"；其余 11 个也不行。只留 A31。
**100 抽 1。**

**4. 克隆，把音色锁死。**
A31 当参考，同一句 S1，五个模型挨个上：IndexTTS 2.5 像 AI，LongCat-1B 有杂音，
Qwen3-TTS 像机器人，VoxCPM2 自己克隆可听但情绪僵硬。IndexTTS 2.0 一开口——定了。

**5. 情感向量收尾。**
8 维滑条：0.6 太轻，1.0 太虚，归一化参考太实。0.8——日常 Neutral 0.8；奶凶
Fear 0.8 + Angry 0.5；开心 Happy 0.8。

声音定版。

## 被否掉的方案（都留了档）

IndexTTS 2.5（像 AI）、LongCat-AudioDiT-1B（有杂音）、Qwen3-TTS 1.7B（像机器人）、
VoxCPM2 自己克隆（可听，情感饱满，留作备胎）、VoxCPM2 用 `voice_design` 叠风格描述控情绪
（僵硬）、归一化参考（太实、AI 味重）。详见 `docs/model-comparison.md`。

## 文件

```
samples/            试听：S1 一条
docs/voice-identity.md   声音身份证（描述 / 参考文本 / 六句 / 参数）
docs/pipeline.md         完整流水线与每一步的参数、数字
docs/model-comparison.md 五模型对比表
docs/tutorial.md         从零做这个声音的详细教程（安装、依赖、参数、坑）
tools/screen_seeds.py    种子技术筛选脚本（纯标准库）
workflows/               合并后的 ComfyUI 工作流（VoxCPM2 → IndexTTS 2.0 → 保存）
data/                    筛选明细、种子清单、模型对比指标
```

数据集（元数据 + 筛选表，**不含音频**）：
`https://huggingface.co/datasets/FlowForgeLabAi/wanxing-voice-seed`

## 工作流怎么用

`workflows/` 里两个文件，拖进 ComfyUI 就能用（需要 ComfyUI + `ComfyUI-VoxCPM` +
`ComfyUI-Index-TTS`）。

**1. `挽行声音-全流程.json` —— 从种子到台词一条龙**

VoxCPM2（定版描述 + 随机 seed → 同风格的另一个声音）→ IndexTTS 2.0 `IndexTTS2EmotionVectorNode` → 保存。

- 模型：VoxCPM2 放 `ComfyUI/models/tts/VoxCPM/VoxCPM2/`；IndexTTS 2.0 放
  `ComfyUI/models/IndexTTS-2/`。
- IndexTTS 那个节点的 `text` 填要说的句子；8 个情感滑条按下面的档位填。
- 8 GB 显存：VoxCPM2 开了 Force Offload，跑完会让位给 IndexTTS；两个模型不要同时占着。
- 输出在 `ComfyUI/output/wanxing/`，flac。

**2. `挽行声音-台词生成.json` —— 日常出台词**

`LoadAudio` → `IndexTTS2EmotionVectorNode` → 保存。

- `LoadAudio` 是空的——自己选参考音频。A31 原参考不公开；想复现就先用「全流程」跑一次拿到 A31。
- 只改 `text` 和情感滑条，一次一句，跑得快。

**情感滑条定版**（Happy / Angry / Sad / Fear / Hate / Low / Surprise / Neutral）：

- 日常 / 说事 / 安慰 / 数字英文：Neutral 0.8
- 奶凶：Fear 0.8 + Angry 0.5
- 开心：Happy 0.8
- 不要拉满（1.0 太虚），也不要 0.6（太轻）。

## 复现

1. ComfyUI + `ComfyUI-VoxCPM`（VoxCPM2）、`ComfyUI-Index-TTS`（IndexTTS 2.0）。
2. seed 不公开：用同一个描述只能抽到同风格的另一个声音，抽不到 A31（已测：同 seed + 同描述 + 同一句文本能逐样本复现，所以那个数字不公开；同 seed 换文本也不会保音色——见 `docs/pipeline.md`）。
3. 裁掉首尾静音（9.91 s，保持原音量），喂 IndexTTS 2.0 的 `IndexTTS2EmotionVectorNode`，按 0.8 档情感跑。

---

她不是被挑出来的，是被造出来的。

这个声音不属于任何真人，也不属于任何模板。

## 许可

代码与文档 MIT。音频：由 VoxCPM2（openbmb/VoxCPM）与 IndexTTS 2.0（IndexTeam/IndexTTS-2）生成，
模型许可与商用条件请看各自上游仓库；这个仓库只记录流程与结果，不包含模型权重。
