import streamlit as st
import matplotlib.pyplot as plt
from calculator import calculate_emi
import fitz
import io
import pytesseract
from PIL import Image
import re
import pandas as pd

import ollama

import requests
# =====================================
# EMI SHIELD - FASTAPI CONNECTION
# =====================================

API_BASE_URL = "https://emi-shield-backend.onrender.com"

def get_auth_headers():
    token = st.session_state.get("access_token", "")
    return {
        "Authorization": f"Bearer {token}"
    }
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def extract_text_from_image(image):
    text = pytesseract.image_to_string(image)
    return text

st.set_page_config(
    page_title="EMI Shield | Smart Loan Analyzer",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================
# EMI SHIELD - LOGIN SESSION
# =====================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "user_role" not in st.session_state:
    st.session_state.user_role = ""

if "access_token" not in st.session_state:
    st.session_state.access_token = ""

if "auth_page" not in st.session_state:
    st.session_state.auth_page = "Login"

# =====================================
# LOGIN AND REGISTRATION
# =====================================

# ==========================================
# EMI SHIELD - CLEAN LOGIN & REGISTER SYSTEM
# ==========================================

if not st.session_state.logged_in:

    st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(135deg, #081426, #102A4C);
    }
    div[data-testid="stTabs"] button {
        font-weight: 700;
        font-size: 16px;
    }
    div[data-testid="stTextInput"] input {
        border-radius: 10px;
        min-height: 45px;
    }
    div[data-testid="stButton"] button {
        border-radius: 10px;
        min-height: 48px;
        font-weight: 700;
    }
    </style>
    """, unsafe_allow_html=True)

    st.title("🛡️ EMI SHIELD")
    st.caption("SMART LOAN ANALYSIS PLATFORM")

    st.write("")

    login_tab, register_tab = st.tabs(["🔐 Login", "📝 Register"])

    # ==========================================
    # LOGIN TAB
    # ==========================================

    with login_tab:

        left_col, right_col = st.columns([1, 1])

        with left_col:

            st.markdown("## Welcome Back")
            st.write("Sign in to access your EMI SHIELD account.")

            st.info(
                "Compare loan offers, understand hidden charges, "
                "and make smarter borrowing decisions."
            )

            st.write("🛡️ Your financial decisions deserve clarity.")

        with right_col:

            st.subheader("Login to your account")

            login_username = st.text_input(
                "Username",
                key="login_username"
            )

            login_password = st.text_input(
                "Password",
                type="password",
                key="login_password"
            )

            if st.button("Login", use_container_width=True):

                if not login_username or not login_password:

                    st.warning("Please enter username and password.")

                else:

                    try:

                        response = requests.post(
                            f"{API_BASE_URL}/login",
                            json={
                                "username": login_username,
                                "password": login_password
                            },
                            timeout=15
                        )

                        if response.status_code == 200:

                            data = response.json()

                            st.session_state.logged_in = True
                            st.session_state.username = data["username"]
                            st.session_state.user_role = data["role"]
                            st.session_state.access_token = data["access_token"]

                            st.success("Login successful!")
                            st.rerun()

                        else:

                            try:
                                error_data = response.json()
                                st.error(
                                    error_data.get(
                                        "detail",
                                        "Login failed."
                                    )
                                )

                            except ValueError:
                                st.error("Login failed. Please try again.")

                    except requests.exceptions.RequestException as e:

                        st.error(
                            "Could not connect to the backend. "
                            "Please check whether the backend is running."
                        )

    # ==========================================
    # REGISTER TAB
    # ==========================================

    with register_tab:

        st.subheader("Create Your Account")

        reg_username = st.text_input(
            "Choose Username",
            key="reg_username"
        )

        reg_email = st.text_input(
            "Email Address",
            key="reg_email"
        )

        reg_password = st.text_input(
            "Create Password",
            type="password",
            key="reg_password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_password"
        )

        if st.button("Register", use_container_width=True):

            if not reg_username or not reg_email or not reg_password:

                st.warning("Please fill in all fields.")

            elif reg_password != confirm_password:

                st.error("Passwords do not match.")

            else:

                try:

                    response = requests.post(
                        f"{API_BASE_URL}/register",
                        json={
                            "username": reg_username,
                            "email": reg_email,
                            "password": reg_password
                        },
                        timeout=15
                    )

                    if response.status_code in (200, 201):

                        st.success(
                            "Registration successful! Please log in."
                        )

                    else:

                        try:
                            error_data = response.json()
                            st.error(
                                error_data.get(
                                    "detail",
                                    "Registration failed."
                                )
                            )

                        except ValueError:
                            st.error("Registration failed.")

                except requests.exceptions.RequestException:

                    st.error("Could not connect to the backend.")

    # Prevent dashboard from opening before login
    st.stop()

# =====================================
# ROLE-BASED DASHBOARD
# =====================================

if st.session_state.user_role == "admin":

    st.title("🛡️ EMI SHIELD - Admin Dashboard")

    st.info(
        f"Welcome, Administrator {st.session_state.username}!"
    )

else:

    st.caption("USER DASHBOARD")

    st.info(
        f"Welcome, {st.session_state.username}!"
    )


# OCR function to extract text from loan documents

def extract_text_from_upload(uploaded_file):

    file_bytes = uploaded_file.getvalue()

    if uploaded_file.name.lower().endswith(".pdf"):
        
                
        pdf = fitz.open(
            stream=file_bytes,
            filetype="pdf"
        )

        extracted_text = ""

        for page in pdf:
            text = page.get_text()

            if text.strip():
                extracted_text += text + "\n"

            else:
                pix = page.get_pixmap(
                    matrix=fitz.Matrix(2, 2)
                )

                image = Image.open(
                    io.BytesIO(pix.tobytes("png"))
                )
                ocr_text=pytesseract.image_to_string(image)

                extracted_text += ocr_text + "\n"
                pdf.close()

        return extracted_text

    else:
        image = Image.open(io.BytesIO(file_bytes))
        extracted_text = pytesseract.image_to_string(image)
        return extracted_text
        # Extract important financial details


def extract_loan_details(text):
    # Normalize text before searching
    text = text.replace("\u20b9", "Rs.")
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\s+", " ", text)


def extract_loan_details(text):
    # Normalize text before searching
    text = text.replace("\u20b9", "Rs.")
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\s+", " ", text)


     
    patterns = {
    "Loan Amount": [
    r"(?:loan amount requested|loan amount|principal loan amount|principal amount|sanctioned amount|amount financed)\s*[:\-]?\s*(?:₹|I|Rs\.?|INR)?\s*([\d,]+(?:\.\d+)?)"
    ],
    "Interest Rate": [
        r"(?:annual interest rate|interest rate|rate of interest|roi)\s*[:\-]?\s*([\d.]+)\s*(?:%|percent|p\.a\.)"
    ],

    "Monthly EMI": [
        r"(?:indicative monthly emi|monthly emi|emi amount|emi)\s*[:\-]?\s*(?:₹|I|Rs\.?|INR)?\s*([\d,]+(?:\.\d+)?)"
    ],

    "Processing Fee": [
        r"(?:processing fee amount|processing fee|processing charges)\s*[:\-]?\s*(?:₹|I|Rs\.?|INR)?\s*([\d,]+(?:\.\d+)?)"
    ],

    "Other Charges": [
        r"(?:other charges|additional charges|documentation fee amount|documentation fee|documentation charges)\s*[:\-]?\s*(?:₹|I|Rs\.?|INR)?\s*([\d,]+(?:\.\d+)?)"
    ]
}

    results = {}

    for field, regex_list in patterns.items():
        results[field] = "Not found"

        for pattern in regex_list:
            match = re.search(pattern, text, re.IGNORECASE)

            if match:
                try:
                    results[field] = float(
                        match.group(1).replace(",", "")
                    )
                    break
                except ValueError:
                    pass

    return results

    for field, regex_list in patterns.items():
        results[field] = "Not found"

        for pattern in regex_list:
            match = re.search(pattern, text, re.IGNORECASE)

            if match:
                try:
                    results[field] = float(
                        match.group(1).replace(",", "")
                    )
                    break
                except ValueError:
                    pass

    return results


def detect_additional_charges(text):

    text = text.replace("\u20b9", "Rs.")
    text = text.replace("\xa0", " ")

    results = []
    total_charges = 0.0

    charge_patterns = {
        "Processing Fee": r"processing fee amount|processing fee|processing charges",
        "GST": r"gst on processing fee|gst on documentation fee|gst amount|goods and services tax",
        "Insurance": r"insurance premium|insurance charges|insurance",
        "Documentation Fee": r"documentation fee amount|documentation fee|documentation charges|document charges",
        "Late Payment Penalty": r"late payment penalty|late payment charges|overdue charges",
        "Foreclosure Charges": r"foreclosure charges|prepayment charges",
        "Other Charges": r"other charges"
    }

    # Extract currency values from each line
    amount_pattern = r"(?:rs\.?|inr)?\s*([\d,]+(?:\.\d{1,2})?)"

    for line in text.splitlines():

        clean_line = re.sub(r"\s+", " ", line).strip()

        if not clean_line:
            continue

        # Don't count percentage rates as monetary charges
        if "%" in clean_line or "percent" in clean_line.lower():
            continue

        for charge_name, pattern in charge_patterns.items():

            if re.search(pattern, clean_line, re.IGNORECASE):

                # Don't count summary totals again
                if re.search(
                    r"total additional charges|total upfront fees|total charges",
                    clean_line,
                    re.IGNORECASE
                ):
                    continue

                amount_match = re.search(
                    amount_pattern,
                    clean_line,
                    re.IGNORECASE
                )

                if amount_match:

                    try:
                        amount = float(
                            amount_match.group(1).replace(",", "")
                        )

                        results.append({
                            "Charge": charge_name,
                            "Amount": amount,
                            "Source": clean_line
                        })

                        total_charges += amount

                    except ValueError:
                        pass

                break

    return results, total_charges


# ==========================================
# EMI SHIELD - CLOUD AI CONNECTION (GROQ)
# ==========================================

def cloud_ai(prompt):
    """Send a prompt to Groq Cloud AI."""

    api_key = st.secrets.get("GROQ_API_KEY")

    if not api_key:
        return "AI Error: GROQ_API_KEY is missing from Streamlit Secrets."

    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
    "model": "openai/gpt-oss-120b",
    "messages": [
        {"role": "user", "content": prompt}
    ],
    "temperature": 0.2,
},
            timeout=60,
        )

        if response.status_code != 200:
          return f"Groq API Error ({response.status_code}): {response.text}"
        data = response.json()

        return data["choices"][0]["message"]["content"]

    except Exception as e:
        return f"AI analysis failed: {e}"


def analyze_loan_offer(extracted_text):

    if not extracted_text or not extracted_text.strip():
        return "No loan document text was extracted."

    prompt = f"""
You are an expert loan offer analyzer.

Analyze the following loan document.

Identify:
1. Loan amount
2. Interest rate
3. Monthly EMI
4. Processing fees
5. Hidden charges
6. Risky clauses
7. Important warnings
8. Overall Loan Risk Assessment

For the Loan Risk Assessment:
- Classify the loan risk as Low, Moderate, or High.
- Explain the reasons for the risk classification.
- Identify expensive fees and penalties.
- Highlight unfavorable loan conditions.
- Mention missing or unclear information.
- Suggest questions the borrower should ask the lender.

Use only information supported by the loan document.
Do not invent charges or loan conditions.
Clearly distinguish document facts from your assessment.
Explain everything in simple language.

Loan Document:
{extracted_text}
"""

    return cloud_ai(prompt)


# ==========================================
# EMI SHIELD - AI LOAN RECOMMENDATION
# ==========================================

def ai_loan_recommendation(loan1_analysis, loan2_analysis):

    prompt = f"""
You are an expert loan comparison assistant.

Compare these two loan analyses.

===== LOAN 1 =====
{loan1_analysis}

===== LOAN 2 =====
{loan2_analysis}

Recommend which loan appears better.

Consider:
- Interest rate
- Monthly EMI
- Processing fees
- Additional charges
- Hidden charges
- Penalties
- Risky clauses
- Important warnings
- Overall risk

Use ONLY the information provided.
Do not invent missing information.

Give your answer in this format:

🏆 RECOMMENDED LOAN:
Loan 1 / Loan 2 / Cannot determine

💰 COST COMPARISON:
Explain which loan appears cheaper.

⚠️ RISK COMPARISON:
Explain which loan appears less risky.

📌 KEY REASONS:
Give 3-5 important reasons.

❓ IMPORTANT THINGS TO CHECK:
Mention missing information the borrower should verify.

FINAL VERDICT:
Give a short explanation.
"""

    return cloud_ai(prompt)
    

st.title("🛡️ EMI SHIELD")


st.markdown("""

<style>

/* EMI SHIELD - PREMIUM FINTECH THEME */

.stApp {
    background-color: #F4F7FC;
    color: #172B4D;
    font-family: "Segoe UI", sans-serif;
}

h1 {
    color: #12305A !important;
    font-weight: 800 !important;
}

h2, h3 {
    color: #173B67 !important;
    font-weight: 700 !important;

/* Streamlit input labels */
div[data-testid="stWidgetLabel"] p,
.stNumberInput label,
.stTextInput label,
.stSelectbox label,
.stFileUploader label {
    color: #173B67 !important;
    font-weight: 700 !important;
    font-size: 15px !important;
}

/* General text visibility */
.stMarkdown p {
    color: #263D5A;
}

}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #102747;
}

