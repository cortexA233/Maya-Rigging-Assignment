# Mesh to Rig 1.1 • External mesh test

[Watch the UE 5.8.3 recording](MeshToRig-FieldTest-EN.mp4) · [Read the measurements](measurements.json)

Each test starts from a Static Mesh, builds an untouched template fit, then repeats the build with edited guides. The comparison shots use the same camera and animation keys. Unreal Python drove the editor, including the guide edits. The edits were specified for these three models. The native Control Rigs were keyed in Sequencer for this test.

| Start | Source | Profile | Input | First build | Reviewed build |
| --- | --- | --- | --- | --- | --- |
| 00:22 | Fox.glb | Quadruped | 576 triangles, Smooth | 22 bones, 4 IK | 22 bones, 4 IK |
| 01:13 | Spider.glb | Spider | 2,712 triangles, Smooth | 28 bones, 8 IK | 28 bones, 8 IK |
| 02:06 | sedan.fbx | Vehicle | 2,032 triangles, Rigid | 6 bones, 4 wheels | 8 bones, 4 wheels |

Bone counts include the root. All meshes use +Y forward.

## Input audit

The original fox and spider GLBs include rigs and animation. In this UE build, forcing Static Mesh on import left nonzero weights on 1,728 fox vertices and 5,461 spider vertices, even with no bones in the copied mesh. For this test we removed the skeleton nodes, skin attributes, animation data and unused binary buffers in temporary GLB copies, retaining the mesh transforms, materials and geometry. UE reported identical LOD 0 vertex positions and triangle index arrays before and after this change. Fox import scale was 0.01. Spider import scale was 1.

The Kenney sedan used the supplied FBX, scale 1, with all parts combined into one mesh. It retained 21 connected shells. All three final inputs had zero bones and zero weighted vertices. No source rig or motion clip was reused.

## Findings

- **Fox** — The automatic hip guides landed too far back. Moving the pelvis and hip guides toward the legs and aligning the paws and tail improved the crouch. The hind legs are simplified to two segments. The weights still need inspection for close-up animation.
- **Spider** — The automatic fit found all eight legs. The knee estimates were too high on some legs. The revised joint positions follow the visible bends. The template still uses one two-bone solver per leg.
- **Sedan** — The first rigid bind assigned two license plates and both tail lights to wheel bones. Adding front and rear trim guides under the chassis reassigned all 40 affected vertices to the body branches. The measured wheel radius was 30 cm. Steering and travel were keyed separately.

Both builds ran Forwards Solve and Backwards Solve in UE. Each leg was tested by moving its IK target 12% of the distance toward its upper joint. Maximum end-position error across the 24 tests was below 0.001 cm. This measures solver tracking only. It does not guarantee correct surface deformation. We checked per-vertex weight sums on all six generated meshes.

## Reuse the reviewed guides

Copy the three JSON files in [GuideProfiles](GuideProfiles) to the project’s `Config/MeshToRig` directory and restart UE. Choose the matching reviewed profile with +Y forward and the skinning mode above. These model-specific edits are saved separately from the built-in templates.

## Credits

- Fox from [Khronos glTF Sample Assets](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/Fox). Model by PixelMannen, CC0. Original rig and animation by tomkranis, glTF conversion by @AsoboStudio and @scurest, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [license](Fox/LICENSE.md) and [metadata](Fox/metadata.json). This test removed the original skin and animations and built new ones in UE.
- Spider by [Quaternius via Poly Pizza](https://poly.pizza/m/yRYJiAJyiM), CC0. The test used a static copy with the original rig and clips removed.
- Sedan from [Kenney Car Kit 3.1](https://kenney.nl/assets/car-kit), CC0.
