# M/S transform and header flag in encoder/decoder (Member 1: commit/)

#Program to implement an audio coder, including Huffman coding and writing a binary compressed file
#as encoded version.
#Usage: python3 audio_encoder.py audiofile.wav [quality], where quality is an optional quality argument.
#Default is quality=100 as 100%. For higher values, the masking threshold is lowered accordingly, 
#to reduce the quantization error and increase the quality, but also increase bit rate.
#For multi-channel audio signals, like stereo, it encodes the channels separately. 
#It writes the compressed signal to file audiofile.acod.
#Gerald Schuller, June 2018

import sys
sys.path.append('./PythonPsychoacoustics')
from psyac_quantization import *
from psyac_ms import *
import numpy as np
import scipy.io.wavfile as wav 
import os
#sudo pip3 install dahuffman
from dahuffman import HuffmanCodec
if sys.version_info[0] < 3:
   # for Python 2
   import cPickle as pickle
else:
   # for Python 3
   import pickle

if len(sys.argv) < 2:
  print("Usage: python3 audio_encoder audiofile.wav [quality]")
  print("default for quaity is 100, higher number give higher quality but higher bit-rate")
  
audiofile=sys.argv[1]
print("audiofile=", audiofile)

if len(sys.argv) >=3:   # was ==3: with a 4th argument (mode) the quality would silently fall back to 100
   quality=float(sys.argv[2])
else:
   quality=100.0
#P14a: 4th argument = stereo mode: lr (default, like the original), ms_min (min rule), ms_direct
mode = sys.argv[3] if len(sys.argv) >= 4 else 'lr'
assert mode in ('lr','ms_min','ms_direct'), mode
   
fs, x= wav.read(audiofile)
#fs, x= wav.read('test48khz.wav')

try:
  channels=x.shape[1] #number of channels, 2 for stereo (2 columns in x)
except IndexError:
  channels=1  # 1 for mono
  x=np.expand_dims(x,axis=1) #add channels dimension 1
  
print("channels=", channels)

N=1024 #number of MDCT subbands
nfilts=64  #number of subbands in the bark domain
#Sine window:
fb=np.sin(np.pi/(2*N)*(np.arange(int(1.5*N))+0.5))

#Store in a pickle binary file:
#remove extension from file name:
name,ext=os.path.splitext(audiofile)
#new extension for compressed file:
encfile=name+'.acod'
print("Compressed file:", encfile)
totalbytes=0

def huff(a):
   #Huffman-code an array (column order); returns (code table, coded bytes)
   flat=np.reshape(a,(1,-1),order='F')[0]
   codec=HuffmanCodec.from_data(flat)
   return codec.get_code_table(), codec.encode(flat)

with open(encfile, 'wb') as codedfile: #open compressed file
   pickle.dump(fs,codedfile)  #write sampling rate
   pickle.dump(channels,codedfile) #write number of channels
   pickle.dump(mode,codedfile) #P14a: stereo mode flag, written once in the header (counted in the file size)
   
   if mode=='lr':
      for chan in range(channels): #loop over channels (original behaviour):
         print("channel ", chan)
         yq, y, mTbarkquant=MDCT_psayac_quant_enc(x[:,chan],fs,fb,N, nfilts,quality=quality)
         print("Huffman Coding")
         tablemT,mTc=huff(mTbarkquant)
         tableyq,yqc=huff(yq)
         pickle.dump(tablemT ,codedfile)
         pickle.dump(tableyq ,codedfile)
         pickle.dump(mTc ,codedfile)
         pickle.dump(yqc ,codedfile)
   else:
      assert channels==2, "mid/side needs a stereo file"
      rule='min' if mode=='ms_min' else 'direct'
      yqM,yqS,sfM,sfS=MDCT_quant_enc_ms(x[:,0],x[:,1],fs,fb,N,nfilts,quality=quality,rule=rule)
      print("Huffman Coding")
      if mode=='ms_min':   #shared scalefactors: transmitted ONCE
         tablemT,mTc=huff(sfM)
         tM,Mc=huff(yqM)
         tS,Sc=huff(yqS)
         for item in (tablemT,mTc,tM,Mc,tS,Sc):
            pickle.dump(item,codedfile)
      else:                #ms_direct: separate scalefactors for M and S, same layout as L/R
         for sf,yq in ((sfM,yqM),(sfS,yqS)):
            tablemT,mTc=huff(sf)
            tableyq,yqc=huff(yq)
            for item in (tablemT,tableyq,mTc,yqc):
               pickle.dump(item,codedfile)

numsamples=np.prod(x.shape)
print("bits per sample from file size =", 8*os.path.getsize(encfile)/numsamples, "(this is the right number)")