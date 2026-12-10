# Threshold rule and psychoacoustic model (Member:2 commit/)

import numpy as np
import scipy.signal
from psyacmodel import *
import sys
sys.path.append('../')
from MDCTfb import *

SQ2 = np.sqrt(2)


def _bark_setup(fs, N, nfilts):
   nfft = 2*N
   W = mapping2barkmat(fs, nfilts, nfft)
   W_inv = mappingfrombarkmat(W, nfft)
   return W, W_inv, nfft


def scalefactors(x, M, fs, N, nfilts=64, quality=100, alpha=0.8):
   """Quantized Bark-domain masking threshold ("scalefactors") of ONE signal x, shape (nfilts, M).
   Same computation as in MDCT_psayac_quant_enc, M = number of MDCT blocks."""
   W, W_inv, nfft = _bark_setup(fs, N, nfilts)
   spreadingfuncmatrix = spreadingfunctionmat(f_SP_dB(fs/2, nfilts), alpha, nfilts)
   f, t, ys = scipy.signal.stft(x, fs=2*np.pi, nperseg=2*N)
   ys *= np.sqrt(2*N/2)/2/0.375
   sf = np.zeros((nfilts, M))
   for m in range(M):
      mXbark = mapping2bark(np.abs(ys[:, m]), W, nfft)
      mTbark = maskingThresholdBark(mXbark, spreadingfuncmatrix, alpha, fs, nfilts)/(quality/100)
      sf[:, m] = np.clip(np.round(np.log2(mTbark)*4), 0, None)
   return sf


def quantize(y, sf, fs, N, nfilts=64):
   """Quantize MDCT subbands y with the step sizes that the decoder derives from the scalefactors sf."""
   W, W_inv, nfft = _bark_setup(fs, N, nfilts)
   mT = np.transpose(mappingfrombark(np.transpose(np.power(2, sf/4)), W_inv, nfft))
   delta = (mT*2)[:-1, :]
   return np.round(y/delta)


def MDCT_quant_enc_ms(xL, xR, fs, fb, N, nfilts=64, quality=100, rule='min'):
   """Mid/side encoder. xL, xR: float arrays. Returns (yqM, yqS, sfM, sfS).
   rule='min':    thresholds from the ORIGINAL L and R, T = min(T_L, T_R) per band, shared by M and S
                  (sfS is None: one set of scalefactors is transmitted).
   rule='direct': thresholds computed on the M and S signals themselves (sfM, sfS)."""
   xL = np.asarray(xL, dtype=np.float64)
   xR = np.asarray(xR, dtype=np.float64)
   yL = MDCTanafb(xL, N, fb)
   yR = MDCTanafb(xR, N, fb)
   M = yL.shape[1]
   yM, yS = (yL+yR)/SQ2, (yL-yR)/SQ2          # MDCT is linear: same as MDCT of M and S
   if rule == 'min':
      sf = np.minimum(scalefactors(xL, M, fs, N, nfilts, quality),
                      scalefactors(xR, M, fs, N, nfilts, quality))
      return quantize(yM, sf, fs, N, nfilts), quantize(yS, sf, fs, N, nfilts), sf, None
   xM, xS = (xL+xR)/SQ2, (xL-xR)/SQ2
   sfM = scalefactors(xM, M, fs, N, nfilts, quality)
   sfS = scalefactors(xS, M, fs, N, nfilts, quality)
   return quantize(yM, sfM, fs, N, nfilts), quantize(yS, sfS, fs, N, nfilts), sfM, sfS