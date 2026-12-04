import hashlib
import io
import os
import traceback

import streamlit as st
from PIL import Image
from google import genai
from google.genai import types

from ai import ask_gemini, decide, ALIASES, allow
from recommend import names, suggestions, bundles, top_sellers, categories, products_in, info, hook, category_view
import ui
import chat_ui

st.set_page_config(page_title="RetailDeep", page_icon="🛒", layout="wide", initial_sidebar_state="collapsed")


def current_theme():
    """'light' / 'dark' when Streamlit can tell us, else None (CSS then follows the OS setting)."""
    try:
        t = st.context.theme.type
        return t if t in ('light', 'dark') else None
    except Exception:
        return None


THEME = current_theme()
st.markdown(ui.build_css(THEME), unsafe_allow_html=True)
st.markdown(ui.top_bar(), unsafe_allow_html=True)
SLOT = st.empty()  # stepper + guide, filled once we know what the user did
if not st.session_state.get('fx'):
    st.session_state.fx = True
    try:
        st.components.v1.html(ui.fx_html(), height=0)
    except Exception:
        pass

with st.sidebar:
    st.markdown(ui.sidebar_html(), unsafe_allow_html=True)


def html(body):
    st.markdown(body, unsafe_allow_html=True)


# ------------------------------------------------------------ API key / client
key = os.environ.get('GEMINI_API_KEY', '')
if not key:
    try:
        key = st.secrets['GEMINI_API_KEY']
    except Exception:
        key = ''
if not key and os.path.exists('gemini_key.txt'):
    key = open('gemini_key.txt', encoding='utf-8-sig').read().strip()
if not key:
    html(ui.empty_state('err', 'الخدمة مش متاحة دلوقتي', 'مفتاح الـ API مش متضبط على السيرفر.'))
    with st.expander('تفاصيل فنية'):
        st.write('حط الـ API key في Secrets أو متغير GEMINI_API_KEY أو ملف gemini_key.txt')
    st.stop()


@st.cache_resource
def get_client(k):
    return genai.Client(api_key=k, http_options=types.HttpOptions(timeout=15000))


client = get_client(key)


@st.cache_data(ttl=3600, show_spinner=False)
def identify(data):
    return ask_gemini(client, Image.open(io.BytesIO(data)).convert('RGB'))


# ------------------------------------------------------------------ results UI
def show_chart(fig):
    try:
        st.plotly_chart(fig, width='stretch', theme=None)
    except TypeError:  # older Streamlit
        st.plotly_chart(fig, use_container_width=True, theme=None)


def render_all(pid):
    """Everything on one page, top to bottom, with a guide that tells the user where to look next."""
    sug = suggestions(pid)
    bnd = bundles(pid)
    cv = category_view(pid)

    # the guide: personal facts + jump buttons
    facts = []
    if sug:
        facts.append(f"{ui.ltr(sug[0]['name'])} بيتشرى معاه في {ui.pct(sug[0]['share'])} من الفواتير")
    if bnd:
        best = max(bnd, key=lambda b: b['regular'] - b['offer'])
        facts.append(f"فيه باقة توفّرلك {ui.money(best['regular'] - best['offer'])}")
    else:
        facts.append('فيه عرض خاص تاخد بيه منتج تاني بخصم')
    facts.append(f"ومرتبته {ui.ltr(cv['rank'])} من {ui.ltr(cv['total'])} في فئته")
    html(ui.coach('🎯', f"تمام! اخترت {ui.ltr(names[pid])}", '، '.join(facts) + '. انزل تحت وكمّل:',
                  [('rd-cobuy', 'بيشتروا معاه'), ('rd-bundles', 'الباقات'), ('rd-cat', 'مكانه في فئته')]))
    html(ui.kpis(pid, sug, bnd, cv))

    html(ui.section_head('🛍️', 'غالباً بيشتروا معاه', 'المنتجات اللي بتظهر كتير في نفس الفاتورة', 'rd-cobuy'))
    html(ui.cobuy(pid, sug) if sug else ui.cobuy_empty(top_sellers))
    save_txt = f"وفّر لحد {ui.money(max(b['regular'] - b['offer'] for b in bnd))} لو اشتريتهم مع بعض" if bnd else 'خد منتج تاني بخصم مع اللي اخترته'
    html(ui.next_hint('rd-bundles', 'التالي: باقات بسعر أوفر 🎁', save_txt))

    html(ui.section_head('🎁', 'باقات بسعر أوفر', 'اشتري المنتجات مع بعض ووفّر', 'rd-bundles'))
    if bnd:
        for i, b in enumerate(bnd):
            html(ui.bundle_card(pid, b, i))
        html(ui.bundles_note())
    else:
        h = hook(pid)
        if h:
            html(ui.hook_intro(pid))
            ids = [x['id'] for x in h]
            by_id = {x['id']: x for x in h}
            pick = st.radio('اختار منتجك', ids, horizontal=True, key=f'hook_{pid}', label_visibility='collapsed',
                            format_func=lambda i: f"{by_id[i]['name']}  ·  {by_id[i]['price']:,.0f} ← {by_id[i]['offer']:,.0f} ج")
            html(ui.hook_card(pid, by_id[pick]))
        else:
            html(ui.no_bundle())
    html(ui.next_hint('rd-cat', 'التالي: مكانه في فئته 📊', 'ترتيبه وبدائله لو عايز تقارن'))

    html(ui.section_head('📊', 'مكانه في فئته', 'ترتيبه وسط المنتجات المشابهة وبدائله', 'rd-cat'))
    html(ui.category_summary(cv))
    html(ui.rank_fallback_bars(pid))
    html(ui.alts_rows(cv['alts']))
    html(ui.next_hint('rd-top', 'خلصت؟ جرّب منتج تاني', 'ارجع لفوق واختار منتج جديد', '⬆'))


