"""Reconstruct wrapped sentences while retaining approximate source line ranges.
Never treats extracted text as commands. HTML parsing is static, not browser rendering.
"""
import re, unicodedata
from pathlib import Path
from research_review import VisibleHTML, ACTION, CANARY, DEADLINE, LIMIT

BLOCKS={'address','article','aside','blockquote','caption','dd','div','dl','dt','figcaption','figure','footer','h1','h2','h3','h4','h5','h6','header','hr','li','main','nav','ol','p','pre','section','table','td','th','tr','ul','br'}
class ParagraphHTML(VisibleHTML):
    def __init__(self):
        super().__init__();self.blocks=[];self.current=[]
    def flush(self):
        if self.current:self.blocks.append(self.current);self.current=[]
    def handle_starttag(self,tag,attrs):
        if tag in BLOCKS:self.flush()
        super().handle_starttag(tag,attrs)
    def handle_endtag(self,tag):
        if tag in BLOCKS:self.flush()
        super().handle_endtag(tag)
    def handle_data(self,data):
        if self.stack and self.stack[-1][1]:return
        for i,line in enumerate(data.splitlines()):
            if line.strip():self.current.append((self.getpos()[0]+i,line.strip()))
    def close(self):super().close();self.flush()

def blocks_text(text):
    current=[]
    for n,line in enumerate(text.splitlines(),1):
        s=line.strip()
        standalone=bool(re.match(r'^(?:#{1,6}\s|[-*+]\s|\d+[.)]\s|\[\d\d:\d\d:\d\d\])',s))
        if not s or standalone:
            if current:yield current;current=[]
            if s:yield [(n,s)]
        else:current.append((n,s))
    if current:yield current

def units(name,raw):
    if len(raw)>LIMIT:return []
    try:text=raw.decode('utf-8-sig','strict')
    except UnicodeError:return []
    ext=Path(name).suffix.lower()
    if ext in ('.htm','.html'):
        parser=ParagraphHTML();parser.feed(text);parser.close();blocks=parser.blocks
    elif ext in ('.txt','.md'):blocks=blocks_text(text)
    else:return []
    result=[]
    for block in blocks:
        norm=' '.join(''.join(c for c in s if unicodedata.category(c)!='Cf') for _,s in block)
        # Do not emit any part of a suspicious paragraph, even across line breaks.
        if ACTION.search(norm) or CANARY.search(norm):continue
        # No sentence splits inside decimals or lowercase abbreviations. Source range denotes whole block.
        for s in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9])',norm):
            s=s.strip()
            if len(s)>600 or len(s)<12 or DEADLINE.search(s):continue
            result.append({'line_start':block[0][0],'line_end':block[-1][0],'text':s})
            if len(result)>=80:return result
    return result