section[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
}

section[data-testid="stSidebar"] a {
    display: block;
    padding: 10px 12px;
    border-radius: 8px;
    text-decoration: none;
    font-weight: 600;
}

section[data-testid="stSidebar"] a:hover {
    background-color: #244A78;
}

/* Metric cards */
div[data-testid="stMetric"] {
    background: #FFFFFF;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #E1E8F0;
    box-shadow: 0 3px 12px rgba(20, 50, 90, 0.06);
}

/* Buttons */
.stButton > button {
    background-color: #1769AA;
    color: white;
    border: none;
    border-radius: 9px;
    padding: 10px 20px;
    font-weight: 700;
    transition: 0.2s ease;
}

.stButton > button:hover {
    background-color: #0E4F86;
    color: white;
    border: none;
}

/* Input fields */
.stNumberInput input,
.stTextInput input {
    border-radius: 8px;
}

/* Section separators */
hr {
    border-color: #DCE5F0;
}

/* Alerts */
div[data-testid="stAlert"] {
    border-radius: 10px;
}

/* FIX: Make ALL widget labels clearly visible */

div[data-testid="stWidgetLabel"],
div[data-testid="stWidgetLabel"] *,
div[data-testid="stWidgetLabel"] p,
div[data-testid="stFileUploader"] label,
div[data-testid="stFileUploader"] label *,
.stNumberInput label,
.stTextInput label,
.stSelectbox label {
    color: #173B67 !important;
    font-weight: 700 !important;
    opacity: 1 !important;
}

