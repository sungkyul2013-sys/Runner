"""castvideo.py out.mp4   voice samples one after another, with who is speaking and what is said"""
import sys, os, subprocess, json, numpy as np, soundfile as sf; from PIL import Image, ImageDraw, ImageFont
S = '/tmp/claude-0/s/673020358756/scratchpad/'; A = S + 'audio/casting/'; F = S + 'fonts/pretendard/package/dist/public/static/Pretendard-%s.otf'; f = lambda w, s: ImageFont.truetype(F % w, s)
L = [('1_teacher22_A_Juan', '선생 (22세, 1953년)', 'A', '가을에 마을이… 풍년이다.\n어머니가… 잘 계신다. 순이도… 잘 있다.\n나… 무에 감이 많이 열렸다.\n천천히 와도 된다.'), ('1_teacher22_B_Hyunseok', '선생 (22세, 1953년)', 'B', None), ('2_deoksu18_A_Minjun', '덕수 (18세, 1953년)', 'A', '형님 편지요. 피란민 편에 받고…\n아홉 달째 못 읽었소. …까막눈이오.\n그거… 우리 집 감이오.'), ('2_deoksu18_B_Hyeok', '덕수 (18세, 1953년)', 'B', None), ('3_deoksu91_A_Namchun', '덕수 (91세, 지금)', 'A', '이제 너를… 기다리는 사람은…\n아무도… 없다.\n나만… 빼고.'), ('3_deoksu91_B_Bongsik', '덕수 (91세, 지금)', 'B', None), ('4_teacher95_BaekSan', '선생 (95세, 지금)', 'A', '…글을 배웠군.\n천천히 오라고 했지 않소.'), ('5_youngteacher_Yuna', '국어 선생님 (지금)', 'A', '읽어 드릴까요?\n그럼… 직접 읽으시면 되겠네요.')]
W, H, sr = 1280, 720, 44100; tmp = S + 'work/cast/'; os.makedirs(tmp, exist_ok=True); snd, seg, last, rep = [], [], '', {}
for i, (n, who, k, t) in enumerate(L):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', A + n + '.mp3', '-ac', '1', '-ar', str(sr), tmp + n + '.wav'], check=True); x, _ = sf.read(tmp + n + '.wav'); r = np.sqrt(np.mean(x[np.abs(x) > .01] ** 2)); y = x * min(.075 / r, .95 / np.abs(x).max()); y = np.r_[np.zeros(int(.9 * sr)), y, np.zeros(int(.9 * sr))]; t = t or last; last = t
    # pitch by autocorrelation, to describe the voice
    P = []
    for a in range(0, len(x) - 2048, 1024):
        q = x[a:a + 2048]
        if np.sqrt(np.mean(q ** 2)) < .02: continue
        q = q - q.mean(); c = np.correlate(q, q, 'full')[2047:]; lo, hi = sr // 400, sr // 60; m = lo + c[lo:hi].argmax(); (c[m] > .45 * c[0]) and P.append(sr / m)
    rep[n] = dict(sec=round(len(x) / sr, 1), f0=round(float(np.median(P))) if P else None, spread=round(float(np.percentile(P, 85) - np.percentile(P, 15))) if P else None, peak=round(float(np.abs(x).max()), 2))
    im = Image.new('RGB', (W, H), (12, 13, 18)); d = ImageDraw.Draw(im); d.text((90, 84), who, font=f('Bold', 44), fill=(244, 242, 236)); d.rounded_rectangle((90, 152, 90 + 150, 152 + 46), 8, fill=(255, 77, 61)); d.text((112, 158), f'후보 {k}', font=f('Bold', 30), fill=(255, 255, 255)); d.multiline_text((90, 250), t, font=f('Medium', 44), fill=(214, 210, 200), spacing=24)
    m = y[int(.9 * sr):-int(.9 * sr)]; N = 180; e = [np.abs(z).max() for z in np.array_split(m, N)]; [d.line((90 + j * 6.1, 620 - v * 60, 90 + j * 6.1, 620 + v * 60), fill=(201, 138, 31), width=3) for j, v in enumerate(e)]; im.save(tmp + f'{i}.png'); snd.append(y); seg.append((i, len(y) / sr))
sf.write(tmp + 'all.wav', np.concatenate(snd), sr); open(tmp + 'l.txt', 'w').write(''.join(f"file '{tmp}{i}.png'\nduration {t:.4f}\n" for i, t in seg) + f"file '{tmp}{seg[-1][0]}.png'\n")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', tmp + 'l.txt', '-i', tmp + 'all.wav', '-vf', 'fps=25,format=yuv420p', '-c:v', 'libx264', '-crf', '20', '-c:a', 'aac', '-b:a', '192k', '-shortest', sys.argv[1]], check=True); print(json.dumps(rep, ensure_ascii=False, indent=0)); print('length', round(sum(t for _, t in seg), 1), 's')
