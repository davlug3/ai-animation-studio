# AI Animation Studio

Local-first, provider-independent Blender production pipeline.

## Quick start
Install Python 3.10+ and Blender. No Python packages are required for the demo.

```sh
python -m studio validate projects/demo/production.json
python -m studio build projects/demo/production.json --blender blender
python -m studio render projects/demo/production.json --blender blender
```
Use `--blender /path/to/blender` (Windows executable paths also supported on Windows). WSL users invoking Windows Blender need paths accessible to Windows and a native Windows Python invocation, or use native Linux Blender. `--device CPU`, `CUDA`, or `OPTIX` selects Cycles execution; unsupported GPU configurations fail rather than silently falling back. Each shot is a separate .blend file; existing rendered frames are retained. Use a fresh output directory after scene changes (automatic content fingerprint invalidation is not implemented).

Demo: two shots of a geometric robot in a studio. It demonstrates reusable geometry, lighting, camera animation and headless rendering, not finished film-quality acting. Voice generation, facial animation, motion retargeting, asset management, audio mixing and timeline export are planned interfaces, not implemented features.

Colab is optional: open notebooks/production.ipynb, mount Drive if desired, install Blender, and invoke the same commands. Keep assets and outputs on persistent storage to survive session termination. Use Git for code and small specifications; do not commit large assets or renders.