/* Improve input box readability */
div[data-baseweb="input"] input {
    background-color: #FFFFFF !important;
    color: #172B4D !important;
}

/* Improve number input appearance */
div[data-testid="stNumberInput"] {
    color: #172B4D !important;
}

/* =====================================
   EMI SHIELD - TEXT VISIBILITY FIX
   ===================================== */

/* All widget labels */
.stApp label,
.stApp label p,
.stApp [data-testid="stWidgetLabel"],
.stApp [data-testid="stWidgetLabel"] p {
    color: #173B67 !important;
    font-weight: 700 !important;
    opacity: 1 !important;
}

/* Metric cards: Risk Score, EMI, Total Interest */
div[data-testid="stMetricLabel"],
div[data-testid="stMetricLabel"] *,
div[data-testid="stMetricValue"],
div[data-testid="stMetricValue"] *,
div[data-testid="stMetricDelta"] {
    color: #173B67 !important;
    opacity: 1 !important;
}

div[data-testid="stMetric"] {
    background-color: #FFFFFF !important;
}

/* Comparison tables */
div[data-testid="stDataFrame"],
div[data-testid="stTable"] {
    color: #172B4D !important;
}

div[data-testid="stDataFrame"] *,
div[data-testid="stTable"] * {
    color: #172B4D !important;
}

/* Text areas and extracted document text */
div[data-testid="stTextArea"] label,
div[data-testid="stTextArea"] label p {
    color: #173B67 !important;
}

div[data-testid="stTextArea"] textarea {
    background-color: #FFFFFF !important;
    color: #172B4D !important;
    border: 1px solid #CBD5E1 !important;
}

/* Expanders */
div[data-testid="stExpander"] summary,
div[data-testid="stExpander"] summary p {
    color: #173B67 !important;
    font-weight: 700 !important;
}

/* Normal application text */
.stApp p,
.stApp span {
    opacity: 1;
}

/* EMI SHIELD - FILE UPLOAD BUTTON FIX */

/* Upload area */
div[data-testid="stFileUploader"] section {
    background-color: #FFFFFF !important;
    border: 2px dashed #A9BED8 !important;
    border-radius: 12px !important;
}

/* Upload button */
div[data-testid="stFileUploader"] button {
    background-color: #1769AA !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
}

/* Upload button text and icon */
div[data-testid="stFileUploader"] button *,
div[data-testid="stFileUploader"] button span {
    color: #FFFFFF !important;
}

/* Hover effect */
div[data-testid="stFileUploader"] button:hover {
    background-color: #0E4F86 !important;
    color: #FFFFFF !important;
}

/* File information */
div[data-testid="stFileUploader"] section span {
    color: #263D5A !important;
}


