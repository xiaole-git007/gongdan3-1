from src.prepare import *
for d in ['D01','D02','D03']:
    seen={}
    counts=Counter()
    labels=Counter()
    for r in cases(d):
        s=r['split']
        counts[s]+=1
        keys=[hashlib.sha256(Path(r['input_path']).read_bytes()).hexdigest()]
        if d=='D01':
            assert Path(r['ground_truth']['template']).is_file()
            if s=='train':labels.update(x[4] for x in r['ground_truth']['boxes'])
        elif s=='train':labels.update([r['ground_truth']['y']])
        for key in keys:assert seen.setdefault(key,s)==s,(key,s)
    print(d,counts,labels)


