# 从零做一个不存在的声音 · 详细教程

参考实现：`github.com/FlowForgeLabAi/wanxing-voice`
数据（元数据 + 筛选表）：`huggingface.co/datasets/FlowForgeLabAi/wanxing-voice-seed`
实测环境：Windows 11 · RTX 5060 Laptop 8 GB · 16 GB RAM · ComfyUI 0.35.0 portable · PyTorch 2.14.0+cu130 · Python 3.13.12

## 0. 它是什么

不是克隆真人。先用 VoxCPM2 的 `voice_design`（一段文字描述 + 随机 seed）从零"设计"出一个声音，
从 100 个种子里筛 + 人耳只留 1 个，再用 IndexTTS 2.0 零样本克隆固定，最后用 8 维情感向量定版。

## 1. 环境

### 1.1 ComfyUI + 两个节点包

- ComfyUI（portable 版，自带的 `python_embeded`）
- `ComfyUI-VoxCPM`（wildminder/ComfyUI-VoxCPM）→ 放到 `ComfyUI/custom_nodes/`
  - 节点：`VoxCPM_TTS`、`VoxCPM_VoiceCloning`、`VoxCPM_AdvancedParams`、`VoxCPM_LoraTrainer`…
- `ComfyUI-Index-TTS`（chenpipi0807/ComfyUI-Index-TTS）→ 放到 `ComfyUI/custom_nodes/`
  - 节点：`IndexTTS2BaseNode`、`IndexTTS2EmotionVectorNode`、`IndexTTS2EmotionAudioNode`、`IndexTTS2EmotionTextNode`、`IndexTTS25*`…

### 1.2 模型

**VoxCPM2**（`openbmb/VoxCPM2`，约 5 GB）→ 放 `ComfyUI/models/tts/VoxCPM/VoxCPM2/`
（文件要放进 VoxCPM2 子目录：`model.safetensors`、`audiovae.pth` 等）。

**IndexTTS 2.0**（`IndexTeam/IndexTTS-2`）→ 放 `ComfyUI/models/IndexTTS-2/`：

```
bpe.model  config.yaml  feat1.pt  feat2.pt  gpt.pth  s2mel.pth  wav2vec2bert_stats.pt
qwen0.6bemo4-merge/            # 1.19 GB
semantic_codec/model.safetensors   # amphion/MaskGCT，177 MB
campplus_cn_common.bin         # funasr/campplus，27 MB
w2v-bert-2.0/                  # facebook/w2v-bert-2.0（config + 2 个权重文件）
bigvgan/                       # nvidia/bigvgan_v2_22khz_80band_256x 的权重（实测用 2.5 目录里的
                               # bigvgan_generator.pt + config.json 也能跑）
```

节点包里自带 `TTS2_download.py` 可以一键下这些（走 huggingface_hub，可切镜像）。手动下的话按上面目录摆。
`w2v-bert-2.0` 有两个 2.3 GB 的权重（`model.safetensors`、`conformer_shaw.pt`），下残缺会报
`no file named model.safetensors ...`——确认都下全。

### 1.3 Python 依赖（IndexTTS 2.0 的坑）

在 `python_embeded` 里装（用 `python_embeded\python.exe -m pip install ...`）：

```
openai-whisper      # vendored 代码里 from whisper.tokenizer import Tokenizer
modelscope
descript-audiotools # PyPI 0.7.2；会把 protobuf 降到 3.19，装完要 sudo 升级回来：
                    # pip install "protobuf>=4.25.8"（onnxruntime 要 ≥4.25）
fugashi  unidic-lite  # 分词器（unidic-lite 建轮子失败时加 --no-cache-dir 或 --no-build-isolation）
wetext  inflect       # 文本归一化（VoxCPM2 的 normalize_text 也要）
```

**transformers 5.x 的兼容补丁**：IndexTTS 2.0 的 vendored 代码 import
`transformers.generation.beam_constraints` 和 `transformers.generation.beam_search`，这两个模块
在 transformers 5.x 里被删了。从 transformers 4.57.3 的 wheel 里把这两个文件复制到
`site-packages/transformers/generation/` 即可（官方只加了两个文件，没降级 transformers）：

```
transformers/generation/beam_constraints.py
transformers/generation/beam_search.py
```

它们只依赖 `transformers.utils.logging` 和 `add_start_docstrings`，5.x 里都还在。

### 1.4 启动注意（8 GB 显存）

- 两个模型不能同时驻留：VoxCPM2 的 `force_offload` 设为 True，跑完让位给 IndexTTS；必要时调 `/free`。
- ComfyUI 的 TMP/TEMP 必须是有效目录（曾因临时目录被清导致 soundfile `System error`）。
- 启动参数：`python_embeded\python.exe -s ComfyUI\main.py --windows-standalone-build --enable-manager --disable-pinned-memory`。

## 2. 抽 100 个种子（VoxCPM2 voice_design）

- 节点：`VoxCPM_TTS`
- 参考文本（所有种子共用）：

  > 你回来啦。我刚刚把今天的事情都整理好了，你先坐一会儿，我慢慢跟你说。要是累了就先休息，不用急着回我，我在这里等你就好。

- 定版 `voice_design`：

  > 成年年轻女性，年龄 18～20 岁，声音轻而软，音量偏小但咬字清楚，不是耳语也不是气声主导。音色清亮干净、偏甜但不腻。音调中等偏高但不尖，带一点点鼻音和轻微气息感，语速偏慢，句中常有短暂停顿。语气胆小、温顺、黏人，尾音轻轻往下收。不要沙哑，不要粗声，不要甜腻夹子音，不要播音腔。

