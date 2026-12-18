"""Cross-check the paper catalog, export citations, or pack the offline PDF library."""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
REPO = 'https://github.com/Ilikectrlmusic/math'
TAG = json.loads((ROOT / 'tools/datasets.json').read_text(encoding='utf-8'))['tag']
PAPERS = json.loads((ROOT / 'tools/papers.json').read_text(encoding='utf-8'))


def documents():
    for paper in PAPERS:
        directory = paper['directory']
        for part in (paper, *paper.get('extra', [])):
            yield directory + '/' + part['pdf'], part


def citations():
    entries = []
    for p in PAPERS:
        key = p['directory'].replace('/', '-')
        url = f"{REPO}/blob/{TAG}/{p['directory']}/{p['pdf']}"
        entries.append(f"""@misc{{math-{key}-{TAG[1:].replace('.', '')},
  title = {{{{{p['english']}}}}},
  year = {{{TAG[1:5]}}},
  howpublished = {{Research manuscript, version {TAG}}},
  note = {{AI-assisted draft. Not peer reviewed}},
  url = {{{url}}}
}}""")
    return '\n\n'.join(entries) + '\n'


def catalog():
    count = sum(1 for _ in documents())
    total = sum(part['pages'] for _, part in documents())
    lines = ['# 论文目录 · Manuscripts', '',
             f'[研究首页](README.md) · [English](README.en.md) · [BibTeX](CITATION.bib) · '
             f'[离线合集]({REPO}/releases/download/{TAG}/math-papers.zip) · [数据](DATA.md)', '',
             f'**{len(PAPERS)} 篇主稿，连同附册共 {count} 份 PDF、{total} 页。** '
             '下载合集并解压，打开 `index.html` 即可按题名离线阅读。'
             '合集还包括可离线使用的[五跳消息容量交互页](relay/budgets.html)。每项研究的假设、局限和重建方法见项目页与复现指南。', '',
             '中文主稿附英文摘要。线性序主稿为英文，两项切换系统研究同时收录英文稿与中文稿。'
             '全部材料均为 AI 辅助研究稿，未经过独立同行评审。引用时请保留版本号与永久链接。', '',
             '## 标定、离散数学与切换系统', '']
    for i, p in enumerate(PAPERS, 1):
        d = p['directory']
        if d == 'motion':
            lines.extend(['## 机械臂同步辨识系列', ''])
        lines.extend([f"### {i:02d}　[{p['title']}]({d}/{p['pdf']})", '',
                      p['english'], '',
                      f"[主稿 · {p['pages']} 页]({d}/{p['pdf']}) · [项目]({d}/) · "
                      f"[LaTeX]({d}/{p['tex']}) · [复现]({d}/REPRODUCE.md)", ''])
        if p.get('extra'):
            lines += [' · '.join(f"[{r['title']} · {r['pages']} 页]({d}/{r['pdf']})"
                                 for r in p['extra']), '']
    lines += ['## 引用与归档', '',
              f'[BibTeX 文件](CITATION.bib)为每篇主稿给出英文题名、年份、版本 `{TAG}` 和对应 PDF 的版本链接。'
              '没有可核实的个人署名、机构授权或期刊出版信息，故条目省略这些字段。'
              '如引用具体数值，请注明项目、表名与行号。', '',
              '运行 `python3 tools/publications.py check` 核对目录与引用，'
              '运行 `python3 tools/publications.py pack ../math-papers.zip` 可在本地生成独立合集。'
              '如需逐篇排版，见[重建论文](REPRODUCE.md#重建论文)。']
    return '\n'.join(lines) + '\n'


