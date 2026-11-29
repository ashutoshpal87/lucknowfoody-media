#!/usr/bin/env python3
"""Generate narration with Sarvam Bulbul v3 — run ONLY after Ashu approves the script + draft cut (paid API).
Usage: SARVAM_API_KEY=... python3 voice.py <post_dir>
Reads story.json (speaker, pace, segments[].text). Writes voice/seg<N>.wav. Skips any segment whose wav already
exists AND whose text is unchanged (voice/seg<N>.txt), so edits regenerate only changed lines. Prints characters sent.
The key is read from the environment only; never write it to a file, memory or repo."""
import json, os, sys, base64, urllib.request
D=os.path.abspath(sys.argv[1]); K=os.environ.get('SARVAM_API_KEY')
if not K: sys.exit('SARVAM_API_KEY not set (Ashu stores it in the cloud environment settings)')
S=json.load(open(os.path.join(D,'story.json'))); V=os.path.join(D,'voice'); os.makedirs(V,exist_ok=True)
sent=0
for i,s in enumerate(S['segments']):
    wav=os.path.join(V,f'seg{i}.wav'); txt=os.path.join(V,f'seg{i}.txt'); t=s['text']
    if os.path.exists(wav) and os.path.exists(txt) and open(txt).read()==t: continue
    body=json.dumps({"text":t,"target_language_code":"hi-IN","model":"bulbul:v3","speaker":S.get('speaker','ratan'),
                     "pace":S.get('pace',0.95),"speech_sample_rate":48000}).encode()
    req=urllib.request.Request("https://api.sarvam.ai/text-to-speech",data=body,headers={"api-subscription-key":K,"Content-Type":"application/json"})
    d=json.load(urllib.request.urlopen(req,timeout=90))
    open(wav,'wb').write(base64.b64decode(d['audios'][0])); open(txt,'w').write(t); sent+=len(t)
print(json.dumps({'chars_sent':sent,'segments':len(S['segments'])}))
