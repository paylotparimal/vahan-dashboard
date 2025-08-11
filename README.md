# vahan-dashboard
# 🚗 VAHAN — Extracted Vehicle Registrations Dashboard

This is a **Streamlit web application** that displays vehicle registration statistics (vehicle type & manufacturer) from the **VAHAN portal**.  
It fetches and visualizes data in an interactive dashboard.

---

## 📌 Features
- 📊 Interactive dashboard using **Streamlit** and **Plotly**
- 📥 Data fetching using **Playwright** web scraping
- 📂 Supports **manual CSV upload** as fallback
- 🔍 View vehicle registrations by type & manufacturer
- 📈 Beautiful charts and graphs for insights

---

## 🗂️ Project Structure
vahan-dashboard/
│-- app.py # Main Streamlit dashboard code
│-- data_fetcher.py # Script to fetch data from VAHAN site
│-- requirements.txt # All Python dependencies
│-- vahan_extracted.csv # Data file (generated or uploaded)
│-- README.md # Project documentation

yaml
Copy code

---

## ⚙️ Installation & Setup

### 1️⃣ Clone the repository
```bash
git clone https://github.com/<your-username>/vahan-dashboard.git
cd vahan-dashboard
2️⃣ Create and activate virtual environment
bash
Copy code
python -m venv venv
venv\Scripts\activate   # For Windows
source venv/bin/activate  # For Mac/Linux
3️⃣ Install dependencies
bash
Copy code
pip install --upgrade pip
pip install -r requirements.txt
4️⃣ Install Playwright browsers
bash
Copy code
python -m playwright install
🚀 Running the Project
Option 1 — Fetch live data
bash
Copy code
python data_fetcher.py
streamlit run app.py
Option 2 — Upload CSV manually
Run:

bash
Copy code
streamlit run app.py
Use the "Browse files" button in the sidebar to upload your vahan_extracted.csv file.

📊 Example Output
The dashboard will show:

Total registrations per vehicle type

Top manufacturers

Interactive charts with filtering

🛠️ Tech Stack
Python 3.10+

Streamlit

Plotly Express

Playwright

🤝 Contributing
Pull requests are welcome!
