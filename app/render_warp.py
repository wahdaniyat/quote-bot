import os as _os
_B=_os.path.dirname(_os.path.abspath(__file__))
import json,sys,subprocess,os
def homography(src,dst):
    A=[];b=[]
    for (x,y),(u,v) in zip(src,dst):
        A.append([x,y,1,0,0,0,-u*x,-u*y]);b.append(u)
        A.append([0,0,0,x,y,1,-v*x,-v*y]);b.append(v)
    n=8
    for i in range(n):
        p=max(range(i,n),key=lambda r:abs(A[r][i]));A[i],A[p]=A[p],A[i];b[i],b[p]=b[p],b[i]
        for r in range(i+1,n):
            f=A[r][i]/A[i][i]
            for c in range(i,n):A[r][c]-=f*A[i][c]
            b[r]-=f*b[i]
    h=[0]*n
    for i in reversed(range(n)):
        h[i]=(b[i]-sum(A[i][c]*h[c] for c in range(i+1,n)))/A[i][i]
    return h+[1]
def render(style_dir,bg,text,author,out,st=None):
    st=st or json.load(open(style_dir+'/style.json'))
    B=[x for x in st['backgrounds'] if x['file']==bg][0]
    PW,PH=B['page']['w'],B['page']['h'];q=B['quad']  # TL,TR,BR,BL in 1080x1350 space
    h=homography([(0,0),(PW,0),(PW,PH),(0,PH)],q)
    a,b,c,d,e,f,g,hh,_=h
    m=[a,d,0,g,b,e,0,hh,0,0,1,0,c,f,0,1]
    z=B['page']['zone']
    H=open(_B+'/template_warp.html').read()
    rep={'BG':'file://'+os.path.abspath(style_dir)+'/'+bg,'PW':PW,'PH':PH,'MATRIX':','.join('%.8g'%x for x in m),
     'ZX':z['x'],'ZY':z['y'],'ZW':z['w'],'ZH':z['h'],'FONT':st['font']['family'],'WEIGHT':st['font']['weight'],'LH':st['font']['line_height'],
     'COLOR':st['text']['color'],'ACOL':st['attribution']['color'],'ASIZE':st['attribution']['size'],'AY':B['page']['author_y'],
     'SM':st['signature']['margin'],'SS':st['signature']['size'],'SC':st['signature']['color'],'SO':st['signature']['opacity'],
     'MAX':st['font']['max_px'],'MIN':st['font']['min_px'],'FEATHER':'file://'+_B+'/assets/feather.png','TALIGN':st['font'].get('align','center'),'TEXT':text,'AUTHOR':author}
    for k,v in rep.items():H=H.replace('@@%s@@'%k,str(v))
    open('/tmp/_w.html','w').write(H)
    out0=out;out='/tmp/_raw.png'
    r=subprocess.run(['google-chrome','--headless=new','--no-sandbox','--disable-dev-shm-usage','--disable-extensions','--mute-audio','--no-zygote','--disable-gpu','--hide-scrollbars','--force-device-scale-factor=1','--window-size=1080,1500','--allow-file-access-from-files','--virtual-time-budget=2000','--screenshot='+out,'file:///tmp/_w.html'],capture_output=True)
    from PIL import Image
    Image.open('/tmp/_raw.png').crop((0,0,1080,1350)).save(out0)
if __name__=='__main__':
    render(sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4],sys.argv[5])
