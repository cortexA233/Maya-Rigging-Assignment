# Mesh to Rig

[English](README.md)

UE 5.8 编辑器插件。从一个无骨骼的 Static Mesh 的 LOD 0 生成独立的 Skeleton、Skeletal Mesh 和可编辑的 Control Rig Blueprint。使用引擎自带的 Geometry Script、Skeletal Mesh Editing Tools、Control Rig 和 Python。拟合与蒙皮在本机完成。

插件在启动时读取 UE 编辑器语言。中文编辑器显示中文参数和提示，其他语言默认显示英文。更改编辑器语言后请重启 UE。

## 使用

1. 将整个 `MeshToRig` 文件夹复制到目标项目的 `Plugins` 下，在 Edit → Plugins 启用 Mesh to Rig，重启编辑器。IronRig 示例工程已启用。
2. 在内容浏览器选中一个静态网格，点击顶部播放按钮右侧的 **Mesh to Rig** 下拉菜单。也可以右键静态网格选择 **Mesh to Rig**，或从 **Tools → Mesh to Rig** 打开同一菜单。在选项窗口里可以更换网格。双足、四足要求 Z 轴向上，朝向选择模型正面指向的本地轴。
3. 选择蒙皮方式和输出目录。直接确认会生成并打开 Control Rig。勾选“先在视口调整关节”会先显示线框和可移动的关节球。按 W 移动，关闭大步长的网格吸附可以精调。用同一菜单的 **Build from Guides** 生成，或用 **Clear Guides** 放弃并恢复视角。预览在当前关卡中使用临时 Actor，UE 可能将关卡标记为已修改。切换关卡前请结束预览。
4. 默认输出在 `/Game/AutoRigs/<名称>/`，重复生成会另建带编号的目录。将 `SK_<名称>` 拖入关卡并添加到 Sequencer，使用其默认绑定 `CR_<名称>`。选择 `root_ctrl`，每条 IK 链对应一个 `<末端名>_ik` 动画通道，1 为 IK、0 为 FK。方框是 IK 目标，菱形控制弯曲方向。反向求解将姿势写入 FK。手动切换前需自行匹配姿势。

## 选择模板

点击 **Mesh to Rig → 生成示例静态模型**，在 `/Game/MeshToRigSamples` 下创建四个原创无骨骼模型。已有同名资产会复用。选择单个模型并使用 **+X**、**Rigid**，勾选「先在视口调整关节」检查位置。

- SM_Hound 对应 Quadruped，可检查前后腿的弯曲方向。
- SM_Beetle 对应 Hexapod，SM_Spider 对应 Spider。模型需要向两侧展腿，每侧三只或四只脚沿前后方向分开。插件按近地截面分组并估算髋膝位置，优先吸附球形关节。每条腿简化为两段 IK。
- SM_Rover 对应 Vehicle。四个圆形轮胎应是独立网格壳，轮轴横向，车轮在同一地面上。插件按外形和位置估算轮心。

| 模板 | 适用输入 | 拟合方式 |
| --- | --- | --- |
| Biped | 对称的 T/A 姿势，双腿分开，手臂与身体留出间隙 | 按躯干和四肢截面估算主要关节，附近有独立球形关节时向球心吸附。生成手脚 IK/FK |
| Quadruped | 自然站立、四足分开、身体沿前后轴延伸的动物或机械角色 | 按足部和膝部截面分出前后左右四条腿，拟合躯干、颈、头和可识别的尾部。每条腿简化为两段 IK |
| Chain | 尾巴、触手、长条道具等沿单轴延伸的网格 | 沿选定的基部到末端方向取 2–64 个截面中心，生成一条 FK 链。适合沿该轴单调延伸的形状 |

Auto 对分离且内部关节较少的小部件使用刚性权重，其余使用平滑权重。Smooth 用 UE 的距离蒙皮，最多保留四个影响并重新归一化。Rigid 将每个独立网格壳整体分配给最近的骨段，适合拆件机械模型，需要至少两个网格壳。单个连续表面请选择 Smooth 或 Auto。

内置拟合基于几何形状和体型假设。身体比例特殊、肢体交叠、弯曲方向异常时先检查关节预览。精细手指、面部和额外肢体可用自定义模板描述。生成后可在 UE 骨骼网格体编辑器继续修权重。

## 编辑引导骨架

