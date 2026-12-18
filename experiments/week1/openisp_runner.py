# TU VIET (Claude, 2026-12-18). Chay pipeline Python cua openISP tung khoi, do thoi gian, tat NLM.
# --root tro toi mot ban checkout openISP (upstream 231add9 hoac nhanh fix/python-pipeline).
# Ho tro:
#   --raw test.RAW (uint16 tho, kich thuoc lay tu config.csv)   hoac
#   --raw file.ARW/.NEF/.CR2/.DNG (doc bang rawpy, xem load_camera_raw)
#   --upstream : noi CSC vao anh CCM nhu isp_pipeline.py cua 231add9 (dung khi --root la upstream)
#   --crop H W : cat giua anh (giu pha Bayer) de chay nhanh
import sys, os, time, json, platform, argparse, io, contextlib
import numpy as np, cv2

def load_openisp_config(root):
    src = open(os.path.join(root, 'isp_pipeline.py'), encoding='utf-8').read()
    head = src.split("rawimg = np.fromfile")[0]      # giu nguyen cach openISP doc config.csv
    g = {}; cwd = os.getcwd(); os.chdir(root); sys.path.insert(0, root)
    with contextlib.redirect_stdout(io.StringIO()): exec(head, g)
    os.chdir(cwd); return g

def bayer_string(raw):
    """mau Bayer cua goc tren-trai, dang 'rggb'/'bggr'/'grbg'/'gbrg' nhu openISP dung"""
    desc = raw.color_desc.decode()                   # vd 'RGBG'
    pat = raw.raw_pattern                            # 2x2 chi so vao desc
    return ''.join(desc[pat[i, j]] for i in range(2) for j in range(2)).lower()

def load_camera_raw(path, crop=None, out_bits=10):
    """Doc ARW/NEF/CR2/DNG bang rawpy, dua ve dang openISP can:
       - so nguyen uint16 o thang out_bits (openISP mac dinh 10 bit, clip 1023)
       - black level tinh lai cung thang, tra ve so AM vi BLC cua openISP CONG offset
       - he so WB cua may (camera_whitebalance) chuan hoa theo G
       - CCM cam->sRGB cua LibRaw (rgb_cam) nhan 1024"""
    import rawpy
    with rawpy.imread(path) as r:
        img = r.raw_image_visible.astype(np.float64)
        pat = bayer_string(r)
        bl = np.array(r.black_level_per_channel, float)       # theo thu tu desc index
        wl = float(r.white_level)
        wb = np.array(r.camera_whitebalance, float)
        desc = r.color_desc.decode()
        # cam->sRGB theo cach cua dcraw: xyz_cam (rgb_xyz_matrix) x sRGB->XYZ, chuan hoa hang, nghich dao
        xyz_cam = np.array(r.rgb_xyz_matrix)[:3, :3]
        srgb2xyz = np.array([[0.412453, 0.357580, 0.180423], [0.212671, 0.715160, 0.072169], [0.019334, 0.119193, 0.950227]])
        cam_rgb = xyz_cam @ srgb2xyz
        cam_rgb = cam_rgb / cam_rgb.sum(axis=1, keepdims=True)
        rgb_cam = np.linalg.inv(cam_rgb) if np.abs(xyz_cam).sum() > 0 else np.eye(3)
        info = dict(file=os.path.basename(path), pattern=pat, black=bl.tolist(), white=wl,
                    wb=wb.tolist(), bits_white=int(np.ceil(np.log2(wl + 1))),
                    shape_visible=list(img.shape), color_matrix=np.round(rgb_cam, 4).tolist())
        # gia tri den theo vi tri Bayer
        pmap = r.raw_pattern
    if crop:
        H, W = crop; h0 = (img.shape[0] - H) // 2 // 2 * 2; w0 = (img.shape[1] - W) // 2 // 2 * 2
        img = img[h0:h0 + H, w0:w0 + W]               # h0, w0 chan -> giu nguyen pha Bayer
    scale = (2 ** out_bits - 1) / wl
    raw10 = np.clip(np.round(img * scale), 0, 2 ** out_bits - 1).astype(np.uint16)
    # black theo vi tri r, gr, gb, b
    pos = {}
    for i in range(2):
        for j in range(2):
            c = desc[pmap[i, j]]
            key = 'r' if c == 'R' else 'b' if c == 'B' else ('gr' if i == ([k for k in range(2) for l in range(2) if desc[pmap[k, l]] == 'R'][0]) else 'gb')
            pos[key] = bl[pmap[i, j]] * scale
    g_wb = wb[1] if wb[1] > 0 else 1.0
    gains = dict(r_gain=wb[0] / g_wb, gr_gain=1.0, gb_gain=1.0, b_gain=wb[2] / g_wb)
    over = dict(raw_h=raw10.shape[0], raw_w=raw10.shape[1], bayer_pattern=pat,
                bl_r=-int(round(pos['r'])), bl_gr=-int(round(pos['gr'])), bl_gb=-int(round(pos['gb'])), bl_b=-int(round(pos['b'])),
                **gains)
    ccm = np.zeros((3, 4)); ccm[:, :3] = np.round(rgb_cam * 1024)
    over['ccm'] = ccm
    info['openisp_overrides'] = {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in over.items()}
    return raw10, over, info

