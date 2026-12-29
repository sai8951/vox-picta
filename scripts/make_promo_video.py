"""Create a still-image promo video with audio using FFmpeg (no Python dependencies)."""
import shutil
import subprocess
import tempfile
from pathlib import Path


def make_promo_video(cfg):
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        raise RuntimeError('FFmpeg not found. Install it with: brew install ffmpeg')
    audio = Path(cfg['audio_path']).expanduser().resolve(strict=True)
    image = Path(cfg['image_path']).expanduser().resolve(strict=True)
    output = Path(cfg['output_path']).expanduser().resolve()
    if output in (audio, image):
        raise ValueError('Output must not overwrite an input.')
    if output.suffix.lower() != '.mp4':
        raise ValueError('Output must be an MP4 file.')
    w, h = cfg.get('width', 1080), cfg.get('height', 1080)
    p = cfg.get('padding', 0)
    fps = cfg.get('fps', 30)
    crf = cfg.get('crf', 18)
    if any(not isinstance(x, int) for x in (w, h, p, fps, crf)) or w <= 0 or h <= 0 or w % 2 or h % 2 or p < 0 or 2*p >= min(w,h) or fps <= 0 or not 0 <= crf <= 51:
        raise ValueError('Invalid dimensions, padding, fps or CRF.')
    color = cfg.get('background_color', '#F5F2ED').replace('#', '0x', 1)
    vf = (f'scale={w-2*p}:{h-2*p}:force_original_aspect_ratio=decrease:force_divisible_by=2,'
          f'pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color={color},setsar=1')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='vox-picta-', dir=output.parent) as tmp:
        tmp = Path(tmp)
        if cfg.get('subtitle_path'):
            shutil.copyfile(Path(cfg['subtitle_path']).expanduser().resolve(strict=True), tmp/'captions.srt')
            vf += ',subtitles=captions.srt'
        target = tmp/'video.mp4'
        cmd = [ffmpeg, '-hide_banner', '-nostdin', '-y', '-loop', '1', '-framerate', str(fps), '-i', str(image),
               '-i', str(audio), '-map', '0:v:0', '-map', '1:a:0', '-map_metadata', '-1', '-map_chapters', '-1',
               '-vf', vf, '-c:v', 'libx264', '-preset', cfg.get('preset', 'fast'), '-tune', 'stillimage',
               '-crf', str(crf), '-pix_fmt', 'yuv420p', '-threads', '4', '-filter_threads', '2',
               '-c:a', 'aac', '-b:a', cfg.get('audio_bitrate', '256k'), '-ar', str(cfg.get('audio_sample_rate', 48000)),
               '-shortest', '-movflags', '+faststart', str(target)]
        subprocess.run(cmd, cwd=tmp, check=True)
        if output.exists() and not cfg.get('overwrite', False):
            raise FileExistsError(output)
        target.replace(output)
    return output


if __name__ == '__main__':
    cfg = {
        'audio_path': '/Users/sai8951/Desktop/sonivestigia_project/vox-picta/ad/Vox-Picta_debut.MP4',
        'image_path': '/Users/sai8951/Desktop/sonivestigia_project/vox-picta/ad/Vox-Picta_debut_with-caption.png',
        'output_path': '/Users/sai8951/Desktop/sonivestigia_project/vox-picta/ad/Vox-Picta_debut_ad_16x9.mp4',

        'width': 1600,
        'height': 900,
        'fps': 30,
        'crf': 18,
        'preset': 'fast',

        'audio_bitrate': '256k',
        'audio_sample_rate': 48000,

        'background_color': '#F5F2ED',
        'padding': 80,

        'subtitle_path': '/Users/sai8951/Desktop/sonivestigia_project/vox-picta/ad/Vox-Picta_debut.srt',  # Optional SRT file for subtitles
        'subtitle_font': 'Georgia',
        'subtitle_font_size': 48,
        'subtitle_color': '#333333',
        'subtitle_position': 'center',

        'overwrite': False,
    }

    print(make_promo_video(cfg))
