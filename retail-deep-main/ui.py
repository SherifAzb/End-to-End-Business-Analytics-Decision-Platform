"""UI layer for RetailDeep: theme tokens, CSS and small HTML builders.

Nothing here touches the model, the data or Streamlit state, so it can be
reused from app.py.
"""
import base64
import io
import json
import os
from functools import lru_cache
from html import escape

from PIL import Image

from recommend import image as catalog_image, emoji, names, info, off, catalog, HIDDEN

try:  # plotly is optional: without it the category rank falls back to HTML bars
    import plotly.graph_objects as go
except Exception:  # pragma: no cover
    go = None

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_FILE = os.path.join(HERE, 'static', 'fonts', 'Cairo.woff2')

# ---------------------------------------------------------------- tokens ----
# Colours are taken from the BFCAI template: navy + cyan on a light-blue field,
# and the dark variant from color.png.
LIGHT = {
    'page': 'linear-gradient(135deg,#f4f8ff 0%,#dce9fb 55%,#bcd5f4 100%)',
    'surface': '#ffffff', 'surface2': '#eef4fc', 'text': '#0b2547', 'muted': '#556a88',
    'line': 'rgba(10,50,110,.14)', 'accent': '#06b6d4', 'ink': '#0e7490', 'bar': '#a9bfdc',
    'ok': '#12803a', 'okbg': 'rgba(18,128,58,.12)', 'warn': '#b45309', 'warnbg': 'rgba(245,158,11,.14)',
    'err': '#b42318', 'errbg': 'rgba(220,38,38,.10)',
    'shadow': '0 1px 2px rgba(8,40,90,.06),0 10px 26px rgba(8,40,90,.08)',
    'glass': 'rgba(255,255,255,.72)', 'b1': '#22d3ee', 'b2': '#818cf8', 'b3': '#34d399',
}
DARK = {
    'page': 'linear-gradient(135deg,#00152f 0%,#002250 55%,#00386f 100%)',
    'surface': '#0b2551', 'surface2': '#12326a', 'text': '#eaf3ff', 'muted': '#9fb6d6',
    'line': 'rgba(150,200,255,.2)', 'accent': '#22d3ee', 'ink': '#67e8f9', 'bar': '#46618c',
    'ok': '#4ade80', 'okbg': 'rgba(74,222,128,.14)', 'warn': '#fbbf24', 'warnbg': 'rgba(251,191,36,.14)',
    'err': '#fca5a5', 'errbg': 'rgba(248,113,113,.14)',
    'shadow': '0 1px 2px rgba(0,0,0,.3),0 10px 26px rgba(0,0,0,.3)',
    'glass': 'rgba(11,37,81,.62)', 'b1': '#06b6d4', 'b2': '#6366f1', 'b3': '#10b981',
}


def _vars(t):
    return ''.join(f'--{k}:{v};' for k, v in t.items())


def theme_vars(theme):
    """theme = 'light' | 'dark' | None. None follows the OS setting."""
    if theme == 'dark':
        return ':root{color-scheme:dark;' + _vars(DARK) + '}'
    if theme == 'light':
        return ':root{color-scheme:light;' + _vars(LIGHT) + '}'
    return (':root{color-scheme:light;' + _vars(LIGHT) + '}@media (prefers-color-scheme: dark){:root{color-scheme:dark;' + _vars(DARK) + '}}')


def font_css():
    """Self-hosted Cairo if static/fonts/Cairo.woff2 or Cairo.ttf exists, else Google Fonts."""
    for fn, fmt in (('Cairo.woff2', 'woff2'), ('Cairo.ttf', 'truetype')):
        if os.path.exists(os.path.join(HERE, 'static', 'fonts', fn)):
            return (f"@font-face{{font-family:'Cairo';src:url('app/static/fonts/{fn}') format('{fmt}');"
                    "font-weight:200 900;font-display:swap}")
    return "@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');"


