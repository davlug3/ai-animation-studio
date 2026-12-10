# Wave 7 interactive editing

Initial implementation: snapshot mesh picking/hiding/pan/zoom, authored proxy axis drag controls, camera and transform key editing, existing rig clip scheduling, schema-driven physics controls and bounded draft history. Native specification validation and immutable saves remain authoritative. This is not a live evaluated 3D viewport: native mesh snapshots remain separate from draft proxies, direct bone pose/IK editing and live solver preview are outstanding. CI and local GPU acceptance pending. Wave 6 dedicated corrective test remains deferred.

Second implementation: editable FK and IK clip keyframes saved in confined immutable catalog snapshots, explicit shared-asset semantics, authored timeline playback. Clip edits are discarded by reopening the revision; scene undo does not cover clip edits. Live evaluation, direct bone viewport manipulation and physics simulation remain outstanding. CI pending.

Unified bounded undo/redo now includes scene and rig clip changes. Added targeted immutable clip revision and rejected-invalid-bone regression coverage. CI pending; live evaluation is still outstanding.

Geometry integration increment: native instance IDs exported with evaluated mesh snapshots; synchronized mesh/proxy selection and draft world translation preview for identified instances. Legacy snapshots remain compatible. This is a first-frame approximation, not a live dependency graph; rotation/scale/pose/physics require rerender. CI pending.
