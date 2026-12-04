import os
import re
from collections import defaultdict
import pandas as pd

rec = pd.read_csv('product_recommendations.csv')
off = pd.read_csv('product_offers.csv').set_index('Product_ID')
bun = pd.read_csv('product_bundles.csv', encoding='utf-8-sig')
catalog = pd.read_csv('products_catalog.csv', encoding='utf-8-sig').set_index('Product_ID')
# Related-product groups used by the "just for you" hook
GROUPS = [
    ['P001', 'P002', 'P040', 'P041', 'P117', 'P082', 'P122', 'P003'],
    ['P003', 'P004', 'P040', 'P117', 'P121', 'P082', 'P090', 'P089', 'P083'],
    ['P007', 'P008', 'P010', 'P005', 'P013', 'P014', 'P018', 'P015', 'P022', 'P121', 'P117', 'P054'],
    ['P006', 'P009', 'P014', 'P017', 'P027', 'P049', 'P050', 'P088', 'P079', 'P055'],
    ['P009', 'P128', 'P046', 'P047', 'P092', 'P036', 'P091'],
    ['P011', 'P122', 'P114', 'P123', 'P019', 'P090', 'P036', 'P127'],
    ['P012', 'P033', 'P032', 'P043', 'P042', 'P024', 'P026', 'P037'],
    ['P005', 'P010', 'P084', 'P079', 'P018', 'P055', 'P048', 'P013'],
    ['P013', 'P018', 'P054', 'P010', 'P038', 'P039', 'P055', 'P022'],
    ['P014', 'P017', 'P029', 'P031', 'P027', 'P050', 'P049', 'P053', 'P051'],
    ['P015', 'P019', 'P021', 'P062', 'P063', 'P064', 'P007', 'P121'],
    ['P016', 'P020', 'P073', 'P062', 'P063', 'P064', 'P066', 'P001', 'P002'],
    ['P019', 'P021', 'P062', 'P063', 'P064', 'P127', 'P011'],
    ['P017', 'P029', 'P126', 'P050', 'P049', 'P088', 'P079', 'P056'],
    ['P022', 'P023', 'P014', 'P013', 'P081', 'P080', 'P044', 'P092'],
    ['P024', 'P025', 'P026', 'P033', 'P032', 'P044', 'P081', 'P091', 'P118', 'P119', 'P116', 'P086'],
    ['P025', 'P027', 'P088', 'P084', 'P079', 'P048', 'P086', 'P052'],
    ['P028', 'P126', 'P050', 'P053', 'P049', 'P056', 'P057'],
    ['P029', 'P031', 'P126', 'P017', 'P050', 'P051', 'P049', 'P056'],
    ['P030', 'P034', 'P046', 'P047', 'P081', 'P091', 'P092', 'P118', 'P119', 'P116'],
    ['P030', 'P033', 'P032', 'P080', 'P081', 'P118', 'P119', 'P116', 'P044'],
    ['P031', 'P050', 'P051', 'P053', 'P017', 'P014', 'P055'],
    ['P027', 'P014', 'P006', 'P088', 'P084', 'P079'],
    ['P032', 'P033', 'P024', 'P026', 'P037', 'P044', 'P042', 'P043', 'P125', 'P124'],
    ['P034', 'P046', 'P047', 'P035', 'P009', 'P091', 'P048', 'P118'],
    ['P036', 'P114', 'P123', 'P122', 'P044', 'P022', 'P007', 'P120'],
    ['P037', 'P033', 'P032', 'P044', 'P081', 'P119', 'P086', 'P043'],
    ['P038', 'P039', 'P013', 'P054', 'P048', 'P086', 'P119', 'P091', 'P022'],
    ['P039', 'P054', 'P048', 'P086', 'P091', 'P119', 'P018'],
    ['P040', 'P041', 'P001', 'P002', 'P117', 'P120', 'P082', 'P083', 'P076'],
    ['P042', 'P043', 'P024', 'P026', 'P125', 'P124', 'P129', 'P118', 'P119'],
    ['P044', 'P045', 'P126', 'P080', 'P081', 'P036', 'P114'],
    ['P048', 'P052', 'P088', 'P084', 'P079', 'P086', 'P055', 'P118'],
    ['P049', 'P050', 'P051', 'P053', 'P055', 'P126', 'P128', 'P069', 'P068'],
    ['P046', 'P047', 'P034', 'P125', 'P124', 'P081', 'P091', 'P053'],
    ['P056', 'P057', 'P068', 'P069', 'P128', 'P126', 'P072', 'P070'],
    ['P058', 'P059', 'P065', 'P069', 'P073', 'P074', 'P082'],
    ['P060', 'P061', 'P015', 'P016', 'P020', 'P073', 'P133'],
    ['P062', 'P063', 'P064', 'P114', 'P016', 'P020', 'P073', 'P074', 'P076', 'P019', 'P120'],
    ['P065', 'P070', 'P074', 'P069', 'P058', 'P057'],
    ['P066', 'P067', 'P076', 'P073', 'P016', 'P020'],
    ['P067', 'P062', 'P114', 'P076', 'P120', 'P117'],
    ['P068', 'P069', 'P056', 'P057', 'P072', 'P077', 'P071'],
    ['P070', 'P074', 'P073', 'P078', 'P075', 'P001', 'P002'],
    ['P071', 'P076', 'P078', 'P077', 'P072', 'P062'],
    ['P072', 'P057', 'P056', 'P068', 'P075', 'P077'],
    ['P075', 'P070', 'P074', 'P078', 'P133'],
    ['P078', 'P071', 'P076', 'P062', 'P063', 'P064'],
    ['P080', 'P081', 'P079', 'P092', 'P087', 'P091', 'P044'],
    ['P079', 'P081', 'P084', 'P088', 'P092', 'P091', 'P086', 'P048'],
    ['P082', 'P083', 'P085', 'P089', 'P090', 'P087', 'P060', 'P061'],
    ['P085', 'P086', 'P083', 'P089', 'P090', 'P060', 'P061'],
    ['P087', 'P080', 'P081', 'P084', 'P092', 'P125', 'P124'],
    ['P117', 'P121', 'P114', 'P123', 'P120', 'P122', 'P062', 'P040'],
    ['P118', 'P119', 'P115', 'P116', 'P120', 'P114', 'P123', 'P044', 'P052'],
    ['P124', 'P125', 'P129', 'P033', 'P032', 'P024', 'P030', 'P044'],
    ['P127', 'P122', 'P073', 'P019', 'P090', 'P011'],
    ['P128', 'P126', 'P056', 'P009', 'P050', 'P053'],
    ['P130', 'P132', 'P131', 'P133', 'P113'],
    ['P131', 'P132', 'P130', 'P133', 'P001'],
    ['P133', 'P132', 'P061', 'P060', 'P082', 'P016'],
    ['P093', 'P097', 'P099', 'P098', 'P096', 'P101', 'P102', 'P100', 'P094', 'P103'],
    ['P094', 'P100', 'P099', 'P098', 'P097', 'P103'],
    ['P095', 'P102', 'P096', 'P103', 'P099', 'P098'],
    ['P101', 'P102', 'P096', 'P097', 'P093'],
    ['P104', 'P110', 'P106', 'P109', 'P111', 'P107'],
    ['P105', 'P108', 'P109', 'P106', 'P107'],
    ['P106', 'P109', 'P104', 'P110', 'P107', 'P112'],
    ['P111', 'P109', 'P104', 'P107', 'P112', 'P113'],
    ['P112', 'P111', 'P107', 'P106', 'P104'],
    ['P113', 'P109', 'P106', 'P095', 'P107'],
    ['P107', 'P106', 'P104', 'P112', 'P105'],
    ['P108', 'P105', 'P109', 'P106', 'P104'],
    ['P109', 'P106', 'P093', 'P097', 'P108', 'P105'],
]

