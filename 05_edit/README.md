# 后期与编码

单镜头连续输出，帧序与工程一致，无剪辑、插帧、变速、片外字幕或额外合成工程。使用 FFmpeg 从 RGB 16 位 PNG 序列输出 H.264，像素格式 yuv420p，BT.709，24 fps。以下命令从工程根目录运行，生成新的副本。

```sh
ffmpeg -n -framerate 24 -start_number 1 -i 04_render/wide/H07_%04d.png -frames:v 96 -an -vf "scale=1280:720:flags=lanczos:out_color_matrix=bt709:in_range=full:out_range=tv,format=yuv420p" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -threads 4 -preset slow -crf 16 -maxrate 18M -bufsize 18M -movflags +faststart -map_metadata -1 reencode.mp4
```

小样采用相同流程，缩至 768×432，CRF 26，最高码率和缓冲参数均设为 850k。播放器可能存在色彩管理差异，以逐帧 PNG 为母版。交付时剥离了 PNG 中的 EXIF 及文本元数据，保留原始 IDAT 数据。
