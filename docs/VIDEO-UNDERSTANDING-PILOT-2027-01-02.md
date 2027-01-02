# Open-model video understanding pilot (2027-01-02) - branch vlm-pilot, not production

Free GitHub runner (4 CPU, 16 GB, no GPU), $0. Licensed Wikimedia Commons videos only; licence re-checked before download;
media deleted after analysis. First 120 s of each video.

| Layer | Model (licence) | Result |
|---|---|---|
| Vision, shot by shot | Qwen2.5-VL-7B-Instruct Q4 (Apache-2.0) via llama.cpp b13895 | Works. 14 shots/video, 66-95 s per shot, ~18 min per video. Mostly accurate (checked against the frames); errors: OCR slips ("kum"), a drawn still called "vector animation", a round white character called a "ghost". |
| Words and timing | faster-whisper small (MIT) | Accurate on narration (Psych2Go 196 wpm, engineerguy 164 wpm). Misses sung lyrics (kids' song: 6 words found). |
| Music / effects / voice tone | CLAP larger_clap_music_and_speech (Apache-2.0), zero-shot | Weak. "whoosh transition sound" wins almost every window on talking videos (likely false); music labels low-confidence. Treat as a hint only. |
| Whole-video synthesis | the same Qwen 7B, text only | Too generic; still states things the evidence does not show. Not good enough to feed writers directly. |

Excluded: Qwen2.5-VL-3B - Qwen Research Licence (non-commercial), despite the Apache tag on the GGUF copy.
VideoLLaMA3 (Apache-2.0) needs transformers + CUDA/flash-attention in its official code; not tried on CPU.

Per-video results: artifact `vlm-pilot` of run 53234771781 (14 days). Shot answers kept in tests/live/pilot_shots/.
