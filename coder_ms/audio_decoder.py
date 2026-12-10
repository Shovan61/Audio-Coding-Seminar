# M/S transform and header flag in encoder/decoder (Member 1: commit/)


#Program to decode the encoded audio signal in *.acod
#usage: python3 audio_decoder.py audiofile.acod
#Writes the decoded audio signal in .wav format in file audiofilerek.wav
#For multichannel signals it uses separate decoding.
#Gerald Schuller, June 2018


import sys
sys.path.append('./PythonPsychoacoustics')
from psyac_quantization import *
import numpy as np
import scipy.io.wavfile as wav 
import os
from dahuffman import HuffmanCodec
if sys.version_info[0] < 3:
   # for Python 2
   import cPickle as pickle
else:
   # for Python 3
   import pickle

if len(sys.argv) < 2:
  print("Usage: python3 audio_decoder audiofile.acod")
  
encfile=sys.argv[1]
print("encoded file=",encfile)

N=1024 #number of MDCT subbands
nfilts=64  #number of subbands in the bark domain
#Sine window:
fb=np.sin(np.pi/(2*N)*(np.arange(int(1.5*N))+0.5))

#Open the pickle binary file:
#remove extension from file name:
name,ext=os.path.splitext(encfile)
#new name end extension for decoded file:
decfile=name+'rek.wav'
print("Decoded file:", decfile)

def dehuff(table,coded,rows):
   codec=HuffmanCodec(code_table=table, check=False)
   return np.reshape(codec.decode(coded),(rows,-1),order='F')

with open(encfile, 'rb') as codedfile: #open compressed file
   fs=pickle.load(codedfile)
   channels=pickle.load(codedfile)
   mode=pickle.load(codedfile)   #P14a: stereo mode flag
   print("fs=", fs, "channels=", channels, "mode=", mode)
   sigs=[]
   if mode=='ms_min':
      tablemT=pickle.load(codedfile); mTc=pickle.load(codedfile)
      tM=pickle.load(codedfile); Mc=pickle.load(codedfile)
      tS=pickle.load(codedfile); Sc=pickle.load(codedfile)
      sf=dehuff(tablemT,mTc,nfilts)
      for t,c in ((tM,Mc),(tS,Sc)):
         xrek, mT, ydeq = MDCTsyn_dequant_dec(dehuff(t,c,N), sf, fs, fb, N, nfilts)
         sigs.append(xrek)
   else:   #lr or ms_direct: every channel has its own scalefactors (original layout)
      for chan in range(channels):
         print("channel ", chan)
         tablemT=pickle.load(codedfile); tableyq=pickle.load(codedfile)
         mTc=pickle.load(codedfile); yqc=pickle.load(codedfile)
         xrek, mT, ydeq = MDCTsyn_dequant_dec(dehuff(tableyq,yqc,N), dehuff(tablemT,mTc,nfilts), fs, fb, N, nfilts)
         sigs.append(xrek)
   x=np.vstack(sigs)    #shape (channels, samples)
   if mode!='lr':       #inverse mid/side: L=(M+S)/sqrt(2), R=(M-S)/sqrt(2)
      m,s=x[0],x[1]
      x=np.vstack(((m+s)/np.sqrt(2),(m-s)/np.sqrt(2)))
x=np.clip(x.T,-2**15,2**15-1)         
#Write decoded signal to wav file:  
wav.write(decfile,fs,np.int16(x))