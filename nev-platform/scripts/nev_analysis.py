# -*- coding: utf-8 -*-
import pandas as pd, glob, os, json, html

# 数据目录 / 输出目录：可用环境变量覆盖，默认按仓库内相对路径推算。
# 原始数据（658MB）不入库；请从 UN Comtrade 重新拉取后放到 NEV_DATA 指定目录。
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # nev-platform/
BASE = os.environ.get("NEV_DATA", os.path.join(ROOT, "data", "raw", "UNComtrade源", "UNComtrade"))
OUT  = os.environ.get("NEV_OUT", ROOT)
YEARS = [2019,2020,2021,2022,2023,2024,2025]
CUTOFF = 2024

summ = pd.read_csv(os.path.join(BASE, "UNComtrade_全球NEV全产业链_整合_报告国年度汇总_2019-2025.csv"), encoding="utf-8-sig")
cn = summ[summ["报告国"]=="中国"].copy()

def yi(v):  # 万美元 -> 亿美元(1位小数)
    return round(v/10000, 1)

china_exp = {y: yi(cn[f"{y}年出口额_万美元"].sum()) for y in YEARS}
china_imp = {y: yi(cn[f"{y}年进口额_万美元"].sum()) for y in YEARS}
cagr = round(((china_exp[2024]/china_exp[2019])**(1/5)-1)*100, 1)

cn["exp2024"] = cn["2024年出口额_万美元"]
top_comm = (cn.groupby("商品")["exp2024"].sum().sort_values(ascending=False)
            .head(15).apply(yi).to_dict())

summ["exp2024"] = summ["2024年出口额_万美元"]
top_reporters = (summ.groupby("报告国")["exp2024"].sum().sort_values(ascending=False)
                 .head(12).apply(yi).to_dict())

files = sorted(glob.glob(os.path.join(BASE, "UNComtrade_全球NEV全产业链_整合_分国别明细_2019-2025_*.csv")))
dest = {}
for f in files:
    df = pd.read_csv(f, encoding="utf-8-sig",
                     usecols=["报告国","年份","伙伴国","方向","贸易额_万美元"])
    sub = df[(df["报告国"]=="中国") & (df["方向"]=="出口") & (df["年份"]<=CUTOFF)]
    g = sub.groupby("伙伴国")["贸易额_万美元"].sum()
    for k,v in g.items():
        dest[k] = dest.get(k,0) + v
dest = {k: yi(v) for k,v in dest.items()}
# 复进口/转口单列
domestic = dest.pop("中国", None)
top_dest = sorted(dest.items(), key=lambda x:-x[1])[:15]

# ---------- 生成 SVG 趋势图 ----------
W,H = 640,300; pl,pr,pt,pb = 60,20,30,40
xs = list(range(len(YEARS)))
vals = [china_exp[y] for y in YEARS]
vmax = max(vals)*1.1
def sx(i): return pl + (W-pl-pr)*i/(len(xs)-1)
def sy(v): return H-pb - (H-pt-pb)*(v/vmax)
pts = [(sx(i), sy(v)) for i,v in zip(xs,vals)]
path = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x,y in pts)
grid = ""
for g in range(0,6):
    yy = pt + (H-pt-pb)*g/5
    grid += f'<line x1="{pl}" y1="{yy:.1f}" x2="{W-pr}" y2="{yy:.1f}" stroke="#eef0f6"/><text x="{pl-8}" y="{yy+4:.1f}" font-size="11" fill="#9aa3c7" text-anchor="end">{int(vmax*(1-g/5))}</text>'
xlab = "".join(f'<text x="{sx(i):.1f}" y="{H-15}" font-size="11" fill="#9aa3c7" text-anchor="middle">{YEARS[i]}</text>' for i in xs)
dots = "".join(f'<circle cx="{sx(i):.1f}" cy="{sy(vals[i]):.1f}" r="4" fill="#4f8cff"/><text x="{sx(i):.1f}" y="{sy(vals[i])-10:.1f}" font-size="11" fill="#1b2440" text-anchor="middle" font-weight="700">{vals[i]:.0f}</text>' for i in xs)
trend_svg = f'''<svg viewBox="0 0 {W} {H}" width="100%" style="max-width:640px">
<text x="{W/2:.0f}" y="18" font-size="13" fill="#1b2440" text-anchor="middle" font-weight="700">中国 NEV 全产业链出口额（亿美元）2019–2025</text>
{grid}{xlab}
<path d="{path}" fill="none" stroke="#4f8cff" stroke-width="2.5"/>
{dots}</svg>'''

def bars(items, unit="亿美元"):
    mx = max(v for _,v in items) if items else 1
    rows = ""
    for name,v in items:
        w = max(2, v/mx*100)
        rows += f'<div class="row"><span class="lbl">{html.escape(str(name))}</span><span class="track"><span class="fill" style="width:{w:.1f}%"></span></span><span class="val">{v:,.0f}{unit}</span></div>'
    return f'<div class="bars">{rows}</div>'

