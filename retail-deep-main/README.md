 <div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12,20,24,30&height=230&section=header&text=RetailDeep%20Assistant&fontSize=58&fontColor=ffffff&animation=fadeIn&fontAlignY=36&desc=The%20%22Deep%22%20part%20of%20the%20Retail%20Intelligence%20%26%20Market%20Basket%20Platform&descSize=17&descAlignY=58" alt="RetailDeep Assistant" width="100%"/>

<a href="https://github.com/SherifAzb/End-to-End-Business-Analytics-Decision-Platform">
<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=21&duration=2800&pause=900&color=2EA043&center=true&vCenter=true&width=760&lines=Point+your+camera+at+a+product+%F0%9F%93%B7;Gemini+finds+the+nearest+catalogue+item+%F0%9F%A4%96;Get+smart+suggestions+and+bundles+%F0%9F%8E%81;A+personal+Just+for+you+deal+%F0%9F%8E%AF;Built+by+the+BFCAI+team+for+DEPI+%F0%9F%9A%80" alt="Typing SVG"/>
</a>

<br/>

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Gemini](https://img.shields.io/badge/Google%20Gemini-Vision-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data-150458?style=for-the-badge&logo=pandas&logoColor=white)
![RTL](https://img.shields.io/badge/UI-Arabic%20RTL-2EA043?style=for-the-badge)

![DEPI](https://img.shields.io/badge/DEPI-Digital%20Egypt%20Pioneers%20Initiative-F0A500?style=for-the-badge)
![BFCAI](https://img.shields.io/badge/Made%20by-BFCAI%20Team-1F6FEB?style=for-the-badge)
![Status](https://img.shields.io/badge/Milestone-Capstone-2EA043?style=for-the-badge)

**Pick a product. See what people buy with it. Get a bundle or a personal deal.**

[✨ Features](#-features) · [🧠 How it works](#-how-it-works) · [🎯 The hook](#-the-just-for-you-hook) · [🚀 Run it](#-run-it-locally) · [🗂️ Files](#️-project-files) · [👥 Team](#-team)

</div>

---

## 📌 About

**RetailDeep Assistant** is the interactive "deep" module of our DEPI capstone **Retail Intelligence & Market Basket Analysis Platform**.

It takes the results of market basket analysis and puts them in front of a shopper or store employee in one simple screen.

Choose a product (from a list, with the camera, or with a photo) and the app shows, on **one result page**:

| Feature | Description |
|:---|:---|
| 🛍️ **Bought together** | Products that usually land in the same basket |
| 🎁 **Bundles** | Ready bundles with regular price, offer price, and savings |
| 🎯 **Just-for-you deal** | When there is no bundle, pick one related product and get it at a discount |
| 📊 **Category view** | The product's rank in its category and three alternatives |

> The main platform (data pipeline, segmentation, association rules, recommender, dashboard) lives in the [End-to-End Business Analytics Decision Platform](https://github.com/SherifAzb/End-to-End-Business-Analytics-Decision-Platform) repository.
>
> This repository is the application that serves its product insights.

---

## ✨ Features

<table>
<tr>
<td width="33%" valign="top">

### 🛒 Pick from the list

Category filter plus a searchable product list.

**No API call and no quota.**

</td>
<td width="33%" valign="top">

### 📷 Camera

Take a photo of the product. Gemini finds the **nearest catalogue product** and draws a box around it.

</td>
<td width="33%" valign="top">

### 📁 Upload a photo

Same smart matching, from any image on your device (`jpg`, `jpeg`, `png`, `webp`).

</td>
</tr>
<tr>
<td valign="top">

### 🛍️ Frequently bought together

Suggestions with a confidence bar. Only partners that appear in **20% or more** of the product's invoices are shown.

</td>
<td valign="top">

### 🎁 Smart bundles

Pairs and triples with regular price, offer price, and savings. The discount is based on the discount that was **actually given** in the data.

</td>
<td valign="top">

### 🎯 "Just for you" hook

For products without a bundle: choose **one** related product and get it at a lower price when bought together.

</td>
</tr>
</table>

**Also included:**

- 🌐 Arabic RTL interface.
- 🌙 Dark and light friendly cards.
- 🖼️ Product images with emoji fallback.
- ⚡ Cached recognition (1 hour).
- 💬 Bilingual (Arabic / English) AI assistant with tool-calling, basket builder, image and voice input — see the Assistant and Deployment sections at the bottom.

---

## 🧠 How it works

```mermaid
flowchart LR
    A([👤 Shopper]) --> B{How do you pick?}
    B -->|🛒 List| E[Product ID]
    B -->|📷 Camera| C[Gemini Vision]
    B -->|📁 Upload| C
    C --> D{Match found and sure?}
    D -->|No| X[⚠️ Not found / unclear]
    D -->|Yes| E
    E --> F[🛍️ Bought together]
    E --> G{Has a bundle?}
    G -->|Yes| H[🎁 Bundle with offer price]
    G -->|No| I[🎯 Just-for-you hook]
    E --> J[📊 Category view]

    style A fill:#1F6FEB,color:#fff,stroke:none
    style C fill:#8E75B2,color:#fff,stroke:none
    style H fill:#2EA043,color:#fff,stroke:none
    style I fill:#F0A500,color:#000,stroke:none
    style X fill:#E5534B,color:#fff,stroke:none
```

**Matching:** The model returns the nearest catalogue product, whether it is an exact or similar match, a confidence score, and a bounding box.

The app tries the fast model first and falls back to the stronger one. Low-confidence results are never shown as a match.

---

## 🎯 The "Just for you" hook

Most products have no strong bundle. Instead of showing an empty section, the app now makes a **personal offer**:

1. 🔗 It looks at **related products** (breakfast items, sandwich items, cooking items, baby care, cleaning, personal care, and more, defined in `recommend.py`).
2. 🚫 It removes near-duplicates, so *Milk 500ml* never offers *Milk 1L*.
3. 🏆 It ranks the rest by relatedness and popularity and keeps the **top 3**.
4. 🎯 The shopper picks **one**, and gets it at a discount **only when bought with the original product**.

### Example

> Looking at **Croissant** → choose *Butter 200g*, *Jam 340g*, or *Baladi Bread Pack* → the chosen item is **10% cheaper** with the croissant.

### Why the store wins too

| Benefit | Explanation |
|:---|:---|
| 📈 Bigger basket | The deal needs a second product in the same order |
| 💸 Controlled discount | 10%, lower than the ~17% average discount already given in the data |
| 🔥 Better acceptance | Popular related items are ranked first |

Change the discount in one line:

```python
HOOK_DISCOUNT = 0.10
```

Located in `recommend.py`.

---

## 🚀 Run it locally

### 1. Clone the repository

```bash
git clone https://github.com/SherifAzb/End-to-End-Business-Analytics-Decision-Platform.git

cd End-to-End-Business-Analytics-Decision-Platform
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows:**
```bash
.venv\Scripts\activate
```

**Linux / macOS:**
```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your Gemini API key

Add your Gemini key using **one** of these methods:

| Method | How |
|:---|:---|
| 📄 File | Create `gemini_key.txt` next to `app.py` and paste the key |
| 🌍 Environment | Set `GEMINI_API_KEY` as an environment variable |
| ☁️ Streamlit Cloud | Add `GEMINI_API_KEY` in **Secrets** |

For Windows PowerShell:

```powershell
$env:GEMINI_API_KEY="your-key"
```

For Linux / macOS:

```bash
export GEMINI_API_KEY="your-key"
```

### 5. Launch the application

```bash
streamlit run app.py
```

> ⚠️ **Never commit `gemini_key.txt` or expose your API key.** It is already in `.gitignore`.
>
> The list mode works without any API key. Only camera and upload modes require Gemini.

<details>
<summary><b>🔧 Rebuild the data files (optional)</b></summary>

`build_bundles.py` reads the full transactions file `data.csv` and only needs to run again when the data changes. (`products_catalog.csv` ships pre-built; its builder script is not part of this repository.)

```bash
pip install numpy scipy

python build_bundles.py data.csv
```

**Bundle rules used by `build_bundles.py`:**

| Rule | Value |
|:---|:---|
| Minimum partner confidence | `0.20` |
| Minimum share of the product's invoices | `10%` |
| Minimum number of invoices | `200` |
| Suggested discount | Real average discount, rounded to 5% |

</details>

---

## 🗂️ Project files

```text
.
├── app.py                        # Streamlit UI: 4 modes (list, camera, upload, assistant)
├── ui.py                         # CSS / HTML builders (RTL, cards)
├── chat_ui.py                    # Assistant chat UI: bubbles, product cards, basket, voice
├── chat_tools.py                 # Assistant data tools (prices, bundles, baskets) - pure pandas
├── ai.py                         # ALL Gemini code: model fallback chain, photo matcher, assistant, usage limits
├── recommend.py                  # Suggestions, bundles, hook (+ related-product groups), category view
├── build_bundles.py              # Builds product_bundles.csv
├── *.csv  images/  assets/       # Data, product photos named by Product_ID
├── tests/                        # python -m unittest discover -s tests
├── Dockerfile  .streamlit/       # Deployment
└── requirements.txt
```

<details>
<summary><b>📝 Notes</b></summary>

- *Spaghetti 500g* is treated as *Pasta 400g*: it is hidden from the list and the camera maps to *Pasta 400g*.
- Product images are read from `images/<Product_ID>.<ext>` first, then from an optional `Image_URL` column.
- The category rank uses the number of sales lines per product.

</details>

---

## 🧰 Tech stack

<div align="center">

![Python](https://img.shields.io/badge/-Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/-Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Pandas](https://img.shields.io/badge/-Pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![Pillow](https://img.shields.io/badge/-Pillow-2EA043?style=flat-square)
![Pydantic](https://img.shields.io/badge/-Pydantic-E92063?style=flat-square&logo=pydantic&logoColor=white)
![Gemini](https://img.shields.io/badge/-Gemini%20API-8E75B2?style=flat-square&logo=googlegemini&logoColor=white)

</div>

---

## 🔗 The full project

| | |
|:---|:---|
| 🏗️ Main repository | [End-to-End Business Analytics Decision Platform](https://github.com/SherifAzb/End-to-End-Business-Analytics-Decision-Platform) |
| 📦 Dataset | [Retail Data on Kaggle](https://www.kaggle.com/datasets/tawfiqakram/retail-data) by `tawfiqakram` |
| 🎓 Program | DEPI – Digital Egypt Pioneers Initiative |
| 👩‍🏫 Supervisor | Sara Ashraf |

---

## 👥 Team

<div align="center">

### 🏛️ BFCAI Team · DEPI Internship

| # | Name |
|:---:|:---|
| 1 | **شريف أيمن السيد عزب** |
| 2 | **سما داود محمد المشوخي** |
| 3 | **علي محمد حسن محمد** |
| 4 | **منة مجدي حسن احمد** |
| 5 | **روان باسم محمد عبدالستار** |

</div>

---

<div align="center">

**Made with 💚 by the BFCAI Team for the DEPI Internship**

*If this project helped you, give it a ⭐*

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12,20,24,30&height=120&section=footer" alt="footer" width="100%"/>

</div>

---

## 💬 Assistant

وضع رابع في التطبيق: **💬 المساعد**. بيرد بلغة المستخدم (عامية مصرية أو English)، والواجهة نفسها فاضلة عربي.
كمان في زرار **"اسأل المساعد عن المنتج ده"** تحت أي نتيجة، وبيفتح الشات وهو عارف المنتج.

## بيعمل إيه
| | |
|:--|:--|
| أسئلة من الداتا | أسعار، بدائل، "بيشتروا معاه إيه"، الباقات والعروض، مقارنة بين منتجات |
| سلة | "معايا 300 جنيه" أو "فطار مصري" ← سلة بالأسعار والباقات المطبّقة تلقائياً + كارت إجمالي |
| صورة | ارفع صورة جوه الشات؛ بتعدي على نفس `identify()`/`decide()` بتوع الكاميرا والرد بيبقى مبني على المنتج اللي اتعرفنا عليه |
| صوت | سجّل سؤالك (`st.audio_input`) ← Gemini بيحوّله لنص ← رد عادي. زرار 🔊 بيقرأ آخر رد (نطق المتصفح، من غير تكلفة API) |

## ازاي مضمون إنه مش بيألّف أسعار
الموديل مبيحسبش أي رقم بنفسه. كل سعر/إجمالي/باقة/نسبة بتيجي من أدوات في `chat_tools.py` (pandas على نفس الـ CSV):
`search_products` · `get_product` · `compare_products` · `find_deals` · `price_basket` · `suggest_basket`.
والباقات بتتطبق بس لو السلة فيها كل أصناف الباقة، بسعر العرض الحقيقي من `product_bundles.csv`.

## الملفات
- `chat_tools.py` — الأدوات (بدون Streamlit/Gemini، سهلة الاختبار)
- `ai.py` — الـ system prompt، استدعاء Gemini مع tool-calling، التفريغ الصوتي، fallback بين الموديلات
- `chat_ui.py` — واجهة الشات (فقاعات بإتجاه تلقائي RTL/LTR، كارت السلة، رفع صورة/صوت)

## إعدادات
- الموديلات: `RD_CHAT_MODELS="model-a,model-b"` (الأول الأساسي والتاني احتياطي). الافتراضي 6 موديلات احتياطية (شوف `ai.py`).
- الحد الأقصى: 40 رسالة للجلسة و800 حرف للرسالة (`MAX_USER_MSGS` / `MAX_CHARS` في `chat_ui.py`).
- نفس مفتاح `GEMINI_API_KEY` بتاع التطبيق، مفيش مفتاح تاني.

---

## 🚢 Deployment, limits and models

المفتاح بس هو `GEMINI_API_KEY`. مفيش حاجة تانية مطلوبة.

## 1) Streamlit Community Cloud (الأسهل)
1. ارفع المشروع على GitHub (من غير `gemini_key.txt`، وهو متحط في `.gitignore`).
2. share.streamlit.io ← New app ← اختار الريبو و`app.py`.
3. App settings ← Secrets ← حط:
   ```toml
   GEMINI_API_KEY = "your-key"
   ```
4. اختياري: متغيرات الحدود (تحت).

## 2) Docker (Render / Railway / Cloud Run / VPS)
```bash
docker build -t retail-deep .
docker run -p 8501:8501 -e GEMINI_API_KEY=your-key retail-deep
```
الصورة بتقرا `PORT` من البيئة (Cloud Run وRender بيحطوه تلقائياً)، وفيها healthcheck على `/_stcore/health`.

## الحدود اللي بتحمي المفتاح (`ai.py`)
كل طلب Gemini (رسالة شات، تفريغ صوت، تعرّف على صورة) بيتحسب. الحدود في الذاكرة لكل نسخة من السيرفر:

| متغير | الافتراضي | معناه |
|:--|:--|:--|
| `RD_GLOBAL_PER_MIN` | 30 | أقصى طلبات في الدقيقة لكل المستخدمين |
| `RD_DAILY_CAP` | 2000 | أقصى طلبات في اليوم |
| `RD_CLIENT_PER_HOUR` | 40 | أقصى طلبات لكل زائر في الساعة (بالـ IP لو متاح) |

كمان: 40 رسالة للجلسة و800 حرف للرسالة (`chat_ui.py`) وحد رفع الصور 8MB (`.streamlit/config.toml`).
لو شغّلت أكتر من نسخة من السيرفر، كل نسخة ليها عدّادها. ولو الـ quota في حساب Gemini نفسه صغير حط الأرقام أقل.

## متغيرات تانية
- `RD_CHAT_MODELS` و`RD_VISION_MODELS` (مفصولين بفاصلة، الأفضل الأول). الموديل اللي بيفشل بيتخطّى لفترة (404 ساعة، 429 دقيقة ونص، غيره 30 ثانية) وبعدين بيتجرب تاني.


## اختبارات
```bash
python -m unittest discover -s tests
```
