"""Streamlit UI for the RetailDeep assistant (chat mode). Logic lives in ai.py / chat_tools.py."""
import hashlib
import io
import json
import os
import re
import time
from functools import lru_cache

import streamlit as st
import streamlit.components.v1 as components
from PIL import Image

import ai
import ui
from recommend import names

MAX_USER_MSGS = 40   # per browser session; ai.py adds global and per-visitor caps
MAX_CHARS = 800
IMG_TYPES = ['jpg', 'jpeg', 'png', 'webp']
_AR = re.compile(r'[\u0600-\u06FF]')
_LETTERS = re.compile(r'[A-Za-z\u0600-\u06FF]')

CSS = '''<style>
[data-testid="stChatInput"] textarea{unicode-bidi:plaintext}
[data-testid="stChatMessage"]{border-radius:14px}
.rdc img{max-height:84px;max-width:100%;object-fit:contain;border-radius:8px}
[data-testid="stChatMessage"]{overflow-wrap:anywhere}
[data-testid="stChatMessage"] img{max-width:100%;height:auto}
@media (max-width:700px){
  /* more room for the text: no avatar column, tighter padding */
  [data-testid="stChatMessage"]{padding:.6rem .7rem;gap:.5rem}
  [data-testid="stChatMessageAvatarUser"],[data-testid="stChatMessageAvatarAssistant"],[data-testid="stChatMessageAvatarCustom"]{display:none}
  [data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{font-size:1rem;line-height:1.7}
  [data-testid="stChatMessage"] table{display:block;overflow-x:auto;max-width:100%}
  /* header row (context / new chat) stays on one line */
  [data-testid="stHorizontalBlock"]:has(.st-key-new_chat){flex-wrap:nowrap!important;gap:.4rem!important;align-items:center}
  [data-testid="stHorizontalBlock"]:has(.st-key-new_chat)>[data-testid="stColumn"]{min-width:0!important;width:auto!important;flex:1 1 auto!important}
  [data-testid="stHorizontalBlock"]:has(.st-key-new_chat)>[data-testid="stColumn"]:first-child{flex:2 1 0!important}
  [data-testid="stHorizontalBlock"]:has(.st-key-new_chat) button{min-height:42px;padding:.3rem .5rem;font-size:.85rem}
  /* chat input is fixed at the bottom: keep the last message above it, respect the home bar */
  [data-testid="stBottom"]>div,[data-testid="stChatInput"]{padding-bottom:max(.4rem,env(safe-area-inset-bottom,0px))}
  .rdc{grid-template-columns:repeat(2,minmax(0,1fr))!important}
  .rdc img{max-height:72px}
  iframe[title="st.iframe"],iframe{max-width:100%}
}
</style>'''


def is_arabic(text):
    letters = _LETTERS.findall(text)
    return bool(letters) and len(_AR.findall(text)) / len(letters) > 0.3


def bidi(text):
    """Each message gets its own direction, so English replies sit left and Arabic ones right inside the RTL app."""
    d = 'rtl' if is_arabic(text) else 'ltr'
    return f'<div dir="{d}" style="text-align:start">\n\n{text.replace("<", "&lt;")}\n\n</div>'


def speak_button(text):
    """Browser text-to-speech (no API cost). Needs a click, so autoplay is never blocked."""
    plain = re.sub(r'\s+', ' ', re.sub(r'[*_`#>\[\]|]', '', text))[:900]
    lang = 'ar-EG' if is_arabic(plain) else 'en-US'
    payload = json.dumps(plain).replace('</', '<\\/')
    components.html(f'''<button id="b" style="font:600 14px system-ui,sans-serif;padding:6px 14px;border-radius:999px;cursor:pointer;
border:1px solid rgba(120,150,200,.5);background:transparent;color:inherit">🔊 اسمع الرد</button>
<script>
const t={payload},l={json.dumps(lang)},b=document.getElementById('b'),label=b.textContent;let on=false;
function load(){{return window.speechSynthesis?speechSynthesis.getVoices():[]}}
b.onclick=()=>{{const s=window.speechSynthesis;if(!s){{b.textContent='🔇 المتصفح مش بيدعم الصوت';return}}
if(on){{s.cancel();on=false;b.textContent=label;return}}
const u=new SpeechSynthesisUtterance(t);u.lang=l;const v=load().find(x=>x.lang.toLowerCase().startsWith(l.slice(0,2)));if(v)u.voice=v;
u.onend=u.onerror=()=>{{on=false;b.textContent=label}};s.speak(u);on=true;b.textContent='⏹ إيقاف'}};
</script>''', height=46)