def run(root, raw, g, upstream_wiring=False):
    sys.path.insert(0, root)
    from model.dpc import DPC; from model.blc import BLC; from model.aaf import AAF
    from model.awb import WBGC; from model.cnf import CNF; from model.cfa import CFA
    from model.gac import GC; from model.ccm import CCM; from model.csc import CSC
    from model.bnf import BNF; from model.eeh import EE; from model.fcs import FCS
    from model.hsc import HSC; from model.bcc import BCC
    T, S = {}, {}
    def tm(name, f):
        t = time.perf_counter()
        with contextlib.redirect_stdout(io.StringIO()): r = f()
        T[name] = round(time.perf_counter() - t, 3); return r
    bp = g['bayer_pattern']; gains = [g['r_gain'], g['gr_gain'], g['gb_gain'], g['b_gain']]
    x = tm('DPC', lambda: DPC(raw.copy(), g['dpc_thres'], g['dpc_mode'], g['dpc_clip']).execute())
    x = tm('BLC', lambda: BLC(x, [g['bl_r'], g['bl_gr'], g['bl_gb'], g['bl_b'], g['alpha'], g['beta']], bp, g['blc_clip']).execute())
    x = tm('AAF', lambda: AAF(x).execute())
    x = tm('AWB', lambda: WBGC(x, gains, bp, g['awb_clip']).execute())
    x = tm('CNF', lambda: CNF(x, bp, 0, gains, 1023).execute())
    rgb = tm('CFA', lambda: CFA(x, g['cfa_mode'], bp, g['cfa_clip']).execute())
    pre = np.einsum('ij,hwj->hwi', g['ccm'][:, :3], rgb.astype(np.float64)) / 1024
    S['ccm_out_gt255_%'] = round(100 * float((pre > 255).mean()), 2)
    S['ccm_out_lt0_%'] = round(100 * float((pre < 0).mean()), 2)
    rgb_ccm = tm('CCM', lambda: CCM(rgb, g['ccm']).execute())
    lut = {i: round(pow(i / 1024, 0.5) * 1024) for i in range(1024)}
    rgb_gc = tm('GC', lambda: GC(rgb_ccm, lut, 'rgb').execute())
    # upstream 231add9 cho CSC doc anh CCM (bo qua gamma); ban fork doc anh GC
    rgb8 = rgb_ccm if upstream_wiring else rgb_gc
    yuv = tm('CSC', lambda: CSC(rgb8, g['csc']).execute())
    T['NLM'] = 'tat'
    y = tm('BNF', lambda: BNF(yuv[:, :, 0], g['bnf_dw'], g['bnf_rw'], g['bnf_rthres'], g['bnf_clip']).execute())
    ee, emap = tm('EE', lambda: EE(y, g['edge_filter'], g['ee_gain'], g['ee_thres'], g['ee_emclip']).execute())
    uv = tm('FCS', lambda: FCS(yuv[:, :, 1:3], emap, g['fcs_edge'], g['fcs_gain'], g['fcs_intercept'], g['fcs_slope']).execute())
    uv = tm('HSC', lambda: HSC(uv, g['hue'], g['saturation'], g['hsc_clip']).execute())
    yb = tm('BCC', lambda: BCC(ee, g['brightness'], g['contrast'] / 32, g['bcc_clip']).execute())
    out = np.empty(yb.shape + (3,), np.uint8); out[..., 0] = yb; out[..., 1:] = uv
    S['U_mean'] = round(float(out[..., 1].mean()), 1); S['V_mean'] = round(float(out[..., 2].mean()), 1)
    S['UV_std'] = round(float(out[..., 1:].astype(float).std()), 2)
    bgr = cv2.cvtColor(out[..., [0, 2, 1]], cv2.COLOR_YCrCb2BGR)   # openISP: Y, Cb, Cr
    return bgr, T, S

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True); ap.add_argument('--raw', required=True)
    ap.add_argument('--out', required=True); ap.add_argument('--crop', nargs=2, type=int)
    ap.add_argument('--upstream', action='store_true', help='noi day nhu upstream 231add9 (CSC doc CCM)'); ap.add_argument('--fcs-gain', type=int); ap.add_argument('--tag', default='')
    a = ap.parse_args()
    g = load_openisp_config(a.root); info = {}
    if a.raw.lower().endswith('.raw'):
        raw = np.fromfile(a.raw, dtype='uint16').reshape(g['raw_h'], g['raw_w'])
        if a.crop: raw = np.ascontiguousarray(raw[:a.crop[0], :a.crop[1]])
    else:
        raw, over, info = load_camera_raw(a.raw, a.crop); g.update(over)
    if a.fcs_gain is not None: g['fcs_gain'] = a.fcs_gain
    bgr, T, S = run(a.root, raw, g, a.upstream)
    os.makedirs(a.out, exist_ok=True)
    name = f"{os.path.splitext(os.path.basename(a.raw))[0]}_{raw.shape[0]}x{raw.shape[1]}_{a.tag or ('upstream' if a.upstream else 'fork')}"
    cv2.imwrite(os.path.join(a.out, name + '.png'), bgr)
    import subprocess
    try:  # chi doc commit hien tai de ghi vao JSON; khong thay doi gi trong git
        commit = subprocess.run(['git', '-C', a.root, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        if subprocess.run(['git', '-C', a.root, 'status', '--porcelain', '--', 'model', 'isp_pipeline.py'], capture_output=True, text=True).stdout.strip():
            commit += '+sua-chua-commit'   # co thay doi chua commit trong model/ hoac isp_pipeline.py
    except OSError:
        commit = ''
    res = dict(name=name, openisp_commit=commit, fcs_gain=g['fcs_gain'], times_s=T, total_s=round(sum(v for v in T.values() if isinstance(v, float)), 2), checks=S,
               awb_gains_used=[g['r_gain'], g['gr_gain'], g['gb_gain'], g['b_gain']], raw_info=info,
               env=dict(python=platform.python_version(), numpy=np.__version__))
    json.dump(res, open(os.path.join(a.out, name + '.json'), 'w'), indent=1, default=str)
    print(json.dumps({k: res[k] for k in ['name', 'times_s', 'total_s', 'checks', 'awb_gains_used']}, default=str))