HIDDEN = ['P035']
names = rec.drop_duplicates('Product_ID').set_index('Product_ID')['Product']
top_sellers = off.sort_values('Lines', ascending=False).head(3)['Product'].tolist()


def suggestions(product_id):
    r = rec[(rec['Product_ID'] == product_id) & (rec['Confidence'] >= 0.2)].sort_values('Confidence', ascending=False)
    return [{'name': x['Suggested'], 'share': float(x['Confidence'])} for _, x in r.iterrows()]


def bundles(product_id):
    out = []
    for _, b in bun[bun['Product_ID'] == product_id].iterrows():
        out.append({
            'items': b['Bundle'].split(' + '),
            'share': float(b['Share_of_Product_Invoices']),
            'regular': float(b['Regular_Price']),
            'offer': float(b['Offer_Price']),
            'discount': float(b['Suggested_Discount']),
        })
    return out



def categories():
    return sorted(catalog.drop(HIDDEN, errors='ignore')['Category'].unique())


def products_in(category=None):
    c = catalog.drop(HIDDEN, errors='ignore')
    if category:
        c = c[c['Category'] == category]
    return c.sort_values('Product').index.tolist()


def info(product_id):
    c = catalog.loc[product_id]
    return {'category': c['Category'], 'price': float(c['Price'])}


