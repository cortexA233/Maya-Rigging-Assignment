# Mesh to Rig

[简体中文](README.zh-CN.md)

Mesh to Rig is an Unreal Engine 5.8 editor plugin. It fits joints to an unrigged Static Mesh at LOD 0, calculates skin weights and creates a Skeleton, a Skeletal Mesh and an editable Control Rig Blueprint. It runs locally using the engine's built-in Geometry Script, Skeletal Mesh Editing Tools, Control Rig and Python plugins.

## Install and run

1. Copy the entire `MeshToRig` directory into your project's `Plugins` folder. Enable **Mesh to Rig** under **Edit → Plugins** and restart the editor. The IronRig sample project already has it enabled.
2. Select a Static Mesh in the Content Browser. Open the **Mesh to Rig** dropdown beside Play and choose a profile. You can also right-click a Static Mesh or use **Tools → Mesh to Rig**.
3. Check **Static Mesh**, **Forward / Chain Axis**, **Skinning Mode** and **Output Folder**. For a standing character, use Z up and choose the local axis that points forward. For a chain, choose the direction from base to tip and set **Joint Count**.
4. Click **OK** to build the assets and open the Control Rig. To adjust the fit first, turn on **Review Joint Guides** before clicking **OK**. Select a guide sphere in the viewport or Outliner and press **W** to move it. Reduce grid snapping for finer adjustments.
5. Choose **Mesh to Rig → Build from Guides** to use the adjusted positions. **Clear Guides** discards the preview and restores the camera. The preview uses temporary actors and may mark the current level as modified. Finish or clear the preview before switching levels.

The plugin reads the editor language at startup. Its labels, tooltips and guide prompts use English by default and Chinese in a Chinese-language editor. Restart UE after changing the editor language. Profile identifiers and control names stay consistent across languages.

## Animate the result

By default, the assets appear under `/Game/AutoRigs/<name>/`. Each subsequent run creates a numbered folder. Drag `SK_<name>` into your level, add it to Sequencer and use its default rig, `CR_<name>`.

Select `root_ctrl` to access each limb's `<end_joint>_ik` channel. Set it to 1 for IK or 0 for FK. Boxes are IK targets. Diamonds set the bend direction. Backwards Solve writes the pose to FK controls. Match the poses before switching manually.

## Choose a profile

Use **Mesh to Rig → Create Sample Meshes** to create four original, unrigged models in `/Game/MeshToRigSamples`. Existing assets at those paths are reused. Select one mesh, choose the profile below, keep **+X** and use **Rigid** for these separate mechanical parts. Turn on **Review Joint Guides** to inspect the fit.

| Sample | Profile | What to inspect |
| --- | --- | --- |
| SM_Hound | Quadruped | Front and rear legs bend in opposite directions. |
| SM_Beetle | Hexapod | Three pairs of feet and six independent IK targets. |
| SM_Spider | Spider | Four pairs of feet and eight independent IK targets. |
| SM_Rover | Vehicle | Four wheel pivots and a chassis. |

| Profile | Mesh preparation | What the plugin fits |
| --- | --- | --- |
| Biped | Symmetrical T-pose or A-pose, legs apart and arms clear of the torso | Torso and limb cross-sections locate the joints. Nearby spherical parts attract the joint pivots. Hands and feet get IK and FK controls. |
| Quadruped | Standing animal or machine with four separate feet and a clear forward axis | The fitter separates the front and rear leg pairs, fits the torso, neck and head, and adds a tail if detected. Each leg uses a two-bone IK chain. |
| Hexapod / Spider | Standing, legs spread to the sides. Feet on each side must be separated front to back. | Groups low cross-sections into three or four rows on each side. Estimates hips and knees and snaps to nearby ball joints. Each leg is simplified to two segments. |
| Vehicle | Four separate, round tire shells on level ground, axles across the vehicle | Finds wheel centers by shell shape and location. Use rigid skinning for mechanical parts. |
| Chain | A tail, tentacle or prop that extends along one axis without doubling back | The fitter samples 2–64 cross-sections along the selected axis and builds an FK chain through their centers. |

**Auto** applies rigid weights to separate shells containing fewer than two joints and smooth weights elsewhere. **Smooth** uses distance-based skinning and normalizes up to four influences per vertex. **Rigid** assigns each connected shell to a single nearby bone. It requires at least two shells. Use **Auto** or **Smooth** for a continuous surface.

