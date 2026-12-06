"""Synthesize background music + whoosh SFX, duck under narration, mix to build/mix.wav."""
import json, wave, numpy as np
SR = 44100
tl = json.load(open('build/timeline.json')); DUR = tl['duration']; N = int(DUR * SR)
t = np.arange(N) / SR
rng = np.random.default_rng(7)
BPM = 112; beat = 60 / BPM; bar = beat * 4
def note(m): return 440 * 2 ** ((m - 69) / 12)
def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); acc = 0.0
    # vectorised one-pole via lfilter-like loop in chunks (numpy only)
    from itertools import accumulate
    y[0] = x[0]
    for i in range(1, len(x)): y[i] = (1 - a) * x[i] + a * y[i - 1]
    return y
def env_adsr(n, a, d, s, r_len):
    e = np.ones(n) * s
    na, nd = int(a * SR), int(d * SR)
    e[:na] = np.linspace(0, 1, na); e[na:na + nd] = np.linspace(1, s, nd)
    nr = int(r_len * SR); e[-nr:] *= np.linspace(1, 0, nr)
    return e
music = np.zeros(N); drums = np.zeros(N)
prog_ = [[60, 64, 67, 71], [55, 59, 62, 67], [57, 60, 64, 67], [53, 57, 60, 64]]   # Cmaj7 G Am F(add)
bass_ = [36, 43, 45, 41]
nbars = int(DUR / bar) + 1
for b in range(nbars):
    t0 = b * bar; ch = prog_[b % 4]
    i0 = int(t0 * SR); n = int(bar * SR)
    if i0 >= N: break
    n = min(n, N - i0); tt = np.arange(n) / SR
    # pad
    pad = sum(np.sin(2 * np.pi * note(m) * tt * (1 + d)) for m in ch for d in (-0.003, 0.003)) / 8
    pad *= env_adsr(n, 0.25, 0.3, 0.8, 0.3)
    music[i0:i0 + n] += 0.22 * pad
    # bass (8ths, pumping)
    for k in range(8):
        s0 = int(k * beat / 2 * SR); ln = int(beat / 2 * SR * 0.9)
        if s0 + ln > n: break
        x = np.arange(ln) / SR; f = note(bass_[b % 4] + (12 if k % 4 == 3 else 0))
        v = (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(4 * np.pi * f * x)) * np.exp(-x * 6)
        music[i0 + s0:i0 + s0 + ln] += 0.28 * v
    # pluck arpeggio 16ths
    pat = [0, 1, 2, 3, 2, 1, 2, 3] * 2
    for k in range(16):
        s0 = int(k * beat / 4 * SR); ln = int(0.22 * SR)
        if s0 + ln > n: break
        x = np.arange(ln) / SR; f = note(ch[pat[k]] + 12)
        v = (np.sin(2 * np.pi * f * x) + 0.25 * np.sin(6 * np.pi * f * x)) * np.exp(-x * 18)
        music[i0 + s0:i0 + s0 + ln] += 0.09 * v * (1.0 if k % 4 == 0 else 0.7)
# drums
nbeats = int(DUR / beat) + 1
for k in range(nbeats):
    s0 = int(k * beat * SR)
    if s0 >= N: break
    # kick every beat (4 on the floor)
    ln = min(int(0.3 * SR), N - s0); x = np.arange(ln) / SR
    kick = np.sin(2 * np.pi * (50 + 110 * np.exp(-x * 30)) * x) * np.exp(-x * 9)
    drums[s0:s0 + ln] += 0.55 * kick
    # clap on 2 & 4
    if k % 2 == 1:
        ln = min(int(0.18 * SR), N - s0); x = np.arange(ln) / SR
        drums[s0:s0 + ln] += 0.16 * rng.standard_normal(ln) * np.exp(-x * 22)
    # hats offbeat
    h0 = s0 + int(beat / 2 * SR); ln = min(int(0.05 * SR), N - h0)
    if ln > 0:
        x = np.arange(ln) / SR; hn = rng.standard_normal(ln); hn = np.diff(np.concatenate([[0], hn]))
        drums[h0:h0 + ln] += 0.07 * hn * np.exp(-x * 60)
bed = music + drums
# intro: drums enter after 1 bar; outro fade
bed *= np.clip(t / 0.4, 0, 1) * np.clip((DUR - t) / 1.5, 0, 1)
# narration + ducking
with wave.open('build/voice.wav') as wf:
    voice = np.frombuffer(wf.readframes(wf.getnframes()), dtype='<i2').astype(np.float64) / 32768
voice = np.pad(voice, (0, max(0, N - len(voice))))[:N]
win = int(0.05 * SR)
envv = np.sqrt(np.convolve(voice ** 2, np.ones(win) / win, mode='same'))
active = (envv > 0.02).astype(float)
# smooth the gate: fast attack, slow release
sm = np.empty(N); g = 0.0
att, rel = np.exp(-1 / (0.03 * SR)), np.exp(-1 / (0.35 * SR))
for i in range(N):
    a = att if active[i] > g else rel
    g = a * g + (1 - a) * active[i]; sm[i] = g
duck = 1 - 0.62 * sm
# whoosh SFX at each scene cut + riser at start
sfx = np.zeros(N)
for s in tl['scenes'][1:]:
    c = int(s['start'] * SR); ln = int(0.55 * SR); s0 = c - int(0.3 * SR)
    x = np.linspace(0, 1, ln); nz = rng.standard_normal(ln)
    # band-limited-ish whoosh: noise through moving lowpass approximated by mixing smoothed noise
    sm1 = np.convolve(nz, np.ones(12) / 12, mode='same'); sm2 = np.convolve(nz, np.ones(4) / 4, mode='same')
    w = (sm1 * (1 - x) + sm2 * x) * np.sin(np.pi * x) ** 2
    sfx[s0:s0 + ln] += 0.5 * w
# soft "pop" for the CTA
c = int((tl['scenes'][-1]['speechEnd'] + 0.1) * SR); ln = int(0.25 * SR); x = np.arange(ln) / SR
sfx[c:c + ln] += 0.35 * np.sin(2 * np.pi * (880 + 600 * x / 0.25) * x) * np.exp(-x * 14)
mix = 0.40 * bed * duck + 1.0 * voice + 0.45 * sfx
mix /= max(1e-9, np.abs(mix).max()) / 0.95
pcm = (mix * 32767).astype('<i2')
with wave.open('build/mix.wav', 'wb') as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())
print('ok', len(pcm) / SR)