- 参数：cfg 2.0，steps 10，normalize_text False，seed 随机，force_offload；dtype auto，device cuda。
- 五组：A 40 个原样；B 20 A + "咬字更清楚、气声更少"；C 15 A + "音调再低一点、更沉稳"；
  D 15 A + "更黏人、尾音更软"；E 10 A + "鼻音更明显一点"。
- 视觉为：每 20 个一组跑一个队列，结果存 `ComfyUI/output/voxcpm2/{A..E}/`，flac。
- 耗时：100 条约 40 分钟（2999 s）。

**教训**：描述里一定要写年龄。第一版没写年龄 → 出来是老年音。**"偏甜" + 18–20 岁容易往夹子音飘**，
用"不要甜腻夹子音、不要播音腔"压住；太甜就删"偏甜"重抽。

## 3. 技术筛选

用仓库的 `tools/screen_seeds.py`（纯标准库，支持 8/16/24/32-bit PCM、float32/64 wav，flac 需系统 ffmpeg）：

```
python screen_seeds.py <放wav的文件夹>
```

阈值（`analyze()` 里）：
- 时长 < 5 s 或 > 60 s
- 峰值 < 0.05（太小声）
- 削波（|s| ≥ 0.999）占比 > 0.1%
- 静音（|s| < 0.01）占比 > 45%
- 0.5 秒窗 RMS 的标准差 > 9 dB（响度起伏大）

结果：100 → **26 合格**（A 10 / B 3 / C 7 / D 4 / E 2），明细 `screen_result.csv`。
脚本只淘汰技术废品，**不判断音色好不好听**——那一步只能靠耳朵。

## 4. 人耳选种

- 26 个合格里按响度最稳排前 15 个先听。
- 结论：前 15 里 4 个"一般"、10 个"太像 AI"；放开其余 11 个也不行。**只留下 A31**。
- A31：10.08 s，48 kHz，f0 中位 229 Hz，p10–p90 166–263 Hz，频谱重心 2319 Hz，RMS -27.0 dBFS。

## 5. 克隆（IndexTTS 2.0）+ 情感向量

- 参考：A31 裁掉首尾静音 → 9.91 s，**保持原音量**（不要归一化）。
- 节点：`IndexTTS2EmotionVectorNode`（`text` = 要说的句子，`reference_audio` = 参考音频）。
- 参数：`mode=Auto`，seed 随机，其余默认（temperature 0.8 / top_p 0.8 / top_k 30 / num_beams 3 / do_sample on）。
- 8 维情感滑条（顺序）：Happy / Angry / Sad / Fear / Hate / Low / Surprise / Neutral。
  - 日常 / 说事 / 安慰 / 数字英文：Neutral 0.8
  - 奶凶：Fear 0.8 + Angry 0.5
  - 开心：Happy 0.8
  - 0.6 太轻；1.0 太虚；归一化参考"太实、AI 味重"；参考 peak 0.35/0.55/0.75 都不如原样。
- 输出：22.05 kHz 单声道。

## 6. 用合并好的工作流

`workflows/` 里两个文件，拖进 ComfyUI 可用：

- **`挽行声音-全流程.json`**：VoxCPM2（定版描述 + 随机 seed → 同风格新声音）→ IndexTTS 2.0 情感向量 → 保存
- **`挽行声音-台词生成.json`**：`LoadAudio`（空白，自己选参考）→ IndexTTS 2.0 情感向量 → 保存

批量生成（API 方式，脚本思路）：对每个句子 POST 一个 prompt，节点 `IndexTTS2EmotionVectorNode`
的 `reference_audio` 连 `LoadAudio`，滑条按档位，`SaveAudioAdvanced` 保存 flac。
本仓库终版是六句 × 3 = 18 条，22.05 kHz，单条约 5–9 秒。

## 7. 常见坑

| 现象 | 原因/解法 |
|---|---|
| `No module named 'whisper'` | `pip install openai-whisper` |
| `No module named 'modelscope'` | `pip install modelscope` |
| `No module named 'audiotools'` | `pip install descript-audiotools`（装完把 protobuf 升回 ≥4.25） |
| `请安装 fugashi` | `pip install fugashi unidic-lite` |
| `No module named 'wetext'` | `pip install wetext inflect` |
| `No module named 'transformers.generation.beam_constraints'` | 补 beam_constraints.py / beam_search.py 两个文件 |
| soundfile `System error` | 换一个有效的 TMP/TEMP 再启动 ComfyUI |
| pip `[WinError 5] 拒绝访问 ... cache` | 加 `--no-cache-dir` |
| `no file named model.safetensors ... w2v-bert-2.0` | 权重没下全，重下 model.safetensors + conformer_shaw.pt |
| 音色像 AI / 太实 | 不要归一化参考；情感别拉满；换 IndexTTS 2.0（2.5 是另一套权重） |
| 同一 seed 换文本音色飘 | VoxCPM2 的 seed 只保同文本；跨句必须靠克隆固定 |

## 8. 参数速查

- A31：seed（不公开）、f0 229 Hz、10.08 s、48 kHz、RMS -27.0、peak 0.20
- IndexTTS 2.0：22.05 kHz，参考 9.91 s，Neutral 0.8 / Fear 0.8+Angry 0.5 / Happy 0.8
- 验收六句 + 全部参数：`docs/voice-identity.md`、`docs/pipeline.md`
