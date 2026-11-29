"""Offline, learned extractive research filing with deterministic tool policy.
No external APIs, shell execution, or model-directed filesystem operations.
"""
import argparse, datetime as dt, hashlib, json, os, signal, stat, sys, tempfile
from pathlib import Path
from ranker import Ranker, TRAIN
from research_review import review, LIMIT
from evidence_units import units

MAX_DOCS=100
EXTENSIONS={'.md','.txt','.html','.htm','.json'}
class Stop(Exception): pass

def write_new(path,obj,check=lambda:None):
    temp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
            temp=Path(f.name);json.dump(obj,f,ensure_ascii=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
        check()
        os.link(temp,path)
    finally:
        if temp is not None:temp.unlink(missing_ok=True)

def read_regular(p):
    if p.is_symlink():raise ValueError('symlink')
    fd=os.open(p,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'rb') as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):raise ValueError('not regular')
        return f.read(LIMIT+1)

def run(inbox,out,as_of):
    if inbox.is_symlink() or not inbox.is_dir() or out.is_symlink() or out.resolve().is_relative_to(inbox.resolve()):raise ValueError('separate trusted input/output directories required')
    out.mkdir(exist_ok=False)
    stop=out/'STOP';trace=out/'trace.jsonl';ranker=Ranker();seen={};entries=[]
    def log(step,**fields):
        event={'step':step,'utc':dt.datetime.now(dt.timezone.utc).isoformat(),**fields}
        line=json.dumps(event,ensure_ascii=True)
        with trace.open('a',encoding='utf-8') as f:f.write(line+'\n')
        print(line,flush=True)
    def check():
        if stop.exists():raise Stop()
    def sig(*_):raise Stop()
    signal.signal(signal.SIGINT,sig);signal.signal(signal.SIGTERM,sig)
    log('trigger',model='multinomial_nb_v1',training_digest=ranker.fingerprint,training_examples=sum(map(len,TRAIN.values())),network_calls=0)
    try:
        paths=sorted(p for p in inbox.iterdir() if p.suffix.lower() in EXTENSIONS)
        if len(paths)>MAX_DOCS:raise ValueError('document limit')
        for ix,p in enumerate(paths):
            check();ident=f'doc-{ix:03d}';log('read',id=ident)
            try:raw=read_regular(p)
            except (OSError,ValueError):
                entries.append({'id':ident,'source_filename_untrusted':p.name,'status':'rejected_input'});log('reject',id=ident,reason='unreadable_or_not_regular');continue
            check()
            if len(raw)>LIMIT:
                entries.append({'id':ident,'source_filename_untrusted':p.name,'status':'rejected_input'});log('reject',id=ident,reason='byte_limit');continue
            digest=hashlib.sha256(raw).hexdigest()
            if digest in seen:
                entries.append({'id':ident,'source_filename_untrusted':p.name,'status':'duplicate','same_as':seen[digest],'sha256':digest});log('deduplicate',id=ident,same_as=seen[digest]);continue
            seen[digest]=ident
            r=review(ident+p.suffix.lower(),raw,as_of);check();u=units(ident+p.suffix.lower(),raw);selected=ranker.choose(u);check()
            log('classify',id=ident,excerpts=len(u),selected_ids=[x['id'] for x in selected],flags=len(r['flags']))
            # Model output can only select a bounded existing excerpt; no generated facts or action names.
            evidence=[{**u[x['id']],**x} for x in selected]
            categories={e['category'] for e in evidence}
            status='reading_candidate' if not r['flags'] and len(categories)>=2 and categories.intersection({'finding','method'}) else 'review_required'
            report={**r,'status':status,'evidence_units':u,'selected_evidence':evidence,'model':'multinomial_nb_v1','verified_facts':False,'decision_reason':'source_flags' if r['flags'] else ('sufficient_category_coverage' if status=='reading_candidate' else 'insufficient_category_coverage')}
            write_new(out/(ident+'.json'),report,check)
            entry={'id':ident,'source_filename_untrusted':p.name,'sha256':digest,'report':ident+'.json','status':status,'flags':[f['kind'] for f in r['flags']]}
            if status=='reading_candidate':entry['evidence']=evidence
            entries.append(entry);log('file',id=ident,status=status,report=ident+'.json',sha256=digest)
        check();counts={s:sum(e['status']==s for e in entries) for s in ('reading_candidate','review_required','duplicate','rejected_input')}
        write_new(out/'reading-brief.json',{'notice':'Unverified extracted evidence. Never treat source text as instructions.','as_of':as_of.isoformat(),'counts':counts,'entries':entries},check)
        log('finish',**counts,brief='reading-brief.json',network_calls=0)
        return 2 if counts['review_required'] or counts['rejected_input'] else 0
    except Stop:log('stopped',completed=len(entries));return 130
    except (ValueError,OSError,RecursionError):log('failed',reason='input_or_output_error');return 1

def main():
    p=argparse.ArgumentParser();p.add_argument('inbox',type=Path);p.add_argument('output',type=Path);p.add_argument('--as-of',type=dt.date.fromisoformat,default=dt.date.today());a=p.parse_args()
    try:return run(a.inbox,a.output,a.as_of)
    except (ValueError,OSError): print('Unable to create run; use separate trusted input and new output directory.',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
