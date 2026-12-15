# Mesh2UnrealRig | Automatic Rigging in Unreal Engine

[Source code](https://github.com/cortexA233/Mesh2UnrealRig) · [Unreal project](IronRig/IronRig.uproject) · [Iron video (1:58)](Demo/Iron-EN.mp4) · [Fox video (1:35)](Demo/Fox-EN.mp4)

This project uses **Mesh to Rig 2.0** to turn a static mesh into a skeleton, a skinned mesh and an editable Control Rig. The two narrated videos show how to rig Iron, a jointed robot, and Fox, a four-legged character with a flexible tail.

![Iron and Fox in the Unreal Editor viewport. The colored shapes control the wrists, feet, spine and tail.](Demo/Controls.png)

## Try the finished rigs

1. Open `IronRig/IronRig.uproject` in **Unreal Engine 5.8.3**. The project includes the plugin and opens the **L_demo** level.
2. In the Content Browser, go to the **Content** root and double-click **LS_Demo**. In Sequencer, expand either character and select the **CR_Iron** or **CR_Fox** track beneath it.
3. Select the box around Iron’s wrist or one of Fox’s paws. Press **W** and drag the blue arrow upward. Watch the elbow or leg bend as the hand or paw moves. Press **Ctrl+Z** to undo.

The sequence is ready for posing and contains no animation keys. If the colored controls are missing, enable **Control Shapes** in the level viewport’s Animation menu.

## Rig a model from scratch

Close Sequencer and open one of the practice levels below. In the Content Browser, select the static mesh in the same folder. Open **Mesh to Rig** on the toolbar and use the settings for that model.

| Level under Content | Static mesh | Profile selection | Forward axis | Skinning |
| --- | --- | --- | --- | --- |
| `Iron/L_Iron` | `SM_Iron` | Choose **Biped** manually | +X | Auto |
| `Fox/L_Fox` | `SM_Fox` | **Suggest and Review** → Quadruped | +Y | Smooth |
| `APose/L_APose` | `SM_APose` | **Suggest and Review** → Biped | +Y | Smooth |

1. Enable **Review Joint Guides** and confirm. Check the colored joint markers from the front and side. Select a marker and press **W** to adjust it.
2. Choose **Mesh to Rig → Build from Guides**. Find the skeleton (`SKEL_`), skeletal mesh (`SK_`) and Control Rig (`CR_`) under `Content/AutoRigs`. Rebuilding Iron or Fox creates a new folder such as `Iron_02` or `Fox_02` and preserves the finished rigs.
3. Drag the new `CR_` asset into an empty part of the level. Try moving a wrist or paw as you did in the demo.

[Plugin guide](IronRig/Plugins/MeshToRig/README.md) · [A-pose walkthrough](IronRig/SourceArt/APose/README.md) · [Model credits and licenses](IronRig/SourceArt/Credits.md)
