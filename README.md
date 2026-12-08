# WASLA 🌱
### AI-Powered Agricultural Supply Chain Intelligence Platform

**Connecting Farmers to Better Markets Through Artificial Intelligence**


**Author:**[ Mariam-203](https://github.com/Mariam-203)
<p align="center">
  <strong>Predict. Match. Optimize. Reduce Waste.</strong>
</p>

---

##  Overview

WASLA is an AI-powered agricultural supply chain intelligence platform designed to help small-scale farmers make smarter, more profitable selling decisions.

The platform combines machine learning, predictive analytics, and optimization techniques to connect farmers with suitable buyers while considering market prices, transportation expenses, and post-harvest losses.

Rather than functioning as a traditional agricultural marketplace, WASLA acts as a **decision intelligence system** that helps farmers understand when to sell, where to sell, and which buyer offers the highest expected net return.

Our initial focus is on addressing agricultural supply chain challenges in Egypt, where fragmented markets, unpredictable prices, inefficient transportation, and limited access to reliable demand information can significantly affect farmers' income.

## Problem Statement

Small-scale farmers in Egypt face several challenges throughout the agricultural supply chain:

- **Unpredictable Market Prices:** Farmers often lack reliable information about market trends and future price movements.
- **Fragmented Supply Chains:** Finding suitable buyers for available agricultural produce can be difficult.
- **Inefficient Transportation:** High transportation costs can reduce the profitability of selling to distant markets.
- **Post-Harvest Losses:** Poor storage, handling, and transportation conditions contribute to agricultural waste.
- **Limited Market Intelligence:** Farmers frequently make selling decisions without access to sufficient market and demand information.

These challenges affect farmers' profitability, increase costs for retailers, and contribute to unnecessary food waste.

##  Our Solution

WASLA transforms agricultural data into actionable recommendations through five interconnected capabilities.

### 1. AI-Based Crop Price Forecasting

Uses historical agricultural price data and machine learning models to identify market trends and estimate future crop prices.

**Key capabilities:**
- Historical price analysis.
- Short-term price forecasting.
- Market trend visualization.
- Forecast uncertainty indicators.
- Selling-time recommendations.

### 2. Intelligent Buyer Matching

Connects available agricultural produce with suitable buyers based on:

- Crop type and variety.
- Product quality and grade.
- Available quantity.
- Buyer demand.
- Geographic location.
- Delivery requirements.

The system ranks feasible buyer options to help farmers identify suitable selling opportunities.

### 3. Transportation Cost Optimization

Evaluates the economic impact of transporting agricultural products to different buyers and markets.

**Key capabilities:**
- Distance-based transportation cost estimation.
- Market destination comparison.
- Delivery feasibility assessment.
- Transportation cost per kilogram.

### 4. Post-Harvest Loss Prediction

Estimates the potential risk of agricultural spoilage based on available product and environmental information.

**Key capabilities:**
- Spoilage-risk estimation.
- Temperature and humidity analysis when available.
- Handling and storage considerations.
- Estimated saleable quantity.

### 5. Smart Selling Decision Engine

The core intelligence component of WASLA.

It combines price forecasts, buyer matching, transportation expenses, and estimated post-harvest losses to identify the most profitable feasible selling option.

**Core calculation:**

Expected Net Return = Expected Sale Revenue − Transportation Cost − Handling Cost − Expected Loss Cost

The system does not simply recommend the buyer offering the highest price. It considers the farmer's expected financial outcome after relevant costs and losses.

---

##  AI & Machine Learning Approach

WASLA follows a modular AI architecture, allowing each intelligence component to be developed and evaluated independently.

| Component | Proposed Techniques | Purpose |
|---|---|---|
| Price Forecasting | Seasonal Baselines, Scikit-learn, XGBoost | Predict crop price trends |
| Spoilage Prediction | Logistic Regression, Random Forest, XGBoost | Estimate spoilage risk |
| Buyer Matching | Rule-Based Filtering, Weighted Ranking | Identify suitable buyers |
| Transportation Analysis | Distance-Based Cost Estimation | Compare delivery expenses |
| Decision Optimization | Weighted Scoring / Optimization | Recommend the best selling option |

**Important:** Model selection depends on dataset availability, quality, and evaluation results. Advanced models will only be used when they provide a measurable improvement over simpler baselines.

## Dataset & Data Sources

WASLA follows a multi-source data strategy because no single public dataset covers all agricultural supply chain requirements.

| Dataset / Source | Application |
|---|---|
| [FAOSTAT](https://www.fao.org/faostat/) | Agricultural production, yield, and producer prices |
| [FAO FPMA](https://www.fao.org/prices/en) | Food price monitoring and market information |
| [WFP DataBridges](https://github.com/WFP-VAM/DataBridgesAPIClient) | Market information and price data access |
| [Mendeley Fruit Spoilage Dataset](https://data.mendeley.com/datasets/czz68d9fwj/1) | Spoilage prediction research and experimentation |
| [FAO Food Loss & Waste Database](https://www.fao.org/platform-food-loss-waste/flw-data) | Post-harvest loss research and benchmarking |
| [World Bank Climate Knowledge Portal](https://climateknowledgeportal.worldbank.org/) | Historical climate information |

### Data Strategy

The platform combines:

1. Historical agricultural price records.
2. Agricultural production and supply information.
3. Public spoilage-related datasets.
4. Buyer and retailer order records.
5. Geographic and transportation information.

Where real buyer orders or transportation records are unavailable, clearly labeled synthetic data and documented assumptions may be used for demonstration purposes.

**Data integrity:** Public observations, model predictions, estimates, and synthetic records must remain distinguishable throughout the system.

---

## System Architecture

WASLA follows a modular architecture that separates data processing, AI intelligence, backend services, and frontend interaction.

```text
                 WASLA PLATFORM
                       |
          +------------+------------+
          |                         |
     Farmer Interface          Buyer Interface
          |                         |
          +------------+------------+
                       |
                  FastAPI Backend
                       |
          +------------+------------+
          |            |            |
     Price AI      Buyer Match    Spoilage AI
          |            |            |
          +------------+------------+
                       |
             Smart Decision Engine
                       |
           Transportation & Cost Analysis
                       |
              Final Recommendation
                       |
                Database Layer
                       |
         Agricultural Data & Market Data
```

### Main System Components

| Layer | Technology | Responsibility |
|---|---|---|
| Data Processing | Python, Pandas, NumPy | Data cleaning and preparation |
| Machine Learning | Scikit-learn, XGBoost | Predictive intelligence |
| Backend | FastAPI | API development and integration |
| Database | PostgreSQL | Data storage and management |
| Frontend | React / Next.js or Streamlit | User interface |
| Optimization | Python / OR-Tools (if needed) | Decision and routing optimization |
| Deployment | Docker | Application deployment and environment management |

The final technology selection may be adjusted according to implementation time and available infrastructure.

---

##  How WASLA Works

The main user journey follows these steps:

**Step 1 — Submit Agricultural Produce**

The farmer enters:
- Crop type.
- Available quantity.
- Product grade.
- Harvest date.
- Farm location.

**Step 2 — Analyze Market Conditions**

WASLA processes available historical market data and generates a short-term price outlook.

**Step 3 — Identify Suitable Buyers**

The matching component filters and ranks potential buyers according to product and delivery requirements.

**Step 4 — Evaluate Transportation and Losses**

The system estimates transportation expenses and potential post-harvest losses.

**Step 5 — Generate the Best Recommendation**

The Smart Selling Decision Engine compares available options and presents the recommended selling opportunity.

**Step 6 — Explain the Recommendation**

The farmer receives:
- Recommended buyer or market.
- Expected selling price.
- Estimated transportation cost.
- Estimated loss cost.
- Expected net return.
- Reasons behind the recommendation.

---

## Model Evaluation

WASLA uses appropriate evaluation metrics for each machine learning component.

| Component | Evaluation Metrics |
|---|---|
| Price Forecasting | MAE, RMSE, sMAPE |
| Spoilage Classification | Precision, Recall, F1-score, PR-AUC |
| Shelf-Life Estimation | MAE |
| Buyer Matching | Precision@K, Recall@K |
| Decision Optimization | Net Return, Transportation Cost per kg |

### Evaluation Principles

- Use chronological train, validation, and test splits for price forecasting.
- Compare forecasting models against simple baselines.
- Avoid data leakage when preparing model features.
- Evaluate matching with clearly defined test scenarios.
- Disclose limitations when working with synthetic or controlled datasets.

---

## Project Roadmap

The initial development is organized into a four-day hackathon sprint.

| Day | Development Stage | Main Deliverables |
|---|---|---|
| Day 1 | Foundation & Data | Project setup, dataset preparation, EDA, API structure, UI planning |
| Day 2 | AI & Intelligence | Price forecasting, buyer matching, transportation cost calculation |
| Day 3 | Integration | Spoilage intelligence, frontend/backend integration, recommendation engine |
| Day 4 | Finalization | Testing, deployment, demo preparation, presentation |

### Development Priorities

**Must-have MVP:**
- Price trend analysis and forecasting.
- Buyer matching.
- Transportation cost estimation.
- Spoilage-risk estimation.
- Smart Selling Decision Engine.
- Farmer-facing dashboard.

**Future Enhancements:**
- Real-time market data integration.
- Advanced route optimization.
- Multi-crop and multi-market support.
- Weather-aware agricultural intelligence.
- Arabic conversational AI assistant.
- Direct integration with agricultural cooperatives and retailers.
- Real farmer and buyer transaction feedback.

---

## Team

WASLA is developed by a collaborative three-member team.

| Team Member | Main Responsibilities |
|---|---|
| **Mariam** | AI & Data Science, price forecasting, model evaluation, explainable AI |
| **Abdulrahman** | Backend Engineering, data pipelines, buyer matching, transportation and optimization APIs |
| **Demiana** | Product Development, frontend, user experience, spoilage intelligence, presentation |

All team members contribute to system integration, testing, and the final product.

---

## Expected Impact

WASLA aims to contribute to a more efficient and sustainable agricultural supply chain.

### Economic Impact
- Better-informed selling decisions.
- Improved expected farmer net returns.
- Reduced unnecessary transportation expenses.
- More efficient buyer-supplier connections.

### Environmental Impact
- Reduced potential post-harvest losses.
- Better utilization of available agricultural produce.
- More efficient transportation decisions.

### Social Impact
- Improved access to market intelligence for small-scale farmers.
- Stronger connections between farmers and retailers.
- More transparent agricultural market decisions.

### Sustainable Development Goals

WASLA aligns with the following United Nations Sustainable Development Goals:

- **SDG 2 – Zero Hunger:** Supporting agricultural productivity and food availability.
- **SDG 8 – Decent Work and Economic Growth:** Supporting farmers' economic opportunities.
- **SDG 9 – Industry, Innovation and Infrastructure:** Applying AI to agricultural supply chains.
- **SDG 12 – Responsible Consumption and Production:** Reducing food loss and waste.

---

## Getting Started

### Prerequisites

- Python 3.10+
- Git
- Node.js (if using the React frontend)
- PostgreSQL (if using the database-backed configuration)

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/WASLA.git

cd WASLA
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it:

**Windows:**

```powershell
.\venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file based on the project's environment configuration.

```env
DATABASE_URL=your_database_connection
API_HOST=127.0.0.1
API_PORT=8000
```

Do not commit credentials or API keys to GitHub.

### 5. Run the Backend

```bash
uvicorn main:app --reload
```

The API documentation will be available at:

```text
http://127.0.0.1:8000/docs
```

### 6. Run the Frontend

Follow the frontend-specific instructions in its directory once the frontend framework and scripts have been finalized.

**Note:** These are the intended setup steps. Exact paths, commands, and dependencies should be updated to match the final repository implementation.

---

## Suggested Repository Structure

```text
WASLA/
│
├── backend/
│   ├── main.py
│   ├── api/
│   ├── services/
│   └── schemas/
│
├── frontend/
│   ├── src/
│   ├── components/
│   └── pages/
│
├── ml/
│   ├── price_forecasting/
│   ├── spoilage_prediction/
│   ├── buyer_matching/
│   └── decision_engine/
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── sample/
│
├── notebooks/
│   ├── price_analysis.ipynb
│   ├── spoilage_analysis.ipynb
│   └── model_evaluation.ipynb
│
├── docs/
│   ├── architecture.md
│   └── datasets.md
│
├── tests/
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

This is the proposed structure; folders should be created as their components are implemented.

---

## Current Scope & Limitations

The initial WASLA prototype is designed to demonstrate the feasibility of AI-driven agricultural decision support.

The accuracy and reliability of its recommendations depend on the availability and quality of historical market data, buyer information, transportation estimates, and spoilage observations.

In the initial prototype:

- Some buyer orders may be simulated.
- Transportation expenses may rely on configurable assumptions.
- Spoilage estimates may be based on controlled public datasets or documented rules.
- Forecasts are estimates, not guaranteed future market prices.

Real-world validation will require collaboration with farmers, wholesalers, retailers, and agricultural cooperatives in Egypt.

---

## Future Vision

Our long-term vision is to develop WASLA into an intelligent agricultural supply chain ecosystem that enables farmers, buyers, and logistics providers to make coordinated, data-driven decisions.

By transforming fragmented agricultural information into actionable intelligence, WASLA aims to make agricultural trade more profitable, transparent, and sustainable.

---

## License

This project is currently under development.

A suitable open-source license will be selected before public distribution. Third-party datasets remain subject to their respective licenses and usage terms.

---

<p align="center">
  <strong>WASLA 🌱</strong><br/>
  Connecting Agriculture. Empowering Farmers. Reducing Waste.
</p>


## Price Forecasting API (AI integration)

- `GET /forecast?horizon=3` returns the AI workstream's schema-v1 forecast payload.
- Supported horizon: 1 to 6 months.
- The model artifact, monthly processed history, preprocessing module, forecasting module and JSON schema are stored under `backend/ai_forecasting/`.
- Install dependencies with `pip install -r requirements.txt`. The saved model was created with scikit-learn 1.9.1, so the requirements pin that version to avoid model deserialization version warnings.
- The bundled historical series ends in December 2025. Until the team refreshes the data and retrains the model, the API returns an explicit stale-data warning. Do not present its forecast months as future/current predictions.
- Source series metadata: Egypt, Tomatoes, National Average, RETAIL, EGP/Kg. This is a historical public-data retail outlook, not a farmgate quote or a buyer offer.
- Do not feed this retail forecast into buyer net-return calculations. Buyer matching and net return continue to use the buyer's listed offer price. The two price bases are different and must remain separate.

Run tests:
```
python -m pytest -v
```
