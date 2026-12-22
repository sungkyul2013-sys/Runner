"""Cuts the photographed branches from their paper and packs them: colour (bled over the edges) left, coverage right; two barks in lf8.webp.
usage: leaves.py GUIDES PHOTOS PH_TEX OUT"""
import sys, os, numpy as np, cv2, json
G, P, T, O = sys.argv[1:5]; N = ['zelkova', 'ginkgo', 'cherry', 'camphor', 'cedar', 'pine', 'oak', 'maple']; TG = dict(zelkova=(.082, .118, .03), ginkgo=(.42, .29, .035), cherry=(.74, .53, .57), camphor=(.052, .086, .022), cedar=(.034, .052, .022), pine=(.05, .072, .03), oak=(.066, .094, .026), maple=(.3, .05, .022)); mean = []
for i, n in enumerate(N):
    f = f'{P}/lf_{n}.png'; ph = os.path.exists(f); a = cv2.imread(f if ph else f'{G}/lf_{n}.png')[..., ::-1].astype(np.float32)/255; a = cv2.resize(a, (1024, 1024), interpolation=cv2.INTER_AREA)
    if n == 'cherry': al = np.clip((np.minimum(a[..., 0], a[..., 1]*1.4+.05)-.22)/.22, 0, 1); al = np.maximum(al, np.clip((.28-a[..., 2])/.12, 0, 1)); c = np.clip((a-(1-al[..., None])*np.array([.08, .16, .6]))/np.maximum(al[..., None], .05), 0, 1)
    else: d = 1-a.min(2); s = a.max(2)-a.min(2); al = np.clip((np.maximum(d*.75, s*1.5)-.1)/.18, 0, 1); c = np.clip((a-(1-al[..., None]))/np.maximum(al[..., None], .05), 0, 1)
    al = cv2.GaussianBlur(al, (0, 0), .7); al = np.clip((al-.25)*1.7, 0, 1); q = 512
    for k in range(4): # clean cell borders
        x, y = k % 2*q, k//2*q; al[y:y+q, x:x+3] = al[y:y+q, x+q-3:x+q] = 0; al[y:y+3, x:x+q] = 0
    w = (al > .85).astype(np.float32); b = c*w[..., None]; acc = b.copy(); ww = w.copy()
    for s in (2, 5, 12, 30, 80): bb = cv2.GaussianBlur(b, (0, 0), s); wb = cv2.GaussianBlur(w, (0, 0), s); m = ww < .5; acc[m] = (bb/np.maximum(wb, 1e-4)[..., None])[m]; ww[wb > .02] = 1
    g = np.array(TG[n])/((b.reshape(-1, 3)**2.2).sum(0)/w.sum()); acc = np.clip(np.clip(acc, 0, 1)**2.2*g, 0, 1)**(1/2.2); mu = np.array(TG[n]); mean.append([round(float(v), 4) for v in mu]); acc[ww < .5] = mu**(1/2.2)
    im = np.zeros((1024, 2048, 3), np.float32); im[:, :1024] = acc; im[:, 1024:] = al[..., None]; cv2.imwrite(f'{O}/lf{i}.webp', (np.clip(im, 0, 1)*255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 82]); print(n, 'photo' if ph else 'guide', f'cover {al.mean():.2f}', mean[-1], os.path.getsize(f'{O}/lf{i}.webp')//1024, 'KB')
im = np.zeros((1024, 2048, 3), np.uint8)
for k, n in enumerate(['bark_brown_02', 'pine_bark']): f = [q for q in os.listdir(f'{T}/{n}') if q.startswith('d.')][0]; im[:, k*1024:k*1024+1024] = cv2.resize(cv2.imread(f'{T}/{n}/{f}'), (1024, 1024), interpolation=cv2.INTER_AREA)
cv2.imwrite(f'{O}/lf8.webp', im, [cv2.IMWRITE_WEBP_QUALITY, 80]); json.dump(mean, open(f'{O}/lf.json', 'w'))