# ------------------------------------------------------------------- css ----
BASE_CSS = r"""
:root{--font:'Cairo','Noto Naskh Arabic','Segoe UI',Tahoma,Arial,sans-serif}
.stApp{background:var(--page);background-attachment:fixed;color:var(--text)}
header[data-testid="stHeader"]{background:transparent}
.stApp :is(h1,h2,h3,h4,p,li,label,button,input,textarea,summary,small,[role="option"]){font-family:var(--font)}
.stApp :is(p,label,li,h1,h2,h3,h4,summary){color:var(--text)}
.stApp bdi,.rd bdi{unicode-bidi:isolate}
html{scroll-behavior:smooth}

/* ---- RTL for the whole main area + sidebar + portals ---- */
[data-testid="stMainBlockContainer"],.block-container,[data-testid="stSidebarContent"]{direction:rtl;text-align:right}
[data-testid="stMainBlockContainer"],.block-container{max-width:940px;padding:1.2rem 1.2rem 4rem}
:is([data-testid="stSelectbox"],[data-testid="stRadio"],[data-testid="stFileUploader"],[data-testid="stCameraInput"],
    [data-testid="stExpander"],[data-testid="stAlert"],[data-testid="stCode"]){direction:rtl;text-align:right}
[data-testid="stCode"],[data-testid="stCode"] *{direction:ltr;text-align:left}
div[data-baseweb="popover"],ul[role="listbox"],[data-testid="stToast"]{direction:rtl;text-align:right}
[data-testid="stWidgetLabel"] p{width:100%;text-align:right;font-weight:700;font-size:.92rem}

/* ---- selectbox: palette colours (old baseweb DOM + new react-aria DOM) ---- */
div[data-baseweb="select"]>div,[data-testid="stSelectbox"] [role="group"]{border-radius:14px!important;background:var(--surface)!important;border:1.5px solid var(--line)!important;min-height:50px;box-shadow:none}
div[data-baseweb="select"]>div:focus-within,[data-testid="stSelectbox"] [role="group"]:focus-within{border-color:var(--accent)!important;box-shadow:0 0 0 3px color-mix(in srgb,var(--accent) 25%,transparent)!important}
div[data-baseweb="select"] *,[data-testid="stSelectbox"] :is(input,button){color:var(--text)!important;text-align:right;background-color:transparent}
[data-testid="stSelectbox"] input::placeholder{color:var(--muted)!important;opacity:1}
div[data-baseweb="select"] svg,[data-testid="stSelectbox"] svg{fill:var(--muted)!important;color:var(--muted)!important}
div[data-baseweb="popover"] :is(ul,[data-baseweb="menu"]),[data-testid="stSelectboxVirtualDropdown"],[data-testid="stSelectboxVirtualDropdown"] [role="listbox"]{background:var(--surface)!important;color:var(--text)!important;border-radius:14px}
div[data-baseweb="popover"]>div,div:has(>[data-testid="stSelectboxVirtualDropdown"]){background:var(--surface)!important;border:1px solid var(--line);border-radius:14px}
:is(div[data-baseweb="popover"] li,[data-testid="stSelectboxVirtualDropdown"] [role="option"]){color:var(--text)!important;background:transparent!important}
:is(div[data-baseweb="popover"] li,[data-testid="stSelectboxVirtualDropdown"] [role="option"]):is(:hover,[data-focused="true"],[data-focus-visible],[aria-selected="true"]){background:var(--surface2)!important}

/* ---- uploader / camera ---- */
[data-testid="stFileUploaderDropzone"]{direction:rtl;border-radius:16px;background:var(--surface);border:2px dashed var(--line)}
[data-testid="stFileUploaderDropzone"]:hover{border-color:var(--accent)}
[data-testid="stFileUploaderDropzoneInstructions"] *{font-size:0!important}
[data-testid="stFileUploaderDropzoneInstructions"]::after{content:"اسحب الصورة هنا أو اختارها من جهازك";font-size:.95rem;color:var(--muted)}
[data-testid="stFileUploaderDropzone"] button{font-size:0!important}
[data-testid="stFileUploaderDropzone"] button::after{content:"اختار صورة";font-size:.95rem}
[data-testid="stCameraInput"] img{display:none}
[data-testid="stCameraInput"] video,[data-testid="stCameraInput"]>div{border-radius:16px;overflow:hidden}
[data-testid="stCameraInput"] button{border-radius:12px}

/* ---- buttons ---- */
.stButton>button{width:100%;border-radius:12px;font-weight:700;border:1.5px solid var(--accent);background:var(--surface);color:var(--text);min-height:46px;transition:transform .15s,background .15s}
.stButton>button:hover{background:var(--surface2);border-color:var(--accent);color:var(--text);transform:translateY(-1px)}
.stButton>button:focus-visible,[data-testid="stRadio"] label:focus-within{outline:3px solid var(--accent);outline-offset:2px}

/* ---- mode switch: segmented pills, no red dot ---- */
[data-testid="stRadio"] [role="radiogroup"]{gap:.45rem;flex-wrap:wrap}
[data-testid="stRadio"] label{padding:9px 18px;border:1.5px solid var(--line);border-radius:99px;background:var(--surface);margin:0;cursor:pointer;transition:all .15s}
[data-testid="stRadio"] label:hover{border-color:var(--accent)}
[data-testid="stRadio"] label>div:first-child:not(:has([data-testid="stMarkdownContainer"])){display:none!important}
[data-testid="stRadioOption"]>div>div:first-child:not([data-testid="stMarkdownContainer"]){display:none!important}
[data-testid="stRadio"] label:has(input:checked){border-color:var(--accent);background:var(--accent)}
[data-testid="stRadio"] label:has(input:checked) *{color:#03213f!important;font-weight:800}
[data-testid="stExpander"] details{background:var(--surface);border:1px solid var(--line);border-radius:14px}

/* ---- components ---- */
.rd{direction:rtl;text-align:right;font-family:var(--font);line-height:1.7;color:var(--text)}
.rd .top{display:flex;align-items:center;gap:14px;margin:0 0 6px}
.rd .mark{display:flex;align-items:flex-end;gap:3px;height:32px}
.rd .mark i{display:block;width:7px;border-radius:2px;background:var(--accent)}
.rd .mark i:nth-child(1){height:12px}.rd .mark i:nth-child(2){height:21px}.rd .mark i:nth-child(3){height:32px}
.rd .ttl{font-size:1.65rem;font-weight:800;line-height:1.2}
.rd .sub{color:var(--muted);font-size:.85rem}
.rd .lead{color:var(--muted);font-size:.95rem;margin:2px 0 14px}
.rd .card{background:var(--glass);backdrop-filter:blur(12px);border:1px solid var(--line);border-radius:18px;box-shadow:var(--shadow);padding:16px 18px;margin-bottom:12px}

/* hero: big pictures first, details next to them */
.rd .hero{background:var(--glass);backdrop-filter:blur(12px);border-radius:20px;box-shadow:var(--shadow);padding:22px 20px 20px;margin:18px 0 14px;position:relative;overflow:hidden;
  display:grid;grid-template-columns:1fr auto;gap:22px;align-items:center;animation:rise .35s ease backwards;scroll-margin-top:70px}
.rd .hero .main{min-width:0}
.rd .hero .lb{font-size:.85rem;color:var(--muted);font-weight:600}
.rd .hero .nm{font-size:2rem;font-weight:800;line-height:1.25;margin:2px 0 10px;overflow-wrap:anywhere}
.rd .meta{display:flex;flex-wrap:wrap;gap:6px 8px}
.rd .tag{display:inline-block;padding:4px 14px;border-radius:99px;background:var(--surface2);border:1px solid var(--line);font-weight:600;font-size:.92rem}
.rd .conf{margin-top:14px}
.rd .conf .ln{display:flex;justify-content:space-between;font-size:.88rem;color:var(--muted);margin-bottom:4px}
.rd .conf .ln b{color:var(--text)}
.rd .pics{display:flex;gap:14px;align-items:flex-start}
.rd figure{margin:0;text-align:center;font-size:.82rem;color:var(--muted);font-weight:600}
.rd figcaption{margin-top:6px}
.rd figure .pic{width:230px;height:230px;border-radius:18px;background:#fff;border:1px solid var(--line);display:flex;align-items:center;justify-content:center;overflow:hidden;font-size:5.5rem}
.rd figure.shot .pic{width:auto;max-width:100%;height:230px;background:var(--surface2)}
.rd figure.shot img{width:auto;height:100%;max-width:100%;object-fit:contain}
.rd figure:not(.shot) img{width:100%;height:100%;object-fit:contain}
.rd .tile .pic{width:120px;height:120px;border-radius:14px;background:#fff;border:1px solid var(--line);display:flex;align-items:center;justify-content:center;overflow:hidden;font-size:3.2rem}
.rd .tile .pic img{width:100%;height:100%;object-fit:contain}

/* camera / upload: the photo gets the full width, details underneath */
.rd .hero.wide{grid-template-columns:1fr}
.rd .hero.wide .pics{order:-1;justify-content:center;flex-wrap:wrap}
.rd .hero.wide figure .pic{width:300px;height:300px}
.rd .hero.wide figure.shot .pic{width:auto;height:300px}

/* KPI strip */
.rd .kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:0 0 6px}
.rd .kpi{background:var(--glass);backdrop-filter:blur(12px);border:1px solid var(--line);border-radius:16px;padding:12px 14px;box-shadow:var(--shadow);animation:rise .4s ease backwards;animation-delay:calc(var(--i,0)*70ms)}
.rd .kpi .k{font-size:.8rem;color:var(--muted);font-weight:600}
.rd .kpi .v{font-size:1.55rem;font-weight:800;line-height:1.25;margin-top:2px}
.rd .kpi .s{font-size:.78rem;color:var(--muted)}
.rd .kpi.go .v{color:var(--ok)}

/* section headers */
.rd .sechead{display:flex;align-items:center;gap:12px;margin:34px 0 12px;padding-top:22px;border-top:1px solid var(--line)}
.rd .sechead .n{flex:0 0 40px;height:40px;border-radius:12px;background:var(--accent);color:#03213f;display:flex;align-items:center;justify-content:center;font-size:1.3rem}
.rd .sechead .t{font-size:1.25rem;font-weight:800;line-height:1.3}
.rd .sechead .d{font-size:.88rem;color:var(--muted)}

.rd .bar{flex:1;height:10px;border-radius:99px;background:var(--surface2);overflow:hidden;border:1px solid var(--line)}
.rd .bar i{display:block;height:100%;background:var(--bar);border-radius:99px;transform-origin:right center;animation:grow .7s cubic-bezier(.2,.7,.2,1) both;animation-delay:calc(var(--i,0)*70ms)}
.rd .top1 .bar i,.rd .you .bar i,.rd .bar.hi i{background:var(--accent)}
.rd .row{display:flex;align-items:center;gap:12px;padding:10px 14px;background:var(--glass);backdrop-filter:blur(12px);border:1px solid var(--line);border-radius:14px;margin-bottom:8px}
.rd .row .nm{flex:0 0 34%;font-weight:600;overflow-wrap:anywhere;display:flex;align-items:center;gap:10px}
.rd .row .pct{flex:0 0 54px;text-align:left;font-weight:700}
.rd .row .badge{flex:0 0 auto;font-size:.72rem;font-weight:700;padding:1px 8px;border-radius:99px;background:var(--accent);color:#03213f}
.rd .mini{flex:0 0 38px;width:38px;height:38px;border-radius:10px;background:#fff;border:1px solid var(--line);display:flex;align-items:center;justify-content:center;overflow:hidden;font-size:1.3rem}
.rd .mini img{width:100%;height:100%;object-fit:contain}
.rd .note{color:var(--muted);font-size:.86rem;margin-top:6px}
.rd .chips{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center}
.rd .chip{padding:4px 12px;border-radius:99px;background:var(--surface2);border:1px solid var(--line);font-weight:600;font-size:.9rem}
.rd .plus{color:var(--muted);font-weight:700}

/* bundles */
.rd .bcard{background:var(--glass);backdrop-filter:blur(12px);border:1px solid var(--line);border-radius:18px;box-shadow:var(--shadow);padding:16px 18px;margin-bottom:12px;animation:rise .35s ease backwards;animation-delay:calc(var(--i,0)*70ms)}
.rd .bhead{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}
.rd .disc{flex:0 0 auto;background:var(--accent);color:#03213f;font-weight:800;border-radius:10px;padding:2px 12px;font-size:1.05rem}
.rd .price{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px;margin-top:12px}
.rd .new{font-size:2.2rem;font-weight:800;line-height:1.1}
.rd .old{font-size:1rem;color:var(--muted);text-decoration:line-through}
.rd .save{display:inline-block;background:var(--okbg);color:var(--ok);font-weight:800;padding:3px 12px;border-radius:99px;font-size:1rem;margin-top:8px}
.rd .pair{display:flex;align-items:center;justify-content:center;gap:16px;flex-wrap:wrap;margin-bottom:4px}
.rd .tile{display:flex;flex-direction:column;align-items:center;gap:8px;min-width:120px}
.rd .hook{background:var(--glass);backdrop-filter:blur(12px);border:1px solid var(--line);border-top:4px solid #f0a500;border-radius:18px;padding:14px 18px;margin:0 0 12px;box-shadow:var(--shadow)}
.rd .hook .you{display:inline-block;background:#f0a500;color:#1a1200;padding:1px 12px;border-radius:99px;font-weight:700;font-size:.82rem;margin-bottom:6px}
.rd .hook .hd{font-size:1.1rem;font-weight:700}
.rd .hook .sb{color:var(--muted);margin-top:2px;font-size:.9rem}

/* category */
.rd .rank{display:flex;align-items:center;gap:14px}
.rd .rank b{font-size:2.6rem;font-weight:800;line-height:1;color:var(--ink)}
.rd .rank .tx{font-weight:600}
.rd .rank .tx small{display:block;color:var(--muted);font-weight:400;font-size:.85rem}
.js-plotly-plot .modebar-container{display:none}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}

/* empty / error states */
.rd .empty{display:flex;gap:14px;align-items:flex-start;padding:16px 18px;border-radius:16px;margin:12px 0;background:var(--glass);backdrop-filter:blur(12px);border:1px solid var(--line)}
.rd .empty .ico{flex:0 0 38px;height:38px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:1.2rem;background:var(--surface2)}
.rd .empty .t{font-weight:700;font-size:1.05rem}
.rd .empty .b{color:var(--muted);font-size:.92rem;margin-top:2px}
.rd .empty.warn{background:var(--warnbg);border-color:var(--warn)}.rd .empty.warn .ico{background:var(--warn);color:#fff}
.rd .empty.err{background:var(--errbg);border-color:var(--err)}.rd .empty.err .ico{background:var(--err);color:#fff}

/* landing */
.rd .steps{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:10px}
.rd .steps div{background:var(--glass);backdrop-filter:blur(12px);border:1px solid var(--line);border-radius:14px;padding:12px 14px;font-size:.9rem}
.rd .steps b{display:block;font-size:1rem}

/* sidebar: always navy */
section[data-testid="stSidebar"]{background:linear-gradient(165deg,#021633 0%,#04224d 55%,#06366e 100%)}
section[data-testid="stSidebar"] :is(p,li,h1,h2,h3,span,label,summary){color:#eaf3ff}
section[data-testid="stSidebar"] button{color:#eaf3ff}
.rd.side{color:#eaf3ff}
.rd.side .brand{display:flex;align-items:center;gap:12px;padding-bottom:14px;border-bottom:1px solid rgba(255,255,255,.25);margin-bottom:14px}
.rd.side .brand b{display:block;font-size:1.05rem;letter-spacing:.02em}
.rd.side .brand small{color:#22d3ee}
.rd.side h4{font-size:1rem;margin:16px 0 6px;color:#22d3ee}
.rd.side p,.rd.side li{font-size:.9rem;color:#eaf3ff}
.rd.side ul{padding-inline-start:18px;margin:0}

/* ===== living background ===== */
.stApp::before{content:"";position:fixed;inset:-25%;z-index:0;pointer-events:none;
  background:radial-gradient(36% 36% at 18% 22%,color-mix(in srgb,var(--b1) 55%,transparent),transparent 70%),
             radial-gradient(32% 32% at 82% 28%,color-mix(in srgb,var(--b2) 50%,transparent),transparent 70%),
             radial-gradient(40% 40% at 55% 88%,color-mix(in srgb,var(--b3) 40%,transparent),transparent 70%);
  filter:blur(36px);animation:aurora 22s ease-in-out infinite alternate}
.stApp::after{content:"";position:fixed;inset:0;z-index:0;pointer-events:none;
  background:radial-gradient(420px circle at var(--mx,70%) var(--my,25%),color-mix(in srgb,var(--accent) 20%,transparent),transparent 65%)}
[data-testid="stAppViewContainer"],[data-testid="stMain"]{position:relative;z-index:1}
.rd-bg{position:fixed;inset:0;z-index:-1;pointer-events:none;overflow:hidden}
.rd-bg span{position:absolute;bottom:-70px;font-size:2.1rem;opacity:.16;animation:floatup linear infinite}
#rd-prog{position:fixed;top:0;left:0;height:3px;width:0;z-index:999999;background:linear-gradient(90deg,var(--accent),#818cf8,var(--ok));box-shadow:0 0 10px var(--accent);transition:width .1s}

/* animated brand */
.rd .ttl{background:linear-gradient(90deg,var(--text),var(--ink),#818cf8,var(--text));background-size:250% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;animation:shine 7s linear infinite}
.rd .mark i{transform-origin:bottom;animation:eq 1.1s ease-in-out infinite alternate}
.rd .mark i:nth-child(2){animation-delay:.25s}.rd .mark i:nth-child(3){animation-delay:.5s}
.rd .hero::before{content:"";position:absolute;inset:0 0 auto 0;height:5px;background:linear-gradient(90deg,var(--accent),#818cf8,var(--ok),var(--accent));background-size:300% 100%;animation:slide 4s linear infinite}
.rd .hero figure:not(.shot) .pic{animation:bob 5s ease-in-out infinite}
.rd .disc,.rd .save{animation:pulse 2.4s ease-in-out infinite}
.rd :is(.kpi,.bcard,.hero,.row,.next){transition:transform .18s ease-out,box-shadow .25s}
.rd :is(.kpi,.bcard,.row):hover{box-shadow:0 14px 34px rgba(8,40,90,.18)}

/* stepper */
.rd .stepper{display:flex;gap:8px;margin:8px 0 6px}
.rd .stp{flex:1;display:flex;align-items:center;gap:8px;padding:8px 12px;border-radius:14px;border:1px solid var(--line);background:var(--glass);backdrop-filter:blur(12px);font-size:.85rem;font-weight:700;color:var(--muted);transition:all .3s}
.rd .stp b{flex:0 0 26px;height:26px;border-radius:50%;background:var(--surface2);display:flex;align-items:center;justify-content:center;font-size:.8rem}
.rd .stp.done b{background:var(--ok);color:#fff}
.rd .stp.on{border-color:var(--accent);color:var(--text);box-shadow:0 0 0 3px color-mix(in srgb,var(--accent) 22%,transparent)}
.rd .stp.on b{background:var(--accent);color:#03213f;animation:pulse 1.6s ease-in-out infinite}

/* guide / coach */
.rd .coach{display:flex;gap:14px;align-items:flex-start;background:var(--glass);backdrop-filter:blur(12px);border:1px solid var(--line);border-radius:20px;padding:14px 16px;margin:14px 0;box-shadow:var(--shadow);animation:rise .5s ease backwards}
.rd .coach .av{flex:0 0 48px;height:48px;border-radius:50%;background:linear-gradient(135deg,var(--accent),#818cf8);display:flex;align-items:center;justify-content:center;font-size:1.5rem;position:relative;animation:wave 2.6s ease-in-out infinite}
.rd .coach .av::after{content:"";position:absolute;inset:0;border-radius:50%;border:2px solid var(--accent);animation:ring 2s ease-out infinite}
.rd .coach .t{font-weight:800;font-size:1.08rem;line-height:1.4}
.rd .coach .b{color:var(--muted);font-size:.94rem;margin-top:2px}
.rd .coach .go{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.rd a.jump{display:inline-flex;align-items:center;gap:6px;padding:6px 14px;border-radius:99px;background:var(--accent);color:#03213f!important;font-weight:800;font-size:.88rem;text-decoration:none!important;transition:transform .15s,filter .15s}
.rd a.jump:hover{filter:brightness(1.1);transform:translateY(-2px)}
.rd a.next{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:20px 0 0;padding:14px 18px;border-radius:16px;border:1.5px dashed var(--accent);background:color-mix(in srgb,var(--accent) 10%,transparent);text-decoration:none!important;color:var(--text)!important}
.rd a.next:hover{background:color-mix(in srgb,var(--accent) 20%,transparent)}
.rd a.next .tt{font-weight:800}.rd a.next .ss{font-size:.85rem;color:var(--muted)}
.rd a.next .arr{font-size:1.7rem;animation:bounce 1.3s ease-in-out infinite}
.rd .sechead{scroll-margin-top:60px}

@supports (animation-timeline:view()){
  .rd :is(.bcard,.row,.card,.sechead,.kpi,a.next){animation:reveal linear backwards;animation-timeline:view();animation-range:entry 0% entry 55%}
}
@keyframes reveal{from{opacity:0;transform:translateY(26px) scale(.97)}to{opacity:1;transform:none}}
@keyframes aurora{0%{transform:translate3d(-3%,-2%,0) rotate(0) scale(1)}100%{transform:translate3d(4%,3%,0) rotate(10deg) scale(1.18)}}
@keyframes floatup{0%{transform:translateY(0) rotate(0)}100%{transform:translateY(-115vh) rotate(40deg)}}
@keyframes shine{to{background-position:250% 0}}
@keyframes slide{to{background-position:300% 0}}
@keyframes eq{from{transform:scaleY(.45)}to{transform:scaleY(1)}}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}
@keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.07)}}
@keyframes wave{0%,100%{transform:rotate(0)}25%{transform:rotate(-8deg)}75%{transform:rotate(8deg)}}
@keyframes ring{0%{transform:scale(1);opacity:.8}100%{transform:scale(1.7);opacity:0}}
@keyframes bounce{0%,100%{transform:translateY(0)}50%{transform:translateY(7px)}}
@media (prefers-reduced-motion:reduce){.stApp::before,.rd-bg,#rd-prog{display:none}}
@media (max-width:700px){.rd .stp span{display:none}.rd .stp.on span{display:inline}.rd .coach{padding:12px}}

@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@media (prefers-reduced-motion:reduce){.rd *{animation:none!important}html{scroll-behavior:auto}}
/* =====================  MOBILE  ===================== */
html,body{-webkit-text-size-adjust:100%}
.stApp{overflow-x:clip}
[data-testid="stMain"]{overflow-x:hidden}
.stApp :is(button,a,summary,label,[role="option"]){-webkit-tap-highlight-color:transparent;touch-action:manipulation}
.rd :is(.kpi .v,.row .nm,.chip,.tag,.hero .nm){overflow-wrap:anywhere}
.rd .bhead{flex-wrap:wrap}

/* hover effects only where there is a real hover (not stuck after a tap) */
@media (hover:none){
  .stButton>button:hover{transform:none}
  .rd a.jump:hover{transform:none}
}

/* touch devices: drop the heavy decorative layers */
@media (pointer:coarse),(max-width:700px){
  .stApp{background-attachment:scroll}
  .stApp::before{inset:0;filter:none;animation:none;opacity:.55}
  .stApp::after,.rd-bg{display:none}
  .rd :is(.card,.hero,.kpi,.row,.bcard,.hook,.coach,.empty,.stp,.steps div){backdrop-filter:none;-webkit-backdrop-filter:none;background:var(--surface)}
  .rd .ttl{animation:none;background:none;color:var(--text);-webkit-text-fill-color:currentColor}
  .rd .hero::before{animation:none}
  .rd .hero figure:not(.shot) .pic,.rd .disc,.rd .save,.rd .coach .av,.rd .coach .av::after,.rd a.next .arr{animation:none}
  /* no scroll-driven reveal on touch: cards are simply there while you scroll */
  .rd :is(.bcard,.row,.card,.sechead,.kpi,a.next){animation:none;opacity:1;transform:none}
}

@media (max-width:700px){
  /* the Streamlit header (menu button) floats over the page: leave room for it + the notch */
  [data-testid="stMainBlockContainer"],.block-container{padding:calc(3.1rem + env(safe-area-inset-top,0px)) .75rem calc(4rem + env(safe-area-inset-bottom,0px))}
  header[data-testid="stHeader"]{height:2.9rem}
  .rd .top{gap:10px}
  .rd .ttl{font-size:1.3rem}
  .rd .lead{font-size:.88rem;margin-bottom:10px}

  /* mode switch: 2x2 grid of big tap targets instead of wrapped pills */
  [data-testid="stRadio"] [role="radiogroup"]{display:grid;grid-template-columns:1fr;gap:.5rem;width:100%}
  .st-key-mode [role="radiogroup"]{grid-template-columns:1fr 1fr!important}
  [data-testid="stRadio"] label{justify-content:center;text-align:center;padding:10px 8px;min-height:48px;width:100%;box-sizing:border-box;border-radius:14px;font-size:.92rem}
  [data-testid="stRadio"] label p{font-size:.92rem;white-space:normal;text-align:center}
  /* the special-offer picker (long labels) stays one item per row */

  /* >=16px in inputs stops iOS Safari zooming the page when a field is focused */
  .stApp :is(input,textarea,select),div[data-baseweb="select"] *,[data-testid="stChatInput"] textarea{font-size:16px!important}
  div[data-baseweb="select"]>div,[data-testid="stSelectbox"] [role="group"]{min-height:52px}
  .stButton>button,[data-testid="stBaseButton-secondary"],[data-testid="stBaseButton-primary"]{min-height:50px;font-size:.98rem;padding:.5rem .8rem;white-space:normal;line-height:1.35}
  [data-testid="stFileUploaderDropzone"]{padding:1rem .75rem;flex-direction:column;gap:.6rem;text-align:center}
  [data-testid="stFileUploaderDropzone"] button{width:100%;min-height:48px}
  [data-testid="stCameraInput"] video{max-height:60vh;object-fit:cover}
  [data-testid="stCameraInput"] button{min-height:46px}
  [data-testid="stExpander"] summary{min-height:48px}

  /* Streamlit columns that hold small buttons: two per row instead of one long stack */
  [data-testid="stHorizontalBlock"]:has([class*="st-key-quick_"]){flex-wrap:wrap!important;gap:.5rem!important}
  [data-testid="stHorizontalBlock"]:has([class*="st-key-quick_"])>[data-testid="stColumn"]{flex:1 1 calc(50% - .5rem)!important;min-width:calc(50% - .5rem)!important;width:auto!important}

  /* stepper: numbers only, the active step shows its label */
  .rd .stepper{gap:6px}
  .rd .stp{padding:7px 9px;gap:6px;justify-content:center}
  .rd .stp.on{flex:2}
  .rd .coach{padding:12px;gap:10px;border-radius:16px}
  .rd .coach .av{flex:0 0 40px;height:40px;font-size:1.25rem}
  .rd .coach .t{font-size:1rem}
  .rd .coach .b{font-size:.9rem}
  .rd .coach .go{gap:6px}
  .rd a.jump{padding:9px 14px;min-height:40px;font-size:.88rem}

  /* hero */
  .rd .hero,.rd .hero.wide{grid-template-columns:1fr;padding:16px 14px;gap:14px;margin:12px 0}
  .rd .hero .nm{font-size:1.5rem}
  .rd .tag{font-size:.86rem;padding:3px 11px}
  .rd .pics{flex-direction:row;align-items:flex-start;gap:10px}
  .rd .pics figure{flex:1 1 0;min-width:0}
  .rd .hero figure .pic,.rd .hero.wide figure .pic{width:100%;height:auto;aspect-ratio:1/1;max-height:min(300px,45vh)}
  .rd .hero figure.shot .pic,.rd .hero.wide figure.shot .pic{width:100%;height:auto;aspect-ratio:1/1;max-height:min(300px,45vh)}
  .rd figure.shot img{width:100%;height:100%;object-fit:cover}
  .rd .hero:not(.wide) .pics{justify-content:center}
  .rd .hero:not(.wide) .pics figure{max-width:240px}

  /* KPIs: two across, the third full width */
  .rd .kpis{grid-template-columns:1fr 1fr;gap:8px}
  .rd .kpi{padding:10px 12px}
  .rd .kpi:last-child{grid-column:1/-1}
  .rd .kpi .v{font-size:1.3rem}

  /* sections */
  .rd .sechead{margin:26px 0 10px;padding-top:16px;gap:10px;scroll-margin-top:3.5rem}
  .rd .sechead .n{flex:0 0 36px;height:36px;font-size:1.15rem}
  .rd .sechead .t{font-size:1.1rem}
  .rd .hero{scroll-margin-top:3.5rem}

  /* rows: name on its own line, bar + number below it */
  .rd .row{flex-wrap:wrap;padding:10px 12px;gap:8px 10px}
  .rd .row .nm{flex:1 1 100%}
  .rd .row .bar{flex:1 1 0;min-width:80px}
  .rd .row .pct{flex:0 0 auto!important;min-width:44px}
  .rd .row .badge{order:3}

  /* bundles */
  .rd .bcard{padding:14px}
  .rd .new{font-size:1.8rem}
  .rd .old{font-size:.92rem}
  .rd .disc{font-size:.95rem}
  .rd .pair{gap:8px;flex-wrap:nowrap;width:100%}
  .rd .tile{min-width:0;flex:1 1 0}
  .rd .tile .pic{width:100%;max-width:120px;height:auto;aspect-ratio:1/1;font-size:2.6rem}
  .rd .tile .chip{font-size:.8rem;text-align:center}
  .rd a.next{padding:12px 14px;margin-top:14px}
  .rd .rank b{font-size:2.1rem}
  .rd .steps{grid-template-columns:1fr}
  .rd .note{font-size:.82rem}
}

@media (max-width:380px){
  .rd .hero .nm{font-size:1.3rem}
  .rd .kpis{grid-template-columns:1fr}
  .rd .new{font-size:1.6rem}
  [data-testid="stRadio"] label p{font-size:.85rem}
}
@media (max-width:700px) and (orientation:landscape){
  .rd .hero figure .pic,.rd .hero.wide figure .pic{max-height:40vh}
}
"""


