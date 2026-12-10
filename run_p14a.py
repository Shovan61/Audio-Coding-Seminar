# Evaluation script (bitrate, SNR, loss, correlation) (Member:4 commit/)

"""P14a experiment: L/R baseline vs fixed M/S (min rule, direct thresholds) on the stereo clips.
   python run_p14a.py [--split tuning|evaluation] [--dir folder_with_wavs]   (run in the main folder)
Writes results/p14a_<split>.csv, results/p14a_<split>_summary.csv and results/p14a_<split>.png"""
import os, sys, csv, argparse, numpy as np, scipy.io.wavfile as w
os.environ.setdefault('AC_CODER_DIR', os.path.abspath('Python-Audio-Coder'))
sys.path.insert(0, 'starter_kit'); import ac_kit as k
ap = argparse.ArgumentParser(); ap.add_argument('--split', default='tuning'); ap.add_argument('--dir')
a = ap.parse_args()
os.makedirs('results', exist_ok=True)

if a.dir:   # own folder of wav files (no manifest)
    clips = [{'path': os.path.join(a.dir, f), 'class': '', 'testset': 'own', 'lr_correlation': ''} for f in sorted(os.listdir(a.dir)) if f.endswith('.wav')]
else:       # shared test set: keep the stereo clips only
    clips = [c for c in k.load_manifest(split=a.split) if w.read(c['path'])[1].ndim == 2]
print("stereo clips:", [(os.path.basename(c['path']), c.get('lr_correlation')) for c in clips])

csv_out = 'results/p14a_%s.csv' % (a.dir and 'own' or a.split)
if os.path.exists(csv_out): os.remove(csv_out)
methods = [('LR baseline', 'Python-Audio-Coder', []), ('MS min rule', 'coder_ms', ['ms_min']), ('MS direct', 'coder_ms', ['ms_direct'])]
for name, coder, extra in methods:
    k.quality_sweep(clips, out_csv=csv_out, method=name, coder_dir=coder, extra_args=extra)   # qualities 50/100/200/400

# bitrate saving of each M/S method vs L/R at EQUAL SNR (interpolated), per clip
rows = list(csv.DictReader(open(csv_out)))
corr = {os.path.basename(c['path']): c.get('lr_correlation', '') for c in clips}
def curve(clip, method):
    p = sorted((float(r['snr_db']), float(r['bits_per_sample'])) for r in rows if r['clip'].startswith(clip[:-4]) and r['method'] == method)
    return np.array(p).T            # row0: snr, row1: bits
summary = []
for c in clips:
    name = os.path.basename(c['path']); base = curve(name, 'LR baseline')
    for m in ('MS min rule', 'MS direct'):
        cur = curve(name, m)
        lo, hi = max(base[0].min(), cur[0].min()), min(base[0].max(), cur[0].max())
        if lo >= hi: summary.append([name, corr[name], m, 'no SNR overlap', '']); continue
        snr = np.linspace(lo, hi, 20)
        r0, r1 = np.interp(snr, *base), np.interp(snr, *cur)
        summary.append([name, corr[name], m, '%.1f..%.1f' % (lo, hi), '%.1f' % np.mean(100*(r0-r1)/r0)])
with open(csv_out.replace('.csv', '_summary.csv'), 'w', newline='') as f:
    wr = csv.writer(f); wr.writerow(['clip', 'lr_correlation', 'method', 'SNR range compared (dB)', 'bitrate saving vs L/R at equal SNR (%)']); wr.writerows(summary)
for s in summary: print(*s, sep=' | ')

import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
names = [os.path.basename(c['path']) for c in clips]
fig, axs = plt.subplots(1, len(names), figsize=(4*len(names), 3.4), squeeze=False)
for ax, n in zip(axs[0], names):
    for m in ('LR baseline', 'MS min rule', 'MS direct'):
        s, b = curve(n, m); ax.plot(b, s, 'o-', label=m)
    ax.set_title('%s\ncorr=%s' % (n, corr[n]), fontsize=8); ax.set_xlabel('bits per sample'); ax.set_ylabel('SNR (dB)'); ax.grid(alpha=.3)
axs[0][0].legend(fontsize=7); fig.tight_layout(); fig.savefig(csv_out.replace('.csv', '.png'), dpi=130)
print("wrote", csv_out)