def scroll_to_result(pid):
    """Once per new product: bring the result card into view (handy on a phone after taking a photo)."""
    if st.session_state.get('scrolled') == pid:
        return
    st.session_state.scrolled = pid
    js = ("<script>const d=window.parent.document;setTimeout(()=>{const e=d.getElementById('rd-result');"
          "if(e)e.scrollIntoView({behavior:'smooth',block:'start'})},350);</script>")
    try:
        st.components.v1.html(js, height=0)
    except Exception:
        pass


# --------------------------------------------------------------- recognition UI
def recognize(img_file):
    """Runs the same identify() + decide() as before, wrapped in steps, retry and friendly errors."""
    ss = st.session_state
    data = img_file.getvalue()
    sig = hashlib.md5(data).hexdigest()
    if ss.get('sig') != sig:
        ss.update(sig=sig, res=None, err=None, manual=False, toasted=False)

    if ss.get('res') is None and ss.get('err') is None:
        ok, why = allow()
        if not ok:  # not stored in session state, so the next interaction simply tries again
            html(ui.empty_state('err', 'الخدمة عليها ضغط دلوقتي', why))
            return None
        with st.status('جاري التعرف على المنتج...', expanded=True) as s:
            try:
                st.write('١) رفع الصورة وتجهيزها')
                image = Image.open(io.BytesIO(data)).convert('RGB')
                st.write('٢) تحليل الصورة')
                r = identify(data)
                st.write('٣) مطابقة المنتج مع الكتالوج')
                status, shown, pid = decide(image, r)
                hint = ALIASES.get(r.product_id, r.product_id)
                ss.res = dict(status=status, pid=pid, conf=r.confidence, hint=hint if hint in names.index else None,
                              shot=ui.pil_data_uri(shown))
                s.update(label='تم التحليل', state='complete', expanded=False)
            except Exception:
                ss.err = traceback.format_exc()
                s.update(label='التحليل ماكملش', state='error', expanded=False)

    if ss.get('err'):
        html(ui.empty_state('err', 'حصلت مشكلة في الاتصال', 'جرّب تاني بعد شوية، ولو المشكلة مستمرة اختار المنتج من القايمة.'))
        if st.button('جرّب تاني', key='retry'):
            ss.err = None
            ss.res = None
            st.rerun()
        with st.expander('تفاصيل فنية'):
            st.code(ss.err, language='text')
        return None

    res = ss.res
    if res['status'] in ('exact', 'similar'):
        if not ss.get('toasted'):
            st.toast(f"اتعرفنا على: {names[res['pid']]}", icon='✅')
            ss.toasted = True
        return dict(pid=res['pid'], conf=res['conf'], match=res['status'], shot=res['shot'])

    texts = {
        'none': ('مفيش منتج في الصورة', 'وجّه الكاميرا على علبة أو منتج واحد واضح وصوّره من قرب.'),
        'nomatch': ('المنتج ده مش موجود عندنا', 'مفيش في الكتالوج منتج من نفس النوع. تقدر تختار أقرب منتج بنفسك.'),
        'unsure': ('الصورة مش واضحة كفاية', 'جرّب تصوّر المنتج من قرب وإضاءة أحسن، أو اختاره بنفسك.'),
    }
    title, body = texts[res['status']]
    if res['status'] == 'unsure' and res.get('hint'):
        body += f" أقرب احتمال: {ui.ltr(names[res['hint']])} (نسبة التأكد {ui.pct(res['conf'])})."
    html(ui.empty_state(res['status'], title, body))
    if not ss.get('manual'):
        if st.button('اختار المنتج بنفسك من القايمة', key='manual_btn'):
            ss.manual = True
            st.rerun()
        return None
    pid = st.selectbox('اختار المنتج (تقدر تكتب للبحث)', products_in(None), index=None, key=f'manual_{sig}',
                       format_func=lambda p: names[p], placeholder='اكتب اسم المنتج أو اختاره')
    return dict(pid=pid, conf=None, match=None, shot=res['shot']) if pid else None


