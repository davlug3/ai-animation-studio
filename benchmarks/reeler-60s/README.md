# Reeler 60-second benchmark

A reusable low-resolution D3-style benchmark. It is generated reproducibly from
`studio.reel.compile_reel`; no generated render output is committed.

* Target preview: 60 seconds, 24 fps, 1440 frames, 480x270, 1 sample.
* Five shots, 12 seconds each.
* Native Blender scenes, captions/audio are covered by the reel pipeline; this
  low-resolution scaffold tests exact frame count and shot representation.
* Visual approval and production-quality D5/D6 checks remain separate.

Reproduce planning files:

```sh
python3 -m studio validate benchmarks/reeler-60s/production.json
python3 -m studio render benchmarks/reeler-60s/production.json \
  --output output/reeler-60s-preview --blender blender --device CPU
```

Check exact frame count:

```sh
ffprobe -v error -count_frames -select_streams v:0 \
  -show_entries stream=nb_read_frames,nb_frames,duration,r_frame_rate \
  -of json output/reeler-60s-preview/beat_hook/preview.mp4
```

`studio render` writes per-shot PNG frames. Use `studio.reel` or `studio.pipeline`
for master assembly, captions and audio; this benchmark intentionally verifies
native frame production first. Full audio/caption synchronization and unrelated
second-brief reuse are separate gates.