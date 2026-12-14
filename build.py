"""Build a self-contained academic homepage with original paper figures."""
import base64, re, time, urllib.request
from pathlib import Path
import fitz
from PIL import Image, ImageChops
from io import BytesIO
root=Path(__file__).resolve().parent
out=root/'dist'
def get(url,name):
    local=root/'sources'/name
    if local.exists(): return local.read_bytes()
    for attempt in range(4):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'WeitaoLiHomepage/1.0 (academic publication figures)'})
            with urllib.request.urlopen(req,timeout=65) as f: data=f.read()
            if data.startswith(b'%PDF') or data.startswith(b'\x89PNG'):return data
            raise ValueError('Unexpected response from '+url)
        except Exception:
            if attempt==3:raise
            time.sleep(4*(attempt+1))
def extract(data,num,page_index):
    doc=fitz.open(stream=data,filetype='pdf')
    page=doc[page_index]
    labels=page.search_for('Figure '+str(num)+':') or page.search_for('Fig. '+str(num)+':')
    labels=[b for b in labels if b.x0<page.rect.width*.32 and b.y0>page.rect.height*.12]
    if not labels:raise RuntimeError('Figure caption not found')
    clip=fitz.Rect(0,0,page.rect.width,min(b.y0 for b in labels)-2)
    pix=page.get_pixmap(matrix=fitz.Matrix(3,3),clip=clip,alpha=False,colorspace=fitz.csRGB)
    im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
    diff=ImageChops.difference(im,Image.new('RGB',im.size,'white')).convert('L').point(lambda x:255 if x>18 else 0)
    box=diff.getbbox()
    if not box:raise RuntimeError('Empty figure')
    im=im.crop(box)
    if im.width<500 or im.height<100:raise RuntimeError('Incomplete figure')
    return im
def encode(im):
    im.thumbnail((1650,1350),Image.Resampling.LANCZOS)
    f=BytesIO();im.save(f,'PNG',optimize=True)
    return 'data:image/png;base64,'+base64.b64encode(f.getvalue()).decode()
def main():
    out.mkdir(exist_ok=True)
    html=(root/'index.html').read_text()
    imgs=[]
    for i,url in enumerate(re.findall(r'<img referrerpolicy="no-referrer" alt="[^"]+" src="([^"]+)"',html.split('<script>')[0])):
        print('Reading',url,flush=True)
        if i==5:im=extract(get('https://aclanthology.org/2025.findings-emnlp.522.pdf','edc.pdf'),1,1)
        elif i==6:im=extract(get('https://arxiv.org/pdf/2606.00869','cpt.pdf'),2,3)
        else:
            im=Image.open(BytesIO(get(url,url.split('/')[-1]))).convert('RGBA')
            back=Image.new('RGB',im.size,'white');back.paste(im,mask=im.getchannel('A'));im=back
        imgs.append(encode(im))
        html=html.replace('src="'+url+'"','src="'+imgs[-1]+'"')
        time.sleep(3)
    assert len(imgs)==7
    html=html.replace('const extracted={};',"""const extracted=Array.from(document.querySelectorAll('#papersList .traceFig img'),img=>img.src);""")
    html=html.replace(' onerror="recover(this,\'+i+\')"','')
    html=re.sub(' onerror="recover\\(this,[0-6]\\)"','',html)
    html=html[:html.index('let loader;')]+html[html.index('function render()'):]
    assert html.count('data:image/png;base64,')==7
    (out/'index.html').write_text(html)
if __name__=='__main__':main()
