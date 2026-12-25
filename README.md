# Convert Videos

[![Current version](https://badge.fury.io/py/convert_videos.svg)](https://badge.fury.io/py/convert_videos)
[![Downloads](https://pepy.tech/badge/convert_videos/month)](https://pepy.tech/project/convert_videos)

[![Build status](https://github.com/justin8/convert_videos/actions/workflows/build-test.yml/badge.svg)](https://github.com/justin8/convert_videos/actions/workflows/build-test.yml)
[![codecov](https://codecov.io/gh/justin8/convert_videos/branch/master/graph/badge.svg)](https://codecov.io/gh/justin8/convert_videos)

This tool allows bulk conversion of videos using ffmpeg, including with hardware acceleration.

By default it will append the codec name to the file, e.g. `Best Movie Ever.avi` -> `Best Movie Ever - x265.mkv`. This can be optionally overridden using the `--in-place` flag.

Videos are only converted if they do not already match the desired codec, allowing you to process a folder of mixed format files and only convert the ones you desire. This can optionally be overridden.

## Usage

Run directly without installing using [`uvx`](https://docs.astral.sh/uv/guides/tools/):

```bash
# Convert all videos in a directory to HEVC (x265)
uvx convert-videos /path/to/videos

# Run in-place with hardware acceleration (e.g. AMD, Nvidia, Intel, or auto-detect)
uvx convert-videos --in-place --encoder auto-detect -q 22 /path/to/videos

# Keep only English audio and subtitles
uvx convert-videos --audio-language eng --subtitle-language eng /path/to/videos

# Perform a dry-run with verbose output
uvx convert-videos --dry-run -v /path/to/videos
```

You can also install it as a persistent tool:

```bash
uv tool install convert-videos
# or
pip install convert-videos
```

### Options

```
Usage: convert-videos [OPTIONS] DIRECTORIES...

Options:
  --version                       Show the version and exit.
  -i, --in-place                  Replace the original files instead of
                                  appending the new codec name
  -f, --force                     Force conversion even if the format of the
                                  file already matches the desired format
  --video-codec TEXT              A target video codec. Supported codecs:
                                  HEVC, AVC  [default: HEVC]
  -q, --quality INTEGER           The quantizer quality level to use.
                                  [default: 17]
  -p, --preset TEXT               FFmpeg preset to use.  [default: slow]
  -w, --width INTEGER             Specify a new width to enable resizing of
                                  the video
  --extra-input-args TEXT         Specify any extra arguments you would like
                                  to pass to FFMpeg input here
  --extra-output-args TEXT        Specify any extra arguments you would like
                                  to pass to FFMpeg output here
  --audio-codec TEXT              A target audio codec  [default: AAC]
  --audio-channels INTEGER        The number of channels to mux sound in to
                                  [default: 2]
  --audio-bitrate INTEGER         The bitrate to use for the audio codec
                                  [default: 160]
  --temp-dir TEXT                 Specify a temporary directory to use during
                                  conversions instead of the system default
  -v, --verbose                   Enable verbose log output
  --container TEXT                Specify a video container to convert the
                                  videos in to  [default: mkv]
  --dry-run                       Do not make actual changes
  --encoder [auto-detect|software|nvidia|intel|intel-hq|intel-archive|amd]
                                  Optionally use a hardware encoder to speed
                                  things up.  [default: auto-detect]
  --audio-language TEXT           Only include audio streams in this language
  --subtitle-language TEXT        Only include subtitle streams in this
                                  language
  --minimum-size-per-hour INTEGER
                                  Skip videos smaller than this threshold (in
                                  MB per hour of duration).
  -h, --help                      Show this message and exit.
```

## Autocomplete

To enable auto-completion:

**zsh**
Add the below to `~/.zshrc`
`eval "$(_CONVERT_VIDEOS_COMPLETE=zsh_source convert-videos)"`

**bash**
Add the below to `~/.bashrc`
`eval "$(_CONVERT_VIDEOS_COMPLETE=bash_source convert-videos)"`

**fish**
Add the following to `~/.config/fish/completions/convert-videos.fish`
`eval (env _CONVERT_VIDEOS_COMPLETE=fish_source convert-videos)`

## File output

### Container

The default output container is `mkv` format. This can be changed with the `--container` flag to anything that is supported by FFMPEG and the chosen video and audio codecs

## Video output

Default settings is HEVC/x265 at quality of 17 with the `slow` preset.

### Codecs

Currently only HEVC (x265) and AVC (h264) are supported for video codecs.

### Resizing

Videos can be resized automatically by providing a width. Height is automatically calculated to ensure that the aspect ratio is maintained.

### Hardware Acceleration

Hardware acceleration is supported on AMD, nVidia, and Intel devices.

Caveats for AMD:

- Conversions use VA-API with CQP (Constant Quantization Parameter) mode for the quality setting.

Caveats for nVidia:

- Conversions use constqp mode for the quality setting instead of CRF, as nvenc does not support CRF.
- b-frames are not currently supported; nvenc itself supports them on 20xx+ series graphics cards.

Caveats for Intel:

- Conversions use global_quality mode as CRF isn't supported on Intel hardware. ICQ and LA-ICQ are apparently better, but only supported on Windows.
- By default, `intel` enables `-extbrc 1`.
- Additional Intel presets are available via `--encoder intel-hq` (full QSV quality suite: `-low_power 0 -extbrc 1 -mbbrc 1 -rdo 1 -look_ahead_depth 40 -adaptive_i 1 -adaptive_b 1 -b_strategy 1`) and `--encoder intel-archive` (full + archive QSV quality suite: `-low_power 0 -extbrc 1 -mbbrc 1 -rdo 1 -look_ahead_depth 100 -adaptive_i 1 -adaptive_b 1 -b_strategy 1 -scenario archive -bf 7 -refs 4 -transform_skip 1`).
- Look-ahead (`-look_ahead 1`) is only added for AVC/H.264.
- There is a bug (current as of 2023-05) where all videos converted with Intel's QSV with FFMPEG have a single I-frame at the start and no more; all Intel encoders enforce `-g:v 120` to work around this.
- 10-bit HEVC videos often cause issues with the Intel decoder.

## Audio output

Default settings is 160kbps 2 channel AAC.

All audio streams will be included by default unless a language filter is specified with `--audio-language`.

## Subtitles

All subtitles will be copied from the source if they exist unless a language filter is specified with `--subtitle-language`.

## Skipping Already-Compressed Videos

Use `--minimum-size-per-hour <MB>` to skip files that are already small enough to not warrant re-encoding:

```bash
# Skip any video smaller than 500 MB per hour of playtime (e.g. a 2-hour movie under 1 GB is skipped)
uvx convert-videos --minimum-size-per-hour 500 /path/to/videos
```
