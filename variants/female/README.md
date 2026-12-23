# Female display variant (unverified)

A female body for the Acu361 explorer, shown only in review mode (`?body=female`, or `?review` for the body switch).
**These point positions are not verified.** The Acu361 male coordinates were agreed point by point by a panel of seven
acupuncturists; nothing here has had that review yet.

## How it was made

1. The body is MakeHuman's young adult female (average of its three race targets; MakeHuman assets are CC0), posed
   limb by limb with MakeHuman's own rig to the Acu361 stance, using joint centres taken from the Acu361 bone layer.
2. MakeHuman's male (same mesh) is posed the same way and fitted non-rigidly onto the Acu361 skin, matching only
   within the same body segment (trunk, each arm, each leg).
3. Every Acu361 point, meridian sample, ruler end and landmark is matched to that fitted male, using only triangles that
   were also within 45 mm before fitting. The triangle and barycentric weights found there are applied to the female, which shares the mesh, and the result is snapped onto
   the female skin.
4. The garment (shorts and chest band) is cut from the female skin with straight hems and offset 1.5 to 4 mm outward.

Rebuild: `MH=/path/to/makehuman ACUSIM=/path/to/acuSim python3 variants/female/tools/build.py`
(needs numpy, scipy, trimesh, rtree, blender-asset-tracer).

## Automatic checks (`data/check.json`)

**Proportions.** For each point and each WHO proportional-bone ruler on the same body segment that it lies along, the
point's position in cun along and across the ruler is compared between the male and the female body. A point that
drifted more than 0.3 cun along its primary ruler was moved back to the male cun value and re-projected onto the skin
(102 points).

**Head and neck against AcuSim.** AcuSim (Sun et al. 2025, *Scientific Data*, doi:10.1038/s41597-025-04934-9; data public
domain) has 3D markers for about 100 cervicocranial points on a female and a male model. Each AcuSim set is aligned to
ours by a similarity transform. Median gap: female 12.0 mm against our female,
male 9.5 mm against the panel male (80 points). A female point is flagged
when its gap exceeds the male gap by more than 10 mm. This check found that the first transfer put ST3, ST4, LI20 and
CV24 inside the mouth (6 to 7 cm off); matching now requires the source triangle to be close before fitting too.

| status | points | meaning |
|---|---|---|
| ok | 202 | within 0.3 cun along and 0.5 cun across every ruler it lies on |
| flag | 101 | off on a ruler or against AcuSim: BL16, BL37, BL38, BL39, BL40, BL45, BL5, BL60, CV24, GB13, GB14, GB15, GB16, GB31, GB33, GB34, GB4, GB5, GB6, GV10, GV16, GV26, GV27, GV28, HT3, HT4, HT5, HT6, HT7, KI10, KI25, KI3, KI4, KI8, KI9, LI13, LI20, LR5, LR6, LR7, LR8, LU4, LU5, PC3, PC6, PC7, SI5, SP6, SP7, ST36, ST37, ST39, TE17, TE4, TE7 |
| chest: needs practitioner | 32 | defined by the nipple or the rib spaces under the breast, which a skin-only model cannot show: CV14, CV15, CV16, CV17, GB22, GB23, HT1, KI22, KI23, KI24, LR14, PC1, SP17, SP18, SP19, ST16, ST17, ST18 |
| no ruler | 335 | located by bony landmarks (vertebrae, tendons, bone edges), not by a ruler: only a practitioner can check |

Passing these checks means the proportions held and the head points agree with one other open model. It does not mean
the location is right on a woman.

## What practitioners still need to do

Review every point on the female body (agree, or move it), with at least two reviewers per point, before the variant
is shown to the public. Start with the flagged and chest points.

## Limits

- Skin only: no muscle, bone, organ, vessel or nerve layers. `nearest_bone` and `bone_distance_mm` in `data/points.json`
  are copied from the male skeleton and are not shown.
- One average body; real bodies vary.
- Meridian lines were carried with the points and not adjusted to the corrected points.

## Licence

Body mesh: MakeHuman base mesh and targets, CC0 (makehumancommunity/makehuman, released as CC0 in 2020).
Point, meridian and ruler data: derived from Acu361 (CC BY-SA 4.0, on Z-Anatomy CC BY-SA 4.0 and BodyParts3D
CC BY-SA 2.1 Japan). This variant is shared under CC BY-SA 4.0.
