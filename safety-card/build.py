#!/usr/bin/env python3
"""cards.json（原稿）から、一覧ページ・カードページ・印刷用シート・QR画像を作る。
使い方: python3 build.py 出力フォルダ 教材本文.html
"""
import json, sys, os, io, shutil, html
import qrcode
import qrcode.image.svg

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]
TEXT_SRC = sys.argv[2]
data = json.load(open(os.path.join(HERE, 'cards.json'), encoding='utf-8'))
META = data['meta']
CARDS = data['cards']
BY_ID = {c['id']: c for c in CARDS}
BASE = META['base_url']
TEXT = META['text_file']
E = html.escape

KIND = {
    'E': ('設備・機器カード', '設備・機器から'),
    'W': ('作業カード', '作業から'),
    'P': ('事象カード', '困ったとき（事象から）'),
    'S': ('有機溶剤の掲示（詳細）', '物質から（有機溶剤の掲示）'),
}
QR_TYPES = ('E', 'S')  # QRを貼るのは設備・機器と物質

# 有機則第24条の掲示事項のうち、物質によらない内容（旧告示第2号・第3号の内容）
LAW_CARE = [
    '有機溶剤等を入れた容器で使用中でないものには、必ずふたをすること。',
    '当日の作業に直接必要のある量以外の有機溶剤等を作業場内へ持ち込まないこと。',
    'できるだけ風上で作業を行い、有機溶剤の蒸気の吸入をさけること。',
    'できるだけ有機溶剤等を皮膚にふれないようにすること。',
]
LAW_AID = [
    '中毒の症状がある者を直ちに通風のよい場所に移し、速やかに、衛生管理者その他の衛生管理を担当する者に連絡すること。',
    '中毒の症状がある者を横向きに寝かせ、できるだけ気道を確保した状態で身体の保温に努めること。',
    '中毒の症状がある者が意識を失っている場合は、消防機関への通報を行うこと。',
    '中毒の症状がある者の呼吸が止まった場合や正常でない場合は、速やかに仰向きにして心肺そ生を行うこと。',
]