def table(items, unit="亿美元"):
    rows = "".join(f'<tr><td>{i+1}</td><td>{html.escape(str(k))}</td><td style="text-align:right">{v:,.1f} {unit}</td></tr>' for i,(k,v) in enumerate(items))
    return f'<table><thead><tr><th>#</th><th>商品</th><th style="text-align:right">2024 出口额</th></tr></thead><tbody>{rows}</tbody></table>'

dom_line = f'<p class="note">复进口/转口口径（伙伴国=中国）：累计 <b>{domestic:,.0f}</b> 亿美元，已单列剔除，不计入下方真实外需目的地。</p>' if domestic else ""

HTML = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>中国 NEV 全产业链贸易分析看板</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;background:#f5f6fa;color:#1b2440;padding:24px}}
.wrap{{max-width:980px;margin:0 auto}}
h1{{font-size:24px;margin-bottom:6px}}
.sub{{color:#6b7394;font-size:14px;margin-bottom:20px}}
.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:22px}}
.card{{background:#fff;border:1px solid #e6e9f2;border-radius:14px;padding:18px}}
.card .k{{font-size:13px;color:#6b7394}}
.card .v{{font-size:26px;font-weight:800;margin-top:6px;color:#1b2440}}
.card .s{{font-size:12px;color:#28a06a;margin-top:4px}}
.panel{{background:#fff;border:1px solid #e6e9f2;border-radius:14px;padding:20px;margin-bottom:18px}}
.panel h2{{font-size:16px;margin-bottom:14px}}
.bars .row{{display:flex;align-items:center;gap:10px;margin:7px 0;font-size:13px}}
.bars .lbl{{width:130px;flex:none;text-align:right;color:#3a4360}}
.bars .track{{flex:1;background:#eef0f6;border-radius:6px;height:18px;overflow:hidden}}
.bars .fill{{display:block;height:100%;background:linear-gradient(90deg,#4f8cff,#2c5fd6);border-radius:6px}}
.bars .val{{width:86px;flex:none;text-align:right;font-weight:700}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
th,td{{padding:7px 10px;border-bottom:1px solid #eef0f6;text-align:left}}
th{{color:#6b7394;font-weight:600}}
.note{{font-size:13px;color:#6b7394;margin:8px 0;line-height:1.6}}
.foot{{font-size:12px;color:#9aa3c7;margin-top:8px;line-height:1.7}}
</style></head><body><div class="wrap">
<h1>中国 NEV 全产业链贸易分析看板</h1>
<div class="sub">数据源：UN Comtrade（HS2017/H5，年度）· 叶级 6 位 HS · 出口 FOB / 进口 CIF · 2025 中国未发布（序列截至 2024）</div>

<div class="cards">
<div class="card"><div class="k">2024 出口总额</div><div class="v">{china_exp[2024]:,.0f}</div><div class="s">亿美元 · 全产业链</div></div>
<div class="card"><div class="k">2019→2024 出口 CAGR</div><div class="v">{cagr}%</div><div class="s">五年复合增速</div></div>
<div class="card"><div class="k">出口 / 进口 比 (2024)</div><div class="v">{china_exp[2024]/china_imp[2024]:.0f}×</div><div class="s">强净出口格局</div></div>
</div>

<div class="panel">{trend_svg}</div>

<div class="panel"><h2>中国 Top 出口目的地（2019–2024 累计，真实外需）</h2>
{bars(top_dest)}
{dom_line}</div>

<div class="panel"><h2>2024 中国出口 Top 商品（HS 叶级，亿美元）</h2>
{table(list(top_comm.items()))}</div>

<div class="panel"><h2>Top 出口经济体 2024（亿美元，全产业链）</h2>
{bars(list(top_reporters.items()))}
<p class="note">注：中国香港、新加坡为区域转口/集散枢纽，数值含转口成分，不等同于当地最终消费；中国约为第 2 名韩国的 <b>{china_exp[2024]/list(top_reporters.values())[1]:.1f} 倍</b>，居全球 NEV 产业链出口首位。</p></div>

<div class="foot">口径说明：金额优先于数量（各国数量申报口径不一）；已剔除 partner=0 世界合计行；不可将出口 FOB 与进口 CIF 直接相减求净值。本看板为只读分析，未改动任何源数据。</div>
</div></body></html>'''

with open(os.path.join(OUT,"nev_dashboard.html"),"w",encoding="utf-8") as f:
    f.write(HTML)
with open(os.path.join(OUT,"nev_result.json"),"w",encoding="utf-8") as f:
    json.dump({"china_exp_yi":china_exp,"china_imp_yi":china_imp,"cagr":cagr,
               "top_comm_yi":top_comm,"top_reporters_yi":top_reporters,
               "top_dest_yi":dict(top_dest),"domestic_yi":domestic}, f, ensure_ascii=False, indent=2)
print("OK: nev_dashboard.html written")
print("2024 出口(亿美元):",china_exp[2024]," CAGR:",cagr," 进口:",china_imp[2024])
print("Top 目的地:", [k for k,_ in top_dest[:5]])