# ------------------------------------------------------------------- cards ---
@lru_cache(maxsize=256)
def _card_img(pid):
    h = ui.pic(pid, 200)
    return h if h.startswith('<img') else f'<span style="font-size:2.4rem" aria-hidden="true">{h}</span>'


def product_cards(cards):
    """Photo cards for the products the assistant chose to show (name, price, bundle badge)."""
    out = ''
    for c in cards:
        badge = ''
        if c.get('bundle_saved', 0) > 0:
            badge = (f'<div style="margin-top:4px;font-size:.78rem;color:var(--ok);background:var(--okbg);border-radius:999px;'
                     f'padding:2px 8px;display:inline-block">🎁 باقة توفّر {ui.money(c["bundle_saved"])}</div>')
        out += ('<div style="background:var(--surface);color:var(--text);border:1px solid var(--line);border-radius:14px;'
                'padding:10px;text-align:center;box-shadow:var(--shadow)">'
                f'<div style="height:84px;display:flex;align-items:center;justify-content:center;margin-bottom:6px">{_card_img(c["id"])}</div>'
                f'<div style="font-weight:700;font-size:.9rem;line-height:1.3">{ui.ltr(c["name"])}</div>'
                f'<div style="color:var(--ink);font-weight:800;margin-top:2px">{ui.money(c["price"])}</div>{badge}</div>')
    return ('<div class="rdc" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:10px;margin-top:8px">'
            f'{out}</div>')


def basket_card(b):
    rows = ''
    for i in b['items']:
        qty = ' ×' + str(i['qty']) if i['qty'] > 1 else ''
        rows += (f'<tr><td style="padding:3px 0">{ui.ltr(i["name"])}{qty}</td>'
                 f'<td style="text-align:end;padding:3px 0">{ui.money(i["line_total"])}</td></tr>')
    gifts = ''.join(f'<div style="color:var(--ok);font-size:.88rem;margin-top:4px">🎁 {ui.ltr(x["bundle"])} — وفّرت {ui.money(x["saved"])}</div>'
                    for x in b['bundles_applied'])
    old = (f'<s style="color:var(--muted);margin-inline-end:8px">{ui.money(b["regular_total"])}</s>' if b['saved'] > 0 else '')
    left = (f'<div style="color:var(--muted);font-size:.85rem;margin-top:4px">الميزانية: {ui.money(b["budget"])} · الباقي: {ui.money(b["left"])}</div>'
            if 'budget' in b else '')
    return (f'<div style="background:var(--surface);color:var(--text);border:1px solid var(--line);border-radius:14px;'
            f'padding:12px 14px;margin-top:8px;box-shadow:var(--shadow)">'
            f'<div style="font-weight:700;margin-bottom:6px">🧺 السلة</div>'
            f'<table style="width:100%;border-collapse:collapse;font-size:.92rem">{rows}</table>{gifts}'
            f'<div style="border-top:1px solid var(--line);margin-top:8px;padding-top:8px;font-weight:800">'
            f'الإجمالي: {old}{ui.money(b["total"])}</div>{left}</div>')


# ----------------------------------------------------------------- helpers ---
def _thumb(data):
    return ai.jpeg_bytes(Image.open(io.BytesIO(data)), 240)


def _image_note(status, pid, conf):
    if status in ('exact', 'similar') and pid:
        return f'{status} match: {names[pid]} (id {pid}), confidence {conf:.0%}'
    return {'none': 'no packaged retail product detected', 'nomatch': 'product is not in the catalogue',
            'unsure': f'unsure, confidence only {conf:.0%}'}.get(status, status)


