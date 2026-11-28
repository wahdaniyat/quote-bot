import os as _os
_B=_os.path.dirname(_os.path.abspath(__file__))
import json,subprocess,os,sys
from PIL import Image
T=open(_B+'/template.html').read()
def prep(src,dst):
    im=Image.open(src).convert('RGB');s=max(1080/im.width,1350/im.height);im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
    l=(im.width-1080)//2;t=(im.height-1350)//2;im.crop((l,t,l+1080,t+1350)).save(dst)
def render(d,st,bgf,text,au,out,font=None):
    z=[b for b in st['backgrounds'] if b['file']==bgf][0]['safe_zone'];f=dict(st['font']);f.update(font or {})
    rep={'BG':'file://'+os.path.abspath(d)+'/'+bgf,'FONT':f['family'],'WEIGHT':f['weight'],'LH':f['line_height'],'COLOR':st['text']['color'],'SHADOW':st['text'].get('shadow','none'),
     'ACOL':st['attribution']['color'],'ASIZE':st['attribution']['size'],'AY':z['y']+z['h']+10,'SM':[b for b in st['backgrounds'] if b['file']==bgf][0].get('sig_margin',st['signature']['margin']),'SS':st['signature']['size'],'SC':st['signature']['color'],'SO':st['signature']['opacity'],
     'MAX':f['max_px'],'MIN':f['min_px'],'X':z['x'],'Y':z['y'],'W':z['w'],'H':z['h'],'FEATHER':'file://'+_B+'/assets/feather.png','TEXT':text,'AUTHOR':au}
    bb=[b for b in st['backgrounds'] if b['file']==bgf][0]
    if 'text_color' in bb:
        for k,v in (('COLOR',bb['text_color']),('ACOL',bb['text_color']),('SC',bb['text_color']),('SHADOW',bb.get('shadow','none'))):rep[k]=v
    H=T
    for k,v in rep.items():H=H.replace('@@%s@@'%k,str(v))
    open('/tmp/_g.html','w').write(H)
    subprocess.run(['google-chrome','--headless=new','--no-sandbox','--disable-dev-shm-usage','--disable-extensions','--mute-audio','--no-zygote','--disable-gpu','--hide-scrollbars','--force-device-scale-factor=1','--window-size=1080,1500','--allow-file-access-from-files','--virtual-time-budget=2000','--screenshot=/tmp/_g.png','file:///tmp/_g.html'],capture_output=True)
    Image.open('/tmp/_g.png').crop((0,0,1080,1350)).convert('RGB').save(out)
S="ما كُلُّ ما يَتَمَنَّى المَرءُ يُدرِكُهُ<br>تَجري الرِّياحُ بِما لا تَشتَهي السُفُنُ"
L="لَعَمرُكَ ما الأَيّامُ إِلّا مَعارِفٌ فَما كانَ مِنها فَاتَ أَو كانَ يُرتَجى فَلا تَجزَعَن مِن حادِثِ الدَّهرِ إِنَّهُ سَيَنقَلِبُ الحالُ وَيَمضي مَعَ الأَيّامِ ما كانَ مِن هَمِّ وَحُزنٍ وَلَيسَ يَدومُ الشَّيءُ مَهما تَطاوَلَ بِهِ العُمرُ"
def sheet(d,st,out):
    fs=[b['file'] for b in st['backgrounds']];sh=Image.new('RGB',(330*6,412*((len(fs)*2+5)//6)))
    for i,b in enumerate(fs):
        for k,(t,a) in enumerate([(S,'— المتنبي'),(L,'— طرفة بن العبد')]):
            o=f'/tmp/_s{i}{k}.jpg';render(d,st,b,t,a,o);idx=i*2+k;sh.paste(Image.open(o).resize((330,412)),((idx%6)*330,(idx//6)*412))
    sh.save(out,quality=85)