CSS = """
:root{--ink:#1f2933;--sub:#52606d;--line:#d9dee3;--bg:#f7f8f9;--accent:#a33b20;--stop:#b42318;--mgr:#3e5c76;--memo:#fff8db;--memoline:#d4b106}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:"Hiragino Sans","Yu Gothic UI","Yu Gothic","Meiryo",sans-serif;color:var(--ink);line-height:1.75;background:#fff}
a{color:#1a5fb4}
.top{background:var(--ink);color:#fff;font-size:13px;padding:8px 14px;display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}
.top a{color:#fff;text-decoration:none}
.demo{background:#fff3cd;border-bottom:1px solid #e6cf7a;font-size:12px;padding:4px 14px;color:#6b5400}
.wrap{max-width:640px;margin:0 auto;padding:16px 16px 40px}
.wide{max-width:1080px}
.kind{margin:0;font-size:12px;color:var(--sub);letter-spacing:.05em}
h1{font-size:24px;margin:2px 0 4px;line-height:1.4}
.cid{margin:0 0 14px;font-size:12px;color:var(--sub)}
h2{font-size:16px;margin:22px 0 6px;padding-bottom:4px;border-bottom:1px solid var(--line)}
h3{font-size:15px;margin:16px 0 4px}
ul,ol{margin:4px 0;padding-left:1.3em}
li{margin:2px 0}
p{margin:6px 0}
.quick{border:2px solid var(--ink);border-radius:10px;padding:10px 14px;margin:8px 0 6px}
.quick h2{border:0;margin:0 0 4px;padding:0;font-size:14px}
.quick dl{margin:0}
.quick dt{font-size:12px;color:var(--sub);margin-top:6px}
.quick dd{margin:0;font-weight:bold}
.check li{list-style:none;margin-left:-1.3em}
.check li::before{content:"□ ";}
.mgr{border-left:4px solid var(--mgr);background:#eef3f8;padding:8px 12px;border-radius:0 8px 8px 0}
.mgr h2{border:0;margin:0 0 2px;font-size:14px;color:var(--mgr)}
.mgr .who{font-size:12px;color:var(--sub);margin:0}
.stop{border-left:4px solid var(--stop);background:#fdf0ee;padding:8px 12px;border-radius:0 8px 8px 0;margin-top:18px}
.stop h2{border:0;margin:0 0 2px;font-size:14px;color:var(--stop)}
.rule{border:1px dashed #8d99a6;padding:8px 12px;border-radius:8px;margin-top:18px}
.rule h2{border:0;margin:0 0 2px;font-size:14px}
.note{font-size:13px;color:var(--sub);background:var(--bg);padding:8px 12px;border-radius:8px;margin-top:18px}
.memo{background:var(--memo);border:1px dashed var(--memoline);padding:6px 10px;border-radius:6px;font-size:13px;margin:10px 0}
.memo::before{content:"下書きメモ：";font-weight:bold}
.prov{display:inline-block;font-size:11px;background:var(--memo);border:1px dashed var(--memoline);padding:0 6px;border-radius:4px;margin-left:6px;font-weight:normal}
.law{border:1px solid var(--line);border-radius:10px;padding:4px 14px 10px;margin-top:16px}
.law>h2{border-bottom:0}
.law .no{display:inline-block;min-width:1.6em;height:1.6em;line-height:1.6em;text-align:center;border-radius:50%;background:var(--ink);color:#fff;font-size:12px;margin-right:6px}
.badge{display:inline-block;font-size:11px;border:1px solid var(--ink);border-radius:4px;padding:0 6px;margin-left:6px;vertical-align:2px}
.cls{display:inline-block;padding:1px 10px;border-radius:4px;font-weight:bold;font-size:13px}
.cls-2{background:#f9d71c;color:#1f2933}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px}
.tag{font-size:12px;border:1px solid var(--line);border-radius:999px;padding:1px 10px;background:var(--bg)}
.rel a{display:block;padding:6px 10px;border:1px solid var(--line);border-radius:8px;margin:6px 0;text-decoration:none;color:var(--ink)}
.rel a span{font-size:12px;color:var(--sub);margin-right:6px}
.foot{margin-top:26px;border-top:1px solid var(--line);padding-top:12px;font-size:12px;color:var(--sub);display:flex;gap:12px;align-items:center}
.foot svg{width:72px;height:72px;flex:none}
dl.def dt{font-weight:bold;margin-top:6px}
dl.def dd{margin:0 0 4px}
/* 一覧 */
.lead{font-size:15px}
.ways{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:14px 0}
.ways div{border:1px solid var(--line);border-radius:10px;padding:10px 14px;background:var(--bg)}
.ways b{display:block}
.tabs{display:flex;flex-wrap:wrap;gap:6px;margin:16px 0 4px;position:sticky;top:0;background:#fff;padding:8px 0;z-index:2;border-bottom:1px solid var(--line)}
.tabs a{font-size:13px;border:1px solid var(--ink);border-radius:999px;padding:3px 12px;text-decoration:none;color:var(--ink)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px}
.item{border:1px solid var(--line);border-radius:10px;padding:10px 12px;display:flex;gap:10px;align-items:flex-start}
.item .t{flex:1}
.item .id{font-size:12px;color:var(--sub)}
.item .nm{font-weight:bold;font-size:16px;display:block;text-decoration:none;color:var(--ink)}
.item .sm{font-size:13px;color:var(--sub);margin:2px 0 0}
.item .rl{font-size:12px;margin-top:4px}
.item svg{width:64px;height:64px;flex:none}
.noqr{width:64px;flex:none;font-size:10px;color:var(--sub);text-align:center;border:1px dashed var(--line);border-radius:6px;padding:12px 2px}
table{border-collapse:collapse;width:100%;font-size:13px}
th,td{border:1px solid var(--line);padding:6px 8px;vertical-align:top;text-align:left}
th{background:var(--bg)}
td.c{text-align:center}
.tw{overflow-x:auto}
@media (max-width:640px){.ways{grid-template-columns:1fr}h1{font-size:21px}}
@media print{.top,.demo,.memo,.tabs{display:none}}
"""

def qr_svg(cid):
    url = BASE + 'c/' + cid + '.html'
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2,
                      error_correction=qrcode.constants.ERROR_CORRECT_M)
    buf = io.BytesIO(); img.save(buf)
    s = buf.getvalue().decode('utf-8')
    s = s[s.index('<svg'):]
    return s.replace('<svg ', '<svg role="img" aria-label="' + cid + 'のQRコード" ', 1)

