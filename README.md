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
--ffmpeg <ffmpeg_folder_path>
--quality <video_encoding_quality>
```

## Data format

```csv
input_video_relative_file_path,start_time,end_time
input_video_relative_file_path|filter,start_time,end_time
"input_video_relative_file_path|filter_1,filter_2,...",start_time,end_time
>>output_video_relative_file_path,output_width,output_height
```

## Example

```
video_1.mp4,00:00:01.000,00:00:04.000
video_2.mp4|hflip,2.5,5.5
video_1.mp4,00:00:03.000,00:00:06.000
>>../OUT/video_1.mp4,1920,1080
video_2.mp4,1,4
"video_1.mp4|hflip,vflip",2.5,5.5
video_2.mp4,3,6
>>../OUT/video_2.mp4,1920,1080
```

```
python --ffmpeg /TOOL/FFMPEG/bin/ --quality 23 stitch.py data.csv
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