IMG_DIR = 'images'
EXTS = ('.jpg', '.jpeg', '.png', '.webp')


def image(product_id):
    """Local file images/<Product_ID>.<ext> first, then optional Image_URL column in the catalogue, else None."""
    for e in EXTS:
        p = os.path.join(IMG_DIR, product_id + e)
        if os.path.exists(p):
            return p
    if 'Image_URL' in catalog.columns:
        u = catalog.loc[product_id, 'Image_URL']
        if isinstance(u, str) and u.startswith('http'):
            return u
    return None


CAT_EMOJI = {'Baby & Kids': '👶', 'Bakery': '🥐', 'Beverages': '🥤', 'Dairy': '🥛', 'Eggs & Poultry': '🍗', 'Frozen': '🧊',
             'Fruits & Vegetables': '🥬', 'Grains & Pasta': '🌾', 'Household': '🧴', 'Oils & Sauces': '🫙',
             'Personal Care': '🧼', 'Snacks': '🍿', 'Sugar & Spices': '🧂'}
# first match wins, so keep the specific words before the general ones
KW_EMOJI = [
    ('formula', '🍼'), ('diaper', '👶'), ('wipes', '🧻'), ('baby snack', '🍪'),
    ('croissant', '🥐'), ('pita', '🫓'), ('baladi', '🫓'), ('bread', '🍞'), ('buns', '🍔'), ('cake', '🍰'), ('biscuit', '🍪'), ('rusk', '🍞'), ('pastry', '🥮'),
    ('apple juice', '🧃'), ('orange juice', '🧃'), ('instant coffee', '☕'), ('coffee', '☕'), ('energy', '⚡'), ('hibiscus', '🥤'), ('malt', '🥤'),
    ('soda', '🥤'), ('tea', '🍵'), ('water', '💧'),
    ('butter', '🧈'), ('cheddar', '🧀'), ('cheese', '🧀'), ('mozzarella', '🧀'), ('cream', '🥛'), ('ghee', '🧈'), ('yogurt', '🥣'), ('labneh', '🥣'), ('milk', '🥛'),
    ('nuggets', '🍗'), ('burger', '🍔'), ('sausage', '🌭'), ('chicken', '🍗'), ('eggs', '🥚'), ('beef', '🥩'), ('turkey', '🦃'),
    ('fries', '🍟'), ('okra', '🥬'), ('peas', '🫛'), ('pizza', '🍕'), ('spinach', '🥬'), ('ice cream', '🍨'),
    ('apples', '🍎'), ('bananas', '🍌'), ('carrots', '🥕'), ('cucumber', '🥒'), ('garlic', '🧄'), ('grapes', '🍇'), ('lemons', '🍋'), ('lettuce', '🥬'),
    ('onions', '🧅'), ('oranges', '🍊'), ('peppers', '🫑'), ('potatoes', '🥔'), ('strawberr', '🍓'), ('tomatoes', '🍅'),
    ('rice', '🍚'), ('bulgur', '🌾'), ('chickpeas', '🫘'), ('cornflakes', '🥣'), ('couscous', '🍚'), ('fava', '🫘'), ('flour', '🌾'), ('lentils', '🫘'),
    ('oats', '🥣'), ('pasta', '🍝'), ('spaghetti', '🍝'),
    ('air freshener', '🌸'), ('foil', '📦'), ('bleach', '🧴'), ('dish soap', '🧽'), ('softener', '🧴'), ('floor', '🧹'), ('laundry', '🧺'), ('paper towels', '🧻'),
    ('sponges', '🧽'), ('tissues', '🤧'), ('trash', '🗑️'),
    ('olive oil', '🫒'), ('oil', '🛢️'), ('hot sauce', '🌶️'), ('ketchup', '🍅'), ('mayonnaise', '🥚'), ('mustard', '🟡'), ('pickles', '🥒'), ('tahini', '🫙'),
    ('tomato', '🍅'), ('vinegar', '🍶'),
    ('body soap', '🧼'), ('deodorant', '🧴'), ('face wash', '🧴'), ('conditioner', '🧴'), ('hand wash', '🧼'), ('razor', '🪒'), ('pads', '🩹'), ('shampoo', '🧴'),
    ('toothbrush', '🪥'), ('toothpaste', '🪥'),
    ('candy', '🍬'), ('chips', '🥔'), ('chocolate', '🍫'), ('cookies', '🍪'), ('dates', '🌴'), ('nuts', '🥜'), ('popcorn', '🍿'), ('pretzels', '🥨'), ('wafer', '🍫'),
    ('pepper', '🌶️'), ('cinnamon', '🟤'), ('cocoa', '🍫'), ('cumin', '🌿'), ('honey', '🍯'), ('jam', '🍓'), ('salt', '🧂'), ('spice', '🌶️'), ('sugar', '🍬'), ('vanilla', '🌼'),
]