勾选「先在视口调整关节」开始预览。**Custom** 默认开启预览，初始只有 `base` 和 `tip`。以下操作位于 Mesh to Rig 菜单的「引导骨架」区域。

1. 在视口或大纲中选择单个关节球，按 W 移动。「编辑所选关节」可修改关节名、父关节名及模型局部坐标（厘米）。父关节名不含 `Guide ` 前缀，顶级分支使用 `root`。移动单个关节不改变子关节的位置。
2. 「添加子关节」默认使用所选关节为父节点，未选择时挂在 root 下。「复制分支」会向上偏移副本。「镜像分支」要求整条分支使用 `_l` 或 `_r` 后缀，按模型中心和朝向反射，已有对侧同名关节会更新位置。
3. 使用「删除分支」移除关节和后代，至少保留两个关节。不要从大纲直接删除临时 Actor。「撤销关节编辑」可恢复最近 20 次菜单编辑，视口移动用 Ctrl+Z 撤销。循环层级、重名及断开的 IK 链会被拒绝。
4. 「另存为模板」会在工程 `Config/MeshToRig` 下新建 JSON 文件并刷新菜单，已有名称不会覆盖。清除预览后可重新选择该模板，按新模型包围盒缩放关节位置。也可以直接选择 **Build from Guides** 生成绑定。

## 用标签和属性生成控制器

选中关节后，在「编辑所选关节」里更改「标签」。只有当前标签对应的属性会生效。「控制器大小」调整显示尺寸，不改变关节位置。

- **FK** 是默认标签，创建跟随父级的 FK 控制器。
- **两段 IK 末端** 放在连续三个关节的最后一个关节，另外两个祖先关节自动参与求解。可指定是否默认启用 IK，直链可设置非零备用弯曲方向。不同求解链不能共用关节。修改中间或末端的父级前先将末端切回 FK。
- **车轮** 放在轮心，设置半径和是否参与转向。轮轴沿模型横向。选择 `root_ctrl`，给 `travel_cm` 和 `steer_deg` 打关键帧即可控制滚动和转向。例如 SM_Rover 使用 26 cm 半径，距离设为 40.84 cm、转向设为 45°，四个轮子转过四分之一圈，前轮同时转向。行驶距离需要和车身位移分别设置，当前没有自动里程推算和悬挂模拟。反向求解把旋转写入 FK 并清零程序控制通道。

新模板使用 `modules` 按关节名保存属性，旧版 `ik` 数组仍可加载。带有 `reference_span` 的模板会按模型最大尺寸缩放轮胎半径。完整字段见[英文说明](README.md)。

## 添加体型

在目标项目的 `Config/MeshToRig/` 下放置 JSON 文件，重启后文件名会出现在菜单中。以下例子可保存为 `Fork.json`。每个关节按名称、父关节、归一化坐标排列。坐标依次沿前、右、上三个轴，0 与 1 是模型包围盒两端。内置 `root` 位于网格原点，按父关节在前的顺序写入。名称使用字母、数字与下划线，以字母开头。左右侧分别以 `_l` 和 `_r` 结尾。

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

每个 `ik` 条目声明起点、弯折点、末端和直链的备用弯曲方向。三个关节必须直接相连，各条 IK 链的关节不能重叠。省略 `ik` 时整棵树使用 FK。模板按包围盒缩放，精调可使用关节预览。

## Python 扩展

在 UE 编辑器 Python 中可以批处理，或用自己的关节预测器替换拟合函数。

```python
import unreal
import mesh_to_rig as mtr

source = unreal.load_asset("/Game/Characters/SM_Creature")
guides = mtr.fit(source, profile="Quadruped", facing="+X")
mesh, rig = mtr.generate(source, guides=guides, skin="Auto")
```

用 `mtr.register_profile("MyProfile", fitter)` 注册自定义函数。函数接收 `surface, segments`，返回 `mtr.Guides()`。调用 `joint(name, parent, position)` 和可选的 `ik(start, bend, end, pole)` 描述分支。拟合空间单位为厘米，+X 朝前、+Y 朝右、+Z 朝上。可查询 `surface.points`、`surface.parts`、`surface.section(axis, value)` 和 `surface.snap(estimate, tolerance)`。在运行时注册后调用 `mesh_to_rig.editor.install_menu()` 刷新菜单；再次启动时需要重新注册 Python 函数。