</style>
""", unsafe_allow_html=True)



    





 




# =====================================
# FUNCTIONAL SIDEBAR NAVIGATION
# =====================================

st.sidebar.title("🛡️ EMI SHIELD")

# =====================================
# USER SESSION & LOGOUT
# =====================================

st.sidebar.success(
    f"Logged in: {st.session_state.username}"
)

st.sidebar.caption(
    f"Role: {st.session_state.user_role}"
)

if st.sidebar.button("🚪 Logout", use_container_width=True):

    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.user_role = ""
    st.session_state.access_token = ""

    st.rerun()
with st.sidebar.expander("🔐 Change Password"):

    with st.form("change_password_form"):

        current_password = st.text_input(
            "Current Password",
            type="password"
        )

        new_password = st.text_input(
            "New Password",
            type="password"
        )

        confirm_password = st.text_input(
            "Confirm New Password",
            type="password"
        )

        change_submitted = st.form_submit_button(
            "Update Password"
        )

    if change_submitted:

        if len(new_password) < 8 or len(new_password) > 128:
            st.sidebar.error(
                "Password must contain 8-128 characters."
            )

        elif new_password != confirm_password:
            st.sidebar.error(
                "New passwords do not match."
            )

        else:
            try:
                response = requests.post(
                    f"{API_BASE_URL}/change-password",
                    json={
                        "current_password": current_password,
                        "new_password": new_password
                    },
                    headers=get_auth_headers(),
                    timeout=10
                )

                if response.status_code == 200:
                    st.sidebar.success(
                        "Password changed successfully!"
                    )
                else:
                    st.sidebar.error(
                        response.json().get(
                            "detail",
                            "Password change failed."
                        )
                    )

            except requests.exceptions.RequestException:
                st.sidebar.error(
                    "Could not connect to backend."
                )

st.sidebar.divider()

st.sidebar.write("Loan Analysis Platform")

st.sidebar.divider()

st.sidebar.markdown(
    "[🏠 Home](#home)"
)

st.sidebar.markdown(
    "[📊 Loan Comparison](#loan-comparison)"
)

st.sidebar.markdown(
    "[🛡️ Risk Analysis](#risk-analysis)"
)

st.sidebar.markdown(
    "[🤖 AI Recommendation](#ai-recommendation)"
)

st.sidebar.markdown(
    "[📈 Reports & Charts](#reports-charts)"
)

st.sidebar.divider()

st.sidebar.caption(
    "EMI Shield | Smart Loan Analysis"
)
# =====================================
# BACKEND CONNECTION TEST
# =====================================

if st.sidebar.button("🔌 Test Backend Connection"):

    try:
        response = requests.get(
            f"{API_BASE_URL}/health",
            timeout=5
        )

        response.raise_for_status()

        st.sidebar.success(
            "Backend connected successfully!"
        )

        st.sidebar.code(response.text)

    except requests.exceptions.RequestException as e:

        st.sidebar.error(
            f"Backend connection failed: {e}"
        )

st.markdown('<div id="loan-comparison"></div>', unsafe_allow_html=True)




# =====================================
# PROFESSIONAL USER DASHBOARD
# =====================================

with st.container(border=True):

    st.title("🛡️ EMI SHIELD")
    st.subheader("Smart Loan Analysis Platform")

    st.write(
        "Compare loans, understand risks and make informed decisions."
    )

    st.info(
        f"Welcome back, {st.session_state.username}! "
        "Your loan analysis workspace is ready."
    )

# =====================================
# FETCH DASHBOARD DATA
# =====================================

loans_data = []
history_data = []

try:
    loans_response = requests.get(
    f"{API_BASE_URL}/loans",
    headers=get_auth_headers(),
    timeout=10
)
    loans_response.raise_for_status()
    loans_data = loans_response.json()

    if not isinstance(loans_data, list):
        loans_data = []

except (requests.exceptions.RequestException, ValueError):
    st.warning("Unable to load saved loan details.")

try:
    history_response = requests.get(
    f"{API_BASE_URL}/history",
    headers=get_auth_headers(),
    timeout=10
)
    history_response.raise_for_status()
    history_data = history_response.json()

    if not isinstance(history_data, list):
        history_data = []

except (requests.exceptions.RequestException, ValueError):
    st.warning("Unable to load comparison history.")

# =====================================
# CALCULATE LOWEST MONTHLY EMI
# =====================================


# =====================================
# CALCULATE LOWEST MONTHLY EMI
# =====================================

emi_values = []

for loan in loans_data:
    try:
        emi_result = calculate_emi(
            float(loan["loan_amount"]),
            float(loan.get("processing_fee", 0)),
            float(loan.get("other_charges", 0)),
            int(loan["tenure_months"]),
            float(loan["annual_interest_rate"])
        )

        emi_values.append(
            float(emi_result["monthly_emi"])
        )

    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        continue

lowest_emi = min(emi_values) if emi_values else None

# =====================================
# DASHBOARD SUMMARY CARDS
# =====================================

st.subheader("📊 Dashboard Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        label="💰 Total Saved Loans",
        value=len(loans_data)
    )

with col2:
    st.metric(
        label="📊 Total Comparisons",
        value=len(history_data)
    )

with col3:
    st.metric(
        label="🏆 Lowest Monthly EMI",
        value=(
            f"₹{lowest_emi:,.2f}"
            if lowest_emi is not None
            else "N/A"
        )
    )


# =====================================
# RECENT LOAN COMPARISON HISTORY
# =====================================


# =====================================
# PROFESSIONAL COMPARISON HISTORY
# =====================================

st.subheader("📜 Recent Comparison History")

if history_data:

    history_df = pd.DataFrame(history_data)

    # Create readable column names
    history_df.columns = [
        column.replace("_", " ").title()
        for column in history_df.columns
    ]

    # Configure table formatting
    column_config = {}

    for column in history_df.columns:

        column_lower = column.lower()

        if any(word in column_lower for word in [
            "emi", "amount", "difference",
            "fee", "payable", "cost", "charge"
        ]):
            if pd.api.types.is_numeric_dtype(history_df[column]):
                column_config[column] = st.column_config.NumberColumn(
                    column,
                    format="₹%.2f"
                )

        elif any(word in column_lower for word in [
            "date", "created at", "timestamp"
        ]):
            try:
                history_df[column] = pd.to_datetime(
                    history_df[column],
                    errors="coerce"
                )

                column_config[column] = st.column_config.DatetimeColumn(
                    column,
                    format="DD MMM YYYY, hh:mm A"
                )
            except (TypeError, ValueError):
                pass

    st.dataframe(
        history_df,
        column_config=column_config,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        f"Showing {len(history_df)} comparison records."
    )

else:
    st.info(
        "No comparison history available yet. "
        "Compare two loan offers to see your history here."
    )

st.divider()

st.subheader("Compare two loan offers and find the real winner")



st.divider()
price = st.number_input("Loan Amount (₹)", min_value=1.0, value=50000.0, key="price")
def load_trap():
    st.session_state.price = 30000.0
    # Offer A: "No-Cost EMI" (0% but fees + add-on)
    st.session_state.af = 708.0   # 2% fee + 18% GST on fee
    st.session_state.ao = 500.0   # "insurance" add-on
    st.session_state.am = 6
    st.session_state.ar = 0.0
    # Offer B: honest loan with small interest, no fees
    st.session_state.bf = 0.0
    st.session_state.bo = 0.0
    st.session_state.bm = 6
    st.session_state.br = 15.0


def load_default():
    st.session_state.price = 50000.0
    st.session_state.af = 500.0
    st.session_state.ao = 300.0
    st.session_state.am = 12
    st.session_state.ar = 12.0
    st.session_state.bf = 0.0
    st.session_state.bo = 0.0
    st.session_state.bm = 24
    st.session_state.br = 14.0


p1, p2 = st.columns(2)
p1.button("⚡ Load No-Cost EMI Trap", on_click=load_trap)
p2.button("↩ Reset Example", on_click=load_default)


def offer_inputs(label, key, fee, other, months, rate):
    st.markdown(f"### {label}")
    f = st.number_input("Processing Fee (₹)", min_value=0.0, value=fee, key=key + "f")
    o = st.number_input("Other Charges (₹)", min_value=0.0, value=other, key=key + "o")
    m = st.number_input("EMI Duration (Months)", min_value=1, value=months, step=1, key=key + "m")
    r = st.number_input("Annual Interest Rate (%)", min_value=0.0, value=rate, key=key + "r")
    return f, o, int(m), r


def analyze(f, o, m, r):
    res = calculate_emi(price, f, o, m, r)
    interest = max(res["monthly_emi"] * m - price, 0)
    return res, interest, f + o
def real_rate(loan, fees, emi, n):
    """Real yearly rate: net amount received today vs monthly EMI payments."""

    net = loan - fees

    if net <= 0 or emi <= 0 or n <= 0:
        return None

    if emi * n <= net:
        return 0.0

    low, high = 0.0, 1.0

    # Find a valid upper bound
    while emi * (1 - (1 + high) ** -n) / high > net:
        high *= 2

        if high > 1000:
            return None

    # Bisection search
    for _ in range(200):
        mid = (low + high) / 2

        pv = emi * (1 - (1 + mid) ** -n) / mid

        if pv > net:
            low = mid
        else:
            high = mid

    monthly_rate = (low + high) / 2

    return monthly_rate * 12 * 100

def show_offer(label, res, interest):
    st.markdown(f"### {label}")
    st.metric("Monthly EMI", f"₹{res['monthly_emi']:,.2f}")
    st.metric("Total Interest", f"₹{interest:,.2f}")
    st.metric("Total Amount Payable", f"₹{res['total_payable']:,.2f}")
    st.metric("Extra Cost", f"₹{res['extra_cost']:,.2f}")


col_a, col_b = st.columns(2)
with col_a:
    offer_a = offer_inputs("Offer A", "a", 500.0, 300.0, 12, 12.0)
with col_b:
    offer_b = offer_inputs("Offer B", "b", 0.0, 0.0, 24, 14.0)

if st.button("Compare Offers", type="primary"):
    try:
        res_a, int_a, fees_a = analyze(*offer_a)
        res_b, int_b, fees_b = analyze(*offer_b)

        st.divider()
        st.header("Verdict")

        total_a = res_a["total_payable"]
        total_b = res_b["total_payable"]
        saving = abs(total_a - total_b)

        if total_a < total_b:
            st.success(f"🏆 Offer A wins. You save ₹{saving:,.2f} overall.")
        elif total_b < total_a:
            st.success(f"🏆 Offer B wins. You save ₹{saving:,.2f} overall.")
        else:
            st.info("It's a tie. Both offers cost the same.")

        c1, c2 = st.columns(2)
        with c1:
            show_offer("Offer A", res_a, int_a)
        with c2:
            show_offer("Offer B", res_b, int_b)
        st.subheader("Advertised vs Real Rate")

        apr_a = real_rate(
            price, fees_a, res_a["monthly_emi"], offer_a[2]
        )

        apr_b = real_rate(
            price, fees_b, res_b["monthly_emi"], offer_b[2]
        )

        r1, r2 = st.columns(2)

        with r1:
         apr_a_display = f"{apr_a:.2f}% / yr" if apr_a is not None else "N/A"

         advertised_a = (
               f"Advertised {offer_a[3]:.1f}%"
                if offer_a[3] is not None
                else "Advertised rate unavailable"
             )

         st.metric(
        "Offer A real rate",
        apr_a_display,
        delta=advertised_a
          )

        with r2:
         apr_b_display = f"{apr_b:.2f}% / yr" if apr_b is not None else "N/A"

         advertised_b = (
        f"Advertised {offer_b[3]:.1f}%"
        if offer_b[3] is not None
        else "Advertised rate unavailable"
          )

         st.metric(
        "Offer B real rate",
        apr_b_display,
        delta=advertised_b
    )
        if apr_a is None or offer_a[3] is None:
            st.warning("APR comparison unavailable because a valid APR could not be calculated.")
        else:
           
    
            if apr_a - offer_a[3] > 3:
        # Keep your existing code here:
             st.error(f"🚨 Offer A advertises {offer_a[3]:.1f}% but really costs {apr_a:.1f}%. Hidden fees are the reason.")

        st.subheader("Where Your Money Goes")
        fig, ax = plt.subplots()
        names = ["Offer A", "Offer B"]
        principal = [price, price]
        interest = [int_a, int_b]
        fees = [fees_a, fees_b]

        ax.bar(names, principal, label="Principal", color="#4CAF50")
        ax.bar(names, interest, bottom=principal, label="Interest", color="#FF5252")
        bottoms = [principal[i] + interest[i] for i in range(2)]
        ax.bar(names, fees, bottom=bottoms, label="Fees", color="#FFC107")
        ax.set_ylabel("₹")
        ax.legend()
        st.pyplot(fig)

        st.subheader("Repayment Summary")
        per100_a = total_a / price * 100
        per100_b = total_b / price * 100
        st.info(
            f"**Offer A:** for every ₹100 borrowed, you pay **₹{per100_a:,.2f}**.\n\n"
            f"**Offer B:** for every ₹100 borrowed, you pay **₹{per100_b:,.2f}**.\n\n"
            f"Difference on this loan: **₹{saving:,.2f}**"
        )

    except ValueError as error:
        st.error(str(error))
        

#st.pyplot(fig)


# Upload section (outside the Compare Offers block)
st.divider()

st.header("📄 Upload Your Loan Offer")

uploaded_file = st.file_uploader(
    "Upload your bank EMI offer",
    type=["pdf", "png", "jpg", "jpeg"],
    help="Upload a PDF or image of your loan offer."
)

if uploaded_file is not None:
      extracted_text = extract_text_from_upload(uploaded_file)
      
      st.success("Document uploaded successfully!")



if uploaded_file is not None:

    st.success("File uploaded successfully!")

    st.write("File name:", uploaded_file.name)

    st.write(
        f"File size: {uploaded_file.size / 1024:.2f} KB"
    )

else:
    st.info("Please upload your loan offer document.")




st.subheader("AI Loan Offer Analysis")
if st.button("Analyze Loan Offer"):

        with st.spinner("Analyzing your loan offer..."):

            try:
                analysis = analyze_loan_offer(extracted_text)
                st.write(analysis)

            except Exception as e:
                st.error(f"Analysis error: {e}")
    
if st.button("Extract Loan Details"):
   try:
        extracted_text = extract_text_from_upload(
        uploaded_file
        )

        if extracted_text.strip():

         details = extract_loan_details(
        extracted_text
        )
         charges, total_charges = detect_additional_charges(extracted_text)

        st.subheader("Additional Charges")
        st.write(charges)
        st.write("Total Additional Charges:", total_charges)
        

        

         
        st.subheader("📊 Extracted Loan Details")

        for i,(field, value) in enumerate(details.items()):

                if value == "Not found":
                    st.warning(f"{field}: Not found")

                else:
                    st.write(f"**{field}:** {value}")

                with st.expander("View Original Extracted Text"):
                 st.text_area("Extracted Text", extracted_text, key=f"extracted_text_{field}")
        
   except Exception as e:
       st.error(f"Extraction Error: {e}")

     

# ==========================================
# EMI SHIELD - LOAN COMPARISON DASHBOARD
# ==========================================

st.divider()
st.header("📊 EMI Shield - Loan Comparison Dashboard")

st.write("Compare two loan offers and find which one costs less.")

# =====================================
# SAVED LOAN OFFERS FROM DATABASE
# =====================================

st.subheader("💾 Saved Loan Offers")
st.caption("All loan records stored in the EMI Shield database.")

if st.button("🔄 Refresh Saved Loans", key="refresh_saved_loans"):
    st.info("Refreshing loan records...")

try:
    response = requests.get(
        f"{API_BASE_URL}/loans",
        timeout=10
    )
    response.raise_for_status()

    saved_loans = response.json()

    if saved_loans:
        loans_df = pd.DataFrame(saved_loans)

        display_columns = [
            "id",
            "lender_name",
            "loan_amount",
            "annual_interest_rate",
            "tenure_months",
            "processing_fee",
            "other_charges",
            "created_at"
        ]

        loans_df = loans_df[display_columns]

        st.dataframe(
            loans_df,
            use_container_width=True,
            hide_index=True
        )

        st.success(f"Total saved loan offers: {len(saved_loans)}")

    else:
        st.info("No loan offers have been saved yet.")

except requests.exceptions.RequestException as e:
    st.error(f"Unable to load saved loans: {e}")


# =====================================
# PROFESSIONAL LOAN INPUT CARDS
# =====================================

st.divider()
st.header("🏦 Compare Your Loan Offers")

st.write(
    "Enter the details of two loan offers "
    "to identify the more economical option."
)

col1, col2 = st.columns(2, gap="large")

with col1:
    with st.container(border=True):

        st.subheader("🏦 Loan Offer 1")
        st.caption("First lender details")

        lender1 = st.text_input(
            "Bank / Lender Name",
            value="Bank A",
            key="lender1"
        )

        amount1 = st.number_input(
            "Loan Amount (₹)",
            min_value=1000.0,
            value=500000.0,
            key="amount1"
        )

        rate1 = st.number_input(
            "Annual Interest Rate (%)",
            min_value=0.0,
            value=12.0,
            key="rate1"
        )

        months1 = st.number_input(
            "Tenure (Months)",
            min_value=1,
            value=60,
            key="months1"
        )

        fee1 = st.number_input(
            "Additional Fees (₹)",
            min_value=0.0,
            value=5000.0,
            key="fee1"
        )

with col2:
    with st.container(border=True):

        st.subheader("🏦 Loan Offer 2")
        st.caption("Second lender details")

        lender2 = st.text_input(
            "Bank / Lender Name",
            value="Bank B",
            key="lender2"
        )

        amount2 = st.number_input(
            "Loan Amount (₹)",
            min_value=1000.0,
            value=500000.0,
            key="amount2"
        )

        rate2 = st.number_input(
            "Annual Interest Rate (%)",
            min_value=0.0,
            value=10.0,
            key="rate2"
        )

        months2 = st.number_input(
            "Tenure (Months)",
            min_value=1,
            value=60,
            key="months2"
        )

        fee2 = st.number_input(
            "Additional Fees (₹)",
            min_value=0.0,
            value=3000.0,
            key="fee2"
        )


def calculate_loan_comparison(principal, annual_rate, months, fees):
    monthly_rate = annual_rate / 1200

    if monthly_rate == 0:
        emi = principal / months
    else:
        emi = (
            principal * monthly_rate *
            (1 + monthly_rate) ** months
        ) / ((1 + monthly_rate) ** months - 1)

    total_payment = emi * months
    total_interest = total_payment - principal
    total_cost = total_payment + fees

    return emi, total_interest, total_cost

# =====================================
# COMPARE BOTH LOAN OFFERS
# =====================================

if st.button("📊 Compare Loans", type="primary", use_container_width=True):
        
        emi1, interest1, total1 = calculate_loan_comparison(
            amount1,rate1,months1,fee1
        )


        emi2, interest2, total2 = calculate_loan_comparison(
            amount2, rate2, int(months2), fee2
        )

        # Store calculated results
        st.session_state["emi1"] = emi1
        st.session_state["emi2"] = emi2

        st.session_state["loan1_interest"] = interest1
        st.session_state["loan2_interest"] = interest2

        st.session_state["loan1_total_cost"] = total1
        st.session_state["loan2_total_cost"] = total2

        st.success("Both loan offers compared successfully!")

        # Display comparison
        col1, col2 = st.columns(2)

        with col1:
            st.subheader(f"🏦 {lender1}")
            st.metric("Monthly EMI", f"₹{emi1:,.2f}")
            st.metric("Total Interest", f"₹{interest1:,.2f}")
            st.metric("Total Repayment", f"₹{total1:,.2f}")

        with col2:
            st.subheader(f"🏦 {lender2}")
            st.metric("Monthly EMI", f"₹{emi2:,.2f}")
            st.metric("Total Interest", f"₹{interest2:,.2f}")
            st.metric("Total Repayment", f"₹{total2:,.2f}")

        difference = abs(total1 - total2)

        if total1 < total2:
            st.success(
                f"🏆 {lender1} has a lower estimated total cost "
                f"by ₹{difference:,.2f}."
            )
        elif total2 < total1:
            st.success(
                f"🏆 {lender2} has a lower estimated total cost "
                f"by ₹{difference:,.2f}."
            )
        else:
            st.info("Both loan offers have equal estimated total costs.")
            # =====================================
# DOWNLOAD LOAN COMPARISON REPORT
# =====================================

if (
    "emi1" in st.session_state
    and "emi2" in st.session_state
    and "loan1_total_cost" in st.session_state
    and "loan2_total_cost" in st.session_state
):

    report_data = {
        "Loan Details": [
            "Monthly EMI",
            "Total Interest",
            "Total Repayment"
        ],
        lender1: [
            st.session_state["emi1"],
            st.session_state["loan1_interest"],
            st.session_state["loan1_total_cost"]
        ],
        lender2: [
            st.session_state["emi2"],
            st.session_state["loan2_interest"],
            st.session_state["loan2_total_cost"]
        ]
    }

    report_df = pd.DataFrame(report_data)

    csv_report = report_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="📥 Download Comparison Report",
        data=csv_report,
        file_name="EMI_Shield_Loan_Comparison.csv",
        mime="text/csv",
        use_container_width=True
    )
        
# =====================================
# SAVE LOAN OFFERS TO DATABASE
# =====================================


if st.button("💾 Save Both Loan Offers", key="save_loan_offers"):

    loan1_data = {
        "lender_name": lender1,
        "loan_amount": amount1,
        "annual_interest_rate": rate1,
        "tenure_months": int(months1),
        "processing_fee": fee1,
        "other_charges": 0
    }

    loan2_data = {
        "lender_name": lender2,
        "loan_amount": amount2,
        "annual_interest_rate": rate2,
        "tenure_months": int(months2),
        "processing_fee": fee2,
        "other_charges": 0
    }

    try:
        response1 = requests.post(
    f"{API_BASE_URL}/loans",
    json=loan1_data,
    headers=get_auth_headers(),
    timeout=10
)
        response1.raise_for_status()

        response2 = requests.post(
    f"{API_BASE_URL}/loans",
    json=loan2_data,
    headers=get_auth_headers(),
    timeout=10
)
        response2.raise_for_status()

        result1 = response1.json()
        result2 = response2.json()

        loan1_id = result1.get("loan_id")
        loan2_id = result2.get("loan_id")

        if loan1_id is None or loan2_id is None:
            st.error("Loan IDs were not returned by the backend.")
        else:
            st.session_state["loan1_id"] = loan1_id
            st.session_state["loan2_id"] = loan2_id

            st.success("Both loan offers saved successfully!")

            st.write("Loan 1 Database ID:", loan1_id)
            st.write("Loan 2 Database ID:", loan2_id)

    except requests.exceptions.RequestException as e:
        st.error(f"Could not save loan offers: {e}")
    except (KeyError, ValueError) as e:
        st.error(f"Unexpected API response: {e}")

# ==========================================
# DOCUMENT-BASED LOAN COMPARISON
# ==========================================

st.divider()
st.header("📂 Compare Two Loan Documents")

st.write("Upload two loan offers to compare their extracted details.")

doc_col1, doc_col2 = st.columns(2)

with doc_col1:
    st.subheader("Loan Document 1")
    loan_doc1 = st.file_uploader(
        "Upload First Loan Document",
        type=["pdf", "png", "jpg", "jpeg"],
        key="loan_document_1"
    )

with doc_col2:
    st.subheader("Loan Document 2")
    loan_doc2 = st.file_uploader(
        "Upload Second Loan Document",
        type=["pdf", "png", "jpg", "jpeg"],
        key="loan_document_2"
    )
# default values for loan comparison 
details1= {}
details2={}
charges1=[]
charges2=[]
total_charges1=0
total_charges2=0

if st.button("📊 Compare Uploaded Documents", key="compare_uploaded_loans"):

    if loan_doc1 is None or loan_doc2 is None:
        st.warning("Please upload both loan documents.")

    else:
        try:
            with st.spinner("Analyzing both loan documents..."):

                text1 = extract_text_from_upload(loan_doc1)
                text2 = extract_text_from_upload(loan_doc2)

                if not text1.strip() or not text2.strip():
                    st.error("Could not extract text from one or both documents.")

                else:
                    details1 = extract_loan_details(text1)
                    details2 = extract_loan_details(text2)

                    charges1, total_charges1 = detect_additional_charges(text1)
                    charges2, total_charges2 = detect_additional_charges(text2)

                    st.success("Both loan documents analyzed successfully!")

                    st.subheader("📋 Loan Comparison Report")

                    col1, col2 = st.columns(2)

                    with col1:
                        st.markdown("### Loan Offer 1")
                        for field, value in details1.items():
                            st.write(f"**{field}:** {value}")

                        st.write("**Total Additional Charges:**", total_charges1)

                    with col2:
                        st.markdown("### Loan Offer 2")
                        for field, value in details2.items():
                            st.write(f"**{field}:** {value}")

                        st.write("**Total Additional Charges:**", total_charges2)

                    st.subheader("📊 Side-by-Side Loan Comparison")

                    comparison_rows = []

                    for field in details1:
                        comparison_rows.append({
                            "Loan Parameter": field,
                            "Loan Offer 1": details1.get(field, "Not found"),
                            "Loan Offer 2": details2.get(field, "Not found")
                        })

                    comparison_rows.append({
                        "Loan Parameter": "Total Additional Charges",
                        "Loan Offer 1": total_charges1,
                        "Loan Offer 2": total_charges2
                    })

                    st.table(comparison_rows)

 
                    # LOAN RISK SCORE
                    st.markdown('<div id="risk-analysis"></div>', unsafe_allow_html=True) 
                    st.subheader("🛡️ Loan Risk Assessment")

                    def calculate_risk_score(details, charges):

                        def get_number(value):
                            try:
                                return float(
                                    str(value).replace(",", "")
                                    .replace("₹", "")
                                    .replace("%", "").strip()
                                )
                            except (ValueError, TypeError):
                                return None

                        interest = get_number(details.get("Interest Rate"))
                        amount = get_number(details.get("Loan Amount"))

                        if interest is None or amount is None or amount <= 0:
                            return None, "Insufficient Data"

                        score = 20

                        if interest > 15:
                            score += 50
                        elif interest > 12:
                            score += 35
                        elif interest > 8:
                            score += 20

                        fee_ratio = (charges / amount) * 100

                        if fee_ratio > 3:
                            score += 30
                        elif fee_ratio > 1:
                            score += 20
                        elif fee_ratio > 0.5:
                            score += 10

                        score = min(score, 100)

                        if score <= 35:
                            risk = "Low Risk"
                        elif score <= 65:
                            risk = "Moderate Risk"
                        else:
                            risk = "High Risk"

                        return score, risk

                    risk1_score, risk1 = calculate_risk_score(
                        details1, total_charges1
                    )

                    risk2_score, risk2 = calculate_risk_score(
                        details2, total_charges2
                    )
                    st.session_state["risk1_score"] = risk1_score
                    st.session_state["risk2_score"] = risk2_score

                    st.session_state["risk1_level"] = risk1
                    st.session_state["risk2_level"] = risk2

                    risk_col1, risk_col2 = st.columns(2)

                    with risk_col1:
                        st.markdown("### Loan Offer 1")
                        if risk1_score is not None:
                            st.metric("Risk Score", f"{risk1_score}/100")
                        st.write("Risk Level:", risk1)

                    with risk_col2:
                        st.markdown("### Loan Offer 2")
                        if risk2_score is not None:
                            st.metric("Risk Score", f"{risk2_score}/100")
                        st.write("Risk Level:", risk2)

                    st.caption(
                        "This is an illustrative rule-based project score, "
                        "not an official credit-risk assessment or financial advice."
                    )


        except Exception as e:
            st.error(f"Document Comparison Error: {e}")
            st.divider()

st.markdown('<div id="ai-recommendation"></div>', unsafe_allow_html=True)
st.subheader("🤖 AI Loan Recommendation")

if st.button("🔍 Compare Loans with AI", key="ai_loan_recommendation"):

    if loan_doc1 and loan_doc2:

        with st.spinner("AI is comparing both loan offers..."):

            ai_result = ai_loan_recommendation(
                loan_doc1,
                loan_doc2
            )

        st.markdown(ai_result)

    else:
        st.warning("Please upload both loan documents first.")

# =====================================
# EMI SHIELD - FINAL DECISION DASHBOARD
# =====================================

st.divider()
st.markdown('<div id="reports-charts"></div>', unsafe_allow_html=True)
st.header("📊 EMI Shield - Final Decision Dashboard")

st.write(
    "Compare the additional charges of both loan offers "
    "and identify the more economical option."
)

# Three dashboard columns
col1, col2, col3 = st.columns(3)

# Loan 1 charges
with col1:
    st.metric(
        label="Loan 1 Additional Charges",
        value=f"₹{total_charges1:,.2f}"
    )

# Loan 2 charges
with col2:
    st.metric(
        label="Loan 2 Additional Charges",
        value=f"₹{total_charges2:,.2f}"
    )

# Difference in charges
with col3:

    difference = abs(total_charges1 - total_charges2)

    st.metric(
        label="Difference in Charges",
        value=f"₹{difference:,.2f}"
    )
# additional charges comparison chart
st.subheader("Additional charges comparison")
chart_data= pd.DataFrame({
    "Loan": ["Loan 1", "Loan 2"],
    "Additional Charges":
    [total_charges1, total_charges2]
})
st.bar_chart(
    chart_data,
    x="Loan",
    y="Additional Charges"
)
# Final charges comparison
st.subheader("🏆 Additional Charges Comparison")

if total_charges1 < total_charges2:

    st.success(
        f"Loan 1 has ₹{difference:,.2f} "
        "lower additional charges."
    )

elif total_charges2 < total_charges1:

    st.success(
        f"Loan 2 has ₹{difference:,.2f} "
        "lower additional charges."
    )

else:

    st.info(
        "Both loans have equal additional charges."
    )

st.caption(
    "Note: Lower additional charges do not necessarily "
    "mean lower overall loan cost. Interest, EMI, tenure "
    "and other conditions must also be considered."
)

st.divider()

# =====================================
# EMI SHIELD - EMI COMPARISON CARDS
# =====================================

st.divider()

st.header("💰 Monthly EMI Comparison")


# =====================================
# EMI DIFFERENCE ANALYSIS
# =====================================

# =====================================
# EMI DIFFERENCE ANALYSIS
# =====================================

emi_loan1 = st.session_state.get("emi1")
emi_loan2 = st.session_state.get("emi2")

if emi_loan1 is not None and emi_loan2 is not None:

    emi_difference = abs(emi_loan1 - emi_loan2)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Loan 1 Monthly EMI",
            f"₹{emi_loan1:,.2f}"
        )

    with col2:
        st.metric(
            "Loan 2 Monthly EMI",
            f"₹{emi_loan2:,.2f}"
        )

    with col3:
        st.metric(
            "Monthly EMI Difference",
            f"₹{emi_difference:,.2f}"
        )

    if emi_loan1 < emi_loan2:
        st.success("Loan 1 has a lower monthly EMI.")

    elif emi_loan2 < emi_loan1:
        st.success("Loan 2 has a lower monthly EMI.")

    else:
        st.info("Both loans have equal monthly EMIs.")

else:
    st.info(
        "Please click Compare Loans to calculate "
        "and display the EMI comparison."
    )

# PREVIOUS COMPARISON HISTORY
# =====================================

st.divider()
st.subheader("📜 Previous Loan Comparisons")

if st.button("🔄 Load Comparison History", key="load_comparison_history"):

    try:
        history_response = requests.get(
    f"{API_BASE_URL}/history",
    headers=get_auth_headers(),
    timeout=10
)

        history_response.raise_for_status()
        history_data = history_response.json()

        if history_data:
            history_df = pd.DataFrame(history_data)

            st.dataframe(
                history_df,
                use_container_width=True,
                hide_index=True
            )

            st.success(
                f"Total comparisons saved: {len(history_data)}"
            )

        else:
            st.info("No comparison history available yet.")

    except requests.exceptions.RequestException as e:
        st.error(f"Unable to load comparison history: {e}")

    # =====================================
    # SAVE COMPARISON TO DATABASE
    # =====================================

    loan1_id = st.session_state.get("loan1_id")
    loan2_id = st.session_state.get("loan2_id")

    if loan1_id and loan2_id:
        try:
            comparison_response = requests.post(
    f"{API_BASE_URL}/compare",
    json={
        "loan1_id": loan1_id,
        "loan2_id": loan2_id
    },
    headers=get_auth_headers(),
    timeout=10
            )

            comparison_response.raise_for_status()
            comparison_result = comparison_response.json()

            st.success("Comparison saved to database!")

            st.write(
                "Comparison Database ID:",
                comparison_result["comparison_id"]
            )

        except requests.exceptions.RequestException as e:
            st.error(f"Database comparison failed: {e}")

    else:
        st.warning(
            "Please save both loan offers before comparing them."
        )

    
else:

    st.info(
        "Please click Compare Loans to calculate "
        "and display the EMI comparison."
    )

st.caption(
    "Note: Lower monthly EMI does not necessarily "
    "mean lower total loan repayment."
)
st.divider()

st.header("🛡️ Loan Risk Score Visualization")

if (
    "risk1_score" in st.session_state
    and "risk2_score" in st.session_state
):

    risk1_score = st.session_state["risk1_score"]
    risk2_score = st.session_state["risk2_score"]

    risk1_level = st.session_state["risk1_level"]
    risk2_level = st.session_state["risk2_level"]

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("🏦 Loan Offer 1")

        if risk1_score is not None:

            st.metric(
                "Risk Score",
                f"{risk1_score}/100"
            )

            st.progress(
                int(risk1_score) / 100
            )

        st.write("Risk Level:", risk1_level)

    with col2:

        st.subheader("🏦 Loan Offer 2")

        if risk2_score is not None:

            st.metric(
                "Risk Score",
                f"{risk2_score}/100"
            )

            st.progress(
                int(risk2_score) / 100
            )

        st.write("Risk Level:", risk2_level)

    st.subheader("📊 Risk Comparison")

    if risk1_score is not None and risk2_score is not None:

        if risk1_score < risk2_score:

           st.success(
                "Loan Offer 1 has a lower assessed risk score."
            )

        elif risk2_score < risk1_score:

            st.success(
                "Loan Offer 2 has a lower assessed risk score."
            )

        else:

            st.info(
                "Both loan offers have equal assessed risk scores."
            )

else:

    st.info(
        "Upload and compare both loan documents "
        "to view the risk visualization."
    )

st.caption(
    "Higher scores indicate higher assessed risk under "
    "the project's illustrative scoring rules. "
    "This is not an official credit-risk assessment."
)

# =========================================
# TOTAL REPAYMENT AND SAVINGS CALCULATOR
# =========================================

st.divider()

st.header("💸 Total Repayment & Savings Analysis")

if (
    "loan1_total_cost" in st.session_state
    and "loan2_total_cost" in st.session_state
):

    total1 = st.session_state["loan1_total_cost"]
    total2 = st.session_state["loan2_total_cost"]

    interest1 = st.session_state["loan1_interest"]
    interest2 = st.session_state["loan2_interest"]

    savings = abs(total1 - total2)

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Loan 1 Total Repayment",
            f"₹{total1:,.2f}"
        )

        st.metric(
            "Loan 1 Total Interest",
            f"₹{interest1:,.2f}"
        )

    with col2:
        st.metric(
            "Loan 2 Total Repayment",
            f"₹{total2:,.2f}"
        )

        st.metric(
            "Loan 2 Total Interest",
            f"₹{interest2:,.2f}"
        )

    st.subheader("🏆 Estimated Savings")

    if total1 < total2:

        st.success(
            f"Loan 1 has an estimated lower total cost "
            f"by ₹{savings:,.2f}."
        )

    elif total2 < total1:

        st.success(
            f"Loan 2 has an estimated lower total cost "
            f"by ₹{savings:,.2f}."
        )

    else:

        st.info(
            "Both loans have equal estimated total costs."
        )

else:

    st.info(
        "Please calculate both loan offers using "
        "the Compare Loans button first."
    )

st.caption(
    "Estimated costs are based on the manual loan inputs "
    "and fees entered into the calculator. Other charges "
    "not included in those inputs may change the result."
)

# =====================================
# INTERACTIVE LOAN COMPARISON CHARTS
# =====================================

st.divider()

st.header("📈 Interactive Loan Comparison Charts")

if (
    "emi1" in st.session_state
    and "emi2" in st.session_state
    and "loan1_total_cost" in st.session_state
    and "loan2_total_cost" in st.session_state
    and "loan1_interest" in st.session_state
    and "loan2_interest" in st.session_state
):

    # Retrieve existing calculated values

    emi1_chart = st.session_state["emi1"]
    emi2_chart = st.session_state["emi2"]

    interest1_chart = st.session_state["loan1_interest"]
    interest2_chart = st.session_state["loan2_interest"]

    total1_chart = st.session_state["loan1_total_cost"]
    total2_chart = st.session_state["loan2_total_cost"]

    # EMI chart

    st.subheader("💰 Monthly EMI Comparison")

    st.bar_chart({
        "Loan 1": [emi1_chart],
        "Loan 2": [emi2_chart]
    })

    # Interest chart

    st.subheader("📊 Total Interest Comparison")

    st.bar_chart({
        "Loan 1": [interest1_chart],
        "Loan 2": [interest2_chart]
    })

    # Total repayment chart

    st.subheader("🏦 Total Repayment Comparison")

    st.bar_chart({
        "Loan 1": [total1_chart],
        "Loan 2": [total2_chart]
    })

else:

    st.info(
        "Please compare both loan offers first "
        "to generate comparison charts."
    )

st.caption(
    "Charts are based on the loan calculations "
    "entered in EMI Shield."
)