def build_css(theme=None):
    return '<style>' + font_css() + theme_vars(theme) + BASE_CSS + '</style>'


# -------------------------------------------------------------- builders ----
def wrap(body, cls=''):
    return f'<div class="rd {cls}">{body}</div>'


def ltr(text):
    return f'<bdi dir="ltr">{escape(str(text))}</bdi>'


def pct(x):
    return ltr(f'{x:.0%}')


def money(x):
    return f'{ltr(f"{x:,.0f}")} ج'


@lru_cache(maxsize=512)
def _thumb_b64(path, size):
    """Resize before base64 so a 1 MB product photo never ends up inside the page."""
    im = Image.open(path)
    im.thumbnail((size, size))
    buf = io.BytesIO()
    try:
        im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB').save(buf, 'WEBP', quality=80)
        mime = 'webp'
    except Exception:
        im.convert('RGB').save(buf, 'JPEG', quality=82)
        mime = 'jpeg'
    return mime, base64.b64encode(buf.getvalue()).decode()


def pil_data_uri(img, size=900):
    """Camera / upload shot. Big enough to be shown at full size (the old 240px made it a postage stamp)."""
    im = img.copy()
    im.thumbnail((size, size))
    buf = io.BytesIO()
    im.convert('RGB').save(buf, 'JPEG', quality=85)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


