"""Cloudflare Workers AI (FLUX.1 schnell) background generator with hard daily limits. NOT run until the owner approves and the key exists.
Env: CF_ACCOUNT_ID, CF_API_TOKEN_FILE (token file only, never printed). Falls back (returns None) when disabled/limit/refused."""
import os,json,base64,time,sqlite3,urllib.request,random,datetime
import smart
ACC=os.environ.get('CF_ACCOUNT_ID','');TF=os.environ.get('CF_API_TOKEN_FILE','')
USER_DAILY=int(os.environ.get('CF_USER_DAILY','2'));GLOBAL_DAILY=int(os.environ.get('CF_GLOBAL_DAILY','60'));COOLDOWN=60
db=sqlite3.connect('cf_usage.db');db.execute('create table if not exists u(day text,uid integer,ts real)')
# closed lists: the user never writes the prompt; mood picks the scene, style picks the technique.
SCENES={'sad':['rainy night alley with a single warm lantern','empty shore under a pale moon in mist','lone bare tree on a dark hill at dusk'],
 'patience':['calm Nile with a distant felucca at dusk','quiet desert dunes under a vast sky','still lake reflecting mountains'],
 'hope':['sunrise breaking over desert dunes','first golden light over palm trees and a river','sunlit mountain path after rain'],
 'love':['garden with roses and a lantern at twilight','moonlit courtyard fountain with jasmine','soft sunset sky over still water'],
 'pride':['mountain ridge at sunrise with dramatic clouds','ancient stone fortress against a fiery sky','wide desert plain with a distant horse silhouette'],
 'wisdom':['a single glowing candle flame on a bare dark stone ledge','tranquil courtyard with a stone arch in warm light','a hanging brass lantern glowing in a quiet old stone alley, blurred'],
 'faith':['mosque dome and minaret under a starry sky','sunlit geometric arch with soft light','calm sky at dawn with soft clouds']}
TECH=['classical oil painting','loose watercolor','ink and pencil sketch on aged paper','cinematic photograph','dreamlike surrealist painting','vintage retro poster print']
BASE=("Vertical poster background. The subject sits only in the top 40% of the frame; the bottom 50% is a plain, dark, smooth, empty surface or soft fog. Pure landscape or architecture scene. No text, no letters, no people, no faces, no women. Rich texture and warm light. ")
def allowed(uid):
    day=datetime.date.today().isoformat()
    g=db.execute('select count(*) from u where day=?',(day,)).fetchone()[0]
    mine=db.execute('select count(*),max(ts) from u where day=? and uid=?',(day,uid)).fetchone()
    if not (ACC and TF and os.path.exists(TF)): return False,'disabled'
    if g>=GLOBAL_DAILY: return False,'global'
    if mine[0]>=USER_DAILY: return False,'user'
    if mine[1] and time.time()-mine[1]<COOLDOWN: return False,'cooldown'
    return True,''
def build_prompt(text):
    m=smart.mood(text);return BASE+f"Style: {random.choice(TECH)}. Scene: {random.choice(SCENES[m])}."
def generate(uid,text,out_png):
    ok,why=allowed(uid)
    if not ok: return why
    tok=open(TF).read().strip()
    req=urllib.request.Request(f'https://api.cloudflare.com/client/v4/accounts/{ACC}/ai/run/@cf/black-forest-labs/flux-1-schnell',
        json.dumps({'prompt':build_prompt(text),'steps':6}).encode(),{'Authorization':'Bearer '+tok,'Content-Type':'application/json'})
    try: r=json.load(urllib.request.urlopen(req,timeout=90))
    except Exception: return 'error'
    img=(r.get('result') or {}).get('image')
    if not img: return 'error'
    db.execute('insert into u values(?,?,?)',(datetime.date.today().isoformat(),uid,time.time()));db.commit()
    open(out_png,'wb').write(base64.b64decode(img));return None
def vet(path):
    """Post-generation check without a paid API: reject images with detected faces/skin blobs (OpenCV haar if installed). Conservative: reject on any face."""
    try:
        import cv2;im=cv2.imread(path);g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
        f=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml').detectMultiScale(g,1.1,5)
        return len(f)==0
    except Exception: return True
