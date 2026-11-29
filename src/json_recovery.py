"""Conservative prefix recovery for a truncated top-level JSON items array."""
import json, re

def recover_items(text):
    """Return only fully parsed prefix items, never repair text or guess values."""
    def pairs(seq):
        d={}
        for k,v in seq:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    def reject(s):raise ValueError('nonstandard number')
    dec=json.JSONDecoder(object_pairs_hook=pairs,parse_constant=reject)
    def ws(i):
        while i<len(text) and text[i] in ' \r\n\t':i+=1
        return i
    i=ws(0);keys=set();items=[]
    if text[i:i+1]!='{':return None
    i=ws(i+1)
    try:
        while i<len(text):
            key,end=dec.raw_decode(text,i)
            if not isinstance(key,str) or key in keys:return None
            keys.add(key);i=ws(end)
            if text[i:i+1]!=':':return None
            i=ws(i+1)
            if key=='items':break
            _,end=dec.raw_decode(text,i);i=ws(end)
            if text[i:i+1]!=',':return None
            i=ws(i+1)
        else:return None
    except (ValueError,RecursionError):return None
    if text[i:i+1]!='[':return None
    i=ws(i+1)
    # Only recover a consecutive prefix, with exact delimiters and no skipped gaps.
    while len(items)<100:
        if i>=len(text) or text[i:i+1]==']':break
        try:obj,end=dec.raw_decode(text,i)
        except (ValueError,RecursionError):break
        if not isinstance(obj,dict):break
        j=ws(end)
        if j<len(text) and text[j] not in ',]':break
        items.append(obj)
        if text[j:j+1]!=',':i=j;break
        i=ws(j+1)
    return {'items':items,'unparsed_offset':i,'status':'unverified_prefix_only'}

def audit_items(items,as_of):
    counts={}
    for item in items:
        v=item.get('id')
        if isinstance(v,str):counts[v]=counts.get(v,0)+1
    result=[]
    for index,item in enumerate(items):
        flags=[];ident=item.get('id');year=item.get('year');doi=item.get('doi');title=item.get('title');published=item.get('published')
        if not isinstance(ident,str) or not ident.strip():flags.append('invalid_id')
        elif counts[ident]>1:flags.append('duplicate_id')
        if type(year) is not int or not 1<=year<=as_of.year:flags.append('year_review')
        if not isinstance(title,str) or not title.strip():flags.append('missing_title')
        if not isinstance(doi,str) or not re.fullmatch(r'10\.\d{4,9}/\S+',doi):flags.append('doi_format_review')
        if published is not None:
            try:
                from datetime import date
                if date.fromisoformat(published)>as_of:flags.append('future_publication')
            except (ValueError,TypeError):flags.append('publication_date_review')
        result.append({'index':index,'flags':flags,'disposition':'quarantine' if flags else 'review_candidate'})
    return result
