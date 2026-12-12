#!/usr/bin/env python3
"""Build the portable interactive design document (requires Python-Markdown)."""

from __future__ import annotations

import argparse
import base64
import html
import json
import mimetypes
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

import markdown


def esc(value: str) -> str:
    return html.escape(value, quote=True)


class SafeHTML(HTMLParser):
    """Keep Markdown formatting while discarding active HTML and unsafe URLs."""

    tags = {"a", "p", "br", "hr", "h1", "h2", "h3", "h4", "h5", "h6", "strong", "em", "del", "code", "pre", "blockquote", "ul", "ol", "li", "table", "thead", "tbody", "tr", "th", "td", "img", "div", "span", "sup", "sub"}
    attributes = {"href", "src", "id", "class", "title", "alt", "colspan", "rowspan", "start"}

    def __init__(self, base: Path):
        super().__init__(convert_charrefs=False)
        self.base = base
        self.output: list[str] = []

    def handle_starttag(self, tag: str, attrs: list):
        if tag not in self.tags:
            return
        safe = []
        for name, value in attrs:
            if name not in self.attributes or value is None:
                continue
            if name in {"src", "href"}:
                normalized = re.sub(r"[\x00-\x20]", "", html.unescape(value))
                if urlsplit(normalized).scheme.lower() not in {"", "http", "https", "mailto"}:
                    continue
                if tag == "img" and name == "src" and not urlsplit(value).scheme and not value.startswith("//"):
                    image = (self.base / unquote(urlsplit(value).path)).resolve()
                    mime = mimetypes.guess_type(image.name)[0]
                    if image.is_file() and mime in {"image/png", "image/jpeg", "image/gif", "image/webp"}:
                        value = f"data:{mime};base64," + base64.b64encode(image.read_bytes()).decode("ascii")
            safe.append(f' {name}="{esc(value)}"')
        self.output.append(f'<{tag}{"".join(safe)}>')

    def handle_endtag(self, tag: str):
        if tag in self.tags:
            self.output.append(f"</{tag}>")

    def handle_data(self, data: str):
        self.output.append(esc(data))

    def handle_entityref(self, name: str):
        self.output.append(f"&{name};")

    def handle_charref(self, name: str):
        self.output.append(f"&#{name};")


