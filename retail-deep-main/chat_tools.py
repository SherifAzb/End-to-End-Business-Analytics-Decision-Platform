"""Data tools the chatbot can call. Pure pandas: no Streamlit, no Gemini.

Every price, bundle and statistic the assistant says comes from here, never from the model's memory.
Each tool returns plain dicts/lists and never raises (errors come back as {"error": ...}).
"""
import functools
import re
from typing import Optional
from collections import Counter

from recommend import bun, catalog, categories, category_view, hook, names, off, rec, HIDDEN

CURRENCY = 'EGP'
_VISIBLE = catalog.drop(HIDDEN, errors='ignore')

# ---- Arabic -> English keywords. The model translates too; this is a safety net for search. ----
AR_EN = {
    'لبن': 'milk', 'حليب': 'milk', 'زبادي': 'yogurt', 'جبنه': 'cheese', 'جبن': 'cheese', 'عيش': 'bread', 'خبز': 'bread',
    'بيض': 'eggs', 'فراخ': 'chicken', 'دجاج': 'chicken', 'لحمه': 'beef', 'لحم': 'beef', 'رز': 'rice', 'ارز': 'rice',
    'مكرونه': 'pasta', 'زيت': 'oil', 'سكر': 'sugar', 'ملح': 'salt', 'شاي': 'tea', 'قهوه': 'coffee', 'عصير': 'juice',
    'مياه': 'water', 'ميه': 'water', 'بطاطس': 'potatoes', 'شيبسي': 'chips', 'شيكولاته': 'chocolate', 'بسكويت': 'biscuit',
    'عسل': 'honey', 'مربي': 'jam', 'زبده': 'butter', 'سمنه': 'ghee', 'فول': 'fava', 'عدس': 'lentils', 'حمص': 'chickpeas',
    'طماطم': 'tomato', 'بصل': 'onions', 'ثوم': 'garlic', 'موز': 'bananas', 'تفاح': 'apples', 'برتقال': 'oranges',
    'ليمون': 'lemons', 'خيار': 'cucumber', 'جزر': 'carrots', 'صابون': 'soap', 'شامبو': 'shampoo', 'معجون': 'toothpaste',
    'فرشه': 'toothbrush', 'حفاضات': 'diapers', 'بامبرز': 'diapers', 'مناديل': 'tissues', 'بيتزا': 'pizza',
    'اطفال': 'baby', 'بيبي': 'baby', 'خل': 'vinegar', 'كاتشب': 'ketchup', 'مايونيز': 'mayonnaise', 'طحينه': 'tahini',
    'مخلل': 'pickles', 'شوفان': 'oats', 'كورنفليكس': 'cornflakes', 'دقيق': 'flour', 'كيك': 'cake', 'تمر': 'dates',
}


def _norm_ar(s):
    s = re.sub(r'[\u064b-\u065f\u0640]', '', s)
    return s.translate(str.maketrans({'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ة': 'ه', 'ى': 'ي'}))


def _translate(query):
    out = []
    for w in re.findall(r'[\w]+', _norm_ar(query.lower())):
        w2 = w[2:] if w.startswith('ال') and len(w) > 3 else w
        out.append(AR_EN.get(w2) or AR_EN.get(w) or w)
    return out


def _lines(pid):
    return float(off.loc[pid, 'Lines']) if pid in off.index else 0.0


def _row(pid):
    c = catalog.loc[pid]
    return {'id': pid, 'name': c['Product'], 'category': c['Category'], 'brand': c['Brand'], 'price': round(float(c['Price']), 2)}


def _valid(pid):
    return isinstance(pid, str) and pid in catalog.index and pid not in HIDDEN


def safe(fn):
    @functools.wraps(fn)
    def inner(*a, **k):
        try:
            return fn(*a, **k)
        except Exception as e:  # tools must never crash the chat
            return {'error': f'{type(e).__name__}: {e}'}
    return inner


# ----------------------------------------------------------------- bundles ---
def _bundle_defs():
    seen, out = set(), []
    for _, b in bun.iterrows():
        ids = tuple(x.strip() for x in str(b['Bundle_IDs']).split('+'))
        key = frozenset(ids)
        if key in seen:
            continue
        seen.add(key)
        out.append({'ids': ids, 'offer': float(b['Offer_Price']), 'share': float(b['Share_of_Product_Invoices']),
                    'name': b['Bundle']})
    return out


