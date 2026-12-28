# 木结构仓库被积雪压垮

**H07 · BA-246/270**　单镜头　4 秒　24 fps　1280 × 720　无声

[成片 MP4](07_output/H07.mp4) · [低码率小样](08_preview/H07_proxy.mp4) · [Blender 源工程](01_project/H07.blend) · [逐帧母版](04_render/wide/) · [权利附件](RIGHTS.md)

![第 1、48、96 帧](08_preview/contact.png)

## 看哪几帧

从敞开的装卸门望向夹层。屋脊附近的积雪加压，右坡内侧先失去支撑，屋面向屋脊一侧倾落。中央屋面绕檐口转动，内缘砸落到夹层。其余几块随断裂的支座一起落下，木板和雪块在装卸区堆积。最里面一跨保持完整，便于对比。

![由积雪接触至碎片落地的六个时间点](08_preview/sequence.png)

沿仓库纵深，从装卸门向后依次是 00 至 04 跨。下表由交付的重雪运动记录算得。第一列时间取该跨主雪块与屋面首次接近，第二列和末列取中心高度变化。中间两列描述碰撞附近的几何状态。

| 跨号 | 雪与屋面接近 | 屋面下降超过 0.12 m | 屋面与夹层接近 | 当帧屋面外缘高于内缘的倾角 | 夹层下降超过 0.12 m |
| --- | ---: | ---: | ---: | ---: | ---: |
| 00 | 12 | 15 | 33 | 9.39° | 36 |
| 01 | 11 | 14 | 32 | 8.71° | 35 |
| 02 | 9 | 13 | 28 | 35.71° | 31 |
| 03 | 13 | 15 | 33 | 9.80° | 36 |
| 04 | 7 | 保持 | 未接近 | — | 保持 |

`impact.py` 用两碰撞盒的面法线及两组棱的叉积作为候选分离轴，投影间隙上限为 0.015 m。表中“接近”是整帧采样的近似观察点。实际接触及连接断裂发生在求解子步内。夹层中心首次下降超过 1 mm 的帧为 33、32、28、33，与对应的接近帧一致。详细记录见 [contact.txt](08_preview/verification/contact.txt)。

## 怎样验证倒塌原因

用 Blender 4.5.9 LTS 打开 `01_project/H07.blend`，无需启用脚本，按空格或拖动时间轴。查看动力学时可打开叠加层，按名称选择刚体和约束。回到相机视图可用小键盘 0。工程采用米制、比例 1，固定相机焦距 38 mm，轨迹可以编辑。

- `Drift 02.0` 至 `Drift 02.2` 是中央跨的三个主要雪块，合计质量参数为 4.7。每跨还有十颗独立的松散雪粒。雪块、屋面和夹层的运动全部来自刚体解算。木料、螺栓和雪壳等外观细节跟随对应的物理载体。
- `Roof 02` 屋脊侧以可断开的固定约束 `Ridge seat 02` 保持位置。外侧的 `Outer eave 02` 为可断开的铰链。夹层 `Loft 02` 由自己的固定约束 `Loft seat 02` 支承。固定约束的另一端引用静止的 Floor 作为世界锚点。
- 刚体世界每帧 12 个子步，迭代 28 次，时间缩放为 0.60。碰撞形状为盒体，木材连接按阈值破断，周围固定装饰不逐件参与求解。参数为虚构动画设置，不用于工程承载评估。

只在另存副本中操作。回到第 1 帧，在场景的刚体世界缓存面板删除烘焙，改动下表中一项，再从第 1 帧烘焙至第 96 帧。每次换条件都从原工程重开。可直接在命令行用下文工具完成同一操作，工具不会回写源工程。

| 复算 | 唯一改动 | 实测结果 |
| --- | --- | --- |
| main | 保持工程原值 | 前四跨先屋面、后夹层下落 |
| light | 将每跨三个 Drift 的合计质量降为 0.05 | 所有屋面和夹层保持 |
| braced | 关闭五个 Ridge seat 的 Breaking，保留重雪 | 所有屋面和夹层保持 |
| isolated | 仅让夹层使用独立碰撞组，保留重力及支座 | 屋面照常下落，五跨夹层全部保持 |
| no_snow_loft | 让雪与夹层分组，屋面和地面仍与两组碰撞 | 前四跨夹层仍在原来的帧达到下降阈值 |

最后两组对照用于区分楼板受撞和积雪直接砸落两种原因。逐帧数据及字段见 [03_cache](03_cache/README.md)。可播放缓存内嵌于工程，交付的 JSON 无需导入。

## 复验命令

从工程包根目录运行。Python 3.11 标准库即可做文件和高度复核。视频解码另需可执行的 FFprobe。场景检查和重算使用 CPython 3.11 与 bpy 4.5.9。请保留断言，避免使用 Python 的 -O 选项。

```sh
python -B verify.py --video
python -B 01_project/tools/check_motion.py 03_cache
python -B 01_project/tools/impact.py
python -B 01_project/tools/audit_scene.py
python -B 01_project/tools/audit_scene.py --rebake main
python -B 01_project/tools/audit_scene.py --rebake light
python -B 01_project/tools/audit_scene.py --rebake braced
python -B 01_project/tools/audit_scene.py --rebake isolated
python -B 01_project/tools/audit_scene.py --rebake no_snow_loft
```

Windows 与另一台 Mac 重开后各自比对所有 75 个动态刚体在全部 96 帧的位置和四元数。Windows 还执行了五组重算。可查 [Windows 回放](08_preview/verification/embedded.txt)、[Mac 回放](08_preview/verification/mac.txt) 和 [各组运行输出](08_preview/verification/)。跨系统复验以烘焙回放为准，独立重算可能因版本、硬件及浮点误差改变接触细节。

在具有 NVIDIA OptiX 的机器上，可用下列命令分别复渲第 33 帧、整镜渲染或从代码重建工程。请指定未占用的新路径。使用其他设备时可以在 Blender 中选择对应 Cycles 设备，保留原采样与色彩设置。

```sh
python -B 01_project/tools/audit_scene.py --render check33.png
python -B 01_project/tools/paint.py --out frames_copy
python -B 01_project/tools/warehouse.py --out rebuild --save
```

## 渲染核对

![同帧对照，左为成片源帧，右为独立重开复渲](08_preview/compare.png)

- [第 33 帧母版](04_render/wide/H07_0033.png) · [独立复渲](08_preview/verification/repeat_0033.png) · [16 位 RGB 逐通道差异](08_preview/verification/repeat_metrics.json)
- Cycles 在 RTX 4060 上以 64 采样渲染，启用 OpenImageDenoise，色彩变换 AgX、Medium High Contrast。原始 PNG 与复渲 PNG 以解码像素比较，允许 GPU 计算及降噪产生微小差异。
- [文件清单与哈希](manifest.json) · [分镜与帧范围](shotlist.csv) · [编码方法](05_edit/README.md) · [第三方清单](02_assets/BOM.csv)
