#!/usr/bin/env python3
"""Build a cinematic story video from story.json (real footage + grade + HTML overlays + calm score + optional voice).
Usage: python3 build_story.py <post_dir> [--draft]
  post_dir holds story.json, the clips/photo it names, avatar.jpg, and optionally voice/seg<N>.wav (from voice.py).
  Without voice files, timing is estimated from words_per_sec (DRAFT: subtitles + music only, no paid calls).
Output: <post_dir>/story.mp4 (+ cover.jpg). Work files go to <post_dir>/_work/."""
import json, os, sys, subprocess, shutil, re, wave
HERE=os.path.dirname(os.path.abspath(__file__)); TOOLS=os.path.dirname(HERE)
D=os.path.abspath(sys.argv[1]); W=os.path.join(D,'_work'); os.makedirs(W,exist_ok=True)
S=json.load(open(os.path.join(D,'story.json'))); FPS=30; XF=0.35; LEAD=0.2; TAIL=1.2
def sh(c): subprocess.run(c,shell=True,check=True)
def wdur(p):
    with wave.open(p) as w: return w.getnframes()/w.getframerate()
segs=S['segments']; vo=[]
for i,s in enumerate(segs):
    vp=os.path.join(D,'voice',f'seg{i}.wav')
    if os.path.exists(vp): sp=wdur(vp); vo.append(vp)
    else: sp=len(s['text'].split())/S.get('words_per_sec',2.4); vo.append(None)
    s['speech']=sp
has_voice=all(vo)
for s_ in segs:   # rule 10c 'voice = subtitles': an end card shows its question instead of subtitles, so the spoken text must be that question (+ sub2)
    if s_.get('endcard') and s_.get('question'):
        P_=r'[,.!?।…:;"\'=👇()\-]'
        spoken=re.sub(P_,' ',s_['text']).split(); shown=re.sub(P_,' ',s_['question']+' '+re.sub('<[^>]+>','',s_.get('sub2',''))).split()
        if not set(spoken)<=set(shown)|{'यानी','मतलब','और','है','बस'}: sys.exit(f"END CARD MISMATCH: spoken '{s_['text']}' vs shown '{s_['question']} / {s_.get('sub2','')}'. Make the spoken line match the end card.")
# segment durations: lead on first, gap between, tail on last
t=0.0
for i,s in enumerate(segs):
    s['v0']=t+(LEAD if i==0 else 0.12)                 # voice start
    d=(LEAD if i==0 else 0.12)+s['speech']+S.get('gap',0.3)+(TAIL if i==len(segs)-1 else 0)
    s['t0']=t; s['t1']=t+d; s['dur']=d; t+=d
TOTAL=t
# 1) graded shots, each dur+XF long (except last)
GRADE=("eq=contrast=1.07:saturation=1.16:gamma=0.97,"
       "colorbalance=rs=-0.02:gs=0.0:bs=0.05:rm=0.02:bm=-0.01:rh=0.07:gh=0.02:bh=-0.05,"
       "curves=all='0/0.035 0.5/0.5 1/0.97',vignette=angle=PI/4.6,noise=alls=5:allf=t")
for i,s in enumerate(segs):
    L=s['dur']+(XF if i<len(segs)-1 else 0); out=os.path.join(W,f's{i}.mp4'); sc=s['shot']
    push=f"scale=w='trunc(1080*(1+0.07*t/{L:.3f})/2)*2':h=-2:eval=frame,crop=1080:1920"
    if 'photo' in sc:
        src=os.path.join(D,sc['photo'])
        sh(f"ffmpeg -nostdin -y -loglevel error -loop 1 -framerate {FPS} -t {L:.3f} -i '{src}' -vf \"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{push},{GRADE},format=yuv420p\" -c:v libx264 -crf 16 -preset fast -r {FPS} '{out}'")
    else:
        src=os.path.join(D,sc['clip']); st=sc.get('start',0)
        cl=float(subprocess.check_output(f"ffprobe -v error -show_entries format=duration -of csv=p=0 '{src}'",shell=True))
        speed=1.0
        if cl-st < L: speed=max(0.5,(cl-st)/L)                 # slow the clip if it is too short (gentle slow-mo)
        sh(f"ffmpeg -nostdin -y -loglevel error -ss {st} -i '{src}' -vf \"setpts=PTS/{speed:.4f},scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{push},{GRADE},fps={FPS},format=yuv420p\" -t {L:.3f} -an -c:v libx264 -crf 16 -preset fast '{out}'")
# 2) xfade chain
inp=' '.join(f"-i '{os.path.join(W,f's{i}.mp4')}'" for i in range(len(segs)))
fc=[]; prev='[0:v]'; off=0.0
for i in range(1,len(segs)):
    off+=segs[i-1]['dur']; trans='fade' if i%2 else 'smoothleft'
    if i==len(segs)-1: trans='fade'
    lab=f'[x{i}]'; fc.append(f"{prev}[{i}:v]xfade=transition={trans}:duration={XF}:offset={off-XF/2:.3f}{lab}"); prev=lab
sh(f"ffmpeg -nostdin -y -loglevel error {inp} -filter_complex \"{';'.join(fc)}\" -map '{prev}' -c:v libx264 -crf 16 -preset fast -t {TOTAL:.3f} '{os.path.join(W,'base.mp4')}'")
# 3) timeline with subtitle chunks
def chunks(text,n=4):
    w=text.replace('...','…').split(); out=[]; cur=[]
    for x in w:
        cur.append(x)
        if len(cur)>=n or re.search(r'[।!?,…]$',x): out.append(' '.join(cur)); cur=[]
    if cur: out.append(' '.join(cur))
    m=[]                                   # never leave a single word alone on screen
    for c in out:
        if m and (len(c.split())<2 or len(m[-1].split())<2) and len((m[-1]+' '+c).split())<=6: m[-1]+=' '+c
        else: m.append(c)
    return m