BUNDLES = _bundle_defs()


def price_items(product_ids):
    """Core pricing: quantities from repeated ids, then real bundles applied greedily (biggest saving first)."""
    qty = Counter(p for p in product_ids if _valid(p))
    if not qty:
        return None
    regular = sum(float(catalog.loc[p, 'Price']) * q for p, q in qty.items())
    left, applied, saved = Counter(qty), [], 0.0
    cands = []
    for b in BUNDLES:
        full = sum(float(catalog.loc[i, 'Price']) for i in b['ids'] if i in catalog.index)
        cands.append((full - b['offer'], full, b))
    for gain, full, b in sorted(cands, key=lambda x: -x[0]):
        if gain <= 0 or any(i not in catalog.index for i in b['ids']):
            continue
        times = min(left[i] for i in b['ids'])
        for _ in range(times):
            for i in b['ids']:
                left[i] -= 1
            applied.append({'bundle': b['name'], 'regular': round(full, 2), 'offer': round(b['offer'], 2), 'saved': round(gain, 2)})
            saved += gain
    items = [dict(_row(p), qty=q, line_total=round(float(catalog.loc[p, 'Price']) * q, 2)) for p, q in qty.items()]
    return {'currency': CURRENCY, 'items': items, 'regular_total': round(regular, 2), 'bundles_applied': applied,
            'saved': round(saved, 2), 'total': round(regular - saved, 2)}


def best_bundle_saving(pid):
    """Biggest saving (EGP) among the real bundles that contain this product, 0 if none."""
    best = 0.0
    for b in BUNDLES:
        if pid in b['ids']:
            p = price_items(list(b['ids']))
            if p:
                best = max(best, p['regular_total'] - b['offer'])
    return round(best, 2)


