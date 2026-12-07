# External chat agent workflow

ChatGPT or any tool-capable AI agent is the production director. Local Commander is a transport for shell commands, not a runtime dependency. Work on the user's authorized host, and use a fresh project/run directory. No model endpoint is required.

1. Read AGENTS.md and inspect repository status.
2. Discover supported capabilities and schemas with python3 -m studio.director contract. For a specific prompt use python3 -m studio.planner request "BRIEF".
3. Author one response JSON object containing brief, production and assets. Preserve the exact brief.prompt. Use stable IDs and report approximations. For large responses write JSON files in chunks on the host; keep tool command limits in mind.
4. Import using python3 -m studio.planner import "BRIEF" response.json --destination projects/NEW_PROJECT. This uses the same validator as API providers, and accepts original procedural assets only. For licensed local assets use the existing declarative authoring route, with provenance and validation.
5. Inspect with python3 -m studio.director inspect projects/NEW_PROJECT.
6. Execute with python3 -m studio.director execute projects/NEW_PROJECT. For long-running shell jobs retrieve job status until completion; do not confuse a job ID with success.
7. Read run.json and each shot's inspection.json; verify review/index.html and referenced media. Serve using python3 -m studio.editor_server. Use Local Commander read_image with the selected device and absolute path to each representative PNG under the authorized output root. Inspect the native image content (content_items in tool wrappers), not the text caption. A local URL is for the user's browser. Record concrete observed defects, separate aesthetic judgment from structural QA, and compare identical shot IDs after revision. If image access fails, ask for screenshots; never claim visual approval.
8. Author a targeted revision request, use python3 -m studio.director revise PROJECT REQUEST --destination NEW_PROJECT, then execute NEW_PROJECT --previous BASELINE_RUN. Compare and repeat as needed without overwriting accepted outputs.

Use the existing engine for all productions. Extend only where an actual capability is missing. The external agent is responsible for creative interpretation and visual decisions; structural checks alone do not establish quality.

The optional Ollama, OpenAI-compatible and command providers are separate operating modes, not prerequisites.

**Fast paths in current Reeler.**

* `python3 -m studio.pipeline creative response.json output/fresh` renders an already agent-authored `{brief,production,assets}` Blender v2 response.
* `python3 -m studio.pipeline creative-prompt --prompt "..." output/fresh --provider command|ollama|openai-compatible|chatgpt|claude ...` asks a configured provider to invent + validate supported original Blender content, then renders. Original procedural `studio.planner` route; licensed assets use `studio.director` + `blend_collection` + provenance. Fresh output.
* `python3 -m studio.pipeline assisted` + `python3 -m studio.assisted` + `reeler-assisted` + `reeler-pipeline assisted` + `/assisted` provides **separate explicitly chosen no-Blender** conversation + per-stage + per-shot external-AI prompts + returned outputs + provenance + revision + approvals for ChatGPT / Google Flow / Runway / Google Veo / other apps. No auto-driving; Google Flow no verified official API; external generated output not mislabeled Blender.
* Convenience `studio.pipeline build` remains five-title-card output, not full arbitrary scene invention.

Local Commander image access requires the host to start with --image-root pointing to the studio output directory. Native image retrieval was verified on JBL-IHO-PC014 on 2026-12-04.

## Termux execution

With Ubuntu installed in proot-distro and /usr/bin/blender present inside Ubuntu, run the same director commands from Termux. The shared runtime binds project, engine and output paths and translates them for native Blender scripts. Explicit --blender overrides the fallback. CPU execution is verified with Blender 4.0.2 on ARM64; GPU support and complete cross-version feature parity are not established.

For a failed post-render run with a saved render checkpoint, use `python -m studio.director execute PROJECT --resume RUN_DIRECTORY` with the original device. The director checks input hashes and rendered artifact hashes before repeating post-processing. Completed runs and changed inputs are rejected. This is post-render recovery, not arbitrary mid-render recovery.
