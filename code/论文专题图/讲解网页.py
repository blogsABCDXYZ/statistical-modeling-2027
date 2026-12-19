"""将小组讲解图文版发布为一个可离线阅读的 HTML。无须旧版 HTML 或联网。"""
import argparse
import base64
import hashlib
import html
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from markdown_it import MarkdownIt

HERE = Path(__file__).resolve().parent
PAPER = HERE.parents[1] / '论文正文' / '第一至六章'
GROUP = '小组讲解_图文版.md'
NAME = '省域碳排放效率的测度、分解与预测'
NAV = [('从广东的变化提问', '提问'), ('效率分怎样算出来', '方法'),
       ('数据来源与估算', '数据'), ('分差与排放信息', '测度'),
       ('两条预测路线', '预测'), ('结论与答疑', '结论')]
esc = html.escape


def read(file):
    return file.read_text(encoding='utf-8-sig')


def check(condition, issue):
    if not condition:
        raise ValueError(issue)


def chapter_parts(source):
    """图注、公式在 Markdown 渲染前取出，避免下划线和反斜线被转义。"""
    figures = []
    equations = []

    def save_figure(match):
        figures.append(match.groups())
        return f'FIGUREPLACEHOLDER{len(figures)}'

    def save_math(match):
        equations.append(match[1].strip())
        return f'MATHPLACEHOLDER{len(equations)}'

    text = re.sub(r'(?m)^!\[(.+)\]\(([^)\n]+)\)\n\n\*\*(图 [^\n]+)\*\*$', save_figure, source)
    text = re.sub(r'(?ms)^\$\$\n(.*?)\n\$\$$', save_math, text)
    check('![' not in text and '$$' not in text and len(figures) == 13, '请检查图注或公式格式')
    title, references, tip, body = text.split('\n\n', 3)
    check(title == '# ' + NAME and '课程精简稿图文版' in references, '请核对讲解稿版本')
    check('贵州' in tip and '广东' in tip, '请同步更新阅读入口')
    return tip, body, figures, equations


def make_figure(atlas, report, num, item):
    alt, relative, caption = item
    info = report['figures'][f'讲解{num:02d}']
    record = info['formats']['png']
    check(relative == record['path'], f'第 {num} 幅图次序不符')
    data = (atlas / relative).read_bytes()
    check(hashlib.sha256(data).hexdigest() == record['sha256'], f'{relative} 校验失败')
    width, height = info['pixels']
    key = re.match(r'图 (\d+-\d+)', caption)[1]
    uri = base64.b64encode(data).decode('ascii')
    return (f'<figure id="fig-{key}"><input type="checkbox" id="zoom{num}" '
            f'aria-label="放大或缩小图 {key}"><label for="zoom{num}" tabindex="-1">'
            f'<img loading="lazy" width="{width}" height="{height}" alt="{esc(alt)}" '
            f'src="data:image/png;base64,{uri}"></label><figcaption>{esc(caption)}</figcaption></figure>')