def emoji(product_id):
    name = catalog.loc[product_id, 'Product'].lower()
    for k, e in KW_EMOJI:
        if k in name:
            return e
    return CAT_EMOJI.get(catalog.loc[product_id, 'Category'], '🛒')


HOOK_DISCOUNT = 0.10
HOOK_PICKS = 3
_STOP = {'pack', 'pc', 'pk', 'jar', 'can', 'box', 'bag', 'tub', 'bags', 'the', 'and'}
_rel = defaultdict(lambda: defaultdict(int))
for _g in GROUPS:
    for _a in _g:
        for _b in _g:
            if _a != _b:
                _rel[_a][_b] += 1


def _tokens(name):
    return {w for w in re.findall(r'[a-z]+', name.lower()) if w not in _STOP and len(w) > 2}


def hook(product_id):
    me = catalog.loc[product_id]
    my_tokens = _tokens(me['Product'])
    top = float(off['Lines'].max())
    scored = []
    for pid, shared in _rel[product_id].items():
        if pid in HIDDEN or pid not in catalog.index:
            continue
        c = catalog.loc[pid]
        if my_tokens & _tokens(c['Product']):
            continue
        score = shared * 3 + float(off.loc[pid, 'Lines']) / top * 2
        scored.append((score, float(c['Price']), pid))
    scored.sort(reverse=True)
    out = []
    for _, price, pid in scored[:HOOK_PICKS]:
        out.append({
            'id': pid,
            'name': catalog.loc[pid, 'Product'],
            'price': price,
            'offer': round(price * (1 - HOOK_DISCOUNT), 2),
            'discount': HOOK_DISCOUNT,
        })
    return out


def category_view(product_id):
    cat = catalog.loc[product_id, 'Category']
    ids = [p for p in catalog[catalog['Category'] == cat].index if p not in HIDDEN]
    ranked = sorted(ids, key=lambda p: -float(off.loc[p, 'Lines']))
    rank = ranked.index(product_id) + 1
    alts = [{'name': catalog.loc[p, 'Product'], 'price': float(catalog.loc[p, 'Price'])} for p in ranked if p != product_id][:3]
    return {'category': cat, 'rank': rank, 'total': len(ranked), 'alts': alts}
