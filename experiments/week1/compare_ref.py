# TU VIET: so anh openISP voi anh tham chieu cua LibRaw (rawpy.postprocess) tren cung vung cat
import sys, numpy as np, rawpy, cv2, json
raw_path, crop_h, crop_w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); imgs = sys.argv[4:]
with rawpy.imread(raw_path) as r:
    ref = r.postprocess(use_camera_wb=True, no_auto_bright=True, gamma=(2, 0), output_bps=8,
                        user_flip=0, demosaic_algorithm=rawpy.DemosaicAlgorithm.LINEAR, output_color=rawpy.ColorSpace.sRGB)
H, W = ref.shape[:2]; h0 = (H - crop_h) // 2 // 2 * 2; w0 = (W - crop_w) // 2 // 2 * 2
ref = ref[h0:h0 + crop_h, w0:w0 + crop_w, ::-1]
def psnr(a, b): m = np.mean((a.astype(float) - b.astype(float)) ** 2); return 10 * np.log10(255 ** 2 / m)
out = {}
for p in imgs:
    im = cv2.imread(p); b = 8  # bo vien 8 px (padding khac nhau)
    out[p.split('/')[-1]] = dict(psnr_vs_libraw=round(psnr(im[b:-b, b:-b], ref[b:-b, b:-b]), 2),
                                 mean_bgr=np.round(im.reshape(-1, 3).mean(0), 1).tolist())
out['libraw_ref_mean_bgr'] = np.round(ref.reshape(-1, 3).mean(0), 1).tolist()
cv2.imwrite(sys.argv[4].rsplit('_', 1)[0] + '_libraw_ref.png', ref)
print(json.dumps(out, indent=1))
