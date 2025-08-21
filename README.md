# Vainu Bot - Automated List Extraction with Selenium

## 📌 Overview
Vainu Bot is a Selenium-based Python automation tool that extracts contact data from the **Vainu web app**. It can automatically search for lists, extract contact information (**Contact, Title, Contact Info, Company**), and save results into a structured CSV file.

---

## 📂 Project Structure


vainu bot/
│── init.py
│── config.py # Project configuration (credentials, lists, settings)
│── cookies.json # Browser cookies (optional, for session persistence)
│── functions.py # Core bot logic and helper functions
│── main.py # Main entry point to run the bot
│── requirements.txt # Python dependencies
│── pycache/ # Auto-generated Python cache files


---

## ⚙️ Configuration (`config.py`)

Before running the bot, **update the following fields**:

- **Credentials**
```python
USERNAME = "your_email@example.com"
PASSWORD = "your_password"


List Names

LIST_NAMES = ["elmia (1).csv", "New List #73"]


ChromeDriver Path

LOCAL_CHROMEDRIVER_PATH = r"C:/User/chromedriver.exe"


Members per list

MEMBERS_PER_LIST = 2

🛠️ Requirements

You need to install the following software:

Python (3.10 or later)

Google Chrome (latest version)

ChromeDriver (matching your Chrome version)

Visual Studio Code (VS Code) (recommended editor)

pip (Python package manager, comes with Python)

💻 Installation Guide
🔹 Windows

Install Python

Download from python.org
.

During installation, check “Add Python to PATH”.

Verify installation:

python --version


Install Google Chrome

Download from google.com/chrome
.

Install ChromeDriver

Find Chrome version: open chrome://settings/help.

Download matching driver from ChromeDriver downloads
.

Extract and update the path in config.py.

Install VS Code

Download from code.visualstudio.com
.

🔹 macOS

Install Python

With Homebrew:

brew install python


Or download from python.org
.

Verify installation:

python3 --version


Install Google Chrome

Download from google.com/chrome
.

Install ChromeDriver

With Homebrew:

brew install chromedriver


Or download manually from ChromeDriver downloads
.

Install VS Code

Download from code.visualstudio.com
.

📦 Install Python Dependencies

1. Create Virtual Environment

Inside your project folder:

# Windows
python -m venv venv

# macOS/Linux
python3 -m venv venv

2. Activate Virtual Environment
# Windows PowerShell
.\venv\Scripts\activate

# macOS/Linux
source venv/bin/activate


You’ll see (venv) appear in the terminal prompt when it’s active.

3. Install Dependencies
pip install -r requirements.txt


requirements.txt

selenium>=4.0.0
webdriver-manager>=3.8.0
python-dotenv>=1.0.0   # optional if you use .env for credentials

▶️ Running the Bot

Open a terminal in the project folder:

cd "D:\selenium 2\vainu bot"


Activate the virtual environment:

# Windows
.\venv\Scripts\activate

# macOS/Linux
source venv/bin/activate


Run the project:

python main.py


(or python3 main.py on macOS/Linux)

Follow the on-screen instructions:

The bot logs in.

Selects list(s).

Prompts for manual filter setup (2 minutes).

Extracts contact data automatically.

Extracted data will be saved into a CSV file.

❓ Troubleshooting

ModuleNotFoundError: No module named 'selenium' → Run pip install -r requirements.txt inside your venv.

Chrome/Driver mismatch → Update ChromeDriver to match your Chrome version.

Bot can’t find elements → Re-check XPaths in functions.py.