import json,re,os,sys
from faster_whisper import WhisperModel
M=json.load(open('audit/manifest.json'));
asr=WhisperModel('medium.en',device='cpu',compute_type='int8')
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
N=int(sys.argv[1]);R=[]
for m in M[N::8]:
    tag=f"{m['slug']}_{m['st']}"
    for k,d in (('old','audit/old'),('new','audit/new')):
        f=f'{d}/{tag}.mp3'
        if os.path.exists(f):
            t,p=hear(f);m[k+'_heard']=t;m[k+'_ok']=ok(m,t);m[k+'_p']=round(p,2)
    R.append(m);print(tag,m.get('old_ok'),repr(m.get('old_heard')),m.get('new_ok'),repr(m.get('new_heard')),flush=True)
json.dump(R,open(f'report{N}.json','w'))
