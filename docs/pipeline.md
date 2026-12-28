# 流水线（2026-12-25 ~ 12-27）

环境：Windows 11，RTX 5060 Laptop 8 GB，16 GB RAM，ComfyUI 0.35.0，Python 3.13（ComfyUI 自带
`python_embeded`），PyTorch 2.14.0+cu130，transformers 5.17.0。全程开源模型，本地推理。

## 1. 种子抽卡（VoxCPM2）

- 节点：ComfyUI-VoxCPM（wildminder）的 `VoxCPM_TTS`，`voice_design` 填描述，`text` 填参考文本。
- 参考文本（100 个全读同一句）：

  > 你回来啦。我刚刚把今天的事情都整理好了，你先坐一会儿，我慢慢跟你说。要是累了就先休息，不用急着回我，我在这里等你就好。

- 五组描述：A 40 个用定版；B 20 个 A + "咬字更清楚、气声更少"；C 15 个 A + "音调再低一点、更沉稳"；
  D 15 个 A + "更黏人、尾音更软"；E 10 个 A + "鼻音更明显一点"。
- 参数：cfg 2.0、steps 10、normalize_text False、seed 随机、force_offload False、dtype auto。
- 输出：`ComfyUI/output/voxcpm2/{A..E}/`，100 个 flac，48 kHz；合计 19.5 分钟音频。
- 耗时：约 40 分钟（2999 s）。

教训：第一版描述没写年龄，生成了老年音。年龄（18–20 岁）必须写进描述；"偏甜"+"18–20 岁"容易往
夹子音飘，要靠"不要甜腻夹子音、不要播音腔"压住。

## 2. 技术筛选（`tools/screen_seeds.py`）

- 只看技术废品：<5 s / >60 s、峰值 <0.05、削波 >0.1%、静音 >45%、响度起伏（0.5 s RMS 标准差）>9 dB。
- 结果：100 → **26 合格**（A 10 / B 3 / C 7 / D 4 / E 2）。淘汰 74：响度起伏大、静音占比高为主。
- 明细：`data/screening.csv`。

## 3. 选种（人耳）

- 从 26 合格里按响度最稳排了前 15 给耳朵听，再放开到其余 11 个。
- 结论：**只有 A31** 被留；前 15 里 4 个"一般"，10 个"太像 AI"；其余 11 个"都不如"。
- A31：10.08 s，48 kHz，f0 中位 229 Hz，p10–p90 166–263 Hz，频谱重心 2319 Hz，RMS -27.0 dBFS。

## 4. 克隆模型对比（同一参考 A31，同一句 S1）

| 模型 | 采样率 | S1 时长 | f0 中位 | 人耳结论 |
|---|---|---|---|---|
| IndexTTS 2.5 Base | 22.05 kHz | 4.91–5.03 s | 222–224 Hz | 像 AI；否决 |
| LongCat-AudioDiT-1B | 24 kHz | 5.63 s | 223–227 Hz | 有杂音、一般；否决 |
| Qwen3-TTS 1.7B VoiceClone | 24 kHz | 4.48–4.67 s | 217–226 Hz | 像机器人；否决 |
| VoxCPM2 自己克隆 | 48 kHz | 6.40 s | 265 Hz | 可听、情感饱满；备胎 |
| **IndexTTS 2.0** | 22.05 kHz | 5.14–5.36 s | 211–223 Hz | **顶级，尾音带点勾人的魅力；定版** |

细表和频谱平坦度/RMS 见 `data/model_comparison.csv`、`docs/model-comparison.md`。

关键发现：
- 不是音高的问题——五个模型的 f0 中位都在 211–227 Hz（A31 是 229）；听感差异在音色/质感
  （频谱平坦度、噪声、共振峰）。
- IndexTTS 2.5 和 2.0 是完全不同的两套权重（gpt 3.26 vs 3.48 GB、s2mel 0.40 vs 1.20 GB，
  2.5 还有独立 codec.pth）；社区盲听榜里 IndexTTS-2（2.0）排第 3，2.5 不在榜。
- 同 seed + 同描述换文本，VoxCPM2 不保音色（S1 上 f0 285 Hz vs A31 229 Hz），所以必须克隆锁音色。

## 5. 情感向量（IndexTTS 2.0 `IndexTTS2EmotionVectorNode`）

8 维滑条：Happy / Angry / Sad / Fear / Hate / Low / Surprise / Neutral。节点内部会乘以一组
bias 并把总权重截到 0.8，所以 0.6 档实际只有约 0.27–0.61 的"替换量"，1.0 档才接近满。

- 0.6 档（Neutral 0.6 / Fear 0.5 + Angry 0.3 / Happy 0.6）：变化太小。
- 1.0 档（原始参考）：太虚。
- 归一化参考（peak 0.95）+ 1.0 档：太实、AI 味重。
- 参考 peak 0.35 / 0.55 / 0.75 梯度：都不如原参考，原参考更"魅"。
- **0.8 档（原始参考）：定版**——日常 Neutral 0.8 / 奶凶 Fear 0.8 + Angry 0.5 / 开心 Happy 0.8。

结论：这条声音的"魅"来自 A31 本身（轻、软、带一点气和鼻音）和原始参考响度；情感向量只加
一点点（0.8 档），不要拉满、不要归一化参考。声线"太实"反而 AI 味更明显。

## 6. 终版六句 × 3

- 18 条全部成功（`indextts2_final_wav/`，22.05 kHz）。
- 时长：S1 4.78–5.27 s / S2 8.42–8.56 / S3 6.14–6.39 / S4 6.28–6.75 / S5 5.19–5.99 / S6 7.02–8.08。
- 试听：`samples/S1_日常.wav` 一条；全部 18 条与 100 个种子音频不公开。

## 产物清单（本机）

```
ComfyUI\output\voxcpm2\{A..E}\*.flac        100 个种子
ComfyUI\output\voxcpm2_wav\screen_result.csv 筛选明细
ComfyUI\input\wanxing_ref_A31.wav            参考（裁首尾静音 9.91 s）
ComfyUI\output\voxcpm2_wav\A_31_...wav       种子音频
ComfyUI\output\indextts2_wav\                IndexTTS 2.0 九句验证三条（S1×3）
ComfyUI\output\indextts2_full_wav\           IndexTTS 2.0 六句 ×3（无情感，07b）
ComfyUI\output\indextts2_final_wav\          终版六句 ×3（情感 0.8）
ComfyUI\output\听一下\                       所有对比组的耳测目录
文档\挽行声音身份证\ / .zip                  声音身份证
```

## 可复现性说明

- 种子 A31 来自 VoxCPM2 + 上述描述（seed 不公开）；同一 seed 换文本不保音色（已测）。
- IndexTTS 2.0 用随机 seed，同一参数多次生成的音色稳定（六句 ×3 已验证），但不是逐样本可复现。
- 所有"像不像人"的结论来自人耳；量化指标只用于解释差异（f0、频谱平坦度、RMS）。
- 未公开：73 句日常台词库（私人内容，不在本次发布里）。

## 许可

代码/文档 MIT；音频由 VoxCPM2 与 IndexTTS 2.0 生成，模型许可见各自上游仓库。