# ------------------------------------------------------------------- tools ---
def make_tools(state):
    """Returns the tool functions. `state` is a dict the tools write the last priced basket into (for the UI card)."""

    @safe
    def search_products(query: str, category: str = '') -> list:
        """Find catalogue products. query: product words in English (translate Arabic first, e.g. 'لبن' -> 'milk').
        category: optional exact category name. Returns up to 8 products with id, name, category, brand, price (EGP)."""
        toks = [t for t in _translate(query) if len(t) > 1]
        df = _VISIBLE
        if category:
            df = df[df['Category'].str.lower() == category.lower()]
        scored = []
        for pid, c in df.iterrows():
            hay = f"{c['Product']} {c['Category']} {c['Brand']}".lower()
            hits = sum(t in hay for t in toks)
            if hits:
                scored.append((hits, _lines(pid), pid))
        scored.sort(reverse=True)
        if not scored:
            return {'results': [], 'note': 'no match', 'categories': categories()}
        return [_row(p) for _, _, p in scored[:8]]

    @safe
    def get_product(product_id: str) -> dict:
        """Full facts for one product: price, category rank, alternatives, products often bought with it (share = fraction
        of this product's invoices that also contain the partner), bundles with real offer prices, and the 'just for you'
        deal (10% off one related product when bought together)."""
        if not _valid(product_id):
            return {'error': f'unknown product_id {product_id}'}
        cv = category_view(product_id)
        r = rec[(rec['Product_ID'] == product_id) & (rec['Confidence'] >= 0.2)].sort_values('Confidence', ascending=False)
        cobuy = [{'id': x['Suggested_ID'], 'name': x['Suggested'], 'share': round(float(x['Confidence']), 3)} for _, x in r.iterrows()]
        bnds = []
        for b in BUNDLES:
            if product_id in b['ids']:
                p = price_items(list(b['ids']))
                bnds.append({'items': b['name'], 'ids': list(b['ids']), 'regular': p['regular_total'], 'offer': round(b['offer'], 2),
                             'saved': round(p['regular_total'] - b['offer'], 2)})
        out = dict(_row(product_id), popularity_rank_in_category=f"{cv['rank']} of {cv['total']}",
                   alternatives=cv['alts'], bought_with=cobuy, bundles=bnds)
        if not bnds:
            out['just_for_you_deals'] = hook(product_id)
        return out

    @safe
    def compare_products(product_ids: list[str]) -> list:
        """Side-by-side facts (price, category, popularity rank in category, best co-purchase partner) for 2-4 products."""
        rows = []
        for p in product_ids[:4]:
            if not _valid(p):
                rows.append({'error': f'unknown product_id {p}'})
                continue
            cv = category_view(p)
            r = rec[rec['Product_ID'] == p].sort_values('Confidence', ascending=False).head(1)
            best = None if r.empty else {'name': r.iloc[0]['Suggested'], 'share': round(float(r.iloc[0]['Confidence']), 3)}
            rows.append(dict(_row(p), category_rank=f"{cv['rank']} of {cv['total']}", top_partner=best))
        return rows

    @safe
    def find_deals(category: str = '', limit: int = 5) -> list:
        """List the best real bundle deals sorted by money saved. category: optional exact category to filter bundles whose
        items include that category. Each deal has items, regular price, offer price and saved amount (EGP)."""
        deals = []
        for b in BUNDLES:
            cats = {catalog.loc[i, 'Category'] for i in b['ids'] if i in catalog.index}
            if category and category not in cats:
                continue
            p = price_items(list(b['ids']))
            if p:
                deals.append({'items': b['name'], 'ids': list(b['ids']), 'regular': p['regular_total'],
                              'offer': round(b['offer'], 2), 'saved': round(p['regular_total'] - b['offer'], 2),
                              'share_of_invoices': round(b['share'], 3)})
        deals.sort(key=lambda d: -d['saved'])
        return deals[:max(1, min(int(limit), 10))]

    @safe
    def price_basket(product_ids: list[str]) -> dict:
        """Price a basket. Pass catalogue ids; repeat an id for quantity. Real bundles are applied automatically when the
        basket contains all their items. Returns lines, bundles applied, regular_total, saved and total (EGP).
        Use this for any total, for recipes and for shopping lists after choosing ids from the catalogue."""
        p = price_items(product_ids)
        if not p:
            return {'error': 'no valid product ids'}
        state['basket'] = p
        return p

    @safe
    def suggest_basket(budget: float, seed_product_ids: Optional[list[str]] = None, max_items: int = 8) -> dict:
        """Build a basket under a budget (EGP). Starts from seed_product_ids (may be empty), then adds products that are
        most often bought with them (or best sellers if no seeds) while the discounted total stays within budget."""
        chosen = [p for p in (seed_product_ids or []) if _valid(p)]
        chosen = list(dict.fromkeys(chosen))
        top = sorted(_VISIBLE.index, key=lambda p: -_lines(p))
        max_items = max(1, min(int(max_items), 15))
        while len(chosen) < max_items:
            score = Counter()
            for p in chosen:
                for _, x in rec[(rec['Product_ID'] == p) & (rec['Confidence'] >= 0.2)].iterrows():
                    if _valid(x['Suggested_ID']) and x['Suggested_ID'] not in chosen:
                        score[x['Suggested_ID']] = max(score[x['Suggested_ID']], float(x['Confidence']))
            order = [p for p, _ in score.most_common()]
            used_cats = {catalog.loc[p, 'Category'] for p in chosen}
            order += [p for p in top if p not in chosen and p not in order and catalog.loc[p, 'Category'] not in used_cats]
            add = next((c for c in order if price_items(chosen + [c])['total'] <= budget), None)
            if add is None:
                break
            chosen.append(add)
        p = price_items(chosen)
        if not p:
            return {'error': 'budget too low for any product', 'budget': budget}
        p['budget'] = budget
        p['left'] = round(budget - p['total'], 2)
        state['basket'] = p
        return p

    @safe
    def show_products(product_ids: list[str]) -> dict:
        """Show photo cards (image, name, price, bundle badge) for up to 6 products in the chat. Call this whenever your
        answer recommends, compares or points to specific products. Do not use it for items of a basket you priced."""
        have = [c['id'] for c in state.get('cards', [])]
        ids = list(dict.fromkeys(have + [p for p in product_ids if _valid(p)]))[:6]
        if not ids:
            return {'error': 'no valid product ids'}
        state['cards'] = [dict(_row(p), bundle_saved=best_bundle_saving(p)) for p in ids]
        return {'shown': len(ids)}

    return [search_products, get_product, compare_products, find_deals, price_basket, suggest_basket, show_products]


def catalog_lines():
    """Compact catalogue for the system prompt: ID | name | category | price."""
    return '\n'.join(f"{p}|{c['Product']}|{c['Category']}|{float(c['Price']):g}" for p, c in _VISIBLE.sort_index().iterrows())
