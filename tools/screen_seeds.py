#!/usr/bin/env python3
"""挽行声音种子第一轮自动筛：只淘汰技术废品，不判断音色好不好听。
用法: python screen_seeds.py <放wav的文件夹>
输出: 同文件夹下 screen_result.csv，并打印建议先听的名单。
支持 WAV: 8/16/24/32-bit PCM、32/64-bit float（含 WAVE_FORMAT_EXTENSIBLE）。
TTS/ComfyUI 常见输出就是 float32 wav，旧版只认 16-bit 会把它们全标 skip。
只用标准库，不用装任何包。
"""
import csv, math, struct, sys
from pathlib import Path

def read_wav(p: Path):
    """返回 (单声道样本列表[-1,1], 采样率, 格式说明)。读不了抛 ValueError。"""
    data = p.read_bytes()
    if len(data) < 44 or data[:4] != b'RIFF' or data[8:12] != b'WAVE':
        raise ValueError('不是 RIFF/WAVE 文件')
    fmt = None
    raw = None
    pos = 12
    while pos + 8 <= len(data):
        cid = data[pos:pos+4]
        size = struct.unpack_from('<I', data, pos+4)[0]
        body = data[pos+8:pos+8+size]
        if cid == b'fmt ':
            fmt = body
        elif cid == b'data':
            raw = body
        pos += 8 + size + (size % 2)  # chunk 按偶数字节对齐
    if fmt is None or raw is None or len(fmt) < 16:
        raise ValueError('缺 fmt 或 data chunk')
    audio_fmt, ch, sr = struct.unpack_from('<HHI', fmt, 0)
    bits = struct.unpack_from('<H', fmt, 14)[0]
    if audio_fmt == 0xFFFE and len(fmt) >= 40:  # extensible: 真格式在 SubFormat GUID 头两字节
        audio_fmt = struct.unpack_from('<H', fmt, 24)[0]
    if ch < 1 or sr < 1:
        raise ValueError(f'声道/采样率异常 ch={ch} sr={sr}')

    if audio_fmt == 3:  # IEEE float
        if bits == 32:
            vals = struct.unpack('<%df' % (len(raw)//4), raw[:len(raw)//4*4])
        elif bits == 64:
            vals = struct.unpack('<%dd' % (len(raw)//8), raw[:len(raw)//8*8])
        else:
            raise ValueError(f'不支持的 float 位深 {bits}')
        label = f'float{bits}'
    elif audio_fmt == 1:  # PCM int
        if bits == 8:  # 8-bit 是无符号，中心 128
            vals = tuple((b - 128) / 128 for b in raw)
        elif bits == 16:
            vals = tuple(s / 32768 for s in struct.unpack('<%dh' % (len(raw)//2), raw[:len(raw)//2*2]))
        elif bits == 24:
            out = []
            for i in range(0, len(raw) - 2, 3):
                v = raw[i] | (raw[i+1] << 8) | (raw[i+2] << 16)
                if v >= 1 << 23:
                    v -= 1 << 24
                out.append(v / 8388608)
            vals = tuple(out)
        elif bits == 32:
            vals = tuple(s / 2147483648 for s in struct.unpack('<%di' % (len(raw)//4), raw[:len(raw)//4*4]))
        else:
            raise ValueError(f'不支持的 PCM 位深 {bits}')
        label = f'pcm{bits}'
    else:
        raise ValueError(f'不支持的 WAV 格式码 {audio_fmt}（如 mp3/flac 请先转 wav）')

    if ch > 1:  # 下混单声道
        vals = tuple(sum(vals[i:i+ch]) / ch for i in range(0, len(vals) - ch + 1, ch))
    return vals, sr, label

def analyze(p: Path):
    try:
        samples, sr, label = read_wav(p)
    except Exception as e:
        return dict(file=p.name, verdict='skip', reason=f'读不了: {e}', fmt='')
    if not samples:
        return dict(file=p.name, verdict='drop', reason='空音频', fmt=label)
    dur = len(samples) / sr
    peak = max(abs(s) for s in samples)
    rms = math.sqrt(sum(s*s for s in samples) / len(samples))
    clip_ratio = sum(1 for s in samples if abs(s) >= 0.999) / len(samples)
    win = max(1, sr // 2); levels = []
    for i in range(0, len(samples) - win + 1, win):
        seg = samples[i:i+win]
        r = math.sqrt(sum(s*s for s in seg) / len(seg))
        if r > 1e-4:
            levels.append(20 * math.log10(r))
    if len(levels) > 1:
        m = sum(levels) / len(levels)
        loud_std = math.sqrt(sum((x-m)**2 for x in levels) / len(levels))
    else:
        loud_std = 0.0
    silence = sum(1 for s in samples if abs(s) < 0.01) / len(samples)  # <-40dB
    reasons = []
    if dur < 5: reasons.append(f'太短{dur:.1f}s')
    if dur > 60: reasons.append(f'太长{dur:.1f}s')
    if peak < 0.05: reasons.append('整体太小声')
    if clip_ratio > 0.001: reasons.append(f'削波{clip_ratio*100:.2f}%')
    if silence > 0.45: reasons.append(f'静音占比{silence*100:.0f}%')
    if loud_std > 9: reasons.append(f'响度起伏大(std {loud_std:.1f}dB)')
    verdict = 'drop' if reasons else 'keep'
    return dict(file=p.name, verdict=verdict, fmt=label,
                reason=';'.join(reasons) or '技术合格，待听音色',
                dur_s=round(dur, 2), peak=round(peak, 3),
                rms_db=round(20*math.log10(rms), 1) if rms else -99,
                clip_pct=round(clip_ratio*100, 3), silence_pct=round(silence*100, 1),
                loud_std_db=round(loud_std, 2))

def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
    files = sorted({*folder.glob('*.wav'), *folder.glob('*.WAV')})
    if not files:
        print(f'{folder} 里没有 wav'); return
    rows = [analyze(f) for f in files]
    out = folder / 'screen_result.csv'
    keys = ['file', 'verdict', 'fmt', 'reason', 'dur_s', 'peak', 'rms_db',
            'clip_pct', 'silence_pct', 'loud_std_db']
    with out.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction='ignore')
        w.writeheader(); w.writerows(rows)
    keep = [r for r in rows if r['verdict'] == 'keep']
    print(f"共 {len(rows)} 个，技术合格 {len(keep)} 个，淘汰/跳过 {len(rows)-len(keep)} 个。明细: {out}")
    print('先听这些（合格里响度最稳的排前面，最多15个）:')
    for r in sorted(keep, key=lambda x: x.get('loud_std_db', 99))[:15]:
        print(f"  {r['file']}  {r['dur_s']}s  {r['fmt']}  响度起伏{r['loud_std_db']}dB")

if __name__ == '__main__':
    main()
