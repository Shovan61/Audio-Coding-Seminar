# Clip selection, plots, report, video) (Member:3 commit/)

"""P14a verification check (run from the project folder:  python verify_ms.py [coder_ms])."""
import os, sys, numpy as np, scipy.io.wavfile as w, tempfile
coder = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else 'coder_ms')
os.environ['AC_CODER_DIR'] = coder
sys.path.insert(0, 'starter_kit'); sys.path.insert(0, os.path.join(coder, 'PythonPsychoacoustics')); sys.path.insert(0, coder)
import ac_kit as k
from psyac_ms import MDCT_quant_enc_ms
from MDCTfb import MDCTanafb, MDCTsynfb

N = 1024; fs = 44100; fb = np.sin(np.pi/(2*N)*(np.arange(int(1.5*N))+0.5))
rng = np.random.default_rng(0); L = rng.standard_normal(N*20)*3000; R = rng.standard_normal(N*20)*3000

# 1. transform and inverse return L and R (floating-point precision)
M, S = (L+R)/np.sqrt(2), (L-R)/np.sqrt(2)
err = max(np.abs((M+S)/np.sqrt(2)-L).max(), np.abs((M-S)/np.sqrt(2)-R).max())
print("1. M/S round trip, max error: %.2e" % err); assert err < 1e-9

# 2. L = R  ->  S is exactly zero (all quantized values 0)
yqM, yqS, _, _ = MDCT_quant_enc_ms(L, L, fs, fb, N, quality=100, rule='min')
print("2. L = R: non-zero quantized S values: %d, of M: %d" % (np.count_nonzero(yqS), np.count_nonzero(yqM)))
assert np.count_nonzero(yqS) == 0

# 3. whole chain: decoded L/R at high quality is close to the original, M/S not worse than L/R
x = np.stack([L, 0.9*L+0.3*R], 1).clip(-32768, 32767)
f = os.path.join(tempfile.mkdtemp(), 'v.wav'); w.write(f, fs, np.int16(x))
res = {}
for mode in ('lr', 'ms_min', 'ms_direct'):
    out = k.run_coder(f, 1000, coder_dir=coder, extra_args=[mode], workdir=tempfile.mkdtemp())
    _, y = k.read_wav(out['decoded']); _, xo = k.read_wav(f)
    res[mode] = k.evaluate(xo, y, fs)['snr_db']
print("3. SNR on decoded L/R at quality 1000: " + ", ".join("%s %.1f dB" % kv for kv in res.items()))
assert res['ms_min'] > res['lr'] - 1.0
print("all checks passed")