def _show(m, last=False):
    with st.chat_message(m['role']):
        if m.get('img'):
            st.image(m['img'], width=160)
        if m.get('voice'):
            st.caption('🎙️ رسالة صوتية')
        st.markdown(bidi(m['text']), unsafe_allow_html=True)
        if m.get('cards'):
            st.markdown(product_cards(m['cards']), unsafe_allow_html=True)
        if m.get('basket'):
            st.markdown(basket_card(m['basket']), unsafe_allow_html=True)
        if m['role'] == 'assistant' and last and not m.get('err'):
            speak_button(m['text'])


def _set_pending(text):
    st.session_state.chat_pending = text


def _reset():
    st.session_state.chat = []
    st.session_state.chat_n += 1
    st.session_state.last_pid = None  # a new chat starts without the old product as context


def _clear_ctx():
    st.session_state.last_pid = None


TYPE_STEP = 2                                          # characters revealed per tick
TYPE_DELAY = float(os.environ.get('RD_TYPE_DELAY', '0.04'))  # seconds per tick: bigger = slower typing, 0 = instant


def _type_out(ph, shown, new):
    """Reveals `new` a few characters at a time so the text appears slowly, like typing."""
    for i in range(0, len(new), TYPE_STEP):
        shown += new[i:i + TYPE_STEP]
        ph.markdown(bidi(shown + ' ▌'), unsafe_allow_html=True)
        if TYPE_DELAY:
            time.sleep(TYPE_DELAY)
    return shown


def _stream_answer(client, history, prompt, jpeg, note, ctx_name):
    """Streams the answer into one placeholder and returns the message dict to store."""
    ph = st.empty()
    ph.markdown('⏳ بفكر…')
    acc = ''
    try:
        for kind, val in ai.stream_reply(client, history, prompt, jpeg, note, ctx_name):
            if kind == 'text':
                acc = _type_out(ph, acc, val)
            elif kind == 'status' and not acc:
                ph.markdown(f'⏳ {val}…')
            elif kind == 'done':
                ph.markdown(bidi(val['text']), unsafe_allow_html=True)
                return dict(role='assistant', text=val['text'], basket=val['basket'], cards=val['cards'])
    except ai.PartialReply as e:
        return dict(role='assistant', err=True, text=e.text.strip() + '\n\n⚠️ الرد اتقطع في النص. اسأل تاني لو محتاج التكملة.')
    except Exception as e:
        return dict(role='assistant', err=True, tech=f'{type(e).__name__}: {e}',
                    text='حصلت مشكلة وأنا بجهز الرد. جرّب تاني بعد شوية. · Something went wrong, please try again.')
    return dict(role='assistant', err=True, text='مفيش رد وصل. جرّب تاني.')


def _header_row():
    try:
        return st.columns([6, 1.3, 1.3], vertical_alignment='center')
    except TypeError:  # older Streamlit without vertical_alignment
        return st.columns([6, 1.3, 1.3])


