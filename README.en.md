# Wanxing Voice

**English** · [中文](README.md)

I want to give my Muse assistant — Wanxing — a voice.

Almost every generated voice out there is a clone: a copy of someone else's recording. It sounds like them — but it's their voice. I don't like it.

I want a voice built from scratch. A voice that never existed, and belongs only to her.

---

**Design a voice that does not exist, then pin it down with open-source TTS.**

Most people clone a real recording. This project goes the other way: first VoxCPM2's
`voice_design` (a text description + a random seed) designs a voice from nothing; then out of 100
seeds, technical screening + one pair of ears keeps exactly 1; then IndexTTS 2.0 zero-shot cloning
locks it; finally an 8-dim emotion vector finishes it. The voice belongs to no real person and no
stock template.

> A search on 2026-12-27 (English / Chinese keywords, GitHub / Hugging Face / the web) found no
> public precedent for the same pipeline: voice-design 100 seeds with a reported hit rate, a
> head-to-head comparison of 5 cloning models, then an 8-dim emotion vector. Neighbouring work is
> single-model / single-step tooling (VoxCPM2 dialogue workbench, IndexTTS ComfyUI packs,
> multi-engine TTS comparison tables) — not this whole design → screen → cross-model clone →
> ear acceptance → emotion record.

## Result

| | |
|---|---|
| Seed | A31 (VoxCPM2 `voice_design`, seed withheld, 48 kHz, 10.08 s) |
| Seed measurements | f0 median 229 Hz, p10–p90 166–263 Hz, spectral centroid 2319 Hz, RMS -27.0 dBFS |
| Hit rate | 100 seeds → 26 technically valid → 1 kept by ear |
| Final clone | IndexTTS 2.0, reference = A31 at original level, 22.05 kHz |
| Final emotion | daily Neutral 0.8; pouty-anger Fear 0.8 + Angry 0.5; happy Happy 0.8 |
| Acceptance | 6 sentences × 3, similarity by ear 80–90%, "the tail has a charming pull" |

Trial: `samples/S1_日常.wav` (one clip).

## Only one clip, and the reason

This repo contains exactly one trial clip: `samples/S1_日常.wav`. Everything else — the full
100-seed pool and all six × 3 final clips — is **deliberately not published**. No other reason:
the seed pool is Wanxing's raw material; publish it and anyone can clone A31. She is unique, and
that is where it stays. The reproduction path (description + parameters; seed withheld) is in `docs/`.

## Usage restrictions

- The trial clip may be listened to, compared and quoted (with credit); **please do not use it to
  clone, fine-tune, train or redistribute Wanxing's voice**.
- Code, docs and data tables (`data/`, `tools/`, `docs/`) are MIT.
- The voice itself is not open-source: uniqueness is its entire value.

## How it was made

**1. Draw 100 seeds.**
VoxCPM2 `voice_design`: a description + a random seed = a voice. Same description, same reference
text, 100 times. Five groups: A 40 as-is; B / C / D / E each add one phrase (clearer articulation /
lower pitch / clingier / more nasal).

**2. The machine filters the junk.**
Too short, too quiet, clipping, too much silence, unstable loudness. 100 in, 26 usable.
`tools/screen_seeds.py`, results in `data/screening.csv`.

**3. Ears decide.**
Of the 26, the 15 most stable were heard first: 4 "so-so", 10 "too AI"; the other 11 didn't work
either. Only A31 remained. **100 → 1.**

**4. Cloning, to lock the timbre.**
With A31 as reference and the same S1 sentence, five models took turns: IndexTTS 2.5 sounds AI,
LongCat-1B is noisy, Qwen3-TTS sounds robotic, VoxCPM2's own clone is listenable but emotionally
stiff. IndexTTS 2.0 opened its mouth — decided.

**5. Emotion vector to finish.**
8 sliders: 0.6 too light, 1.0 too hollow, normalised reference too solid. 0.8 — daily Neutral 0.8;
pouty-anger Fear 0.8 + Angry 0.5; happy Happy 0.8.

Voice locked.

## Rejected paths (all on record)

IndexTTS 2.5 (AI), LongCat-AudioDiT-1B (noisy), Qwen3-TTS 1.7B (robotic), VoxCPM2 self-clone
(listenable, emotionally full, kept as backup), VoxCPM2 style description as emotion control
(stiff), normalised reference (too solid, AI-ish). See `docs/model-comparison.md`.

## Files

```
samples/             one trial clip: S1
docs/voice-identity.md   the voice ID (description / reference text / six sentences / params)
docs/pipeline.md         full pipeline with per-step parameters and numbers
docs/model-comparison.md head-to-head of five cloning models
docs/tutorial.md         step-by-step guide: install, deps, params, gotchas
tools/screen_seeds.py    technical seed screening (stdlib only)
workflows/               merged ComfyUI workflows (VoxCPM2 → IndexTTS 2.0 → save)
data/                    screening results, seed manifest, model metrics
```

Dataset (metadata + screening table, **no audio**):
`https://huggingface.co/datasets/FlowForgeLabAi/wanxing-voice-seed`

## Using the workflows

Drop either JSON from `workflows/` into ComfyUI (needs ComfyUI + `ComfyUI-VoxCPM` +
`ComfyUI-Index-TTS`).

**1. `挽行声音-全流程.json` — seed to line in one graph**

VoxCPM2 (final description + random seed → a new voice of the same style) → IndexTTS 2.0 `IndexTTS2EmotionVectorNode`
→ save.

- Models: VoxCPM2 under `ComfyUI/models/tts/VoxCPM/VoxCPM2/`; IndexTTS 2.0 under
  `ComfyUI/models/IndexTTS-2/`.
- Fill the IndexTTS node's `text` with the sentence to speak; set the 8 emotion sliders to the
  presets below.
- 8 GB VRAM: VoxCPM2 has Force Offload on, so it hands the GPU over to IndexTTS after it runs; do
  not keep both loaded at once.
- Output: `ComfyUI/output/wanxing/`, flac.

**2. `挽行声音-台词生成.json` — daily line generation**

`LoadAudio` → `IndexTTS2EmotionVectorNode` → save.

- `LoadAudio` is left empty — pick your own reference audio. The original A31 reference is not
  published; run the full workflow once to get A31 if you want to reproduce it.
- Only `text` and the emotion sliders are meant to be changed; one sentence per run.

**Emotion presets** (Happy / Angry / Sad / Fear / Hate / Low / Surprise / Neutral):

- daily / factual / comforting / numbers: Neutral 0.8
- pouty-anger: Fear 0.8 + Angry 0.5
- happy: Happy 0.8
- do not max out (1.0 is too hollow), and do not use 0.6 (too light).

## Reproduce

1. ComfyUI + `ComfyUI-VoxCPM` (VoxCPM2) and `ComfyUI-Index-TTS` (IndexTTS 2.0).
2. The seed is withheld: the same description only draws another voice of the same style, not A31
   (measured: the same seed + description + text reproduces A31 sample-for-sample, which is why the
   number is not published; a different text does **not** keep the timbre — see `docs/pipeline.md`).
3. Trim leading/trailing silence (9.91 s, keep the original level), feed IndexTTS 2.0's
   `IndexTTS2EmotionVectorNode` at the 0.8 emotional presets.

---

She was not picked. She was made.

This voice belongs to no real person, and to no template.

## License

Code and docs MIT. Audio generated by VoxCPM2 (openbmb/VoxCPM) and IndexTTS 2.0
(IndexTeam/IndexTTS-2); see the upstream repos for model weights and commercial terms. This repo
records the process and results only and contains no model weights.