tl={'total':TOTAL,'segments':[]}
for s in segs:
    cs=chunks(s['text']); tot=sum(len(c) for c in cs); a=s['v0']; subs=[]
    for c in cs:
        b=a+s['speech']*len(c)/tot; subs.append({'t0':round(a,3),'t1':round(b+0.05,3),'text':c}); a=b
    tl['segments'].append({k:s.get(k) for k in ('kicker','tag','title','insert','endcard','fact','src','route','question','cta','sub2')}|{'t0':s['t0'],'t1':s['t1'],'subs':subs})
json.dump(tl,open(os.path.join(W,'timeline.json'),'w'),ensure_ascii=False,indent=1)
# 4) overlay frames (html copied next to avatar so relative paths work)
shutil.copy(os.path.join(HERE,'overlay.html'),os.path.join(D,'_overlay.html'))
ov=os.path.join(W,'ov'); shutil.rmtree(ov,ignore_errors=True)
sh(f"node '{os.path.join(HERE,'overlay_frames.js')}' '{os.path.join(D,'_overlay.html')}' '{os.path.join(W,'timeline.json')}' '{ov}' {FPS}")
# 5) audio: calm score with swells on cuts; voice placed per segment; music ducks under voice
cuts=','.join(f"{s['t0']:.2f}" for s in segs[1:])
mus=os.path.join(W,'music.wav'); sh(f"python3 '{os.path.join(TOOLS,S.get('music','food_music')+'.py')}' '{mus}' {TOTAL:.2f}")  # food_music = soft cafe-style default (Ashu, 2 Dec)
final=os.path.join(D,'story.mp4')
if has_voice:
    vin=' '.join(f"-i '{p}'" for p in vo); n=len(vo)
    dl=';'.join(f"[{i+3}:a]aresample=48000,adelay={int(segs[i]['v0']*1000)}|{int(segs[i]['v0']*1000)}[v{i}]" for i in range(n))
    afc=(f"{dl};{''.join(f'[v{i}]' for i in range(n))}amix=inputs={n}:normalize=0,pan=stereo|c0=c0|c1=c0,highpass=f=90,equalizer=f=2500:t=q:w=1.0:g=3,apad=whole_dur={TOTAL:.3f},asplit[vo][vk];"
         f"[2:a]aresample=48000,highpass=f=100,equalizer=f=2000:t=q:w=1.2:g=4,volume=1.1[mu];[mu][vk]sidechaincompress=threshold=0.05:ratio=2.5:attack=30:release=400[md];"
         f"[vo][md]amix=inputs=2:normalize=0,acompressor=threshold=-18dB:ratio=2.5:attack=10:release=200,volume=7dB,alimiter=limit=0.89[a]")
    sh(f"ffmpeg -nostdin -y -loglevel error -i '{os.path.join(W,'base.mp4')}' -framerate {FPS} -i '{ov}/%04d.png' -i '{mus}' {vin} "
       f"-filter_complex \"[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v];{afc}\" -map '[v]' -map '[a]' -c:v libx264 -crf 20 -maxrate 9M -bufsize 18M -preset medium "
       f"-c:a aac -b:a 192k -ar 48000 -ac 2 -t {TOTAL:.3f} -movflags +faststart '{final}'")
else:
    sh(f"ffmpeg -nostdin -y -loglevel error -i '{os.path.join(W,'base.mp4')}' -framerate {FPS} -i '{ov}/%04d.png' -i '{mus}' "
       f"-filter_complex \"[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v];[2:a]highpass=f=110,equalizer=f=1400:t=q:w=1.2:g=9,equalizer=f=3000:t=q:w=1.0:g=7,acompressor=threshold=-20dB:ratio=3:attack=10:release=200,loudnorm=I=-11:TP=-1.0:LRA=7[a]\" -map '[v]' -map '[a]' -c:v libx264 -crf 20 -maxrate 9M -bufsize 18M -preset medium "
       f"-c:a aac -b:a 192k -ar 48000 -ac 2 -t {TOTAL:.3f} -movflags +faststart '{final}'")
# loudness auto-gain to about -11.5 LUFS (short files make loudnorm undershoot), full re-encode
I=float(re.findall(r'I:\s+(-?[0-9.]+) LUFS',subprocess.run(f"ffmpeg -nostdin -hide_banner -i '{final}' -af ebur128 -f null -",shell=True,capture_output=True,text=True).stderr)[-1])
g=max(-6,min(8,-11.5-I)); tmp=final+'.tmp.mp4'
sh(f"ffmpeg -nostdin -y -loglevel error -i '{final}' -af 'volume={g:.2f}dB,alimiter=limit=0.89' -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart '{tmp}'"); os.replace(tmp,final)
if has_voice:   # rulebook 11a: AI voice chip for the first 3 s
    sh(f"python3 '{os.path.join(HERE,'ai_tag.py')}' '{final}' '{final}.tag.mp4'"); os.replace(final+'.tag.mp4',final)
sh(f"ffmpeg -nostdin -y -loglevel error -ss 0.4 -i '{final}' -frames:v 1 '{os.path.join(D,'cover.jpg')}'")
print(json.dumps({'total':round(TOTAL,2),'voice':has_voice,'segments':[(round(s['t0'],2),round(s['dur'],2)) for s in segs]}))