def pic(pid, size=520):
    p = catalog_image(pid)
    if not p:
        return emoji(pid)
    if p.startswith('http'):
        return f'<img src="{escape(p)}" alt="{escape(names[pid])}" loading="lazy" referrerpolicy="no-referrer">'
    try:
        mime, data = _thumb_b64(p, size)
    except Exception:
        return emoji(pid)
    return f'<img src="data:image/{mime};base64,{data}" alt="{escape(names[pid])}" loading="lazy">'


_by_name = {v: k for k, v in names.items()}


def mini(name):
    """38px thumbnail (or emoji) for a product known only by its name."""
    pid = _by_name.get(name)
    return f'<span class="mini" aria-hidden="true">{pic(pid, 96) if pid else "🛒"}</span>'


def tile(pid, name):
    return f'<div class="tile"><div class="pic">{pic(pid, 280)}</div><span class="chip">{ltr(name)}</span></div>'


def top_bar():
    return bg_layer() + wrap('<div class="top" id="rd-top"><div class="mark" aria-hidden="true"><i></i><i></i><i></i></div>'
                '<div><div class="ttl">RetailDeep Assistant</div><div class="sub">BFCAI Team · DEPI</div></div></div>'
                '<div class="lead">اختار منتج أو صوّره، وكل التوصيات هتظهر تحته في صفحة واحدة، اسحب لتحت وشوفها.</div>')


