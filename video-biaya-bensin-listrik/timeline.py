"""Build the 60 s timeline: split narration into 8 paragraphs, insert pauses,
write timeline.json (for the renderer) and voice.wav (re-timed narration)."""
import json, subprocess, numpy as np
SR = 44100
words = []
for line in open('words.txt'):
    w, s, e = line.split(); words.append([w, float(s), float(e)])
starts = ['Isi', 'Anggap', 'Mobil', 'Mobil', 'Artinya,', 'Kamu', 'Tipsnya:', 'Mau']
# paragraph start indexes (first occurrence in order)
idx, k = [], 0
for i, (w, s, e) in enumerate(words):
    if k < len(starts) and w == starts[k] and (not idx or i > idx[-1]):
        idx.append(i); k += 1
assert len(idx) == 8, idx
idx.append(len(words))
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'build/narasi.mp3', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                     capture_output=True, check=True).stdout
audio = np.frombuffer(raw, dtype=np.float32)
LEAD, GAP, TOTAL = 0.4, 0.4, 60.0
out = np.zeros(int(TOTAL * SR), dtype=np.float32)
scenes, cursor = [], LEAD
for p in range(8):
    ws = words[idx[p]:idx[p + 1]]
    # cut points: midway into surrounding silence
    a = 0.0 if p == 0 else (words[idx[p] - 1][2] + ws[0][1]) / 2
    b = len(audio) / SR if p == 7 else (ws[-1][2] + words[idx[p + 1]][1]) / 2
    seg = audio[int(a * SR):int(b * SR)].copy()
    f = int(0.012 * SR); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    off = cursor - a
    o = int(cursor * SR); out[o:o + len(seg)] += seg
    scene_start = 0.0 if p == 0 else cursor - 0.35
    scenes.append({'start': round(scene_start, 3),
                   'speechStart': round(ws[0][1] + off, 3), 'speechEnd': round(ws[-1][2] + off, 3),
                   'words': [[w, round(s + off, 3), round(e + off, 3)] for w, s, e in ws]})
    cursor += (b - a) + GAP
for i, s in enumerate(scenes):
    s['end'] = scenes[i + 1]['start'] if i < 7 else TOTAL
print('narration ends at', scenes[-1]['speechEnd'])
for s in scenes: print(s['start'], s['end'], s['words'][0][0])
json.dump({'duration': TOTAL, 'scenes': scenes}, open('build/timeline.json', 'w'), indent=1)
import wave
pcm = (np.clip(out, -1, 1) * 32767).astype('<i2')
with wave.open('build/voice.wav', 'wb') as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())