STYLE = r"""
:root{--bg:#f3f5f3;--paper:#fff;--ink:#172c30;--muted:#53686c;--line:#dce5e1;--accent:#006b58;--soft:#e8f4ee;--gold:#9e6c16;--nav:270px;font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:var(--ink);background:var(--bg);line-height:1.65}
*{box-sizing:border-box}body{margin:0}button,input{font:inherit}button,a,input{touch-action:manipulation}button{cursor:pointer}a{color:var(--accent);text-underline-offset:3px}button:focus-visible,a:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid #d38d31;outline-offset:3px}[hidden]{display:none!important}
.sidebar{position:fixed;inset:0 auto 0 0;width:var(--nav);padding:28px 20px;background:#123e36;color:#fff;overflow-y:auto;z-index:3}.brand{font-weight:800;font-size:23px;letter-spacing:-1px}.brand small{display:block;color:#bed7cd;font-size:11px;letter-spacing:2px;font-weight:500;margin-top:4px}.sidebar nav{margin-top:30px}.sidebar nav a{display:block;color:#d6e9e2;text-decoration:none;padding:8px 12px;margin:3px 0;border-radius:7px;font-size:13px;border-left:3px solid transparent}.sidebar nav a.sub{font-size:12px;padding-left:24px}.sidebar nav a:hover,.sidebar nav a.active{background:#23584d;color:#fff;border-color:#efc573}.side-note{font-size:12px;color:#bed7cd;border-top:1px solid #477064;margin-top:28px;padding-top:15px}
main{margin-left:var(--nav);max-width:1500px;padding:36px 5vw 70px}.hero{padding:30px 0 24px;border-bottom:1px solid var(--line)}.eyebrow{text-transform:uppercase;letter-spacing:2px;font-size:11px;color:var(--accent);font-weight:750}.hero h1{font-size:clamp(30px,4vw,48px);line-height:1.16;letter-spacing:-1.5px;margin:12px 0}.hero p{color:var(--muted);max-width:780px}.chips{display:flex;gap:8px;flex-wrap:wrap}.chip{font-size:11px;padding:4px 10px;border:1px solid var(--line);border-radius:30px;background:var(--paper);color:var(--accent)}
.toolbar{position:sticky;top:0;z-index:2;display:flex;gap:8px;align-items:center;flex-wrap:wrap;background:rgba(243,245,243,.97);padding:14px 0;border-bottom:1px solid var(--line)}.toolbar input{flex:1;min-width:160px;max-width:440px}.toolbar button,.diagram-tools button,.copy,.top-link{background:#fff;border:1px solid var(--line);border-radius:6px;padding:7px 11px;color:var(--ink);font-size:12px;min-height:38px}.toolbar input,.table-filter{border:1px solid #b9ccc1;background:white;border-radius:6px;padding:8px 12px;font-size:13px;color:var(--ink)}#search-status{font-size:12px;color:var(--muted);min-width:90px}.progress{position:fixed;top:0;left:var(--nav);height:3px;background:#d99f37;z-index:9;width:0}
.document{padding-top:22px}.document>h1{font-size:30px}.section{margin:18px 0;background:var(--paper);border:1px solid var(--line);border-radius:10px;scroll-margin-top:100px}.section>summary{font-size:21px;font-weight:750;padding:21px 24px;cursor:pointer;background:#fbfcfa;border-radius:10px;color:#194338}.section>summary::marker{color:var(--accent)}.section-body{padding:4px 26px 28px;min-width:0}h2,h3,h4,h5{line-height:1.35;scroll-margin-top:110px}h3{font-size:20px;margin-top:32px;border-bottom:1px solid var(--line);padding-bottom:9px}h4{font-size:16px;margin-top:27px}p,li{font-size:14px}li{margin:4px 0}strong{color:#163e34}blockquote{border-left:4px solid #b9d8c9;background:#f0f7f3;padding:8px 16px;margin:18px 0;color:var(--muted)}code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:.88em;background:#eef3ef;padding:2px 4px;border-radius:3px;overflow-wrap:anywhere}pre{position:relative;background:#122c2b;color:#e4f0e9;border-radius:8px;padding:20px;overflow:auto;font-size:12px;line-height:1.6}pre code{background:none;color:inherit;padding:0;overflow-wrap:normal}.copy{float:right;margin:4px}img{max-width:100%;height:auto}.table-wrap{overflow:auto;margin:14px 0 26px;border:1px solid var(--line);border-radius:7px}table{border-collapse:collapse;width:100%;font-size:12px;background:white}th{text-align:left;background:#eaf1eb;color:#214a3d;font-weight:750;white-space:nowrap}td,th{padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top}td{min-width:90px;max-width:550px;overflow-wrap:anywhere}tr:last-child td{border-bottom:0}tbody tr:nth-child(even){background:#fafcf9}.table-filter{display:block;width:min(100%,420px);margin:12px 0 0}.table-count{font-size:11px;color:var(--muted);margin-left:8px}
.diagram{border:1px solid var(--line);border-radius:9px;background:#fff;margin:22px 0;overflow:hidden}.diagram-head{padding:12px 16px;border-bottom:1px solid var(--line);font-size:13px;color:var(--ink)}.diagram-head strong{color:var(--accent);margin-right:6px}.diagram-tools{display:flex;flex-wrap:wrap;align-items:center;gap:7px;padding:10px 14px;border-bottom:1px solid var(--line);background:#fbfcfa}.diagram-tools span{font-size:11px;color:var(--muted)}.diagram-tools a{font-size:12px}.diagram-canvas{overflow:auto;max-height:80vh;background:#F6F7F8}.diagram-canvas svg{display:block;width:100%;height:auto;margin:0 auto}.dd-node{cursor:pointer;transition:opacity .15s}.dd-node:focus{outline:none}.dd-node:focus-visible rect,.dd-node.sel rect{stroke-width:2.4px}.dd-edge,.dd-label{transition:opacity .15s}.has-focus .dd-node:not(.on),.has-focus .dd-edge:not(.on),.has-focus .dd-label:not(.on){opacity:.14}.has-focus .dd-edge.on path{stroke-width:2px}.relations{max-height:240px;overflow:auto;padding:8px 18px 13px;background:#fff;font-size:12px;border-top:1px solid var(--line)}.relations p{font-size:12px;margin:5px 0}.relations p:first-child{color:var(--muted)}.hit{background:#ffe6a1;color:inherit;padding:0 1px}.top-link{position:fixed;right:20px;bottom:20px;z-index:4;text-decoration:none;box-shadow:0 2px 12px #123e3620}.footer{font-size:12px;color:var(--muted);padding-top:24px;border-top:1px solid var(--line)}.empty-state{padding:24px;background:#fff5df;border:1px solid #e8c478;border-radius:8px}.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
@media(max-width:1000px){:root{--nav:220px}main{padding:25px 25px 60px}.sidebar{padding:22px 12px}.section-body{padding:3px 18px 22px}}@media(max-width:720px){:root{--nav:0px}.sidebar{position:static;width:auto;padding:17px 20px}.sidebar nav{display:flex;overflow:auto;gap:5px;margin-top:12px;max-height:110px;flex-wrap:wrap}.sidebar nav a{font-size:11px;padding:4px 8px}.sidebar nav a.sub,.side-note{display:none}.brand small{display:inline;margin-left:15px}.progress{left:0}main{margin:0;padding:15px 14px 65px}.hero{padding-top:10px}.section>summary{font-size:18px;padding:15px}.section-body{padding:2px 13px 20px}.toolbar button{padding:6px 8px}.toolbar input{max-width:none}}
@media print{body{background:#fff;color:#000}.sidebar,.toolbar,.progress,.top-link,.diagram-tools,.table-filter,.table-count,.copy,.relations,.footer{display:none!important}main{margin:0;padding:0;max-width:none}.hero{padding:0 0 15px}.hero h1{font-size:28px}.section{border:0;margin:0;break-before:auto}.section>summary{padding:18px 0 6px;font-size:22px;list-style:none;background:#fff}.section-body{padding:0}.table-wrap,.diagram-canvas{overflow:visible;max-height:none}table{font-size:9px}td,th{padding:5px;min-width:0;max-width:none}pre{white-space:pre-wrap;font-size:9px;background:#f4f4f4;color:#000}h3,h4{break-after:avoid}.diagram-canvas svg{min-width:0!important;width:100%!important;max-height:1000px}.diagram{break-inside:avoid}.document details:not([open])>*{display:block}.hit{background:transparent}.hero .chips{display:none}@page{margin:16mm}}
"""

