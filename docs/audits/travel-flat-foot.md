# Flat-foot orientation correction

Same 49-frame forward walking motion as travel-baseline. Optional
`inherit_rotation: false` on the two foot bones disables inherited
shin rotation while retaining positional hierarchy. Default remains true.

| Maximum over both feet | Baseline (mm) | Corrected (mm) |
|---|---:|---:|
| Ankle IK error | 0.027 | 0.027 |
| Ground penetration | 26.340 | 0.024 |
| Stance sole marker displacement/frame | 3.896 | 0.014 |
| Stance sole marker total drift | 34.642 | 0.015 |
| Stance sole marker height error | 14.812 | 0.024 |

All proposed flat-ground point-contact gates pass. Ground penetration is
measured over evaluated shoe vertices. The single marker does not represent
a full contact patch. The current shoes remain ellipsoids. This correction
deliberately holds orientation fixed and is not a heel-to-toe gait.
Visual quality, rolling contacts, toe articulation and balance remain open.

Reproduce by building travel-demo into a fresh output directory, executing
scripts/audit_motion.py in Blender, then running scripts/check_contact_audit.py
with the resulting JSON report.
