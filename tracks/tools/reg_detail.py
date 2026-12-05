"""register a 4x detail to the best 2x detail (more inliers), compose to overview coordinates"""
import cv2, numpy as np, json, sys
f = sys.argv[1]; B = cv2.imread(f'/mnt/user-data/uploads/{f}-image.png')
best = None
for g in ('f1c02f4c', 'd5af7022', '9524d69c'):
    A = cv2.imread(f'/mnt/user-data/uploads/{g}-image.png')
    sift = cv2.SIFT_create(6000)
    ka, da = sift.detectAndCompute(cv2.cvtColor(A, cv2.COLOR_BGR2GRAY), None)
    Bs = cv2.resize(B, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    kb, db = sift.detectAndCompute(cv2.cvtColor(Bs, cv2.COLOR_BGR2GRAY), None)
    m = cv2.BFMatcher().knnMatch(db, da, k=2)
    good = [x[0] for x in m if len(x) == 2 and x[0].distance < 0.75 * x[1].distance]
    if len(good) < 10: continue
    src = np.float32([kb[q.queryIdx].pt for q in good]) * 2; dst = np.float32([ka[q.trainIdx].pt for q in good])
    M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=2.5, maxIters=20000)
    if M is None: continue
    n = int(inl.sum()); print(f, '->', g, 'good', len(good), 'inliers', n, 'scale', round(np.hypot(M[0, 0], M[0, 1]), 4))
    if best is None or n > best[0]: best = (n, g, M)
n, g, M = best
G = np.vstack([np.array(json.load(open(f'reg_{g}.json'))['detail_to_overview']), [0, 0, 1]])
T = (G @ np.vstack([M, [0, 0, 1]]))[:2]
json.dump(dict(detail_to_overview=T.tolist(), inliers=n, via=g), open(f'reg_{f}.json', 'w')); print('composed via', g, n)
