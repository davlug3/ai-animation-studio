# Interior benchmark

An externally AI-authored production brief compiled into the existing v2 declarative contract. No benchmark-specific Blender execution code.

From the repository root:

```sh
python3 -m studio.capabilities
python3 -m studio validate benchmarks/interior/production.json
python3 -m studio build benchmarks/interior/production.json --output output/benchmark-interior
python3 -m studio render benchmarks/interior/production.json --output output/benchmark-interior
```

Outputs: establishing/scene.blend and establishing/000001.png. All assets are original procedural geometry defined in assets.json. No external downloads or ignored intermediates are required.

Review furniture placement, framing, window lighting and material appearance. Limitations: open window, primitive-based furniture, no detailed surface textures. This is not a photorealism benchmark pass yet.
