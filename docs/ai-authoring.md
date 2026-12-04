# AI scene authoring workflow

1. Run python3 -m studio.capabilities to discover implemented operations and exact schemas.
2. Write a brief with required capabilities and explicitly disclose unsupported requirements.
3. Author a v2 production.json and assets.json; use stable identifiers, metres, Z-up, degrees and project-relative asset references.
4. Validate capability requirements with studio.capabilities.require_capabilities and validate the specification with python3 -m studio validate.
5. Build into a fresh output directory with python3 -m studio build, then render with python3 -m studio render. Keep native Blender files.
6. Inspect the actual preview, compare against the brief, record missing features and revise the specification. Extend the reusable engine only if the contract cannot express a necessary operation.

See benchmarks/interior for a complete minimal static scene. External agents can use this workflow without an API key. There is no bundled automatic natural-language compiler yet.

## Production director

Use python3 -m studio.director contract to discover the external-agent workflow; inspect PROJECT to validate a brief and hash its inputs; execute PROJECT to build, render and verify artifacts in a fresh numbered output directory. Optional --output specifies an unused directory. Each successful run contains run.json and review/index.html. Static frame galleries are not motion approval. No bundled prompt compiler yet.

For the primary ChatGPT/Local Commander workflow, see [External chat agent workflow](external-agent.md). Use planner import to accept agent-authored JSON without calling a model endpoint.

### Environments, annotations and animation review

Scenes optionally accept `sky` (elevation_deg, rotation_deg, strength) and
`mist` (location, size, density). Sky uses the native Blender sky texture
and sun disc; mist is a bounded homogeneous scattering volume.
Shot `annotations` accept text, world-space location and size_m; text faces
the active camera. Labels are static, not automatically attached to moving
parts. Animated director runs require FFmpeg and FFprobe; specify
`--ffmpeg /path/to/ffmpeg` if not on PATH. The director encodes H.264 MP4,
checks decoded frame count, and includes looping playback in the review.
Native scene inspection samples start, middle and end frames. This is not
continuous collision testing, perceptual motion analysis or visual approval.

See benchmarks/outdoor-ph and benchmarks/engineering-coupling for examples.
