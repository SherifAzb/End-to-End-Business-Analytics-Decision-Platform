<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0F766E&height=230&section=header&text=Retail%20Intelligence&fontSize=54&fontColor=ffffff&fontAlignY=38&desc=Market%20Basket%20Analysis%20Platform&descSize=22&descAlignY=60" width="100%" alt="Retail Intelligence"/>

<a href="https://github.com/SherifAzb/End-to-End-Business-Analytics-Decision-Platform">
<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&duration=3000&pause=900&color=4F46E5&center=true&vCenter=true&width=820&lines=From+supermarket+receipts+to+customer+segments;Apriori+rules+that+show+what+is+bought+together;A+shopping+assistant+that+reads+photos+and+chats+in+Arabic+and+English" alt="typing"/>
</a>

<br/>

![Python](https://img.shields.io/badge/Python-0F766E?style=flat-square&logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-0EA5A4?style=flat-square&logo=scikitlearn&logoColor=white)
![mlxtend](https://img.shields.io/badge/mlxtend-4F46E5?style=flat-square)
![Streamlit](https://img.shields.io/badge/Streamlit-6366F1?style=flat-square&logo=streamlit&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-8B5CF6?style=flat-square&logo=googlegemini&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-F59E0B?style=flat-square&logo=powerbi&logoColor=black)
![DEPI](https://img.shields.io/badge/DEPI-Digital%20Egypt%20Pioneers-F59E0B?style=flat-square)
![BFCAI](https://img.shields.io/badge/Made%20by-BFCAI%20Team-0EA5E9?style=flat-square)
![Last commit](https://img.shields.io/github/last-commit/SherifAzb/End-to-End-Business-Analytics-Decision-Platform?style=flat-square&color=0F766E)

[Overview](#overview) · [Data](#the-data) · [Segmentation](#customer-segments) · [Basket rules](#market-basket-rules) · [RetailDeep](#retaildeep) · [Architecture](#how-it-fits-together) · [Run it](#run-it) · [Team](#-team)

</div>

---

## Overview

A supermarket has years of receipts and few answers. This project reads **814,929 transaction lines** from 136,452 invoices and answers four plain questions:

| Question | What we built | Where |
|:--|:--|:--|
| Who are our customers? | RFM features and K-Means, 8 named segments | `ML/Final.ipynb` |
| What is bought together? | Apriori frequent itemsets and association rules | `ML/Final.ipynb` |
| What should a shopper be offered? | Suggestions, bundles and offers in an app | `deep18/`, [retail-deep](https://github.com/SherifAzb/retail-deep) |
| How do we look at it all? | EDA notebooks and a Power BI dashboard | `EDA/`, `Analysis/` |

<table>
<tr>
<td align="center"><b>814,929</b><br/><sub>transaction lines</sub></td>
<td align="center"><b>136,452</b><br/><sub>invoices</sub></td>
<td align="center"><b>7,000</b><br/><sub>customers</sub></td>
<td align="center"><b>133</b><br/><sub>products</sub></td>
<td align="center"><b>25</b><br/><sub>stores</sub></td>
<td align="center"><b>75.1M</b><br/><sub>revenue</sub></td>
<td align="center"><b>20.1M</b><br/><sub>profit</sub></td>
</tr>
</table>

<p align="center"><img src="docs/depi_infographic_v5.png" alt="Project infographic" width="100%"/></p>

> Everything on this page comes from the notebooks and code in this repository, or from the linked RetailDeep repository.

---

## The data

Retail Data from Kaggle by [`tawfiqakram`](https://www.kaggle.com/datasets/tawfiqakram/retail-data). Supermarket transactions from 1 January 2024 to 31 December 2025, in four tables.

| Table | Main fields |
|:--|:--|
| transactions | line, invoice, customer, date, product, quantity, price, discount, store, payment method, channel |
| customers | city, age group, gender, join date, loyalty member, preferred payment |
| products | name, category, brand, cost and list price, perishable flag |
| stores | name, city, area, region, size class, opening date |

<details>
<summary><b>Numbers from the EDA notebook</b></summary>

| Measure | Value |
|:--|--:|
| Revenue after discounts | 75,143,797 |
| Profit | 20,102,542 (margin 26.8%) |
| Discount share of gross sales | 3.4% |
| Average invoice | 551 (median 456) |
| Lines and items per invoice | 6.0 and 12.7 |
| Product categories | 13 |
| Revenue 2024 / 2025 | 37.69M / 37.46M |

`EDA/EDA.ipynb` also checks missing values, duplicates and orphan product ids, looks at product concentration, channels, payment methods, customer spend (top 10% and 20%), customers who bought once or went quiet for 90 and 180 days, and product pairs by support and lift.

</details>

---

## Customer segments

`ML/Final.ipynb`

1. Build Recency (days since last purchase), Frequency (distinct invoices) and Monetary (sum of cost price) per customer.
2. Apply `log1p` and `StandardScaler`.
3. Check K with the elbow method.
4. Fit **K-Means, K = 8** (`random_state=42`, `n_init=10`) and view it in 2D with PCA.

```mermaid
pie showData
    title Customers per segment
    "Loyal" : 1335
    "Valuable" : 1049
    "At Risk" : 1026
    "Potential Loyal" : 979
    "Hibernating" : 864
    "Champions" : 764
    "Recent High Spenders" : 700
    "Lost" : 283
```

| Cluster | Segment | Customers |
|:--:|:--|--:|
| 0 | Recent High Spenders | 700 |
| 1 | Valuable Customers | 1,049 |
| 2 | At Risk Customers | 1,026 |
| 3 | Champions | 764 |
| 4 | Hibernating Customers | 864 |
| 5 | Lost Customers | 283 |
| 6 | Loyal Customers | 1,335 |
| 7 | Potential Loyal Customers | 979 |

`EDA/Analysis_After_ML.ipynb` and `Analysis/insights and visualization.ipynb` then profile each segment (age group, category, month, last quarter, store size).

---

## Market basket rules

`ML/Final.ipynb`, with `mlxtend`.

1. One basket per invoice, products as 0/1 columns.
2. **Apriori** with `min_support = 0.01` finds 157 frequent itemsets.
3. `association_rules` with confidence of at least 0.3, sorted by lift.

| Basket | Support |
|:--|--:|
| Baladi Bread + Eggs + Milk | 8.0% |
| Cooking Oil + Rice + Chicken | 5.4% |
| Tomato Sauce + Pasta | 4.9% |
| Diapers + Baby Wipes | 3.0% |
| Shampoo + Hair Conditioner | 2.3% |
| Dish Soap + Sponges | 1.9% |

Support is the share of invoices that contain the basket. The suggestions, bundles and offers that RetailDeep shows are saved as CSV files (`product_recommendations.csv`, `product_bundles.csv`, `product_offers.csv`).

---

## RetailDeep

A Streamlit app with an Arabic right-to-left interface. Live app: [https://retail-deep-dtsqqqgs7tjwhargz4cccz.streamlit.app/](https://retail-deep-dtsqqqgs7tjwhargz4cccz.streamlit.app/).
Code: `deep18/` here, newest version in the [retail-deep](https://github.com/SherifAzb/retail-deep) repository.

| Mode | What happens |
|:--|:--|
| Pick from a list | Choose a category and a product. No API call. |
| Camera | Photograph a product. Gemini Vision matches it to the catalogue. |
| Upload | Same matching from a saved photo. |
| Assistant | Chat in Arabic or English. Text, a photo or a voice question. (retail-deep repository) |

After a product is chosen the app shows what is bought together (rule confidence of at least 0.20), bundles with regular price, offer price and discount, a just-for-you offer when no bundle exists, and the product's rank in its category with alternatives.

<details>
<summary><b>How recognition and the assistant work</b></summary>

- The vision model returns a catalogue product, a confidence score and a bounding box. A fast Gemini model runs first, a stronger one is the fallback, and anything under 0.5 confidence is not shown as a match. Results are cached for one hour.
- The assistant uses Gemini with tool calling. Prices, totals, bundles and percentages come from tools that read the CSV files, so the model does not make numbers up. Usage limits protect the API quota. See `README_CHAT.md` in the retail-deep repository.

</details>

---

## Power BI dashboard

The team also built a Power BI dashboard on this data. The Power BI file is not stored in this repository.

| Page | Focus |
|:--|:--|
| Executive Overview | Overall retail performance |
| Customer Segments | Customer segments |
| Products | Product performance |
| Stores | Store performance |
| Discounts | Discount behaviour |

---

## How it fits together

```mermaid
flowchart LR
    A[Raw CSV tables] --> B[Cleaning checks and EDA]
    B --> C[RFM features] --> D[K-Means, K = 8] --> G[Segment analysis]
    B --> E[Invoice x product matrix] --> F[Apriori rules] --> H[Suggestions, bundles, offers]
    H --> I[RetailDeep app]
    J[Gemini Vision] --> I
    K[Gemini assistant with data tools] --> I
    B --> L[Power BI dashboard]
    D --> L
```

**Stack:** Python, pandas, NumPy, scikit-learn, mlxtend, matplotlib, seaborn, Plotly, Jupyter, Streamlit, google-genai, Pillow, Pydantic, Power BI, Git and GitHub.

---

## Repository map

```text
.
├── EDA/        EDA.ipynb, Analysis_After_ML.ipynb, EDA write-up (PDF)
├── ML/         Final.ipynb  (RFM, K-Means, Apriori)
├── Analysis/   insights and visualization.ipynb
├── deep18/     RetailDeep app, catalogue and suggestion CSVs
├── deep(16-11)/  earlier RetailDeep snapshot
└── docs/       planning document and presentation (PDF)
```

---

## Run it

```bash
git clone https://github.com/SherifAzb/End-to-End-Business-Analytics-Decision-Platform.git
cd End-to-End-Business-Analytics-Decision-Platform
pip install pandas numpy scikit-learn mlxtend matplotlib seaborn plotly jupyter
```

Open the notebooks in this order: `EDA/EDA.ipynb`, `ML/Final.ipynb`, `EDA/Analysis_After_ML.ipynb`, `Analysis/insights and visualization.ipynb`. They read the cleaned CSV files from a local folder, so change the paths at the top of each notebook.

```bash
cd deep18
pip install -r requirements.txt
streamlit run app.py
```

Picking a product from the list needs no key. Camera and upload recognition need a `GEMINI_API_KEY`. Never commit keys to GitHub.

---

## Scope

Built: EDA, RFM segmentation, Apriori rules, the RetailDeep app and assistant, the Power BI dashboard. Not part of this project: a trained recommendation model, a SQL database, and recommendation accuracy metrics such as Hit@K.

Only anonymised identifiers are used. Photos sent to the app are processed by Google Gemini under the provider's policies.

| | |
|:--|:--|
| Dataset | [Retail Data on Kaggle](https://www.kaggle.com/datasets/tawfiqakram/retail-data) |
| Program | DEPI, Digital Egypt Pioneers Initiative |
| Supervisor | Sara Ashraf |

---

## 👥 Team

<div align="center">

### 🏛️ BFCAI Team · DEPI Data Scientist Track

| # | Team Member |
|:---:|:---|
| 1 | **شريف أيمن السيد عزب** |
| 2 | **سما داود محمد المشوخي** |
| 3 | **علي محمد حسن محمد** |
| 4 | **منة مجدي حسن احمد** |
| 5 | **روان باسم محمد عبدالستار** |

</div>

---

<div align="center">

**Built with 💚 by the BFCAI Team for the DEPI Internship**

*Turning Retail Data into Intelligent Decisions.*

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12,20,24,30&height=120&section=footer" width="100%" alt="Footer"/>

</div>