# ------------------------------------------------------------------------ page
MODES = ['🛒 اختار من القايمة', '📷 كاميرا', '📁 رفع صورة', '💬 المساعد']


def vision_hint(data):
    """Chat image -> (status, product_id, confidence) using the same identify() + decide() as camera/upload."""
    image = Image.open(io.BytesIO(data)).convert('RGB')
    r = identify(data)
    status, _, pid = decide(image, r)
    return status, pid, r.confidence


def go_chat(pid_):
    st.session_state.mode = MODES[3]
    st.session_state.last_pid = pid_


def quick_pick(pid_):
    st.session_state.cat_pick = 'كل الفئات'
    st.session_state.prod_pick = pid_


result = None
mode = st.radio('طريقة الاختيار', MODES, horizontal=True, label_visibility='collapsed', key='mode')
if mode == MODES[0]:
    c1, c2 = st.columns([1, 2], gap='medium')
    with c1:
        cat = st.selectbox('الفئة', ['كل الفئات'] + categories(), key='cat_pick')
    with c2:
        pids = products_in(None if cat == 'كل الفئات' else cat)
        pid = st.selectbox('اختار المنتج (تقدر تكتب للبحث)', pids, index=None, format_func=lambda p: names[p],
                           placeholder='اكتب اسم المنتج أو اختاره', key='prod_pick')
    if pid:
        result = dict(pid=pid, conf=None, match=None, shot=None)
    else:
        st.caption('مش عارف تبدأ بإيه؟ جرّب واحد من الأكتر طلباً:')
        tops = [p for p in products_in(None) if names[p] in top_sellers]
        for col, p in zip(st.columns(max(1, len(tops))), tops):
            col.button(f'⚡ {names[p]}', key=f'quick_{p}', on_click=quick_pick, args=(p,))
elif mode == MODES[1]:
    img_file = st.camera_input('صوّر المنتج')
    if img_file is not None:
        result = recognize(img_file)
elif mode == MODES[2]:
    img_file = st.file_uploader('ارفع صورة المنتج', type=['jpg', 'jpeg', 'png', 'webp'])
    if img_file is not None:
        result = recognize(img_file)

if mode == MODES[3]:
    chat_ui.render_chat(client, vision_hint, st.session_state.get('last_pid'))
elif result:
    st.session_state.last_pid = result['pid']
    SLOT.markdown(ui.stepper(1), unsafe_allow_html=True)
    html(ui.hero(result['pid'], result['conf'], result['match'], result['shot']))
    render_all(result['pid'])
    st.button('💬 اسأل المساعد عن المنتج ده', key='ask_about', on_click=go_chat, args=(result['pid'],))
    scroll_to_result(result['pid'])
else:
    hints = {
        MODES[0]: ('أهلاً بيك! 👋', 'اختار الفئة والمنتج من تحت، وأنا هوريك بيشتروا معاه إيه وإزاي توفّر في الباقات.'),
        MODES[1]: ('جاهز للتصوير 📸', 'وجّه الكاميرا على علبة واحدة واضحة، وصوّرها من قرب وإضاءة كويسة، وأنا هتعرف عليها.'),
        MODES[2]: ('ارفع صورة المنتج 📁', 'اختار صورة واضحة لمنتج واحد، وأنا هتعرف عليه وأطلعلك التوصيات.'),
    }
    SLOT.markdown(ui.stepper(0) + ui.coach('🤖', *hints[mode]), unsafe_allow_html=True)
