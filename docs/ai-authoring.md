# AI scene authoring workflow

1. Run python3 -m studio.capabilities to discover implemented operations and exact schemas.
2. Write a brief with required capabilities and explicitly disclose unsupported requirements.
3. Author a v2 production.json and assets.json; use stable identifiers, metres, Z-up, degrees and project-relative asset references.
4. Validate capability requirements with studio.capabilities.require_capabilities and validate the specification with python3 -m studio validate.
5. Build into a fresh output directory with python3 -m studio build, then render with python3 -m studio render. Keep native Blender files.
6. Inspect the actual preview, compare against the brief, record missing features and revise the specification. Extend the reusable engine only if the contract cannot express a necessary operation.

See benchmarks/interior for a complete minimal static scene. External agents can use this workflow without an API key.

**Prompt compilation choices.** `studio.director` itself has no bundled model; external agents author validated JSON. `studio.pipeline creative response.json output/fresh` renders agent-authored output. `studio.pipeline creative-prompt --prompt ... output/fresh --provider ...` can invoke optional `command`, `ollama`, `openai-compatible`, `chatgpt`, `claude` providers through `studio.planner`. `render_creative_prompt` uses `studio.planner.compile_project`. No generated video substitute. `assisted` mode offers no-Blender external-AI handoffs.

## Production director

Use python3 -m studio.director contract to discover the external-agent workflow; inspect PROJECT to validate a brief and hash its inputs; execute PROJECT to build, render and verify artifacts in a fresh numbered output directory. Optional `--output`. Each successful run contains `run.json`, rendered artifacts, inspection + `review/index.html`. Static frame galleries are not motion approval. `studio.director` has no bundled model; agents/providers author validated plans. **Other entrypoints:** `studio.pipeline creative`, `creative-prompt`, `render_creative_prompt`, `render_creative_response`, `assisted`. `creative-prompt` uses `studio.planner`. Revise into fresh outputs preserving accepted outputs + checking `--previous`.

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

### Asset provenance, terrain scattering and production QA

Optional project-root provenance.json (version 1, files array) records
path, source, author, license and sha256 for external collection and map
files. The director verifies every supplied entry and coverage of all
referenced external files. Missing manifests are reported, not implicitly
verified; quality.json may require_provenance. License assertions are not
independent legal verification. Use authorized assets only.

Scene scatter batches reference an explicit terrain instance and specify
bounds, seed, count, lod (asset and max_distance_m), optional spacing_m,
max_slope_deg, rectangular exclude zones, scale_range and lod_origin.
Native raycasts place instances on the uppermost surface. LOD is static,
not automatically updated with camera motion; count must be satisfiable.
Collection terrain itself is not supported.

Optional quality.json version 1 has a shots dictionary of per-shot policies:
objects (root object names), collision_pairs, max_speed_m_s,
overlap_tolerance_m and reject_overlap. Every integer frame is evaluated;
reports are linked from the review. Overlap candidates use world AABBs,
not exact mesh collision or swept-volume analysis. Speed is translational,
not a full perceptual motion measure. Policies should select pairs with
meaningful non-contact expectations. Visual approval remains separate.
