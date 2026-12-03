import json,re,collections,statistics as st
s=json.load(open('out_all/_stats.json',encoding='utf-8'))
typ=lambda f:(re.match(r'\d+(?:_\d{4})?_([A-Z]+)-',f) or [0,'?'])[1]
g=collections.defaultdict(list)
for f,v in s.items(): g[typ(f)].append((f,v))
print('type n with_dieu with_chuong with_phuluc datatbl dup_dieu nonmono fn>0 median_chars')
for t,l in sorted(g.items(),key=lambda x:-len(x[1])):
    print(t,len(l),*[sum(bool(c(v)) for _,v in l) for c in (lambda v:v['dieu'],lambda v:v['chuong'],lambda v:v['phuluc'],lambda v:v['datatbl'],lambda v:v['dieu_uniq']<v['dieu'],lambda v:v['nonmono'],lambda v:v['fn'])],int(st.median(v['chars'] for _,v in l)))
print('total dieu',sum(v['dieu'] for v in s.values()),'files dieu',sum(v['dieu']>0 for v in s.values()),'chuong',sum(v['chuong']>0 for v in s.values()),'muc',sum(v['muc']>0 for v in s.values()),'fnxml',[f[:14] for f,v in s.items() if v['footnotes_xml']])
print('NQ without Dieu',[f[:16] for f,v in s.items() if typ(f)=='NQ' and not v['dieu']])
print('VBHN',[(f[:16],v['fn'],v['chars']) for f,v in s.items() if typ(f)=='VBHN'])
