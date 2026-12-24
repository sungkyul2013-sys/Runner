"""cavity.py maps_dir   where dust stays, from the finished relief"""
import sys, cv2, numpy as np
o = sys.argv[1]; blur = lambda I, s: cv2.GaussianBlur(I, (0, 0), s); H = cv2.imread(o + '/height.png', -1).astype(np.float32); h2 = cv2.resize(H, (2048, 2048), interpolation=cv2.INTER_AREA) / 32767.5; c1, c2 = blur(h2, 9) - blur(h2, .8), blur(h2, 2.2) - h2; cav = np.clip(c1 / .055, 0, 1) * .75 + np.clip(c2 / .018, 0, 1) * .45; cv2.imwrite(o + '/cavity.png', (np.clip(cav, 0, 1) * 255).astype(np.uint8)); print('cavity', np.percentile(cav, [50, 90, 99]).round(2))
