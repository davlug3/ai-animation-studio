# AI scene authoring workflow

1. Run python3 -m studio.capabilities to discover implemented operations and exact schemas.
2. Write a brief with required capabilities and explicitly disclose unsupported requirements.
3. Author a v2 production.json and assets.json; use stable identifiers, metres, Z-up, degrees and project-relative asset references.
4. Validate capability requirements with studio.capabilities.require_capabilities and validate the specification with python3 -m studio validate.
5. Build into a fresh output directory with python3 -m studio build, then render with python3 -m studio render. Keep native Blender files.
6. Inspect the actual preview, compare against the brief, record missing features and revise the specification. Extend the reusable engine only if the contract cannot express a necessary operation.

See benchmarks/interior for a complete minimal static scene. External agents can use this workflow without an API key. There is no bundled automatic natural-language compiler yet.