# -------------------------------------------------------------------- page ---
def render_chat(client, vision_hint, pid_ctx=None):
    """client: Gemini client. vision_hint(bytes) -> (status, pid, confidence) using the app's existing matcher."""
    ss = st.session_state
    ss.setdefault('chat', [])
    ss.setdefault('chat_n', 0)
    ss.setdefault('chat_audio_sig', None)
    st.markdown(CSS, unsafe_allow_html=True)

    ctx_name = names[pid_ctx] if pid_ctx in names.index else None
    st.markdown(ui.coach('💬', 'المساعد الذكي · Smart Assistant',
                         'اسألني بالعربي أو بالإنجليزي: أسعار، باقات، بديل لمنتج، أو اعملّي سلة على قد ميزانيتك. · Ask me in Arabic or English.'),
                unsafe_allow_html=True)
    row = _header_row()
    if ctx_name:
        row[0].caption(f'🎯 آخر منتج اخترته: {ctx_name}')
        row[1].button('✕ شيله', key='clear_ctx', on_click=_clear_ctx, help='متبعتش المنتج ده للمساعد كسياق', use_container_width=True)
    row[2].button('🗑️ جديد', key='new_chat', on_click=_reset, disabled=not ss.chat, use_container_width=True)

    n = ss.chat_n
    with st.expander('📎 صورة  ·  🎙️ صوت', expanded=False):
        img = st.file_uploader('ارفع صورة منتج', type=IMG_TYPES, key=f'chat_img_{n}')
        aud = st.audio_input('أو سجّل سؤالك بصوتك', key=f'chat_aud_{n}') if hasattr(st, 'audio_input') else None
    img_bytes = img.getvalue() if img is not None else None
    if img_bytes:
        st.caption('📎 الصورة هتتبعت مع رسالتك الجاية.')
        st.button('🔍 ده إيه؟ وفيه عليه عروض؟', on_click=_set_pending, args=('ده منتج إيه؟ وفيه عليه عروض أو باقات؟',))

    for i, m in enumerate(ss.chat):
        _show(m, last=(i == len(ss.chat) - 1))

    if not ss.chat:
        chips = ['إيه أوفر باقة عندكم؟', 'معايا 300 جنيه، اعملي سلة تكفي أسبوع', 'I have 200 EGP, build me a healthy basket',
                 'ازاي أجهّز فطار مصري وكام هيكلّف؟']
        if ctx_name:
            chips[0] = f'إيه اللي بيتشرى مع {ctx_name}؟'
        cols = st.columns(2)
        for i, c in enumerate(chips):
            cols[i % 2].button(c, key=f'chip_{i}', on_click=_set_pending, args=(c,), use_container_width=True)

    used = sum(1 for m in ss.chat if m['role'] == 'user')
    limited = used >= MAX_USER_MSGS
    if limited:
        st.info('وصلت للحد الأقصى من الرسائل في الجلسة دي. اضغط "جديد" لبدء محادثة جديدة.')
    typed = st.chat_input('اكتب سؤالك… / Ask me anything', max_chars=MAX_CHARS, disabled=limited)

    prompt, from_voice = ss.pop('chat_pending', None), False
    if not prompt and typed:
        prompt = typed.strip()[:MAX_CHARS]
    if not prompt and aud is not None:
        data = aud.getvalue()
        sig = hashlib.md5(data).hexdigest()
        if sig != ss.chat_audio_sig:
            ok, why = ai.allow()
            if not ok:
                st.warning(why)
            else:
                ss.chat_audio_sig = sig
                with st.spinner('بسمع رسالتك…'):
                    try:
                        prompt = ai.transcribe(client, data)[:MAX_CHARS]
                    except Exception:
                        prompt = None
                        st.warning('معرفتش أسمع التسجيل. جرّب تاني أو اكتب سؤالك.')
                if prompt:
                    from_voice = True
                elif prompt is not None:
                    st.warning('مسمعتش كلام واضح في التسجيل. جرّب تاني.')
    if not prompt or limited:
        return

    ok, why = ai.allow(2 if img_bytes else 1)
    if not ok:
        st.warning(why)
        return

    history = [m for m in ss.chat if not m.get('err')]
    user_msg = dict(role='user', text=prompt, img=_thumb(img_bytes) if img_bytes else None, voice=from_voice)
    ss.chat.append(user_msg)
    _show(user_msg)
    with st.chat_message('assistant'):
        note, jpeg = None, None
        if img_bytes:
            st.caption('🔍 بتعرّف على الصورة…')
            jpeg = ai.jpeg_bytes(Image.open(io.BytesIO(img_bytes)))
            try:
                note = _image_note(*vision_hint(img_bytes))
            except Exception:
                note = 'matching failed, describe what you see and ask for the product name'
        ss.chat.append(_stream_answer(client, history, prompt, jpeg, note, ctx_name))
    ss.chat_n += 1
    st.rerun()