def bg_layer():
    ems = ['🛒', '🥚', '🍚', '🥛', '🧴', '🍞', '🥫', '🍎', '🧃', '🍫']
    sp = ''.join(f'<span style="left:{4 + i * 9.6:.0f}%;font-size:{1.6 + (i % 3) * .6:.1f}rem;animation-duration:{22 + (i * 7) % 17}s;'
                 f'animation-delay:-{(i * 5) % 23}s">{e}</span>' for i, e in enumerate(ems))
    return f'<div class="rd-bg" aria-hidden="true">{sp}</div>'


def stepper(stage):
    """stage 0 = nothing picked yet, 1 = product picked (reading the results)."""
    labels = ['اختار منتج', 'شوف التوصيات', 'وفّر بالباقة']
    cls = ['on', '', ''] if stage == 0 else ['done', 'on', '']
    return wrap('<div class="stepper">' + ''.join(
        f'<div class="stp {c}"><b>{"✓" if c == "done" else i + 1}</b><span>{t}</span></div>' for i, (c, t) in enumerate(zip(cls, labels))) + '</div>')


def coach(icon, title, body, jumps=None):
    go = ''
    if jumps:
        go = '<div class="go">' + ''.join(f'<a class="jump" href="#{i}" data-jump>{t} ⬇</a>' for i, t in jumps) + '</div>'
    return wrap(f'<div class="coach"><div class="av" aria-hidden="true">{icon}</div><div><div class="t">{title}</div><div class="b">{body}</div>{go}</div></div>')