def qr_png(cid, path):
    url = BASE + 'c/' + cid + '.html'
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=12, border=2)
    q.add_data(url); q.make(fit=True)
    q.make_image(fill_color='black', back_color='white').save(path)

def page(title, body, depth, wide=False):
    up = '../' * depth
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>{E(title)}</title>
<meta name="claude:search" content="実験室の設備・機器、作業、事象、有機溶剤の掲示を同じ骨格でまとめたカードの見本。PCでは一覧で体系的にたどり、スマホではQRコードから1枚だけを開いて読む。QRラベルと紙の掲示案の印刷用シートもある。">
<style>{CSS}</style></head>
<body>
<div class="top"><a href="{up}index.html">化学物質の安全衛生 Web版テキスト｜カード一覧</a><a href="{up}{TEXT}">教材本文</a></div>
<div class="demo">MTG用の見本（v{META['version']}）。内容は確定していない。</div>
<div class="wrap{' wide' if wide else ''}">
{body}
</div></body></html>"""

def ul(items, cls=''):
    c = f' class="{cls}"' if cls else ''
    return f'<ul{c}>' + ''.join(f'<li>{E(x)}</li>' for x in items) + '</ul>'

def sec(label, inner):
    return f'<h2>{E(label)}</h2>{inner}'

def quick(c):
    rows = ''.join(f'<dt>{E(k)}</dt><dd>{E(v)}</dd>' for k, v in c['quick'])
    return f'<section class="quick" aria-label="まず見る"><h2>まず見る</h2><dl>{rows}</dl></section>'

def related(c, up):
    out = ''
    if c.get('related'):
        out += '<h2>関連するカード</h2><div class="rel">' + ''.join(
            f'<a href="{r}.html"><span>{r}</span>{E(BY_ID[r]["name"])}</a>' for r in c['related'] if r in BY_ID) + '</div>'
    if c.get('links'):
        out += '<h2>教材で詳しく</h2>' + '<ul>' + ''.join(
            f'<li><a href="{up}{TEXT}#{a}">{E(l)}</a></li>' for l, a in c['links']) + '</ul>'
    return out

def memos(c):
    return ''.join(f'<div class="memo">{E(m)}</div>' for m in c.get('memo', []))

def foot(c):
    return (f'<div class="foot">{qr_svg(c["id"])}<div>このページのQRコード（{c["id"]}）<br>'
            f'番号 {c["id"]}・更新 {META["updated"]}<br>'
            f'<a href="../index.html#{c["type"]}">同じ種類のカードを一覧で見る</a></div></div>')

def card_body(c):
    t = c['type']
    kind = KIND[t][0]
    b = f'<p class="kind">{kind}</p><h1>{E(c["name"])}</h1><p class="cid">番号 {c["id"]}</p>'
    if t == 'S':
        return substance_body(c, kind)
    b += quick(c)
    if t == 'E':
        b += sec('主な用途', f'<p>{E(c["use"])}</p>')
        b += sec('使い方の要点', ul(c['how']))
    elif t == 'W':
        b += sec('目的', f'<p>{E(c["purpose"])}</p>')
        b += sec('使い方の要点', ul(c['how']))
    else:
        b += sec('どんな現象か（原理）', f'<p>{E(c["principle"])}</p>')
    b += sec('想定される被害' if t == 'P' else '起こりうること', ul(c['what']))
    b += sec('起こりやすい場面' if t == 'P' else 'きっかけ', ul(c['trigger']))
    b += sec('異常のサイン（前兆）', ul(c['sign']))
    if t == 'E':
        b += sec('使う前に確かめること', ul(c['check'], 'check'))
    b += sec('防ぐには（注意事項）', ul(c['prevent'] if t == 'P' else c['care']))
    if t == 'E':
        b += ('<section class="mgr" style="margin-top:18px"><h2>管理する人がやること</h2>'
              '<p class="who">点検や記録は、使う人ではなく管理する人の仕事である。</p>' + ul(c['mgr']) + '</section>')
    b += f'<section class="stop"><h2>{"起きたら" if t == "P" else "異常に気づいたら"}</h2><p>{E(c["stop"])}</p></section>'
    if t == 'E':
        b += f'<section class="rule"><h2>この施設のルール（記入例：たぬき大学）</h2><p>{E(c["rule"])}</p></section>'
    b += related(c, '../')
    if t in ('E', 'W'):
        b += '<p class="note">このカードは一般的な注意点をまとめたもので、操作手順書ではない。手順は、機種の説明書と担当者の指導に従う。</p>'
    if t == 'E':
        b += '<p class="note">「この施設のルール」は架空の大学（たぬき大学）の記入例であり、実際の大学のルールではない。</p>'
    b += memos(c) + foot(c)
    return b

def substance_body(c, kind):
    b = f'<p class="kind">{kind}</p><h1>{E(c["name"])}</h1><p class="cid">番号 {c["id"]}・CAS番号 {c["cas"]}</p>'
    b += (f'<div class="tags"><span class="cls cls-2">{E(c["organic_class"])}</span>'
          f'<span class="tag">{E(c["fire"])}</span><span class="tag">主な用途：{E(c["use"])}</span></div>')
    b += quick(c)
    prov = '<span class="prov">仮</span>' if c.get('provisional') else ''
    b += '<section class="law"><h2>有機溶剤中毒予防規則 第24条の掲示事項</h2>'
    b += (f'<h3><span class="no">1</span>生ずるおそれのある疾病の種類及びその症状{prov}</h3>'
          f'<dl class="def"><dt>疾病の種類</dt><dd>{E(c["disease_types"])}</dd>'
          f'<dt>症状</dt><dd>{E(c["symptoms"])}</dd></dl>')
    b += f'<h3><span class="no">2</span>取扱い上の注意事項</h3>' + '<ol>' + ''.join(f'<li>{E(x)}</li>' for x in LAW_CARE) + '</ol>'
    b += f'<h3><span class="no">3</span>中毒が発生したときの応急処置</h3>' + '<ol>' + ''.join(f'<li>{E(x)}</li>' for x in LAW_AID) + '</ol>'
    b += ('<p class="note" style="margin-top:8px">部屋に蒸気が充満している、倒れている人が複数いるなど、自分も危ないときは中に入らない。'
          '周りの人に知らせ、安全な場所から119番と学内の緊急連絡先へ知らせる（教材 第3章 3.4と同じ考え方）。</p>')
    b += f'<h3><span class="no">4</span>有効な呼吸用保護具を使用しなければならない場所</h3><p>{E(c["ppe_place"])}</p>'
    b += '</section>'
    b += sec('燃える性質', f'<p>{E(c["fire"])}。引火点が常温より低く、少しの火の気や静電気でも蒸気に火がつく。使わないときは容器のふたを閉め、火の気から離す。</p>')
    b += sec('実験室での扱い', ul(c['lab_care']))
    b += sec('もっと詳しく', '<p>使っている製品のラベルとSDS（安全データシート）で、危険性・有害性と保護具を確かめる。</p>')
    b += related(c, '../')
    b += f'<div class="memo">{E(c["disease_note"])}</div>'
    b += '<div class="memo">掲示事項2・3は、旧告示（昭和47年労働省告示第123号、令和5年3月31日廃止）の内容。令和5年3月29日付け基発0329第32号で、引き続きこの内容を記載する方法が示されている。</div>'
    b += '<div class="memo">QRの先のWebページだけで有機則第24条の掲示を満たせるかは、労働基準監督署などへの確認が必要。紙の掲示に何を残すかとあわせてMTGで検討。</div>'
    b += memos(c) + foot(c)
    return b

def index_body():
    b = '<h1>設備・機器／作業／事象／物質カード（見本）</h1>'
    b += ('<p class="lead">実験室の設備・機器、よく行う作業、よく起きる事象、有機溶剤の掲示を、同じ骨格のカードにまとめる見本である。'
          '同じ原稿から、2つの見え方を作る。</p>')
    b += ('<div class="ways"><div><b>PCで体系的に見る（このページ）</b>種類ごと・入口ごとに並べて、カード同士のつながりと教材本文への道をたどれる。</div>'
          '<div><b>スマホでQRから1枚だけ見る</b>設備・機器と物質には、種類ごとに1つのQRコードを貼る。読み取ると、その1枚だけが開く。</div></div>')
    b += '<nav class="tabs" aria-label="入口">' + ''.join(f'<a href="#{t}">{KIND[t][1]}</a>' for t in 'EWPS') + '<a href="#map">つながり</a><a href="#how">作り方</a><a href="print.html">印刷用シート</a></nav>'
    for t in 'EWPS':
        items = [c for c in CARDS if c['type'] == t]
        b += f'<h2 id="{t}">{KIND[t][1]}</h2><div class="grid">'
        for c in items:
            q = f'<a href="c/{c["id"]}.html" title="QRの読み取り先を開く">{qr_svg(c["id"])}</a>' if t in QR_TYPES else '<div class="noqr">QRなし<br>（リンクでたどる）</div>'
            rl = ''
            if c.get('related'):
                rl = '<div class="rl">関連：' + '、'.join(f'<a href="c/{r}.html">{r}</a>' for r in c['related']) + '</div>'
            b += (f'<div class="item"><div class="t"><span class="id">{c["id"]}・{KIND[t][0]}</span>'
                  f'<a class="nm" href="c/{c["id"]}.html">{E(c["name"])}</a><p class="sm">{E(c["summary"])}</p>{rl}</div>{q}</div>')
        b += '</div>'
    # つながり
    ids = [c['id'] for c in CARDS]
    b += '<h2 id="map">つながり（どのカードからどのカードへ行けるか）</h2><div class="tw"><table><thead><tr><th>カード</th>' + ''.join(f'<th class="c">{i}</th>' for i in ids) + '</tr></thead><tbody>'
    for c in CARDS:
        b += f'<tr><th>{c["id"]} {E(c["name"])}</th>' + ''.join(
            f'<td class="c">{"●" if i in c.get("related", []) else ""}</td>' for i in ids) + '</tr>'
    b += '</tbody></table></div>'
    # 共通の骨格
    rows = [
        ('まず見る（3行）', '●', '●', '●', '●'),
        ('主な用途／目的／原理', '主な用途', '目的', '原理', '主な用途'),
        ('使い方の要点', '●', '●', '', ''),
        ('起こりうること', '●', '●', '想定される被害', '（掲示事項1）'),
        ('きっかけ', '●', '●', '起こりやすい場面', ''),
        ('異常のサイン（前兆）', '●', '●', '●', ''),
        ('使う前に確かめること', '●', '', '', ''),
        ('防ぐには（注意事項）', '●', '●', '●', '（掲示事項2）、実験室での扱い'),
        ('管理する人がやること（点検）', '●', '', '', ''),
        ('異常に気づいたら／起きたら', '●', '●', '●', '（掲示事項3）'),
        ('この施設のルール', '●', '', '', ''),
        ('関連するカード・教材で詳しく', '●', '●', '●', '●'),
    ]
    b += '<h2 id="frame">共通の骨格</h2><p>種類が違っても、項目の名前と順番をそろえる。カード同士で言っていることが食い違わないようにするためである。物質カードは、有機則第24条の掲示事項（1〜4）を軸にする。</p>'
    b += '<div class="tw"><table><thead><tr><th>項目</th><th>設備・機器</th><th>作業</th><th>事象</th><th>物質</th></tr></thead><tbody>'
    for r in rows:
        b += '<tr><th>' + E(r[0]) + '</th>' + ''.join(f'<td class="c">{E(x)}</td>' for x in r[1:]) + '</tr>'
    b += '</tbody></table></div>'
    # 作り方
    b += ('<h2 id="how">作り方とQRの決めごと</h2><ul>'
          '<li><strong>原稿は1つ。</strong>カードの中身は1つの原稿（一覧表）で管理し、そこからこの一覧と各カードのページ、QRコードを自動で作る。同じことを2か所に手で書かない。</li>'
          '<li><strong>1つの種類に、1つのQR。</strong>QRを読むと、その種類のカード1枚だけが開く（例：c/E-04.html）。台ごとのQRは、PIが負荷なく作れる仕組みができてから段階的に検討する。</li>'
          '<li><strong>番号は一度決めたら変えず、使い回さない。</strong>中身を直してもURLは変わらないので、貼ったシールを貼り替えずに済む。</li>'
          '<li><strong>QRを貼るのは設備・機器と物質。</strong>作業と事象のカードは、設備・機器のカードからリンクでたどる。</li>'
          '<li><strong>QRコードの宛先はまだ仮。</strong>見本のQRは、見本の置き場所（GitHub Pages）を指している。大学のページに移すときは、住所を1行書き換えて作り直す。見本のQRは、実際の設備には貼らない。</li>'
          '</ul>')
    b += '<div class="memo">大学のサイトの改修でパスが変わらないかを、先に情報系の部署に確認する。</div>'
    return b

def print_body():
    b = '<h1>印刷用シート（見本）</h1><p>テプラなどのラベル印刷や、A4での印刷を想定した見本である。QRコードは見本の置き場所を指しているため、実際の設備には貼らない。</p>'
    b += '<h2>設備・機器に貼るQRラベル</h2><div class="labels">'
    for c in [c for c in CARDS if c['type'] == 'E']:
        b += (f'<div class="label">{qr_svg(c["id"])}<div><span class="lt">使う前にスキャン</span>'
              f'<span class="ln">{E(c["name"])}</span><span class="li">{c["id"]}</span></div></div>')
    b += '</div>'
    b += ('<h2>有機溶剤の掲示（紙）の案</h2><p>紙には要点を残し、詳しい内容はQRコードの先に置く案である。'
          '紙に何を残せば有機則第24条の掲示を満たせるかは、確認してから決める。</p><div class="posters">')
    for c in [c for c in CARDS if c['type'] == 'S']:
        rows = ''.join(f'<dt>{E(k)}</dt><dd>{E(v)}</dd>' for k, v in c['quick'])
        b += (f'<div class="poster"><div class="pband">{E(c["organic_class"])}</div>'
              f'<p class="pt">有機溶剤（{E(c["name"])}）の注意事項</p>'
              f'<p class="pf">{E(c["fire"])}・火気厳禁</p><dl>{rows}</dl>'
              f'<div class="pq">{qr_svg(c["id"])}<p>掲示事項の全文（疾病の種類と症状、取扱い上の注意、応急処置、保護具）はこちら<br><span class="li">{c["id"]}</span></p></div></div>')
    b += '</div>'
    b += '<div class="memo">紙の掲示のレイアウト・色・絵表示（GHS）の扱いは仮。第2種有機溶剤の区分の色（黄）は、有機則第25条の表示との関係で要確認。</div>'
    return b

PRINT_CSS = """
.labels{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:10px}
.label{border:1px solid #1f2933;border-radius:6px;padding:8px;display:flex;gap:10px;align-items:center;break-inside:avoid}
.label svg{width:90px;height:90px;flex:none}
.label span{display:block}
.lt{font-size:12px;font-weight:bold;border-bottom:1px solid #1f2933;margin-bottom:2px}
.ln{font-size:15px;font-weight:bold}
.li{font-size:11px;color:#52606d}
.posters{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
.poster{border:2px solid #1f2933;border-radius:6px;overflow:hidden;break-inside:avoid}
.pband{background:#f9d71c;font-weight:bold;padding:6px 12px;font-size:18px}
.poster .pt{font-weight:bold;font-size:16px;padding:0 12px;margin:8px 0 0}
.poster .pf{padding:0 12px;font-size:13px;color:#b42318;font-weight:bold}
.poster dl{padding:0 12px;margin:4px 0}
.poster dt{font-size:12px;color:#52606d;margin-top:4px}
.poster dd{margin:0;font-weight:bold;font-size:14px}
.pq{display:flex;gap:10px;align-items:center;border-top:1px solid #d9dee3;padding:8px 12px;margin-top:8px;font-size:12px}
.pq svg{width:96px;height:96px;flex:none}
"""

def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, 'c')); os.makedirs(os.path.join(OUT, 'qr'))
    if not TEXT.startswith('..'):
        shutil.copy(TEXT_SRC, os.path.join(OUT, TEXT))
    for c in CARDS:
        open(os.path.join(OUT, 'c', c['id'] + '.html'), 'w', encoding='utf-8').write(
            page(f'{c["name"]}（{c["id"]}）', card_body(c), 1))
        if c['type'] in QR_TYPES:
            qr_png(c['id'], os.path.join(OUT, 'qr', c['id'] + '.png'))
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(
        page('カード一覧（見本）', index_body(), 0, wide=True))
    pb = page('印刷用シート（見本）', print_body(), 0, wide=True).replace('</style>', PRINT_CSS + '</style>', 1)
    open(os.path.join(OUT, 'print.html'), 'w', encoding='utf-8').write(pb)
    print('built', len(CARDS), 'cards')

main()
