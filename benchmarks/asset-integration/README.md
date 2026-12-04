# Native asset integration fixture

Original CC0-1.0 test assets, not photorealistic production art. The source
collection and five PNG maps are included with their SHA-256 provenance.
The fixture verifies collection import, packed textures, color spaces,
deterministic placement, exclusion bounds and two static LOD tiers.

Run:

    python3 -m studio.director execute benchmarks/asset-integration
    blender -b output/director-asset-integration-run-01/integration/scene.blend --python-exit-code 1 --python scripts/check_asset_integration.py

Use the actual allocated run directory in the second command.
Regenerating source files with scripts/create_asset_fixture.py requires
recalculating the manifest hashes.
