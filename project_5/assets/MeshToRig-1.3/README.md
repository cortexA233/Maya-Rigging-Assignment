# Mesh to Rig 1.3 · UE 5.8.3 验收

[场景实拍](gallery.png) · [各模型实测数据](validation.json) · [输入文件、署名、许可及修改说明](../../IronRig/SourceArt/TestModels/README.md) · [插件操作说明](../../IronRig/Plugins/MeshToRig/README.zh-CN.md)

用安装包在独立工程里导入 14 个静态模型。基础验收通过 14 个，附加压力测试共 78 个姿势，其中 66 个没有触发警告，12 个检测到新的三角面交叉。所有生成的 Skeletal Mesh、Skeleton 和原生 Control Rig 已在独立工程重载，默认 Control Rig 和引导数据均可读取。

## 逐模型结果

| 模板 | 模型 | 压力姿势数 | 需复查的姿势 |
| --- | --- | ---: | --- |
| Biped | Man | 6 | 无 |
| Biped | Woman | 6 | 左脚抬起、下蹲、转头 |
| Quadruped | Fox_Static | 6 | 无 |
| Quadruped | ShibaInu | 6 | 左后脚抬起 |
| Hexapod | WorkerAnt | 8 | 分别抬六条腿、下蹲 |
| Hexapod | StagBeetle | 8 | 转头 |
| Spider | Spider_Static | 10 | 无 |
| Spider | BlockSpider | 10 | 无 |
| Vehicle | sedan | 3 | 无 |
| Vehicle | Pickup | 3 | 无 |
| Chain | Fish | 3 | 无 |
| Chain | Snake | 3 | 无 |
| Custom | DeskLamp | 3 | 无 |
| Custom | DeskFan | 3 | 无 |

两个 Custom 案例采用模型说明中提供的局部关节坐标。其余用内置模板和指定的朝向、蒙皮方式。各个模型在场景中按展示需要缩放，测量使用网格自身的厘米坐标。

## 修正与边界

- 锹甲的鞘翅、躯干、眼部和触角等共 3,456 个参考顶点。1.2 中有 3,056 个受腿骨影响，1.3 中为 0。逐条抬腿 10 cm 的对照测试中，最大非目标位移估算从 10.47 cm 降到 0。转头姿势仍有交叉提示。[腹部权重](wing-weights.png)
- 工蚁使用从足端追踪的分支来找关节。深度折叠的腿还需要稳定的次轴。修正后压力姿势中最大边长比为 1.28，仍应检查膝和躯干附近的穿插。[工蚁抬腿](ant-review.png)
- 双足模板减少近直腿向内侧翻折。女性人形在部分动作下仍有局部交叉。[人形前臂权重和轴向](arm-weights.png) · [女性人形抬脚](knee-review.png)
- 基础检查涵盖关节、控制器、正反向求解、权重和独立运动，压力检查另外比较静止与变形表面。结果来自原生骨骼变换与最终权重的线性蒙皮估算。交叉提示需人工确认。相切、共面和已有交叉不作为新增穿插，已相交独立部件的三角形接触对变化另计。车辆的轮拱间隙、衣物碰撞和整段动画仍需回放确认。

## 如何复查

在验收工程的 `Content/MeshToRigChecks_296f0922/Rigs` 中选择一个 SK 资产，使用 **Mesh to Rig → Inspect Binding**。**Next Pose** 和 **Previous Pose** 切换姿势，紫色标出交叉区域。**Return to Guides** 后选择关节，使用 **Show / Hide Weights** 查看权重。查看工程下的 `Saved/MeshToRig/*_stress.json` 可获得样本顶点、部件、影响骨骼和处理建议。

在测试工程执行 [verify_models.py](../../IronRig/SourceArt/TestModels/verify_models.py) 可重新生成全部 14 个用例。输出目录每次带新的随机编号。
