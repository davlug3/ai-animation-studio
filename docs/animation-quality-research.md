# Rigging and animation quality research

## Scope
Improve the existing editable Blender engine before facial animation or dialogue.
Use references as design evidence, not claims that the current implementation
achieves production quality. Keep Blender 4.0.2 compatibility on Android; verify
newer APIs against the actual installed version. No large datasets or dependencies
are required for the first quality pass.

## References and implementation implications

1. Blender Rigify generated rig features:
   https://docs.blender.org/manual/en/4.5/addons/rigging/rigify/rig_features.html
   - Separate animator controls, mechanism bones and deform bones.
   - Define rest axes, pole placement, FK/IK snapping and parent spaces.
   - Add heel/toe pivots, foot roll and optional stretch limits.
   - Treat Rigify as a reference architecture; do not require the add-on yet.
2. Blender 4.0 Armature and corrective shape keys:
   https://docs.blender.org/manual/en/4.0/modeling/modifiers/deform/armature.html
   https://docs.blender.org/manual/en/4.0/addons/animation/corrective_shape_keys.html
   - Retain Preserve Volume; improve connected topology and weight gradients.
   - Add twist distribution and pose-driven correctives after stress testing.
3. Kavan et al., Skinning with Dual Quaternions:
   https://users.cs.utah.edu/~ladislav/dq/
   - Compare linear and volume-preserving skinning under bending/twisting.
   - Inspect joint bulges, twist artifacts and surface distortion; DQS is not
     a complete anatomical deformation model.
4. Kovar, Schreiner, Gleicher, Footskate Cleanup for Motion Capture Editing (2002):
   https://research.cs.wisc.edu/graphics/Gallery/kovar.vol/Cleanup/
   https://research.cs.wisc.edu/graphics/Gallery/FootskateSolver/
   - Smooth contact activation and release; preserve heel/ball constraints.
   - Correct root reach continuously; avoid knee singularities and popping.
   - Existing ankle-lock test is insufficient to establish full-foot contact.
   - Review solver licensing before copying any code.
5. University of Oklahoma gait terminology and gait review:
   https://www.ouhsc.edu/bserdac/dthompso/web/gait/terms.htm
   https://pmc.ncbi.nlm.nih.gov/articles/PMC8595292/
   - Model heel contact, loading, midstance, heel rise, toe-off and swing.
   - Approximately 60% stance is a reference for ordinary walking, not a
     universal parameter for all speeds or characters.
   - Distinguish walk double support from running flight phases.
6. Ubisoft La Forge, Introducing Learned Motion Matching:
   https://www.ubisoft.com/en-us/studio/laforge/news/6xXL85Q3bF2vEj76xmnmIu/introducing-learned-motion-matching
   - Match phase, pose, foot velocity and root trajectory before blending.
   - Use shortest-path quaternion interpolation and smooth velocity transitions.
   - Preserve active contacts across transitions; evaluate inertialization later.
   - Do not require ML or large motion databases for initial offline workflow.
7. Carnegie Mellon Graphics Lab Motion Capture Database:
   https://mocap.cs.cmu.edu/
   https://mocap.cs.cmu.edu/info.php
   - Use a few selected motion sequences as reference, after checking terms.
   - Record source, performer/clip identifier, license and conversion details.
   - Retarget rotations using rest-pose offsets, bone mapping and scale-aware IK.
8. Traditional animation principles:
   https://www.lafilm.edu/blog/history-and-use-12-principles-of-animation/
   - Evaluate anticipation, timing, arcs, easing, overlapping action, staging
     and readable poses. Avoid uniform sinusoidal movements for every joint.

## Implementation sequence
A. Baseline visual and numerical audit: front, side, three-quarter cameras;
   full-speed and slow playback, contact markers, bone overlays, diagnostic plots.
B. Rig architecture: explicit anatomical axes, deform/control separation,
   stable poles, pelvis and shoulder controls, independent feet and toes.
C. Foot contact solver: heel/ball/toe anchors in world coordinates; smooth
   roll and contact changes; reach-aware root correction.
D. Skinning: unified joint topology, weights, twist and corrective shapes.
E. Gait and acting: phase-based locomotion, asymmetric poses, weight transfer,
   coordinated upper body, starts/stops, speed changes and turns.
F. Motion library and transitions: quaternion interpolation, phase alignment,
   contact-aware transitions, retargeting, reference-motion comparisons.
G. Visual approval and regression suite before deferred features.

## Proposed engineering acceptance gates
These are initial project targets, not universal industry standards. Adjust
against model scale, gait style and reference footage.
- Stable IDs, finite transforms, normalized weights and no unexpected bone stretch.
- Flat-ground planted contact anchor drift <= 2 mm per frame and <= 5 mm
  over the contact interval for an approximately 1.8 m test character.
- Ground penetration <= 2 mm at evaluated sole contact markers.
- Reachable IK target error <= 2 mm; report unreachable cases explicitly.
- Report joint angular velocity/acceleration spikes, contact transitions,
  mesh triangle distortion and self-intersection; tune limits from references.
- Inspect front/side/three-quarter renders at normal speed and slow motion.
- Repeat with different proportions, at least three strides, starts, stops,
  turns and transitions; do not equate a single numerical pass with realism.
- User approves visual quality before moving to dialogue.

## Current limitations
Existing clips are simplified procedural motions. Only ankle tracking and
selected skin deformation have been numerically checked. Full sole contact,
realistic biomechanics, retargeting and animation appeal are unverified.