SCRIPT = r"""
const $ = (s, r=document) => r.querySelector(s);
const $$ = (s, r=document) => [...r.querySelectorAll(s)];
const sections = $$('.section');
const search = $('#search');
let searchTimer;
function openSections(value){ sections.forEach(s => s.open=value); }
$('#expand').onclick=()=>openSections(true);
$('#collapse').onclick=()=>openSections(false);
$('#print').onclick=()=>{openSections(true);window.print()};
window.addEventListener('beforeprint',()=>{openSections(true);sections.forEach(s=>s.hidden=false);$$('tr[hidden]').forEach(r=>r.hidden=false)});
function clearHighlights(){ $$('.hit').forEach(n=>n.replaceWith(document.createTextNode(n.textContent))); $('.document').normalize(); }
function runSearch(){
  clearHighlights(); const q=search.value.trim(); const key=q.toLocaleLowerCase('vi');let count=0;
  sections.forEach(s=>{const match=!q||s.textContent.toLocaleLowerCase('vi').includes(key);s.hidden=!match;if(match&&q)s.open=true});
  if(q){const walker=document.createTreeWalker($('.document'),NodeFilter.SHOW_TEXT,{acceptNode(n){return n.parentElement.closest('script,style,svg,button,mark')?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT}});let node;const nodes=[];while(node=walker.nextNode())nodes.push(node);
    nodes.forEach(n=>{const text=n.textContent;const lower=text.toLocaleLowerCase('vi');let start=0,at;const frag=document.createDocumentFragment();while((at=lower.indexOf(key,start))!==-1){frag.append(document.createTextNode(text.slice(start,at)));const mark=document.createElement('mark');mark.className='hit';mark.textContent=text.slice(at,at+q.length);frag.append(mark);start=at+q.length;count++}if(start){frag.append(document.createTextNode(text.slice(start)));const detail=n.parentElement.closest('.diagram-source');if(detail)detail.open=true;n.replaceWith(frag)}});
  }
  $('#search-status').textContent=q?`${count} kết quả`:'Toàn bộ tài liệu';
  $('#no-results').hidden=!q||sections.some(s=>!s.hidden);
}
search.addEventListener('input',()=>{clearTimeout(searchTimer);searchTimer=setTimeout(runSearch,180)});
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key==='k'){e.preventDefault();search.focus()}if(e.key==='Escape'&&document.activeElement===search){search.value='';runSearch()}});
$$('.sidebar nav a').forEach(a=>a.onclick=()=>{const node=document.getElementById(decodeURIComponent(a.hash.slice(1)));if(node){const s=node.closest('.section');if(s){s.open=true;s.hidden=false}}});
$$('table').forEach(table=>{
 const wrap=document.createElement('div');wrap.className='table-wrap';table.before(wrap);wrap.append(table);
 const rows=$$('tbody tr',table);if(rows.length<5)return;
 const label=document.createElement('label');label.className='sr-only';label.textContent='Lọc các hàng trong bảng';const input=document.createElement('input');input.type='search';input.className='table-filter';input.placeholder='Lọc trong bảng này…';input.setAttribute('aria-label','Lọc các hàng trong bảng');
 const count=document.createElement('span');count.className='table-count';count.textContent=`${rows.length} hàng`;wrap.before(input,count);
 input.oninput=()=>{let shown=0;const q=input.value.trim().toLocaleLowerCase('vi');rows.forEach(r=>{r.hidden=!r.textContent.toLocaleLowerCase('vi').includes(q);if(!r.hidden)shown++});count.textContent=`${shown} / ${rows.length} hàng`};
});
$$('pre:not(.diagram pre)').forEach(pre=>{const button=document.createElement('button');button.type='button';button.className='copy';button.textContent='Sao chép';pre.before(button);button.onclick=async()=>{try{await navigator.clipboard.writeText(pre.textContent);button.textContent='Đã sao chép'}catch{button.textContent='Chọn mã để sao chép'}setTimeout(()=>button.textContent='Sao chép',1600)}});
// Inline SVG diagrams: select a block to highlight its relations; Esc or "Hiện tất cả" resets.
$$('.diagram').forEach(box=>{
 const svg=$('.diagram-canvas svg',box);if(!svg)return;
 const data=JSON.parse($('.model-data',box).textContent),rel=$('.relations',box);
 const nodes=$$('.dd-node',svg),links=$$('.dd-edge,.dd-label',svg);
 const name=id=>{const n=nodes.find(n=>n.dataset.node===id),t=n&&(n.querySelector('text[font-weight="600"]')||n.querySelector('text'));return t?t.textContent:({START:'Điểm bắt đầu',END:'Điểm kết thúc'}[id]||id)};
 const base=Number(svg.dataset.minWidth)||0;let zoom=1;
 $$('[data-zoom]',box).forEach(b=>b.onclick=()=>{zoom=Math.max(.6,Math.min(2.4,zoom+Number(b.dataset.zoom)));svg.style.width=`${zoom*100}%`;svg.style.minWidth=`${Math.round(base*zoom)}px`});
 if(!data.relations.length){rel.textContent='Quan hệ cha–con được thể hiện bằng vị trí trên cây; hình này không có danh sách quan hệ riêng.';$('[data-reset]',box).hidden=true;$('.diagram-tools span',box).hidden=true;return}
 let current=null;
 function show(id){rel.replaceChildren();const list=data.relations.filter(r=>!id||r.a===id||r.b===id);const head=document.createElement('p');
  head.textContent=id?`Quan hệ của ${name(id)} (${list.length})`:`${nodes.length} khối · ${data.relations.length} quan hệ. Chọn một khối trên hình để làm nổi bật.`;rel.append(head);
  list.forEach(r=>{const p=document.createElement('p');p.textContent=r.text;rel.append(p)})}
 function focus(id){current=id;const near=new Set([id]);
  links.forEach(l=>{const on=Boolean(id)&&(l.dataset.a===id||l.dataset.b===id);l.classList.toggle('on',on);if(on){near.add(l.dataset.a);near.add(l.dataset.b)}});
  nodes.forEach(n=>{n.classList.toggle('on',near.has(n.dataset.node));n.classList.toggle('sel',n.dataset.node===id)});
  svg.classList.toggle('has-focus',Boolean(id));show(id)}
 const toggle=id=>focus(id===current?null:id);
 nodes.forEach(n=>{n.setAttribute('tabindex','0');n.setAttribute('role','button');n.setAttribute('aria-label',`Làm nổi bật quan hệ của ${name(n.dataset.node)}`);
  n.addEventListener('click',()=>toggle(n.dataset.node));n.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();toggle(n.dataset.node)}})});
 box.addEventListener('keydown',e=>{if(e.key==='Escape')focus(null)});
 $('[data-reset]',box).onclick=()=>focus(null);
 show(null);
 $('[data-download]',box).onclick=e=>{const copy=svg.cloneNode(true);copy.removeAttribute('style');copy.removeAttribute('data-min-width');copy.classList.remove('has-focus');copy.querySelectorAll('.on,.sel').forEach(n=>n.classList.remove('on','sel'));const url=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(copy)],{type:'image/svg+xml'}));const link=document.createElement('a');link.href=url;link.download=e.currentTarget.dataset.download;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
});
const tocLinks=$$('.sidebar nav a');
const observer=new IntersectionObserver(entries=>{entries.forEach(e=>{if(e.isIntersecting){tocLinks.forEach(a=>a.classList.toggle('active',a.hash===`#${e.target.id}`))}})},{rootMargin:'-90px 0px -65% 0px'});$$('h2[id],h3[id],.section[id]').forEach(n=>observer.observe(n));
window.addEventListener('scroll',()=>{const max=document.documentElement.scrollHeight-innerHeight;$('.progress').style.width=`${max>0?Math.min(100,scrollY/max*100):0}%`},{passive:true});
if(location.hash){const target=document.getElementById(decodeURIComponent(location.hash.slice(1)));if(target){const section=target.closest('.section');if(section)section.open=true}}
"""


