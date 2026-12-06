# Video Reels: Keunggulan Mobil Listrik vs Mobil Bensin

Video animasi 2D vertikal (1080×1920, 30 fps, 60 detik) untuk Reels/TikTok/Shorts.

**Hasil akhir:** `mobil-listrik-vs-bensin-reels.mp4`

## Isi video
| Waktu | Adegan |
|---|---|
| 0–5 dtk | Hook: Mobil Listrik VS Mobil Bensin |
| 5–15 dtk | 1. Lebih hemat (±Rp200/km vs ±Rp850/km) |
| 15–22 dtk | 2. Nol emisi gas buang |
| 22–31 dtk | 3. Perawatan murah (tanpa ganti oli, busi, filter bensin) |
| 31–39 dtk | 4. Akselerasi instan (torsi penuh sejak awal) |
| 39–45 dtk | 5. Senyap & nyaman |
| 45–53 dtk | 6. Banyak insentif (bebas ganjil-genap Jakarta, pajak lebih ringan) |
| 53–60 dtk | Rangkuman + ajakan Follow |

Narasi: ElevenLabs (suara "Jeffry", bahasa Indonesia). Musik latar & efek suara disintesis sendiri (bebas hak cipta).

## Cara membuat ulang
```bash
python3 timeline.py      # potong narasi per kalimat, susun timeline 60 dtk -> build/timeline.json, build/voice.wav
python3 audio.py         # musik + SFX + ducking -> build/mix.wav
node render.js video     # render animasi canvas (Playwright) -> build/frames.mp4
ffmpeg -i build/frames.mp4 -i build/mix.wav -c:v copy -c:a aac -b:a 192k -af loudnorm=I=-14:TP=-1.5 -shortest mobil-listrik-vs-bensin-reels.mp4
```
Pratinjau langsung di browser: buka `animasi.html?play` lewat server lokal (mis. `python3 -m http.server`).
Ubah teks/warna/adegan di `animasi.html` (fungsi `scene0` … `scene7`).
