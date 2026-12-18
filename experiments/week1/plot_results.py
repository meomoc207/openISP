# TU VIET (Claude, 2026-12-18). Ve bieu do tu file JSON ma openisp_runner.py ghi ra.
# Khong go so lieu tay: moi con so tren hinh doc tu JSON.
# Dung:
#   python plot_results.py timing  out.png run1.json [run2.json ...]   # thoi gian tung khoi, nhieu lan chay canh nhau
#   python plot_results.py grid    out.png a.png b.png [c.png ...]     # ghep anh canh nhau, nhan = ten file
import sys, json, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def timing(out, files):
    runs = [json.load(open(f)) for f in files]
    blocks = [k for k, v in runs[0]['times_s'].items() if isinstance(v, (int, float))]
    blocks.sort(key=lambda k: -runs[0]['times_s'][k])
    y = np.arange(len(blocks)); h = 0.8 / len(runs)
    fig, ax = plt.subplots(figsize=(9, 0.38 * len(blocks) + 1.6))
    for i, r in enumerate(runs):
        vals = [r['times_s'].get(b, 0) for b in blocks]
        label = f"{r['name']} (tong {r['total_s']:.1f} s)"
        bars = ax.barh(y + i * h, vals, height=h, label=label)
        for yy, v in zip(y + i * h, vals):
            ax.text(v, yy, f' {v:.1f}' if v >= 1 else f' {v:.3f}', va='center', fontsize=8)
    ax.set_yticks(y + h * (len(runs) - 1) / 2, blocks); ax.invert_yaxis()
    ax.set_xlabel('giay / anh (1 luong CPU)')
    r0 = runs[0]; top = blocks[0]
    ax.set_title(f"{top} chiem {100 * r0['times_s'][top] / r0['total_s']:.0f}% thoi gian ({r0['name']})")
    ax.legend(fontsize=8, loc='lower right'); ax.spines[['top', 'right']].set_visible(False)
    env = r0.get('env', {})
    src = '; '.join(f"{os.path.basename(f)} (openISP {r.get('openisp_commit', '?')[:7]}{'+' if 'sua' in r.get('openisp_commit', '') else ''})" for f, r in zip(files, runs))
    fig.text(0.01, 0.01, f"nguon: {src} | python {env.get('python')} numpy {env.get('numpy')}", fontsize=7, color='gray')
    fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(out, dpi=150); print('ghi', out)

def grid(out, files):
    import cv2
    ims = [cv2.imread(f)[..., ::-1] for f in files]
    fig, axs = plt.subplots(1, len(ims), figsize=(4.5 * len(ims), 3.2))
    for ax, im, f in zip(np.atleast_1d(axs), ims, files):
        ax.imshow(im); ax.set_title(os.path.basename(f), fontsize=8); ax.axis('off')
    fig.tight_layout(); fig.savefig(out, dpi=150); print('ghi', out)

if __name__ == '__main__':
    {'timing': timing, 'grid': grid}[sys.argv[1]](sys.argv[2], sys.argv[3:])
