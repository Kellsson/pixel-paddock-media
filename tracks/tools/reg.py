"""register a detail image to the overview image (similarity via ORB + RANSAC), compose with the overview's world fit"""
import cv2, numpy as np, json, sys
A = cv2.imread(sys.argv[1]); Bi = cv2.imread(sys.argv[2])     # overview, detail
orb = cv2.ORB_create(8000)
ka, da = orb.detectAndCompute(cv2.cvtColor(A, cv2.COLOR_BGR2GRAY), None)
# detail is ~2x: downscale to overview scale guess for matching robustness
kb, db = orb.detectAndCompute(cv2.cvtColor(Bi, cv2.COLOR_BGR2GRAY), None)
m = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(db, da, k=2)
good = [x[0] for x in m if len(x) == 2 and x[0].distance < 0.8 * x[1].distance]
src = np.float32([kb[g.queryIdx].pt for g in good]); dst = np.float32([ka[g.trainIdx].pt for g in good])
M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=3, maxIters=20000)
print('matches', len(good), 'inliers', int(inl.sum()), 'M', M.tolist(), 'scale', np.hypot(M[0,0], M[0,1]))
json.dump(dict(detail_to_overview=M.tolist(), inliers=int(inl.sum())), open(sys.argv[3], 'w'))
