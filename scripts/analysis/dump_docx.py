# Dump docx -> text (paragraphs, tables as 'a | b') + structure stats. Usage: dump_docx.py outdir file...
import sys,zipfile,re,os,json,unicodedata
from xml.etree import ElementTree as ET
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def ptxt(p): return ''.join(t.text or '' for t in p.iter(W+'t')).replace('\xa0',' ').strip()
def extract(path):
    z=zipfile.ZipFile(path); root=ET.fromstring(z.read('word/document.xml'))
    out=[];ntbl=0;datatbl=0
    for el in root.find(W+'body'):
        if el.tag==W+'p': out.append(ptxt(el))
        elif el.tag==W+'tbl':
            ntbl+=1; rows=el.findall(W+'tr')
            ncol=max((len(r.findall(W+'tc')) for r in rows),default=0)
            if ncol>2 or len(rows)>3: datatbl+=1
            for r in rows: out.append('[T] '+' | '.join(ptxt(c) for c in r.findall(W+'tc')))
    return [l for l in out if l],ntbl,datatbl,('word/footnotes.xml' in z.namelist())
def stats(lines):
    t='\n'.join(lines)
    d=lambda p:len(re.findall(p,t,re.M))
    dieu=re.findall(r'^Điều (\d+)([a-zđ]?)\.',t,re.M)
    nums=[int(a) for a,_ in dieu]
    return dict(chars=len(t),dieu=len(dieu),dieu_uniq=len(set(dieu)),chuong=d(r'^Chương [IVXL]+'),muc=d(r'^Mục \d+'),phan=d(r'^PHẦN|^Phần '),
      diem=d(r'^[a-zđ]\) '),phuluc=d(r'^PHỤ LỤC|^Phụ lục'),mau=d(r'^Mẫu số'),fn=d(r'^\[\d+\]'),
      camcu=d(r'^Căn cứ'),hieuluc=d(r'có hiệu lực|hiệu lực thi hành'),bai=d(r'bãi bỏ|thay thế'),
      nonmono=sum(1 for a,b in zip(nums,nums[1:]) if b<a))
if __name__=='__main__':
    od=sys.argv[1];os.makedirs(od,exist_ok=True);res={}
    for f in sys.argv[2:]:
        L,nt,dt,fn=extract(f);b=os.path.basename(f)
        open(os.path.join(od,b+'.txt'),'w',encoding='utf-8').write('\n'.join(L))
        s=stats(L);s.update(tbl=nt,datatbl=dt,footnotes_xml=fn);res[b]=s
    json.dump(res,open(os.path.join(od,'_stats.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=0)
