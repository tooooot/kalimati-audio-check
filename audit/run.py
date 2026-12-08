import json,re,os,urllib.request,subprocess,time
from faster_whisper import WhisperModel
M=json.load(open('audit/manifest.json'));KEY=os.environ['ELEVENLABS_API_KEY'];V='hpp4J3VqNfWAUOO0d1Us'
asr=WhisperModel('medium.en',device='cpu',compute_type='int8');os.makedirs('audit/new',exist_ok=True)
HOM=[{'two','to','too','2'},{'four','for','fore','4'},{'one','won','1'},{'eight','ate','8'},{'red','read'},{'nose','knows'},{'eye','i','aye'},{'sun','son'},{'hi','high'},{'bye','by','buy'},{'blue','blew'},{'see','sea'},{'ant','aunt'},{'three','3'},{'five','5'},{'six','6'},{'seven','7'},{'nine','9'},{'ten','10'},{'hair','hare'},{'pear','pair'},{'bear','bare'},{'flower','flour'},{'meat','meet'},{'right','write'},{'new','knew'}]
LET={'a':{'a','ay'},'b':{'b','be','bee'},'c':{'c','see','sea'},'i':{'i','eye'},'j':{'j','jay'},'k':{'k','kay'},'o':{'o','oh'},'p':{'p','pee'},'q':{'q','queue','cue'},'r':{'r','are'},'t':{'t','tea','tee'},'u':{'u','you'},'y':{'y','why'}}
norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
def hear(f):
    seg,_=asr.transcribe(f,language='en',beam_size=5,condition_on_previous_text=False)
    seg=list(seg);return ' '.join(s.text.strip() for s in seg),(min((s.avg_logprob for s in seg),default=-9))
def ok(m,t):
    w=norm(m['en']);words=[norm(x) for x in t.split() if norm(x)]
    if m['st']=='j' and words and words[-1]=='nice':words=words[:-1]
    got=''.join(words)
    if m['slug'].startswith('letter-'):
        return got in LET.get(w,{w}) or got in {'letter'+x for x in LET.get(w,{w})}
    if got==w:return True
    return any(w in h and got in h for h in HOM)
def tts(text,out,speed,model,stab):
    body=json.dumps({'text':text,'model_id':model,'voice_settings':{'stability':stab,'similarity_boost':0.8,'speed':speed}}).encode()
    r=urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{V}?output_format=mp3_44100_128',data=body,headers={'xi-api-key':KEY,'Content-Type':'application/json'})
    open('/tmp/raw.mp3','wb').write(urllib.request.urlopen(r,timeout=120).read())
    # يُقصّ الصمت من الطرفين فقط، مع هامش، وتُطبَّع الذروة
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i','/tmp/raw.mp3','-af','silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.12,areverse,loudnorm=I=-18:TP=-2','-ar','44100','-b:a','64k',out],check=True)
SPEED={'n':0.92,'s':0.7,'f':1.12,'j':1.0}
R=[]
for m in M:
    tag=f"{m['slug']}_{m['st']}";t,p=hear(f'audit/old/{tag}.mp3');m.update(old_heard=t,old_ok=ok(m,t),old_p=round(p,2))
    if not m['slug'].startswith('letter-'):
        w=m['en'][0].upper()+m['en'][1:].lower();j=m['st']=='j'
        base=f'{w}! Nice!' if j else f'{w}.'
        tries=[(base,'eleven_turbo_v2',.6),(base,'eleven_turbo_v2',.8),(f'{w}! Nice!' if j else f'{w}!','eleven_flash_v2',.6),(base,'eleven_multilingual_v2',.75)]
        for i,(text,model,stab) in enumerate(tries):
            f=f'audit/new/{tag}.mp3' if i==0 else '/tmp/cand.mp3'
            try:tts(text,f,SPEED[m['st']],model,stab)
            except Exception as e:print('TTS',tag,e,flush=True);time.sleep(3);continue
            h,p=hear(f)
            if i==0:m.update(new_heard=h,new_ok=ok(m,h),new_try=0)
            if i and ok(m,h):os.replace(f,f'audit/new/{tag}.mp3');m.update(new_heard=h,new_ok=True,new_try=i)
            if m.get('new_ok'):break
    R.append(m);print(tag,m['old_ok'],repr(m['old_heard']),m.get('new_ok'),repr(m.get('new_heard')),flush=True)
    if len(R)%25==0:json.dump(R,open('audit/report.json','w'))
json.dump(R,open('audit/report.json','w'))
