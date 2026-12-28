# 验证记录

**制作环境**　Windows AMD64、Python 3.11.16、bpy 4.5.9 LTS、NVIDIA RTX 4060、Cycles OptiX、FFmpeg 9.0.2。另一台电脑使用 macOS arm64、Python 3.11.16、bpy 4.5.9 LTS 读取同一份缓存。

下列命令从工程根目录运行。txt 记录保留了程序实际打印的检查行，去掉了本地目录和 Blender 的逐帧进度。验证程序不保存对工程的改动。

| 操作 | Windows | Mac |
| --- | --- | --- |
| `python -B 01_project/tools/audit_scene.py` | [embedded](embedded.txt) | [mac](mac.txt) |
| `python -B 01_project/tools/audit_scene.py --rebake main` | [重雪](main.txt) | — |
| `python -B 01_project/tools/audit_scene.py --rebake light` | [轻雪](light.txt) | — |
| `python -B 01_project/tools/audit_scene.py --rebake braced` | [加固](braced.txt) | — |
| `python -B 01_project/tools/audit_scene.py --rebake isolated` | [隔离夹层](isolated.txt) | — |
| `python -B 01_project/tools/audit_scene.py --rebake no_snow_loft` | [仅屏蔽雪与夹层的碰撞](no_snow_loft.txt) | — |
| `python -B 01_project/tools/check_motion.py 03_cache` | — | [独立阈值复核](motion.txt) |
| `python -B 01_project/tools/impact.py` | — | [碰撞盒与夹层响应](contact.txt) |

## 复渲的逐像素差异

主序列由保存后的工程重开渲染。重开另一个独立进程复渲第 33 帧，比较 [序列帧](../../04_render/wide/H07_0033.png) 与 [复渲帧](repeat_0033.png)。两图以 RGB48LE 解码，先转为有符号 32 位数，再逐通道取绝对差。共 2,764,800 个通道值，[实测数据](repeat_metrics.json)中的平均绝对差约为 5.60，最大差为 125，量程为 0 至 65,535。两图存在细微数值差异。归一化平均绝对差约为 0.00855%。

若修改了刚体或连接，请在副本上清除烘焙后重算。Blender 在更新依赖图时可能将缓存标为需要更新。原始工程在两台机器上都能直接读出 96 帧已烘焙的运动数据。检查以 `is_baked`、缓存覆盖范围、逐帧变换和独立重算为依据。
