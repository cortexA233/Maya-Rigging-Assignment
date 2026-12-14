# Mesh to Rig 内置模板测试模型

7 个内置模板各有 2 个独立模型，合计 14 个。下表列出 UE 5.8 和 Mesh to Rig 2.0 的测试输入。每一行只算一个模型，同一模型的原件、静态副本和其他格式不重复计数。

## 手动导入

在内容浏览器中为每个模型单独建目录，避免同名材质冲突。只导入表中的文件，统一缩放设为 **1**，选择 **Force All Mesh As Type → Static Mesh** 和 **Combine Static Meshes → Combine All**。选中生成的静态网格，在 Mesh to Rig 中使用表内设置。关节数不含 `root`，Chain 的方向从基部指向末端。

| 模板 | 测试文件 | 轴 | 蒙皮 | 验收要点 | 作者与原始发布页 | 许可 |
| --- | --- | --- | --- | --- | --- | --- |
| Biped | [Man.glb](Man_Quaternius/Man.glb) | +Y | Smooth | 19 个关节，双手双脚 4 条 IK，检查独立衣物 | [Quaternius · Man](https://poly.pizza/m/HMnuH5geEG) | CC0 |
| Biped | [Woman.glb](Woman_Quaternius/Woman.glb) | +X | Smooth | 19 个关节，4 条 IK，检查肩肘弯曲 | [Quaternius · Animated Woman](https://poly.pizza/m/9kF7eTDbhO) | CC0 |
| Quadruped | [Fox_Static.glb](Fox_Khronos/Fox_Static.glb) | +Y | Smooth | 21 个关节，4 条 IK，长尾有 4 节 | [PixelMannen 等 · Fox](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/Fox) | CC0、CC BY 4.0 |
| Quadruped | [ShibaInu.glb](ShibaInu_Quaternius/ShibaInu.glb) | +Y | Smooth | 17 个关节，4 条 IK，卷尾未单独成链 | [Quaternius · Shiba Inu](https://poly.pizza/m/y4wdQpg767) | CC0 |
| Hexapod | [WorkerAnt.glb](WorkerAnt_mujtaba-io/WorkerAnt.glb) | -Y | Smooth | 27 个关节，6 条三段 FABRIK，检查踝点和长足弯折 | [mujtaba-io · Ant](https://opengameart.org/content/ant-3d-model-rigging-animated-low-poly-ish) | CC0 |
| Hexapod | [StagBeetle.glb](StagBeetle_Vinish/StagBeetle.glb) | +Y | Auto | 21 个关节，6 条 IK，检查甲壳、触角的部件归属 | [vinish.dev · Stag Beetle](https://vinish.dev/free-3d-models/insects) | CC BY 4.0 |
| Spider | [Spider_Static.glb](Spider_Quaternius/Spider_Static.glb) | +Y | Smooth | 27 个关节，8 条 IK，抬腿时眼睛保持不动 | [Quaternius · Spider](https://poly.pizza/m/yRYJiAJyiM) | CC0 |
| Spider | [BlockSpider.glb](BlockSpider_jeremy/BlockSpider.glb) | -X | Smooth | 27 个关节，8 条 IK，检查相邻腿是否串动 | [jeremy · Spider](https://poly.pizza/m/7ky8XvFh9Wf) | CC BY 3.0 |
| Vehicle | [sedan.fbx](Sedan_Kenney/sedan.fbx) | +Y | Rigid | 4 轮，半径约 30 cm，检查车牌和尾灯 | [Kenney · Car Kit 3.1](https://kenney.nl/assets/car-kit) | CC0 |
| Vehicle | [Pickup.fbx](Pickup_Quaternius/Pickup.fbx) | +Y | Rigid | 4 轮，半径约 43.85 cm，仅前轮转向 | [Quaternius · Pickup Truck](https://poly.pizza/m/qn4grQgHm8) | CC0 |
| Chain | [Fish.glb](Fish_Quaternius/Fish.glb) | -Y | Smooth | 8 个 FK 关节，从鱼头到尾鳍 | [Quaternius · Fish](https://poly.pizza/m/BEcU9rjiAq) | CC0 |
| Chain | [Snake.glb](Snake_Quaternius/Snake.glb) | +Z | Smooth | 8 个 FK 关节，沿直立段向上，贴地尾部留在基部 | [Quaternius · Snake](https://poly.pizza/m/x9x0viZs8V) | CC0 |
| Custom | [DeskLamp.glb](DeskLamp_Quaternius/DeskLamp.glb) | +Y | Rigid | 旋转灯头，灯臂与底座保持不动 | [Quaternius · Light Desk](https://poly.pizza/m/uJDWrSJGVH) | CC0 |
| Custom | [DeskFan.glb](DeskFan_CreativeTrio/DeskFan.glb) | +Y | Rigid | 四片扇叶绕同一个轴心转动，底座保持不动 | [CreativeTrio · Desk Fan](https://poly.pizza/m/OlTLyyXoXY) | CC0 |

**Custom 需要手动放置两个关节。** 在引导预览中使用「编辑所选关节」，按模型局部坐标填写，单位为厘米。

| 模型 | `base` | `tip` | 手动检查 |
| --- | --- | --- | --- |
| DeskLamp | (0, 0, 3.5) | (0, 9.5, 49) | 绕 X 轴转动 `tip_ctrl` |
| DeskFan | (0, -4, 16.5) | (0, 1.6, 16.5) | 绕 Y 轴转动 `tip_ctrl` |

## 验收安装包与示例工程

仓库根目录下的 `project_5` 中，用系统 Python 运行 `python IronRig/SourceArt/TestModels/release.py`。可传 `--editor` 指定 UE 5.8 的 UnrealEditor-Cmd 路径。脚本只在新建的临时工程里操作。第一次启动从安装包生成模型并测试，第二次在全新编辑器进程重载和执行功能测试，第三次在中文编辑器中复核保存结果。成功后安装包、日志及数据存到 `IronRig/Saved/MeshToRig-2.0`。临时工程路径打印在控制台，便于复查。

[2.0 交付与验收](../../../assets/MeshToRig-2.0/README.md) 中的示例工程可单独解压。打开启动关卡 Stage 并停止播放，在编辑器中运行仓库里的 [verify_demo.py](verify_demo.py) 复查 14 套绑定、两条序列轨道和两段已烘焙的动画。结果在示例工程 `Saved/demo_validation.json`。

## 批量复测

在启用了 Mesh to Rig 的独立测试工程中，用 UE 的 **Execute Python Script** 执行 [verify_models.py](verify_models.py)。脚本从自身所在目录导入表中模型，每次在 `/Game/MeshToRigChecks_<随机编号>/` 新建 `Inputs` 和 `Rigs`，会保留输入、材质和生成的绑定。全部完成时输出日志包含 `MTRTEST MODELS PASS 14`。

脚本检查关节和 IK 数量、车轮标签、正反向求解及权重。IK 和车轮使用插件的变形检查，报告写入工程的 `Saved/MeshToRig/`。Chain 和 Custom 的报告为 `no_ik_or_wheels`，脚本另外旋转一个 FK 控制器 25°，根据骨骼变换和权重检查活动区域与固定区域的顶点位移。

查看 `MTRTEST STRESS SUMMARY` 和 `*_stress.json`，核对基础断言和 78 个压力姿势的结果。固定样本会检查 1.5 基准中的输入哈希与姿势数，有警告、缺失用例、未完成检查或额外避让时不会输出通过。选中生成的 SK 资产，点击 **Mesh to Rig → 检查绑定** 可在视口定位异常。

`MTRTEST ISOLATION` 记录男女模型分别抬左右手时胸腹与对侧手臂的最大位移，要求小于 0.01 cm，并确认手掌移动超过 5 cm。脚本还检查对侧腿、头顶、卷尾、工蚁踝点和锹甲非腿部区域。额外的四个 `MTRTEST FORWARD STEP PASS` 按人物实际朝向迈步，单独记录，保留原压力测试中近竖直腿朝网格 +Y 偏移的动作。

1.5 增加 `MTRTEST CLEARANCE`，检查女性模型左右脚分别向内抬起的 21 个位置，以及锹甲头部向两侧从 0° 转到 25° 的各 26 个位置。共 94 次采样，含各组起点。测试保留原始控制器输入、抬脚高度、横向位置、支撑脚与转头角度。每组还测试 0、0.5 和 1 三档避让强度及反向求解。`MTRTEST BYPASS` 记录关闭避让时复现的交叉。报告中 `adjusted` 表示应用了避让且没有其他警告。

## 人工复查

- 逐条抬腿并检查躯干、附属部件和落脚点。锹甲的独立鞘翅、触角可能分到腿部权重，自动检查只覆盖部分顶点。需要修正时，在引导预览中显示部件，将鞘翅指定给 `abdomen`，触角指定给 `head`。
- 车辆用 `travel_cm` 测滚动，用 `steer_deg` 测前轮转向。轿车原始 FBX 缺少平滑组信息，UE 会提示警告。部分模型也有切线提示，检查渲染效果时请留意法线。

## 来源、许可与修改

- 表中 CC0 指 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。分发署名许可的模型或改作时，请一并保留作者、来源、许可链接和修改说明。
- Fox 由 PixelMannen 建模（CC0），tomkranis 绑定并制作动画，@AsoboStudio 和 @scurest 转换为 glTF（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）。保留了 [许可](Fox_Khronos/LICENSE.md) 和 [元数据](Fox_Khronos/metadata.json)。静态版去掉了骨架、权重和动画，缩放为原来的 0.01 倍。
- “Stag Beetle” by [vinish.dev](https://vinish.dev/free-3d-models/)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。移除骨架、权重和动画，放大 30 倍，折叠的内翅改用不透明材质以兼容 UE 导入。
- “Spider” by [jeremy](https://poly.pizza/m/7ky8XvFh9Wf)，[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)。改名为 BlockSpider，缩放为原来的 0.005 倍。
- Quaternius 的角色、动物按静态网格导出，移除已有绑定与动画。Man、Woman、Shiba Inu、Fish、Snake 分别缩放至 0.375、0.32、0.25、0.2、0.5 倍。Man 清理了鞋底退化面。Pickup 合并了每个轮胎内部的重合顶点，导出为内嵌贴图的 FBX。WorkerAnt 从 Blender 原件导出静态 GLB，脚底移至地面。台灯、风扇保留原始 GLB 数据。
- 原始 `Fox.glb` 和 `Spider.glb` 保留供对照。强制静态导入也可能残留旧权重，请使用表内的 `_Static.glb`。轿车另附原始 GLB 和 [Kenney 许可](Sedan_Kenney/License.txt)，测试时使用 FBX 并保留相邻的 `Textures` 目录。