def build(source: str, source_name: str, base: Path | None = None) -> str:
    diagrams: list[str] = []

    root = base or Path.cwd()

    def replace_diagram(match: re.Match) -> str:
        # The Markdown carries the SVG source inline (see diagrams/src/build.py),
        # optionally followed by an italic caption line.
        svg, slug, caption = match["svg"], match["slug"], match["caption"]
        if not caption:
            title = re.search(r"<title[^>]*>(.*?)</title>", svg, re.S)
            caption = html.unescape(title[1]) if title else slug
        head, rest = svg.split(">", 1)
        head = re.sub(r'\s(?:width|style)="[^"]*"', "", head)
        view = re.search(r'viewBox="[\d.-]+ [\d.-]+ ([\d.]+)', head)
        min_width = round(float(view[1]) * 0.8) if view else 640
        svg = head.replace("<svg ", f'<svg data-min-width="{min_width}" style="min-width:{min_width}px" ', 1) + ">" + rest
        meta = root / "diagrams" / f"{slug}.json"
        model = json.loads(meta.read_text(encoding="utf-8")) if meta.is_file() else {"relations": []}
        payload = json.dumps(model, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
        count = len(diagrams) + 1
        value = f"""<figure class="diagram" id="hinh-{count}">
<figcaption class="diagram-head"><strong>Hình {count}.</strong>{esc(caption)}</figcaption>
<div class="diagram-tools"><button type="button" data-reset>Hiện tất cả</button><button type="button" data-zoom="0.2" aria-label="Phóng to sơ đồ">＋</button><button type="button" data-zoom="-0.2" aria-label="Thu nhỏ sơ đồ">−</button><button type="button" data-download="{esc(slug)}.svg">Tải SVG</button><span>Chọn một khối để làm nổi bật quan hệ · Esc để bỏ chọn</span></div>
<div class="diagram-canvas">{svg}</div>
<div class="relations" aria-live="polite"></div>
<script type="application/json" class="model-data">{payload}</script>
</figure>"""
        diagrams.append(value)
        # A placeholder block keeps the SVG out of Markdown and the HTML sanitizer.
        return f'\n\n<div id="diagram-placeholder-{count}"></div>\n\n'

    inline_svg = re.compile(
        r'^(?P<svg><svg [^\n]*data-diagram="(?P<slug>[\w-]+)"[^\n]*\n.*?^</svg>)[^\S\n]*$'
        r"(?:\n[^\S\n]*\n\*(?P<caption>[^*\n]+)\*[^\S\n]*$)?",
        re.M | re.S,
    )
    prepared = inline_svg.sub(replace_diagram, source)
    # Markdown documents are repository-owned, but disable arbitrary active HTML.
    prepared = re.sub(r"<(script|iframe|object|embed)\b[^>]*>.*?</\1\s*>", lambda m: esc(m[0]), prepared, flags=re.I | re.S)
    md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists", "toc"], extension_configs={"toc": {"permalink": False}})
    converted = md.convert(prepared)
    safe = SafeHTML(base or Path.cwd())
    safe.feed(converted)
    body = "".join(safe.output)
    for i, diagram in enumerate(diagrams, 1):
        body = body.replace(f'<div id="diagram-placeholder-{i}"></div>', diagram)
    toc: list[tuple[str, str, bool]] = []
    for entry in md.toc_tokens:
        candidates = entry["children"] if entry["level"] == 1 else [entry]
        for child in candidates:
            if child["level"] <= 2:
                toc.append((child["id"], re.sub("<[^>]+>", "", child["name"]), False))
                for sub in child.get("children", []):
                    if sub["level"] == 3:
                        toc.append((sub["id"], re.sub("<[^>]+>", "", sub["name"]), True))
    chunks = re.split(r'(<h2 id="[^"]+">.*?</h2>)', body)
    structured = chunks[0]
    for i in range(1, len(chunks), 2):
        heading = chunks[i]
        content = chunks[i + 1] if i + 1 < len(chunks) else ""
        match = re.match(r'<h2 id="([^"]+)">(.*?)</h2>', heading)
        if match:
            structured += f'<details class="section" id="{match[1]}" open><summary>{match[2]}</summary><div class="section-body">{content}</div></details>'
        else:
            structured += heading + content
    nav = "".join(f'<a href="#{esc(key)}" class="{"sub" if sub else "main-link"}">{esc(label)}</a>' for key, label, sub in toc)
    return f'''<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="description" content="Tài liệu thiết kế DevOrDead theo Template #2, kèm mô hình quan hệ và đặc tả dữ liệu tương tác."><title>DevOrDead — Tài liệu thiết kế | Template #2</title><style>{STYLE}</style></head>
<body id="top"><div class="progress" aria-hidden="true"></div>
<aside class="sidebar"><div class="brand">DevOrDead<small>DESIGN DOCUMENT / 02</small></div><nav aria-label="Mục lục tài liệu">{nav}</nav><p class="side-note">Bản thiết kế cho phiên bản nghiệm thu.<br>HTML hoạt động ngoại tuyến.<br><kbd>Ctrl</kbd> + <kbd>K</kbd> để tìm kiếm.</p></aside>
<main><header class="hero"><div class="eyebrow">Nhập môn Công nghệ phần mềm · Template #2</div><h1>Thiết kế DevOrDead</h1><p>Mô hình nghiệp vụ, kiến trúc hệ thống, dữ liệu và giao diện cho nền tảng luyện tập và mô phỏng phỏng vấn IT cá nhân hóa.</p><div class="chips"><span class="chip">Thiết kế mục tiêu</span><span class="chip">UC01–UC18</span><span class="chip">Markdown + HTML tương tác</span><span class="chip">Ngoại tuyến</span></div></header>
<div class="toolbar" role="search"><label class="sr-only" for="search">Tìm trong tài liệu</label><input id="search" type="search" placeholder="Tìm bảng, use case, thuật ngữ…" autocomplete="off"><span id="search-status" aria-live="polite">Toàn bộ tài liệu</span><button id="expand" type="button">Mở tất cả</button><button id="collapse" type="button">Thu gọn</button><button id="print" type="button">In / PDF</button></div>
<p id="no-results" class="empty-state" hidden>Không tìm thấy nội dung phù hợp. Thử từ khóa ngắn hơn hoặc xóa bộ lọc.</p>
<article class="document">{structured}</article><footer class="footer">Nguồn nội dung: {esc(source_name)}. Các sơ đồ là tệp SVG trong diagrams/, sinh lại bằng diagrams/src/build.py; danh sách quan hệ dưới mỗi hình là bản chữ của cùng nội dung.</footer></main>
<a class="top-link" href="#top" aria-label="Về đầu tài liệu">↑ Đầu trang</a><script>{SCRIPT}</script></body></html>'''


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, default=Path(__file__).with_name("Template2_Design.md"))
    parser.add_argument("output", nargs="?", type=Path, default=None)
    args = parser.parse_args()
    output = args.output or args.source.with_suffix(".html")
    source = args.source.read_text(encoding="utf-8")
    output.write_text(build(source, args.source.name, args.source.parent), encoding="utf-8")
    print(f"Created {output} ({output.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
