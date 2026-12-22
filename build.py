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


# Build the public search profile after rendering the publication figures.
if __name__ == '__main__':
    site = 'https://tsinghua-dhy.github.io/'
    key = '2c9b193b660cc5447e8252823ad18c25'
    assets = out / 'assets'
    assets.mkdir(exist_ok=True)
    names = iter(['weitao-li.jpg','agent-hospital.png','ur2.png','ceg.png',
                  'trace.png','ua-bench.png','edc2-rag.png','cpt.png'])

    def asset(match):
        path = assets / next(names)
        path.write_bytes(base64.b64decode(match[2], validate=True))
        return 'src="assets/' + path.name + '"'

    html = (out / 'index.html').read_text(encoding='utf-8')
    html = html[:html.index('<title>')] + '''<title>Weitao Li (李伟韬) | Tsinghua University · 清华大学</title>
<meta name="msvalidate.01" content="52DB7352BCB19BD01B6840C49E834836" />
<meta name="google-site-verification" content="vN5mtaw-CtBMD6A_73nWGjzI1fXMilZ4NiY0pUvYp0Q" />
<meta name="description" content="Weitao Li (李伟韬), PhD student in Computer Science at Tsinghua University. 李伟韬，清华大学计算机系博士研究生，研究高质量数据生成、医疗大模型、RAG 系统与智能体后训练。">
<link rel="canonical" href="https://tsinghua-dhy.github.io/">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="profile">
<meta property="og:title" content="Weitao Li (李伟韬) | Tsinghua University · 清华大学">
<meta property="og:url" content="https://tsinghua-dhy.github.io/">
<meta property="og:image" content="https://tsinghua-dhy.github.io/assets/weitao-li.jpg">
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"ProfilePage","url":"https://tsinghua-dhy.github.io/","mainEntity":{
"@type":"Person","name":"Weitao Li","alternateName":"李伟韬","url":"https://tsinghua-dhy.github.io/",
"image":"https://tsinghua-dhy.github.io/assets/weitao-li.jpg","jobTitle":"PhD Student",
"affiliation":{"@type":"CollegeOrUniversity","name":"Tsinghua University","alternateName":"清华大学"},
"sameAs":["https://scholar.google.com/citations?user=54zYIJ0AAAAJ","https://github.com/Tsinghua-dhy"]}}
</script>
''' + html[html.index('<style>'):]
    html = re.sub('<img class="original"[^>]*>', '', html)
    html, count = re.subn(r'src="data:image/(jpeg|png);base64,([^"]+)"', asset, html)
    assert count == 8 and 'data:image/' not in html
    (out / 'index.html').write_text(html, encoding='utf-8')
    (out / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {site}sitemap.xml\n')
    (out / 'sitemap.xml').write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{site}</loc></url>
</urlset>
''')
    (out / (key + '.txt')).write_text(key)
