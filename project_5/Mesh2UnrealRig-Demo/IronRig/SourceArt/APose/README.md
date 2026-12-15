# Automatic joint placement on an A-pose character

Start with an unrigged character and inspect how Mesh to Rig estimates joint positions from the mesh. The practice level contains only the static character, lighting and scenery.

| Static mesh | Automatic joint placement | Left forearm weights |
| --- | --- | --- |
| ![A-pose character wearing a dark shirt and light trousers](human.jpg) | ![Wireframe view with 19 joint guides](guides.jpg) | ![Skin weights for the left forearm](weights.jpg) |

## Inspect the fit

1. Open `Content/APose/L_APose` in the included **IronRig** project. Wait for the materials to finish compiling. If you updated the plugin, restart Unreal Editor first.
2. Select **SM_APose** in the Content Browser and confirm that its asset type is **Static Mesh**. Choose **Mesh to Rig → Suggest and Review**. Keep **Biped**, **+Y** and **Smooth**, enable **Review Joint Guides** and confirm.
3. Check the shoulders, elbows, wrists and ankles from the front and side. Use **Show / Hide Mesh** to see the guides inside the body.
4. Select `Guide lowerarm_l` in the Outliner and choose **Show / Hide Weights**. Select the opposite forearm to compare the two weight maps.
5. Turn off the weight preview and choose **Build from Guides**. The first build creates `SKEL_APose`, `SK_APose` and `CR_APose` in `Content/AutoRigs/APose`. If you only want to inspect the guides, choose **Clear Guides** before switching levels.

## Try a hand lift and a squat

Hide the original static character to avoid overlap. Drag the new Control Rig into the level and keep IK enabled for the hands and feet. In Sequencer, set the following keys at **30 fps**. All values are local translations in centimeters for the default fit.

| Frame | `hand_r_ik_ctrl` X / Y / Z | `pelvis_ctrl` Z |
| --- | --- | --- |
| 0 | 0 / 0 / 0 | 0 |
| 30 | 0 / 14 / 16 | 0 |
| 60 | 0 / 0 / 0 | 0 |
| 90 | 0 / 0 / 0 | −10 |
| 120 | 0 / 0 / 0 | 0 |

**Suggested narration**

“I’m starting with a static mesh in an A-pose. The plugin identifies a biped and places the joints from the mesh geometry. Watch the shoulders, elbows and wrists as I rotate the view.”

## Source and validation

- Mint lists [A-Pose Male Character](https://mint.gg/free-3d-models/a-pose-male-character) under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). [Included GLB](A_Pose_Male.glb) · [Original download](https://mint.gg/free-3d-models/download/a-pose-male-character)
- The source mesh has 19,554 triangles and contains no skeleton, animation or skin weights. Importing it as a static mesh with a Z offset of approximately +93.97 cm placed the soles on the ground. The fit used no joint annotations or saved skeleton.
- The screenshots come from a separate UE 5.8.3 test project. The plugin used symmetry and foot contact regions to identify the body type, then estimated joint positions from mesh cross sections. Without manual adjustments, it produced 19 guides, 20 bones including the root, and four IK chains.
- The rig passed six pose checks covering each hand lift, each foot lift, a squat and a head turn. Run the [regression test](../../Plugins/MeshToRig/Tests/apose.py) in a project copy because it creates rig assets.

**Original GLB SHA-256**

`a88ec9e43d56fb97db78e639807868ded73f0136fe0e7282cd8ecd422eaae13b`