def next_hint(target, title, sub, arrow='⬇'):
    return wrap(f'<a class="next" href="#{target}" data-jump><div><div class="tt">{title}</div><div class="ss">{sub}</div></div><span class="arr" aria-hidden="true">{arrow}</span></a>')


FX_JS = r"""
(function(){
 const d=document, r=d.documentElement;
 const bar=d.createElement('div'); bar.id='rd-prog'; d.body.appendChild(bar);
 const sc=()=>{const m=d.querySelector('[data-testid="stMain"]'); if(!m) return; const h=m.scrollHeight-m.clientHeight; bar.style.width=(h>0?m.scrollTop/h*100:0)+'%'};
 d.addEventListener('scroll',sc,true);
 let last=null;
 d.addEventListener('pointermove',e=>{
   r.style.setProperty('--mx',e.clientX+'px'); r.style.setProperty('--my',e.clientY+'px');
   if(!matchMedia('(hover:hover)').matches) return;
   const t=e.target.closest&&e.target.closest('.rd .kpi,.rd .bcard,.rd .hero,.rd .row,.rd a.next');
   if(last&&last!==t){last.style.transform='';last=null}
   if(t){const b=t.getBoundingClientRect(),px=(e.clientX-b.left)/b.width-.5,py=(e.clientY-b.top)/b.height-.5;
     t.style.transform='perspective(900px) rotateX('+(-py*4).toFixed(2)+'deg) rotateY('+(px*4).toFixed(2)+'deg) translateY(-2px)'; last=t}
 },{passive:true});
 d.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a[data-jump]'); if(!a) return;
   e.preventDefault(); const t=d.getElementById(a.getAttribute('href').slice(1)); if(t) t.scrollIntoView({behavior:'smooth',block:'start'})});
})();
"""


