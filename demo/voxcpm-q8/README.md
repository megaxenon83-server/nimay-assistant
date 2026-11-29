# VoxCPM2 Q8_0 GGUF på Intel Arc B580 — lyttemappe

Q8_0 GGUF (llama.cpp-omni + Vulkan) mot originalen (PyTorch bf16, torch 2.15.0+xpu),
begge kjørt på samme maskin (Arc B580, i7-11700K, Windows 11) med samme 15 norske setninger.

| | Q8 GGUF | bf16 original |
|---|---|---|
| Filer | `./no01_hverdag.wav` … `./no15_sporsmal.wav` | `./bf16-b580/no01_hverdag.wav` … |
| RTF (median) | **0,648** | 1,456 |
| TTFA | 187 ms | 240–1026 ms |
| VRAM, maks (OS-dedikert) | 5 786 MB | 6 392 MB |
| RAM, arbeidssett | 1,69 GB | 10,8 GB |
| WER (nb-whisper-large, 15 setn.) | **10,66 %** | 8,90 % |
| Total lydlengde | 126,6 s | 125,0 s |

- Alle WAV-er: 48 kHz mono float32, `cfg=2.0`, `timesteps=10`, `seed=42`.
- Seed-varians: `samples/voxcpm2-q8/seed7/` har de fem første setningene med `seed=7`
  (WER 20,9 % mot 14,9 % for seed 42 — modellen er seed-følsom, uavhengig av kvantisering).
- `results.json` — alle per-setning-målinger + metode
- `asr.json` — WER/CER per setning (nb-whisper-large)
- `audio-compare.json` — varighet/RMS/peak Q8 mot bf16
- `gpu-summary.json` — VRAM/RAM/GPU-% fra sampleren
- `startup-vulkan.log` — utdrag av oppstartsloggen som viser Vulkan0/Arc B580

**Ikke lyttet ennå:** disse filene er målt, ikke vurdert av øre. Hør spesielt på
`no14_tall.wav` (Q8 leste «12. desember» som «12.12.») og `no03_humor.wav`
(der første setning faller ut i Q8-kjøringen).

Full rapport: `research/08-voxcpm2-q8-gguf.md`.
