#!/usr/bin/env python3
"""Warm, calm, original score for craving Reels (no busy tabla, no harsh sizzle). numpy synthesis, copyright-free.
Usage: python3 calm_music.py out.wav seconds [swell_times]  e.g. 2.5,5.2
Soft tanpura drone + mellow bansuri-like melody + gentle low heartbeat pulse + airy swells. Raag Bhupali (S R G P D)."""
import numpy as np, wave, sys
SR=44100; out=sys.argv[1]; dur=float(sys.argv[2]) if len(sys.argv)>2 else 8.0
swells=[float(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else [dur*0.33,dur*0.66]
N=int(SR*dur); t=np.arange(N)/SR; mix=np.zeros(N); rng=np.random.default_rng(5)
sa=146.83  # D
# soft drone: Sa + Pa, only low harmonics, slow shimmer
for f,a in [(sa/2,.55),(sa*0.75,.32),(sa,.22)]:
    for h,ha in [(1,1),(2,.4),(3,.18)]:
        mix+=a*ha*np.sin(2*np.pi*f*h*t+rng.random()*6)*(0.82+0.18*np.sin(2*np.pi*0.18*t+h))
mix*=0.06
# bansuri-like melody: sine with breath noise + soft vibrato, legato long notes
scale=[1,9/8,5/4,3/2,5/3,2]  # S R G P D S'
notes=[(0.4,2,1.8),(2.4,3,1.6),(4.1,4,1.5),(5.7,2,1.9)]  # (start, scale-idx, length) -> gentle rising-then-settle
notes=[n for n in notes if n[0]<dur]
for st,idx,ln in notes:
    n=int(min(ln,dur-st)*SR); tt=np.arange(n)/SR; f=sa*2*scale[idx]
    vib=1+0.006*np.sin(2*np.pi*5*tt)
    tone=np.sin(2*np.pi*f*np.cumsum(vib)/SR)+0.25*np.sin(2*np.pi*2*f*np.cumsum(vib)/SR)
    breath=rng.normal(0,1,n); b=np.zeros(n); a=0
    for j in range(n): a=a+0.08*(breath[j]-a); b[j]=breath[j]-a
    env=np.minimum(1,tt/0.25)*np.minimum(1,(ln-tt)/0.4); env=np.clip(env,0,1)
    seg=(tone*0.5+b*0.06)*env
    e=min(N,int(st*SR)+n); s=int(st*SR); mix[s:e]+=0.4*seg[:e-s]
# gentle low pulse (heartbeat), soft, ~56 bpm
beat=60/56; b=0.3
while b<dur-0.2:
    st=int(b*SR); m=int(0.5*SR); tt=np.arange(m)/SR
    s=np.sin(2*np.pi*(70*np.exp(-tt*6)+48)*tt)*np.exp(-tt*6.5)
    e=min(N,st+m); mix[st:e]+=0.16*s[:e-st]; b+=beat
# airy swells at transitions (soft, filtered noise up)
for at in swells:
    st=int((at-0.6)*SR); n=int(1.1*SR); w=rng.normal(0,1,n); o=np.zeros(n); a=0
    cut=np.linspace(.01,.12,n)
    for j in range(n): a=a+cut[j]*(w[j]-a); o[j]=a
    env=np.sin(np.linspace(0,np.pi,n))**2
    s=max(st,0); e=min(N,st+n); mix[s:e]+=0.14*(o*env)[max(0,-st):e-st]
    # soft chime to mark the beat
    m=int(1.4*SR); tt=np.arange(m)/SR
    ch=sum(np.sin(2*np.pi*f*tt)*np.exp(-tt*d)*g for f,d,g in [(sa*4,3.5,.4),(sa*6,5,.2)])
    cs=int(at*SR); ce=min(N,cs+m); mix[cs:ce]+=0.1*ch[:ce-cs]
fade=np.ones(N); fi=int(.35*SR); fo=int(1.0*SR); fade[:fi]=np.linspace(0,1,fi); fade[-fo:]=np.linspace(1,0,fo)
mix*=fade; mix/=np.max(np.abs(mix))+1e-9; mix*=0.8
d=(mix*32767).astype(np.int16)
with wave.open(out,'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())
print('ok',out,dur)
