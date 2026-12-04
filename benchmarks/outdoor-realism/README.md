# Woodland realism benchmark

Rebuild from a clean checkout:

    python3 scripts/setup_realism_assets.py
    python3 scripts/create_realism_scene.py
    python3 -m studio.director execute benchmarks/outdoor-realism

Requires Blender, Python and curl. The download lock pins 20 Poly Haven CC0 files by URL, size and SHA-256. Downloaded media, packed derivative collections and generated provenance are ignored. Setup skips verified files and unchanged prepared collections. The terrain uses authored elevation and texture bump, not scanned topography. Rock LOD is static; the woodland is not a geographically verified Philippine environment.
