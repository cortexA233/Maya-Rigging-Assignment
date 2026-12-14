# IronRig · A Pose 自动识别演示

| 原始静态网格 | 自动拟合的引导关节 | 左前臂权重预览 |
| --- | --- | --- |
| ![穿黑色上衣和浅色长裤的 A Pose 角色](human.jpg) | ![UE 线框和 19 个自动摆放的引导关节](guides.jpg) | ![左前臂蒙皮权重](weights.jpg) |

## 录制步骤

1. 使用这个工程自带的 Mesh to Rig。插件更新后重启 UE，打开 `Content/APose/L_APose`。等材质编译完毕，画面中应只出现一个人形角色。
2. 在内容浏览器选中 **SM_APose**，让观众看清资产类型是 Static Mesh。打开 **Mesh to Rig → Suggest and Review**（自动识别并预览）。保留自动建议的 **Biped、+Y、Smooth**，勾选引导预览并确认。
3. 先展示正面，再转到侧面。用 **Show / Hide Mesh** 检查肩、肘、腕和脚踝的位置。大纲中选 `Guide lowerarm_l`，打开 **Show / Hide Weights**，再切换到另一只手臂。
4. 关闭权重预览，点 **Build from Guides**，展示 `Content/AutoRigs/APose` 下的 SKEL、SK 和 CR 三项资产。若只拍引导阶段，点 **Clear Guides** 再换关卡。
5. 展示动作时，先隐藏关卡中的原静态角色，避免与绑定角色重叠。在 Sequencer 中使用生成的 Control Rig，局部位移单位为厘米。保持手脚 IK 开启。

| 30 fps 帧号 | `hand_r_ik_ctrl` 的 X / Y / Z | `pelvis_ctrl` 的 Z |
| --- | --- | --- |
| 0 | 0 / 0 / 0 | 0 |
| 30 | 0 / 14 / 16 | 0 |
| 60 | 0 / 0 / 0 | 0 |
| 90 | 0 / 0 / 0 | −10 |
| 120 | 0 / 0 / 0 | 0 |

可用英文口播：*I’m starting with a static mesh in an A-pose. The plugin identifies a biped and places the joints from the mesh geometry. Look at the shoulders, elbows and wrists as I rotate the view.*

## 来源与验证

- 原始文件 [A_Pose_Male.glb](A_Pose_Male.glb) 来自 [Mint · A-Pose Male Character](https://mint.gg/free-3d-models/a-pose-male-character)，发布页标注 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。[原始 GLB 下载](https://mint.gg/free-3d-models/download/a-pose-male-character)。
- 原始 SHA-256 为 `a88ec9e43d56fb97db78e639807868ded73f0136fe0e7282cd8ecd422eaae13b`。原件包含 19,554 个三角面，没有骨架、动画或蒙皮权重。UE 静态导入时沿 Z 平移约 93.97 cm，使鞋底贴地。未添加关节标注，也没有使用预存骨架。
- 本页截图来自 UE 5.8.3 的独立测试工程。自动识别使用几何对称性和脚底接触区域；拟合使用身体截面估算关节，未手动微调。测试得到 19 个引导关节、20 根骨骼（含根骨）和 4 条 IK 链。左右抬手、左右抬脚、下蹲及转头六个压力姿势均通过。正式关卡只保留静态输入。
- [回归测试](../../Plugins/MeshToRig/Tests/apose.py) 会生成测试绑定，请在工程副本中运行。上述位移只对应此模型的默认拟合。
