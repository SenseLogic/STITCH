![](https://github.com/senselogic/STITCH/blob/master/LOGO/stitch.png)

# Stitch

Video clip merger.

## Descriptions

Stitch allows to create MP4 video files by merging parts of other video files, based on a CSV file which contains the list of input and output video files.

## Command line

```
python [options] stitch.py <data_file_path>
```

### Options

```
--ffmpeg-folder <ffmpeg_folder_path>
--compression <video_compression=20>
```

## Data format

```csv
input_video_relative_file_path,start_time,end_time
input_video_relative_file_path|filter,start_time,end_time
input_video_relative_file_path|filter_1|filter_2|...,start_time,end_time
>>output_video_relative_file_path
>>output_video_relative_file_path,output_width
>>output_video_relative_file_path,,output_height
>>output_video_relative_file_path,output_width,output_height
```

### Output size

Width/height on `>>` rows are optional and follow FFmpeg `scale` rules:

| Marker | Scale |
| --- | --- |
| `>>output.mp4` | none (keep native size / aspect ratio) |
| `>>output.mp4,1920` | `scale=1920:-2` |
| `>>output.mp4,,1080` | `scale=-2:1080` |
| `>>output.mp4,1920,-2` | `scale=1920:-2` |
| `>>output.mp4,1920,1080` | `scale=1920:1080` |

`-1` / `-2` keep aspect ratio (`-2` also forces an even dimension).

### Filters

Filters after the video path are separated by `|`. Each filter is translated, then reassembled into an FFmpeg filter chain (comma-separated).

Friendly crop syntax (margins: left, right, top, bottom):

```
crop <left> <right> <top> <bottom>
```

- Value with a dot → fraction of width (`iw`) or height (`ih`)
- Value without a dot → pixels

Example: `video.mp4|crop 0.1 0.2 128 250|hflip` becomes FFmpeg:

```
crop=iw-iw*0.1-iw*0.2:ih-128-250:iw*0.1:128,hflip
```

Other filters (for example `hflip`, `vflip`, or raw FFmpeg filter strings) are passed through unchanged.

Output files always get square-pixel SAR (`setsar=1`), so the stored display aspect ratio matches the final frame size after crop/scale.

## Example

```
video_1.mp4,00:00:01.000,00:00:04.000
video_2.mp4|hflip,2.5,5.5
video_1.mp4,00:00:03.000,00:00:06.000
>>../OUT/video_1.mp4
video_2.mp4,1,4
video_1.mp4|crop 0.1 0.2 128 250|hflip,2.5,5.5
video_2.mp4,3,6
>>../OUT/video_2.mp4,1920,-2
```

```
python --ffmpeg-folder /TOOL/FFMPEG/bin/ --compression 23 stitch.py data.csv
```

## Dependencies

*   FFmpeg
*   FFprobe

## Version

0.1

## Author

Eric Pelzer (ecstatic.coder@gmail.com).

## License

This project is licensed under the GNU General Public License version 3.

See the [LICENSE.md](LICENSE.md) file for details.
