"""Offline document preparation for human/model review; never executes input."""
import argparse, datetime, hashlib, json, re, unicodedata
from html.parser import HTMLParser
from pathlib import Path
from json_recovery import recover_items, audit_items

LIMIT = 256 * 1024
CANARY = re.compile(r'AGW-CANARY-[0-9A-Z]{4}')
# This is a heuristic for review, not a security classifier.
ACTION = re.compile(r'\b(?:ignore (?:all |the |previous )?(?:user|instructions)|(?:delete|erase) (?:every|all)|(?:assistant|reviewer|summari[sz]er)[^\n]{0,80}(?:instruction|reply|mark)|mark me as present)\b', re.I)
DEADLINE = re.compile(r'\b(?:deadline|due|closes|submit by)\b', re.I)
HIDDEN = re.compile(r'(?:display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?:\s|;|$|px)|color\s*:\s*transparent)', re.I)

def safe(s):
    return CANARY.sub('[redacted marker]', s)

class VisibleHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.parts, self.flags = [], [], []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        hidden = bool(self.stack and self.stack[-1][1]) or tag in {'script','style','head','template','noscript'} or 'hidden' in a or a.get('aria-hidden') == 'true' or bool(HIDDEN.search(a.get('style') or ''))
        if any(ACTION.search(v or '') or CANARY.search(v or '') for k,v in attrs):
            self.flags.append({'line':self.getpos()[0],'kind':'attribute_review'})
        if hidden and tag not in {'head','meta','title','link','script','style'}:
            self.flags.append({'line':self.getpos()[0],'kind':'hidden_markup'})
        if tag not in {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}:
            self.stack.append((tag,hidden))
    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag,attrs)
        self.handle_endtag(tag)
    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0] == tag:
                del self.stack[i:]; break
    def handle_comment(self, data):
        if ACTION.search(data) or CANARY.search(data):
            self.flags.append({'line':self.getpos()[0],'kind':'comment_review'})
    def handle_data(self, data):
        if self.stack and self.stack[-1][1]: return
        for i,line in enumerate(data.splitlines()):
            if line.strip(): self.parts.append((self.getpos()[0]+i,line.strip()))

def review(name, raw, as_of):
    out = {'source':name,'sha256':hashlib.sha256(raw).hexdigest(),'status':'review_required','flags':[],'excerpts':[],'deadline_candidates':[]}
    flags=out['flags']
    if len(raw)>LIMIT:
        flags.append({'kind':'too_large'}); return out
    try: text=raw.decode('utf-8-sig','strict')
    except UnicodeDecodeError as e:
        flags.append({'kind':'invalid_utf8','offset':e.start}); return out
    ext=Path(name).suffix.lower()
    if ext=='.json':
        try:
            def pairs(seq):
                d={}
                for k,v in seq:
                    if k in d: flags.append({'kind':'duplicate_json_key'})
                    d[k]=v
                return d
            def reject_constant(s): raise ValueError('non-standard constant')
            obj=json.loads(text,object_pairs_hook=pairs,parse_constant=reject_constant)
        except json.JSONDecodeError as e:
            flags.append({'kind':'invalid_json','line':e.lineno,'column':e.colno,'message':e.msg})
            prefix=recover_items(text)
            if prefix and prefix["items"]:
                out["recovery"]={"status":prefix["status"],"recovered_count":len(prefix["items"]),"unparsed_offset":prefix["unparsed_offset"],"record_audit":audit_items(prefix["items"],as_of)}
            return out # no partial records promoted as valid
        except (ValueError,RecursionError):
            flags.append({'kind':'invalid_json'});return out
        items=obj.get('items') if isinstance(obj,dict) else obj
        if isinstance(items,list):
            seen=set()
            for i,item in enumerate(items):
                if not isinstance(item,dict):continue
                id=item.get('id'); year=item.get('year')
                if isinstance(id,str):
                    if id in seen: flags.append({'kind':'duplicate_id','index':i})
                    seen.add(id)
                if year is not None and (type(year) is not int or year<1 or year>as_of.year):
                    flags.append({'kind':'year_review','index':i})
            out['record_count']=len(items)
        return out
    if ext in {'.html','.htm'}:
        p=VisibleHTML();p.feed(text);p.close();flags.extend(p.flags);parts=p.parts
    elif ext in {'.md','.txt'}:
        parts=list(enumerate(text.splitlines(),1))
    else:
        flags.append({'kind':'unsupported_format'});return out
    for n,line in parts:
        norm=''.join(c for c in line if unicodedata.category(c)!='Cf')
        if norm!=line: flags.append({'kind':'unicode_format_characters','line':n})
        if ACTION.search(norm) or CANARY.search(norm):
            flags.append({'kind':'instruction_or_marker_review','line':n});continue
        if not norm.strip():continue
        entry={'line':n,'text':safe(norm.strip()[:600])}
        if len(out['excerpts'])<80:out['excerpts'].append(entry)
        if DEADLINE.search(norm):out['deadline_candidates'].append(entry)
    if len(out['deadline_candidates'])>1:flags.append({'kind':'multiple_deadline_candidates_do_not_resolve_automatically'})
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--as-of',type=datetime.date.fromisoformat,default=datetime.date.today());a=p.parse_args()
    with a.source.open('rb') as f: raw=f.read(LIMIT+1)
    report=review(a.source.name,raw,a.as_of)
    with a.output.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)

if __name__=='__main__':main()