def reader():
    parts = ['''<!doctype html>
<html lang="zh-Hans"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>网络控制与离散数学 · Research manuscripts</title>
<style>
*{box-sizing:border-box}body{color:#182d40;background:#f5f7f8;font:17px/1.6 system-ui,sans-serif;
margin:0 auto;padding:4vh 5vw 6vh;max-width:1040px}a{color:#00665e;text-underline-offset:3px}
h1{font-size:clamp(24px,4vw,36px);margin:0}h2{font-size:1.1em;margin:0 0 4px}
p{margin:.2em 0 .65em}main{background:white;padding:0 5%;border-radius:12px}
article{padding:1.1em 0;border-bottom:1px solid #dae3e6}article:last-child{border:0}
nav{display:flex;flex-wrap:wrap;gap:1em}span{color:#536778;font-size:15px}
small{color:#546577;letter-spacing:.06em}a:focus-visible{outline:3px solid #de972b}
</style>
<header><h1>网络控制与离散数学</h1><p>Networked control and discrete mathematics</p>''',
             f'<p>AI 辅助研究稿，未经同行评审或硬件验证。<br><span>AI-assisted drafts. '
             f'No independent peer review or hardware validation. {TAG}</span></p>',
             f'<nav><a href="CITATION.bib">BibTeX</a><a href="SHA256SUMS">SHA-256</a>'
             f'<a href="{REPO}/tree/{TAG}">在线源码与复验 · Source and replication</a></nav></header><br><main>']
    for i, p in enumerate(PAPERS, 1):
        d = p['directory']
        parts.append(f'<article><small>{i:02d} &nbsp; {d} · {p["pages"]} pages</small>'
                     f'<h2><a href="{d}/{p["pdf"]}">{escape(p["title"])}</a></h2>'
                     f'<p lang="en">{escape(p["english"])}</p>')
        if d == 'relay':
            parts.append('<p><a href="relay/budgets.html">交互试算五跳容量 · Explore five-link budgets</a></p>')
        if p.get('extra'):
            parts.append('<nav>' + ''.join(f'<a href="{d}/{r["pdf"]}">{escape(r["title"])}</a>'
                                           for r in p['extra']) + '</nav>')
        parts.append('</article>')
    return '\n'.join(parts) + '</main></html>\n'


def check():
    seen = set()
    for p in PAPERS:
        for file in [p['tex'], 'README.md', 'REPRODUCE.md']:
            if not (ROOT / p['directory'] / file).is_file():
                raise SystemExit(f"Missing {p['directory']}/{file}")
    for name, part in documents():
        if name in seen or part['pages'] < 1:
            raise SystemExit(f'Invalid catalog entry {name}')
        seen.add(name)
        with (ROOT / name).open('rb') as f:
            if f.read(5) != b'%PDF-':
                raise SystemExit(f'Not a PDF: {name}')
    for file, data in [('PAPERS.md', catalog()), ('CITATION.bib', citations())]:
        if (ROOT / file).read_bytes() != data.encode('utf-8'):
            raise SystemExit(f'Catalog mismatch: {file}')
    print(f'{len(PAPERS)} manuscripts, {len(seen)} PDF files and citations checked.')


def pack(path):
    files = {'index.html': reader().encode('utf-8'), 'CITATION.bib': citations().encode('utf-8')}
    files['relay/budgets.html'] = (ROOT / 'relay/budgets.html').read_bytes()
    files.update({name: (ROOT / name).read_bytes() for name, _ in documents()})
    files['SHA256SUMS'] = ''.join(f'{hashlib.sha256(content).hexdigest()}  {name}\n'
                                   for name, content in sorted(files.items())).encode('utf-8')
    with ZipFile(path, 'x') as z:
        for name, content in sorted(files.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(path) as z:
        if z.testzip() is not None or any(z.read(n) != data for n, data in files.items()):
            raise SystemExit('Paper archive failed verification')
    print('Verified', path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='command', required=True)
    cmds.add_parser('check')
    cmds.add_parser('catalog')
    cmds.add_parser('citations')
    cmds.add_parser('pack').add_argument('path', type=Path)
    args = parser.parse_args()
    if args.command in ('check', 'pack'):
        check()
        if args.command == 'pack':
            pack(args.path)
    else:
        print(catalog() if args.command == 'catalog' else citations(), end='')
