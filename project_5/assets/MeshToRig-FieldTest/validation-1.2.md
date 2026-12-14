# Mesh to Rig 1.2 field validation

Unreal Engine 5.8.3 · [Source models, credits and 1.1 recording](report.md) · [Full probe data](deformation-1.2.json)

## Acceptance recording

[Watch the v1.2 recording](MeshToRig-1.2-Acceptance-EN.mp4) · [Optional Simplified Chinese subtitles](MeshToRig-1.2-Acceptance-EN.zh-CN.srt)

This is an edited capture of the UE editor driven by Python with keyed Sequencer motion. The three external models start with no bones or skin weights. The main playback shots use v1.2 automatic fits. The split screens replay the old and new rigs with identical control inputs. The fox and spider comparisons hold the reviewed guide positions fixed. The sedan uses automatic fits in both versions.

| Start | Check |
| --- | --- |
| 00:14 | Fox paw isolation |
| 00:49 | Spider leg regions, branch editing and facial stability |
| 01:30 | Sedan plates and tail lights during wheel roll |
| 02:03 | Deliberate rover roof misassignment and recovery |
| 02:26 | Four-link FABRIK, reachable and out-of-range targets |
| 02:57 | FK chain, hexapod and biped playback |
| 03:37 | Probe results and model credits |

The 26 checks cover only the three external models and their six v1.2 builds. The roof fault, FABRIK reach and remaining profiles are separate examples. The FK-only tube is a visual check.

## Independent motion checks

Both versions ran the same native control inputs in fresh Control Rig instances. For each pose, the checker read the generated mesh weights and evaluated linear skinning with the rig's bone transforms. Distances below refer to the **largest unintended displacement** among protected vertices, in centimeters.

| Model and pose | Guides held constant | Protected vertices | 1.1 | 1.2 |
| --- | --- | ---: | ---: | ---: |
| Fox, move front left paw by (0, 10, 12) | Reviewed | 85 | 3.1701 | <0.001 |
| Spider, move front left tip by (0, −23, 49) | Reviewed | 5,129 | 31.2004 | <0.001 |
| Sedan, roll wheels 90° | Automatic, no trim guides | 208 | 100.8060 | 0 |

Protection uses other contact patches on a continuous character, separate non-target components on the spider and exterior reference vertices on the sedan. The sedan fixture additionally checks that each wheel owns exactly 216 vertices and that the front and rear trim stays off the wheels. The test includes a negative control. Assigning the sample rover's roof to a wheel must trigger a warning.

The ZIP was installed in a separate project. Its six field rigs (automatic and reviewed on each asset) passed 26 probes in total. Each field test requires drift below 0.001 cm. The maximum estimate was 0.00000768 cm. These limits are stricter than the general warning threshold used by the menu. All six saved rigs also passed after reload.

## Guide placement

The references are the artist-specified guide positions from the earlier field test. The model-specific JSON files were used for comparisons and the separate reviewed builds. Built-in fits run from geometry alone.

| Measurement in cm | 1.1 mean | 1.2 mean |
| --- | ---: | ---: |
| Fox, pelvis plus both hind hips and knees | 18.17 | 2.27 |
| Spider, eight knee pivots | 76.59 | 3.93 |

Distances to the previous edits measure agreement with those choices. They do not establish anatomical ground truth. The presets still simplify legs to two bones. Multi-link FABRIK needs an edited chain. These tests do not certify wheel clearance, collisions, weight quality at every joint, or animation across a full range of motion.

## Reproduce

Use a disposable UE project and install the 1.2 plugin. The prepared FieldCheck project includes the three clean inputs, the reviewed JSON profiles and the six outputs. Open `Content/TestIsolation`. Plain folders contain automatic builds. Folders ending in `_02` contain reviewed builds. Scene actors are scaled for display. Inspection uses the original mesh-local centimeters. Run `Tests/isolation.py` from the plugin and inspect `Saved/MeshToRig` for the probe reports. Run `Tests/acceptance.py` for the editor, built-in meshes, FABRIK and weight rule tests.

The prior video documents version 1.1 only. No source animation or prior weights were used to build the 1.2 rigs.