def fx_html():
    code = json.dumps(FX_JS).replace('</', '<\\/')
    return (f"<script>const p=window.parent;if(!p.__rdFx){{p.__rdFx=1;const s=p.document.createElement('script');"
            f"s.textContent={code};p.document.head.appendChild(s)}}</script>")


def conf_label(c):
    return 'عالية' if c >= 0.8 else 'متوسطة' if c >= 0.6 else 'مقبولة'


def hero(pid, conf=None, match=None, shot_uri=None):
    meta = info(pid)
    lb = 'المنتج اللي اتعرفنا عليه' if conf is not None else 'المنتج المختار'
    if match == 'similar':
        lb = 'أقرب منتج في الكتالوج'
    conf_html = ''
    if conf is not None:
        w = max(0, min(100, round(conf * 100)))
        conf_html = (f'<div class="conf"><div class="ln"><span>نسبة التأكد ({conf_label(conf)})</span><b>{pct(conf)}</b></div>'
                     f'<div class="bar hi" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{w}" '
                     f'aria-label="نسبة التأكد {w}%"><i style="width:{w}%"></i></div></div>')
    shot = ''
    if shot_uri:
        shot = (f'<figure class="shot"><div class="pic"><img src="{shot_uri}" alt="الصورة اللي صوّرتها"></div>'
                f'<figcaption>صورتك</figcaption></figure>')
    cat_cap = 'في الكتالوج' if shot_uri else ''
    cap = f'<figcaption>{cat_cap}</figcaption>' if cat_cap else ''
    body = (f'<div class="hero{" wide" if shot_uri else ""}" id="rd-result"><div class="main"><div class="lb">{lb}</div><div class="nm">{ltr(names[pid])}</div>'
            f'<div class="meta"><span class="tag">{ltr(meta["category"])}</span><span class="tag">السعر {money(meta["price"])}</span></div>'
            f'{conf_html}</div>'
            f'<div class="pics">{shot}<figure><div class="pic">{pic(pid)}</div>{cap}</figure></div></div>')
    return wrap(body)


def kpis(pid, sug, bnd, cv):
    """Three headline numbers so the page can be skimmed before scrolling."""
    price = info(pid)['price']
    cards = [('السعر', money(price), info(pid)['category'], '')]
    cards.append(('ترتيبه في فئته', ltr(cv['rank']), f'من {ltr(cv["total"])} منتج', ''))
    if bnd:
        best = max(bnd, key=lambda b: b['regular'] - b['offer'])
        cards.append(('أوفر باقة', f'وفّر {money(best["regular"] - best["offer"])}', f'خصم {pct(best["discount"])}', 'go'))
    elif sug:
        cards.append(('بيتشرى معاه', ltr(sug[0]['name']), f'في {pct(sug[0]["share"])} من فواتيره', ''))
    else:
        cards.append(('بيتشرى معاه', '—', 'مفيش ارتباط واضح', ''))
    out = ''.join(f'<div class="kpi {c}" style="--i:{i}"><div class="k">{k}</div><div class="v">{v}</div><div class="s">{s}</div></div>'
                  for i, (k, v, s, c) in enumerate(cards))
    return wrap(f'<div class="kpis">{out}</div>')


def section_head(icon, title, desc, sid=''):
    return wrap(f'<div class="sechead" id="{sid}"><div class="n" aria-hidden="true">{icon}</div>'
                f'<div><div class="t">{title}</div><div class="d">{desc}</div></div></div>')


def cobuy(pid, sug):
    rows = ''
    for i, s in enumerate(sug):
        w = round(s['share'] * 100)
        cls = 'row top1' if i == 0 else 'row'
        tag = '<span class="badge">الأعلى</span>' if i == 0 else ''
        rows += (f'<div class="{cls}" style="--i:{i}"><div class="nm">{mini(s["name"])}{ltr(s["name"])}</div>'
                 f'<div class="bar" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{w}" '
                 f'aria-label="{escape(s["name"])}: {w}% من الفواتير"><i style="width:{w}%"></i></div>{tag}'
                 f'<div class="pct">{pct(s["share"])}</div></div>')
    return wrap(rows + f'<div class="note">النسبة معناها: من الفواتير اللي فيها {ltr(names[pid])}، كام فاتورة فيها المنتج ده كمان.</div>')


def cobuy_empty(top_sellers):
    chips = '<span class="plus">·</span>'.join(f'<span class="chip">{ltr(n)}</span>' for n in top_sellers)
    return wrap('<div class="empty"><div class="ico" aria-hidden="true">؟</div><div><div class="t">مفيش منتج بيتشرى معاه بشكل واضح</div>'
                '<div class="b">دي الأكتر طلباً عندنا:</div></div></div>' f'<div class="chips">{chips}</div>')


def bundle_card(pid, b, i=0):
    chips = '<span class="plus">+</span>'.join(f'<span class="chip">{ltr(n)}</span>' for n in b['items'])
    saved = b['regular'] - b['offer']
    disc = ltr('-' + f"{b['discount']:.0%}")
    return wrap(
        f'<div class="bcard" style="--i:{i}"><div class="bhead"><div class="chips">{chips}</div>'
        f'<span class="disc" aria-label="خصم {b["discount"]:.0%}">{disc}</span></div>'
        f'<div class="price"><span class="new">{money(b["offer"])}</span><span class="old">{money(b["regular"])}</span></div>'
        f'<div class="save">وفّر {money(saved)}</div>'
        f'<div class="note">الباقة دي اتباعت مع بعض في {pct(b["share"])} من فواتير {ltr(names[pid])}</div></div>')


def bundles_note():
    return wrap('<div class="note">سعر الباقة تقدير مبني على متوسط الخصم اللي اتعمل فعلاً على المنتجات دي.</div>')


