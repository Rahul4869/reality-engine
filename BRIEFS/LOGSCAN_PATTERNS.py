import re,glob,os,collections,sys,json
files=sys.argv[1:]
def P(x,f=0): return re.compile(x,f)
I=re.I
pats={
'google_api_key':P(r'AIza[0-9A-Za-z_-]{30,}'),'ya29':P(r'ya29\.[0-9A-Za-z_-]{10,}'),'refresh_1//0':P(r'1//0[0-9A-Za-z_-]{20,}'),
'sk_key':P(r'\bsk-(?!ant)[A-Za-z0-9_-]{20,}'),'sk-ant':P(r'sk-ant[0-9A-Za-z_-]{8,}'),'sk_hex':P(r'\bsk_[0-9a-f]{20,}'),
'gh_token':P(r'gh[pousr]_[A-Za-z0-9]{20,}'),'github_pat':P(r'github_pat_[A-Za-z0-9_]{20,}'),'meta_EAA':P(r'\bEAA[A-Za-z0-9]{20,}'),
'modal_ak_as':P(r'\ba[ks]-[A-Za-z0-9]{16,}'),'private_key':P(r'BEGIN [A-Z ]*PRIVATE KEY'),'bearer':P(r'Bearer\s+[A-Za-z0-9._-]{20,}'),
'email':P(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'),
'sheet_url':P(r'spreadsheets/d/[A-Za-z0-9_-]{20,}'),'sheet_bare44':P(r'(?<![A-Za-z0-9_/+-])1[A-Za-z0-9_-]{43}(?![A-Za-z0-9_/+=-])'),
'drive_link':P(r'(?:drive|docs)\.google\.com/[^\s"\'<>)]*[A-Za-z0-9_-]{19,}[^\s"\'<>)]*'),
'drive_ref':P(r'(?:drive:|folders/|file/d/|[?&]id=)[A-Za-z0-9_-]{19,}'),
'drive_bare':P(r'(?<![A-Za-z0-9_/+.-])(?=[A-Za-z0-9_-]*[a-z])(?=[A-Za-z0-9_-]*[A-Z])(?=[A-Za-z0-9_-]*[0-9])1[A-Za-z0-9_-]{27,32}(?![A-Za-z0-9_/+=.-])'),
'drive_field':P(r'''(?:folder|file|drive|sheet|spreadsheet|cover|kit)(?:_?id)?["']?\s*[:=]\s*["']?(?=[A-Za-z0-9_-]*\d)(?=[A-Za-z0-9_-]*[A-Z])[A-Za-z0-9_-]{25,}''',I),
'phone_in':P(r'(?<![0-9A-Za-z._-])(?:\+?91[ -]?)?[6-9]\d{9}(?![0-9A-Za-z_-])'),'phone_plus':P(r'(?<![0-9A-Za-z])\+\d{1,3}[ -]?\d{4,5}[ -]?\d{5,6}(?!\d)'),
'long_digits15':P(r'(?<![0-9A-Za-z._-])\d{15,17}(?![0-9A-Za-z_.-])'),
'wa_field':P(r'(?:wa_id|phone_number_id|display_phone_number|waba|recipient_id|whatsapp_(?:to|number|id)|wamid)["\']?\s*[:=.]\s*["\']?[A-Za-z0-9+=_-]{8,}',I),
'modal_link':P(r'https?://(?:www\.)?modal\.com/(?:apps|id|logs|settings)/[^\s"\'<>)]+|https?://[a-z0-9-]+--[a-z0-9-]+\.modal\.run[^\s"\'<>)]*'),
'modal_workspace':P(r'(?:modal\s+(?:profile|workspace)|workspace)\s*[:=]\s*["\']?[a-z0-9][a-z0-9-]{3,}',I),
'PAN':P(r'(?<![A-Za-z0-9])[A-Z]{5}\d{4}[A-Z](?![A-Za-z0-9])'),
}
def step_of(cur,l):
    m=re.search(r'##\[group\](.*)',l)
    return m.group(1)[:60] if m else cur
hits=[]
for f in files:
    cur='?'
    for n,l in enumerate(open(f,encoding='utf-8-sig',errors='replace'),1):
        cur=step_of(cur,l)
        parts=l.rstrip('\n').split('\t')
        body=parts[-1];job=parts[0] if len(parts)>2 else ''
        for k,c in pats.items():
            for m in c.finditer(body):
                v=m.group(0)
                if k=='email' and re.search(r'@(?:[\w-]+\.)*example\.(com|org|net)$|noreply',v,I): continue
                hits.append({'k':k,'v':v,'f':os.path.basename(f),'n':n,'step':cur,'job':job})
json.dump(hits,open('hits.json','w'))
c=collections.Counter(h['k'] for h in hits)
print('files',len(files),'patterns',len(pats))
for k,v in c.most_common():
    hs=[h for h in hits if h['k']==k]
    print(k,v,'distinct',len({h['v'] for h in hs}),'runs',len({h['f'] for h in hs}),collections.Counter(h['f'].split('_')[0] for h in hs).most_common(5))
