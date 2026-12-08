#!/usr/bin/env bash
# Build video.mp4 and keyframes.jpg for the Astral Age entry.
# 8 original scenes (540x960) -> slow zoom each -> 1s crossfades ->
# 45s vertical 1080x1920 H.264 video with the original ambient soundtrack.
# Then the keyframes sheet exactly as the kit rules prescribe.
set -euo pipefail
cd "$(dirname "$0")"

python3 generate_video.py build/scenes
python3 generate_audio.py build/audio.wav 45

# Each scene holds 6.5s (156 frames at 24fps) with a slow zoom; scenes are
# chained with 1s crossfades, so total = 8*6.5 - 7*1 = 45s.
ffmpeg -v error -y \
  -loop 1 -t 6.5 -i build/scenes/scene-0.png \
  -loop 1 -t 6.5 -i build/scenes/scene-1.png \
  -loop 1 -t 6.5 -i build/scenes/scene-2.png \
  -loop 1 -t 6.5 -i build/scenes/scene-3.png \
  -loop 1 -t 6.5 -i build/scenes/scene-4.png \
  -loop 1 -t 6.5 -i build/scenes/scene-5.png \
  -loop 1 -t 6.5 -i build/scenes/scene-6.png \
  -loop 1 -t 6.5 -i build/scenes/scene-7.png \
  -i build/audio.wav \
  -filter_complex "\
[0:v]zoompan=z='min(zoom+0.0009,1.12)':d=156:s=1080x1920:fps=24[v0]; \
[1:v]zoompan=z='min(zoom+0.0009,1.12)':d=156:s=1080x1920:fps=24[v1]; \
[2:v]zoompan=z='min(zoom+0.0009,1.12)':d=156:s=1080x1920:fps=24[v2]; \
[3:v]zoompan=z='min(zoom+0.0009,1.12)':d=156:s=1080x1920:fps=24[v3]; \
[4:v]zoompan=z='min(zoom+0.0009,1.12)':d=156:s=1080x1920:fps=24[v4]; \
[5:v]zoompan=z='min(zoom+0.0009,1.12)':d=156:s=1080x1920:fps=24[v5]; \
[6:v]zoompan=z='min(zoom+0.0009,1.12)':d=156:s=1080x1920:fps=24[v6]; \
[7:v]zoompan=z='min(zoom+0.0009,1.12)':d=156:s=1080x1920:fps=24[v7]; \
[v0][v1]xfade=transition=fade:duration=1:offset=5.5[x1]; \
[x1][v2]xfade=transition=fade:duration=1:offset=11[x2]; \
[x2][v3]xfade=transition=fade:duration=1:offset=16.5[x3]; \
[x3][v4]xfade=transition=fade:duration=1:offset=22[x4]; \
[x4][v5]xfade=transition=fade:duration=1:offset=27.5[x5]; \
[x5][v6]xfade=transition=fade:duration=1:offset=33[x6]; \
[x6][v7]xfade=transition=fade:duration=1:offset=38.5,format=yuv420p[vout]" \
  -map "[vout]" -map 8:a -t 45 -c:v libx264 -crf 20 -preset medium \
  -c:a aac -b:a 128k -movflags +faststart video.mp4

# Keyframes sheet, exactly as the kit rules prescribe.
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
rm -f still-*.png

echo "--- video.mp4 ---"
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_name,width,height -of default=noprint_wrappers=1 video.mp4
echo "--- keyframes.jpg ---"
ffprobe -v error -show_entries stream=width,height -of csv=p=0 keyframes.jpg
ls -la video.mp4 keyframes.jpg
