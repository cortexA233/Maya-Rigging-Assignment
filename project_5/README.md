# Mesh2UnrealRig · 自动绑定课程作业

[GitHub 代码仓库](https://github.com/cortexA233/Mesh2UnrealRig) · [UE 5.8 示例工程](Demo/IronRig-UE5.8.zip) · [Iron 演示（1:58）](Demo/Iron-EN.mp4) · [Fox 演示（1:35）](Demo/Fox-EN.mp4)

本作业用 Unreal Engine 编辑器插件 **Mesh to Rig 2.0**，从静态模型生成骨架、蒙皮权重和可编辑的 Control Rig。两段英文解说视频分别展示了机器人手脚的 IK 控制，以及狐狸的四足支撑和尾巴姿势。

![UE 实机截图，Iron 和 Fox 身上的彩色线框是可拖动的控制器](Demo/Controls.png)

## 试用已绑定的角色

1. 解压 `IronRig-UE5.8.zip`，用 **UE 5.8.3** 打开 `IronRig/IronRig.uproject`。工程已包含插件，默认进入 `L_demo` 关卡。
2. 在内容浏览器的 `Content` 根目录双击 **LS_Demo**。在 Sequencer 中展开角色，单击下方同名的 `CR_Iron` 或 `CR_Fox` 控制轨道。
3. 在视口中选中 Iron 手腕或 Fox 脚掌旁的方框，按 **W**，向上拖动蓝色箭头，观察手肘或膝关节弯曲。按 **Ctrl + Z** 撤销。

`LS_Demo` 用于交互摆姿势，未预设动画关键帧。若看不到彩色线框，请在关卡视口的动画菜单中勾选 **Control Shapes**。

## 从静态模型重新绑定

关闭 Sequencer，打开下表中的任一练习关卡。每个关卡都保留了未绑定的静态模型。在内容浏览器中选中对应的 `SM_` 资产，再打开工具栏的 **Mesh to Rig**。

| 练习关卡（相对 Content） | 同目录静态模型 | 菜单选项 | 朝向 | 蒙皮 |
| --- | --- | --- | --- | --- |
| `Iron/L_Iron` | `SM_Iron` | 手动选 `Biped`（双足） | +X | Auto |
| `Fox/L_Fox` | `SM_Fox` | 自动识别并预览（Suggest and Review），确认 `Quadruped` | +Y | Smooth |
| `APose/L_APose` | `SM_APose` | 自动识别并预览，确认 `Biped` | +Y | Smooth |

1. 勾选 **先在视口调整关节（Review Joint Guides）** 并确认。检查彩色关节球的位置，必要时按 **W** 微调。
2. 选择 **Mesh to Rig → Build from Guides**。在 `Content/AutoRigs` 中查看生成的骨架（`SKEL_`）、骨骼网格（`SK_`）和控制绑定（`CR_`）。
3. 将新生成的 `CR_` 资产拖到关卡空白处试摆姿势。重复绑定会生成 `Iron_02`、`Fox_02` 等新目录，原示例保留。

模型来源与署名见工程内的 `SourceArt/Credits.md`。