The built-in profiles estimate joint placement from geometry. Review the guides for unusual proportions, overlapping limbs or unexpected bends. Use custom profiles for fingers, facial joints or additional limbs. You can refine the weights in the Skeletal Mesh Editor.

## Edit a Guide Skeleton

Start any profile with **Review Joint Guides** enabled. **Custom** starts with just `base` and `tip` and defaults to review mode. Use the **Guide Skeleton** section of the Mesh to Rig menu while the preview is open.

1. Select one guide sphere or its `Guide …` actor in the Outliner. Press **W** to move it. **Edit Selected Guide** accepts mesh-local centimeters, a unique name and an exact parent name without the `Guide ` prefix. Use `root` for a top-level branch.
2. **Add Child** starts at the selected joint or at `root` with nothing selected. **Duplicate Branch** copies the subtree and offsets it upward. **Mirror Branch** reflects across the mesh center using the chosen forward axis. Use `_l` or `_r` on the entire branch. Existing matching guides on the opposite side move to the reflected positions.
3. **Delete Branch** removes the whole subtree after confirmation. Keep at least two joints. **Undo Guide Edit** restores up to 20 previous menu edits. Use Ctrl+Z for ordinary viewport moves. Cycles, duplicate names and broken IK chains are rejected.
4. **Save as Profile** writes a new JSON file to the project's `Config/MeshToRig` directory and refreshes the menu. Choose a new name for each revision. **Clear Guides** ends the preview. Fit the saved profile to another similar mesh with the same forward direction, or choose **Build from Guides** to generate assets directly.

Saved positions scale with the mesh bounds. Moving a guide changes its own pivot. Children keep their mesh positions. The menu operates on temporary guides, so use **Delete Branch** instead of deleting actors from the Outliner.

## Add a JSON profile

Save the example below as `Config/MeshToRig/Fork.json` in the target project. Restart the editor to see **Fork** in the menu.

Each joint has a name, a parent and a normalized position in forward, right and up order. Values 0 and 1 mark the two ends of the mesh bounds. The built-in `root` sits at the mesh origin. Define parents before children. Names must start with a letter and contain only letters, digits and underscores. Use `_l` and `_r` for left and right.

```json
{
  "joints": [
    ["hub", "root", [0.5, 0.5, 0.15]],
    ["boom_l", "hub", [0.5, 0.38, 0.3]],
    ["hinge_l", "boom_l", [0.5, 0.2, 0.55]],
    ["tip_l", "hinge_l", [0.5, 0.05, 0.93]],
    ["boom_r", "hub", [0.5, 0.62, 0.3]],
    ["hinge_r", "boom_r", [0.5, 0.8, 0.55]],
    ["tip_r", "hinge_r", [0.5, 0.95, 0.93]]
  ],
  "ik": [
    ["boom_l", "hinge_l", "tip_l", [1, 0, 0]],
    ["boom_r", "hinge_r", "tip_r", [1, 0, 0]]
  ]
}
```

Each `ik` entry specifies the start, bend and end joints followed by a fallback pole direction for a straight limb. These joints must form a direct chain. Each joint can belong to only one IK solver. Omit `ik` for an FK-only rig. Template positions scale to the bounding box and can be adjusted in the guide preview.

## Extend the fitter in Python

Use the UE Python console or an editor script for batch processing.

```python
import unreal
import mesh_to_rig as mtr

source = unreal.load_asset("/Game/Characters/SM_Creature")
guides = mtr.fit(source, profile="Quadruped", facing="+X")
mesh, rig = mtr.generate(source, guides=guides, skin="Auto")
```

Register a custom function with `mtr.register_profile("MyProfile", fitter)`. The function takes `surface, segments` and returns an `mtr.Guides()` tree. Use `joint(name, parent, position)` and optionally `ik(start, bend, end, pole)` to describe its branches. The fitter works in centimeters with +X forward, +Y right and +Z up. It can use `surface.points`, `surface.parts`, `surface.section(axis, value)` and `surface.snap(estimate, tolerance)`.

After registering a profile at runtime, call `mtr.editor.install_menu()` to refresh the menus. Register Python profiles again when the editor starts.