def hook_intro(pid):
    return wrap('<div class="hook"><span class="you">عرض خاص</span>'
                f'<div class="hd">خد منتج من دول مع {ltr(names[pid])} بخصم</div>'
                '<div class="sb">الخصم شغال لما المنتجين يكونوا في نفس الطلب.</div></div>')


def hook_card(pid, x):
    base = info(pid)['price']
    saved = x['price'] - x['offer']
    disc = ltr('-' + f"{x['discount']:.0%}")
    return wrap(
        f'<div class="bcard"><div class="bhead"><div class="pair">{tile(pid, names[pid])}<span class="plus">+</span>{tile(x["id"], x["name"])}</div>'
        f'<span class="disc">{disc}</span></div>'
        f'<div class="price"><span class="new">{money(base + x["offer"])}</span><span class="old">{money(base + x["price"])}</span></div>'
        f'<div class="save">وفّر {money(saved)}</div>'
        f'<div class="note">الخصم على {ltr(x["name"])} لما تاخده مع {ltr(names[pid])}.</div></div>')


def no_bundle():
    return wrap('<div class="empty"><div class="ico" aria-hidden="true">؟</div><div><div class="t">مفيش باقة واضحة للمنتج ده دلوقتي</div></div></div>')


def category_summary(cv):
    return wrap(f'<div class="card"><div class="rank"><b>{ltr(cv["rank"])}</b>'
                f'<div class="tx">ترتيبه من {ltr(cv["total"])} منتج في فئة {ltr(cv["category"])}<small>الترتيب حسب عدد مرات البيع</small></div></div></div>')


def alts_rows(alts):
    if not alts:
        return ''
    rows = ''.join(f'<div class="row"><div class="nm" style="flex:1">{mini(x["name"])}{ltr(x["name"])}</div>'
                   f'<div class="pct" style="flex:0 0 auto">{money(x["price"])}</div></div>' for x in alts)
    return wrap('<div class="note" style="margin:14px 0 8px;font-weight:700;color:var(--text)">بدائل في نفس الفئة</div>' + rows)


def rank_data(pid, top=6):
    """Read-only view of the same numbers category_view() ranks by (Lines)."""
    cat = catalog.loc[pid, 'Category']
    ids = [p for p in catalog[catalog['Category'] == cat].index if p not in HIDDEN]
    ranked = sorted(ids, key=lambda p: -float(off.loc[p, 'Lines']))
    shown = ranked[:top]
    if pid not in shown:
        shown = shown[:-1] + [pid]
    return [(catalog.loc[p, 'Product'], int(off.loc[p, 'Lines']), p == pid) for p in shown]


def rank_summary_text(pid):
    d = rank_data(pid)
    return 'ترتيب الأكتر مبيعاً في الفئة: ' + '، '.join(f'{n} {v:,}' + (' (المنتج الحالي)' if cur else '') for n, v, cur in d)


def rank_figure(pid, theme=None):
    """Horizontal Plotly bars; the selected product uses the accent colour."""
    if go is None:
        return None
    t = DARK if theme == 'dark' else LIGHT
    txt = t['text'] if theme in ('dark', 'light') else '#8aa0bd'
    d = rank_data(pid)
    fig = go.Figure(go.Bar(
        x=[v for _, v, _ in d], y=[n for n, _, _ in d], orientation='h',
        marker_color=[t['accent'] if cur else t['bar'] for _, _, cur in d],
        text=[f'{v:,}' for _, v, _ in d], textposition='outside', cliponaxis=False,
        hovertemplate='%{y}: اتباع %{x:,} مرة<extra></extra>'))
    fig.update_layout(
        height=44 * len(d) + 30, margin=dict(l=10, r=10, t=6, b=6), bargap=.35, showlegend=False,
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Cairo, 'Segoe UI', Tahoma, sans-serif", color=txt, size=13),
        xaxis=dict(visible=False, autorange='reversed'),
        yaxis=dict(autorange='reversed', side='right', showgrid=False, ticksuffix='  '))
    return fig


def rank_fallback_bars(pid):
    d = rank_data(pid)
    mx = max(v for _, v, _ in d) or 1
    rows = ''.join(
        f'<div class="row{" you" if cur else ""}" style="--i:{i}"><div class="nm">{mini(n)}{ltr(n)}</div>'
        f'<div class="bar" role="progressbar" aria-valuemin="0" aria-valuemax="{mx}" aria-valuenow="{v}" aria-label="{escape(n)}: {v:,}">'
        f'<i style="width:{v / mx * 100:.0f}%"></i></div>'
        f'{"<span class=badge>ده المنتج</span>" if cur else ""}<div class="pct" style="flex:0 0 64px">{ltr(f"{v:,}")}</div></div>'
        for i, (n, v, cur) in enumerate(d))
    return wrap(rows + '<div class="note">الرقم = عدد مرات بيع المنتج. أطول شريط = الأكتر مبيعاً في الفئة.</div>')


def empty_state(kind, title, body):
    ico = {'none': '؟', 'nomatch': '؟', 'unsure': '!', 'err': '!'}.get(kind, '!')
    cls = 'err' if kind == 'err' else 'warn'
    return wrap(f'<div class="empty {cls}" role="status"><div class="ico" aria-hidden="true">{ico}</div>'
                f'<div><div class="t">{title}</div><div class="b">{body}</div></div></div>')


def welcome():
    steps = ('<div class="steps"><div><b>اختار</b>من القايمة من غير كاميرا</div>'
             '<div><b>صوّر</b>وجّه الكاميرا على المنتج</div><div><b>ارفع</b>صورة جاهزة للمنتج</div></div>')
    return wrap('<div class="note" style="font-size:.95rem">ابدأ بمنتج، وهتلاقي تحته: بيشتروا معاه إيه، والباقات الموفّرة، ومكانه في فئته.</div>' + steps)


def sidebar_html():
    team = ['شريف أيمن السيد عزب', 'سما داود محمد المشوخي', 'علي محمد حسن محمد', 'منة مجدي حسن احمد', 'روان باسم محمد عبدالستار']
    li = ''.join(f'<li>{escape(n)}</li>' for n in team)
    return wrap(
        '<div class="brand"><div class="mark" aria-hidden="true"><i></i><i></i><i></i></div>'
        '<div><b>BFCAI TEAM</b><small>Depi final project</small></div></div>'
        '<h4>عن المشروع</h4><p>RetailDeep Assistant هو الجزء التفاعلي في مشروع التخرج Retail Intelligence &amp; Market Basket Analysis Platform. '
        'بيعرض للمستخدم المنتجات اللي بتتشرى مع بعض والباقات المقترحة، سواء اختار المنتج أو صوّره.</p>'
        f'<h4>فريق BFCAI</h4><ul>{li}</ul>', 'side')
