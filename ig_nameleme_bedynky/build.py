import subprocess, math, sys
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance

D = '/home/user/cloude-feki/ig_nameleme_bedynky'
S = D + '/src/'
W, H, FPS = 1080, 1920, 30
RED = (179, 32, 45)
F = '/usr/share/fonts/opentype/inter/InterDisplay-'
def font(w, s): return ImageFont.truetype(F + w + '.otf', s)

def load(name):
    im = ImageOps.exif_transpose(Image.open(S + name)).convert('RGB')
    return ImageEnhance.Contrast(im).enhance(1.04)

def cover_fit(im, w, h):
    r = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))

def label(img, lines, y, sizes=None, bg=RED, fg='white', anchor_center=True):
    """Řádky textu v červených boxech pod sebou, vycentrované."""
    d = ImageDraw.Draw(img)
    sizes = sizes or [88] * len(lines)
    for t, s in zip(lines, sizes):
        f = font('Black' if s >= 80 else 'Bold', s)
        b = d.textbbox((0, 0), t, font=f)
        tw, th = b[2] - b[0], b[3] - b[1]
        px, py = 34, 22
        x = (W - tw) // 2 if anchor_center else 80
        x = max(70, x)
        d.rounded_rectangle((x - px, y - py, x + tw + px, y + th + py), 18, fill=bg)
        d.text((x - b[0], y - b[1]), t, font=f, fill=fg)
        y += th + 2 * py + 14
    return img

def ease(t): return 0.5 - 0.5 * math.cos(math.pi * t)

# --- REEL ---
shots = [
    ('3747c9b1.jpg', 2.2, ['Dárek na poslední', 'chvíli?'], 300, 'in'),
    ('76f7be7c.jpg', 1.6, ['Bedýnky jsou', 'hotové'], 300, 'out'),
    ('6bf56e22.jpg', 1.6, ['Mlejnické svářo,', 'med, škvarkovka'], 300, 'in'),
    ('b5fd0dd6.jpg', 1.4, ['Malá'], 300, 'out'),
    ('3d2f5086.jpg', 1.4, ['Střední'], 300, 'in'),
    ('082fc1f8.jpg', 1.6, ['Velká, zabalená', 'i s mašlí'], 300, 'out'),
    ('f0e95d55.jpg', 1.8, ['Přijďte vybrat'], 300, 'in'),
]
CTA_DUR = 2.6

def render_frames():
    for name, dur, txt, ty, mode in shots:
        base = cover_fit(load(name), int(W * 1.12), int(H * 1.12))
        overlay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        label(overlay, txt, ty, [86] * len(txt))
        n = round(dur * FPS)
        for i in range(n):
            p = ease(i / max(1, n - 1))
            z = 1.0 + 0.10 * (p if mode == 'in' else 1 - p)
            cw, ch = W * 1.12 / z, H * 1.12 / z
            cx, cy = base.width / 2, base.height / 2
            fr = base.crop((cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)).resize((W, H), Image.BILINEAR)
            fr.paste(overlay, (0, 0), overlay)
            yield fr
    # CTA
    n = round(CTA_DUR * FPS)
    cta = Image.new('RGB', (W, H), RED)
    d = ImageDraw.Draw(cta)
    def c(t, y, f, fill='white'):
        b = d.textbbox((0, 0), t, font=f); d.text(((W - (b[2] - b[0])) // 2 - b[0], y), t, font=f, fill=fill)
    c('NAMELEME', 640, font('Black', 140))
    c('farmářská prodejna', 810, font('SemiBold', 64))
    c('Nové Strašecí', 980, font('Bold', 72))
    c('@_nameleme_', 1110, font('Medium', 58), (255, 225, 225))
    for i in range(n):
        yield cta

def reel():
    out = D + '/nameleme_bedynky_reel.mp4'
    tmp = D + '/frames/silent.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for fr in render_frames():
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    # tichá AAC stopa kvůli kompatibilitě, hudbu přidat v aplikaci
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', tmp, '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-shortest',
                    '-map_metadata', '-1', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', out], check=True)

def reel_cover():
    im = cover_fit(load('3747c9b1.jpg'), W, H)
    label(im, ['Dárek na poslední', 'chvíli?'], 520, [92, 92])  # uvnitř výřezu 3:4 (y 240-1680)
    label(im, ['Hotové bedýnky v prodejně'], 860, [56])
    im.save(D + '/nameleme_bedynky_cover.jpg', quality=92)

def story_bedynky():
    im = cover_fit(load('f0e95d55.jpg'), W, H)
    label(im, ['Dárek na poslední', 'chvíli?'], 280, [92, 92])
    label(im, ['Bedýnky máme hotové.', 'Malé, střední i velké.'], 560, [60, 60])
    d = ImageDraw.Draw(im)
    d.rectangle((0, H - 380, W, H - 220), fill=RED)
    f = font('Bold', 58); t = 'NAMELEME  ·  Nové Strašecí'
    b = d.textbbox((0, 0), t, font=f); d.text(((W - b[2] + b[0]) // 2 - b[0], H - 330), t, font=f, fill='white')
    im.save(D + '/nameleme_bedynky_story.jpg', quality=92)

def story_ginger():
    ph = load('ginger.jpg')
    ph = ph.resize((W, round(ph.height * W / ph.width)), Image.LANCZOS)  # 1080x1440
    im = Image.new('RGB', (W, H), RED)
    ph = ph.crop((0, 110, W, 110 + 1260))
    im.paste(ph, (0, 280))
    d = ImageDraw.Draw(im)
    def c(t, y, f, fill='white'):
        b = d.textbbox((0, 0), t, font=f); d.text(((W - (b[2] - b[0])) // 2 - b[0], y), t, font=f, fill=fill)
    c('Nově u nás', 120, font('Black', 104))
    c('Ginger Shot', 1580, font('Black', 72))
    c('zázvor s mangem · 50 ml', 1670, font('SemiBold', 48))
    im.save(D + '/nameleme_ginger_story.jpg', quality=92)

if __name__ == '__main__':
    reel_cover(); story_bedynky(); story_ginger()
    if 'noreel' not in sys.argv:
        reel()