def render(atlas):
    source = read(atlas / GROUP)
    tip, body, figures, equations = chapter_parts(source)
    report = json.loads(read(atlas / '核对' / '图片检查.json'))
    formulae = read(HERE / '讲解公式.html.in').strip().split('\n\n')
    tex = [re.search(r'(?s)<annotation encoding="application/x-tex">(.*?)</annotation>', eq)[1]
           for eq in formulae]
    check(tex == equations, '正文公式发生变化，请先核对 MathML 和相应 TeX 原式')
    md = MarkdownIt('commonmark', {'html': False}).enable('table')
    chapters = re.split(r'(?m)^## (第[一二三四五六]章)　(.+)$', body)
    check(len(chapters) == 19, '需要六个章节')

    def heading(match):
        heading = match[1]
        if heading == '小组讨论时可以互相问的四个问题':
            return f'<h3 id="quiz">{heading}</h3>'
        label, title = heading.split('　', 1)
        key = label.split('—')[0].replace('.', '-')
        return f'<h3 id="s{key}"><small>{label}</small>{title}</h3>'

    parts = [md.render(chapters[0])]
    for idx in range(1, 7):
        chapter, title, content = chapters[idx * 3 - 2:idx * 3 + 1]
        check(chapter[1] == '一二三四五六'[idx - 1], '章节次序不符')
        parts.extend([f'<section id="c{idx}"><div class="ink">{chapter}</div><h2>{esc(title)}</h2>',
                      re.sub(r'<h3>(.*?)</h3>', heading, md.render(content)), '</section>'])
    article = '\n'.join(parts)
    article = article.replace('<table>', '<div class="overflow" tabindex="0"><table>').replace(
        '</table>', '</table></div>').replace('<th ', '<th scope="col" ')
    article = article.replace('<a href="https://', '<a target="_blank" rel="noopener noreferrer" href="https://')
    for n, equation in enumerate(formulae, 1):
        article = article.replace(f'<p>MATHPLACEHOLDER{n}</p>',
                                  f'<div class="equation" tabindex="0">{equation}</div>')
    # 章节导读和组内自测的表格提供直达相应章节的链接。
    for n, word in enumerate('一二三四五六', 1):
        article = re.sub(fr'(<td[^>]*>)(第{word}章 · [^<]+)(</td>)',
                         fr'\1<a href="#c{n}">\2</a>\3', article, count=1)
    for target in ('s4-2', 's3-3-3', 's4-4', 's5-6'):
        article = re.sub(r'(<tr>\s*<td[^>]*>为什么[^<]*</td>\s*<td[^>]*>)([^<]+)(</td>)',
                         fr'\1<a href="#{target}">\2</a>\3', article, count=1)
    nav = ''.join(f'<a href="#c{n}"><b>{n:02d}</b><span>{title}</span><em>{brief}</em></a>'
                  for n, (title, brief) in enumerate(NAV, 1))
    page = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>{NAME} · 小组讲解</title>
<style>{read(HERE / '讲解阅读.css')}</style></head>
<body><div class="page"><aside><a class="brand" href="#start">省域碳排放效率</a>
<div class="nav-label">章节导航</div><nav aria-label="章节导航">{nav}</nav>
<div class="extra"><a href="#s6-2">一分钟介绍</a><a href="#quiz">组内自测</a><a href="#start">返回开头 ↑</a></div>
<p>图号对应课程精简稿图文版<br>点图可放大或缩小<br>宽表和大图可左右滑动</p></aside>
<main><header id="start"><div class="ink">小组讲解稿 · 第一至六章 · 专题图文版</div>
<h1>{NAME.replace('的测度','的<wbr>测度')}</h1><p class="tip">{esc(tip)}</p>
<div class="jump"><a href="#s6-2">一分钟介绍</a><a href="#s4-2">广东分差</a>
<a href="#s5-2">贵州预测</a><a href="#quiz">组内自测</a></div></header>
{article}
<footer>《{NAME}》 · 小组讲解稿<a href="#start">返回开头 ↑</a></footer></main></div></body></html>
'''
    ids = re.findall(r' id="([^"]+)"', page)
    refs = re.findall(r' href="#([^"]+)"', page)
    check(len(ids) == len(set(ids)) and not set(refs) - set(ids), '页面存在重复或失效的锚点')
    check(not re.findall(r'href="(?!#|https://)', page), '单文件网页不能依赖其他本地文件')
    check(page.count('<table>') == 21 and page.count('<math ') == len(equations), '表格或公式不完整')
    check('MATHPLACEHOLDER' not in page and '**' not in page, '请检查 Markdown 转换')
    check([int(v) for v in re.findall(r'<p>FIGUREPLACEHOLDER(\d+)</p>', page)] ==
          list(range(1, len(figures) + 1)), '图序不完整')
    return re.sub(r'<p>FIGUREPLACEHOLDER(\d+)</p>',
                  lambda m: make_figure(atlas, report, int(m[1]), figures[int(m[1]) - 1]), page)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--图集', type=Path, default=PAPER / '专题图集')
    parser.add_argument('--输出', type=Path, default=PAPER / (NAME + '_小组讲解.html'))
    parser.add_argument('--核验', action='store_true', help='仅比对成品与重新生成的内容')
    args = parser.parse_args()
    data = render(args.图集).encode('utf8')
    path = args.输出
    check(path.suffix.lower() == '.html', '输出应为 HTML 文件')
    if not args.核验:
        with NamedTemporaryFile(dir=path.parent, delete=False, suffix='.tmp') as temp:
            temp.write(data)
        Path(temp.name).replace(path)
    check(path.read_bytes() == data, 'HTML 与当前图文稿不一致')
    print(f'{path.name}  6 章、13 图、21 表、3 式，SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
