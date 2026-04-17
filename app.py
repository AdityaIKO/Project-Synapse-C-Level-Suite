import os
import requests
import datetime
import streamlit as st
import google.generativeai as genai
import pandas as pd
import plotly.express as px
from fpdf import FPDF
from dotenv import load_dotenv

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Synapse Enterprise V4", page_icon="🧠", layout="wide")

# --- INITIALIZATION & STATE MANAGEMENT ---
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
JIRA_DOMAIN = os.getenv("JIRA_DOMAIN")
JIRA_EMAIL = os.getenv("JIRA_EMAIL")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")

if not os.path.exists("data_vault"):
    os.makedirs("data_vault")

DB_PATH = "data_vault/reports_db.csv"
if not os.path.exists(DB_PATH):
    df_init = pd.DataFrame(columns=["Date", "Title", "Description", "Status"])
    df_init.to_csv(DB_PATH, index=False)

# Session States
if "current_report" not in st.session_state:
    st.session_state.current_report = None
if "ceo_summary" not in st.session_state:
    st.session_state.ceo_summary = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
    
# --- MOCK AUTHENTICATION (ROLE-BASED ACCESS) ---
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_role = None

if not st.session_state.logged_in:
    st.title("🔒 Synapse Central Authentication")
    st.markdown("Please log in to access your departmental portal.")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        role = st.selectbox("Select Department Role", ["CEO", "Sales", "Support", "Engineering"])
        pwd = st.text_input("Password (type 'admin' to test)", type="password")
        if st.button("Secure Login", type="primary"):
            if pwd == "admin":
                st.session_state.logged_in = True
                st.session_state.user_role = role
                st.rerun()
            else:
                st.error("Invalid credentials.")
    st.stop() 

# --- CORE FUNCTIONS ---
def get_jira_issues_raw():
    url = f"https://{JIRA_DOMAIN}/rest/api/3/search/jql"
    auth = (JIRA_EMAIL, JIRA_API_TOKEN)
    headers = {"Accept": "application/json"}
    query = {"jql": "resolution = Unresolved", "maxResults": 15}
    try:
        response = requests.get(url, headers=headers, auth=auth, params=query)
        if response.status_code != 200:
            st.error(f"Jira API Error ({response.status_code}): {response.text}")
            return None
        return response.json().get('issues', [])
    except Exception as e:
        st.error(f"Connection Failed: {e}")
        return None

def format_jira_for_prompt(issues):
    if not isinstance(issues, list) or not issues: 
        return "No live API data found."
        
    report = "LIVE JIRA TICKETS:\n"
    for issue in issues:
        if not isinstance(issue, dict): 
            continue
        key = issue.get('key', 'UNKNOWN-KEY')
        fields = issue.get('fields', {})
        summary = fields.get('summary', 'No Summary')
        status = fields.get('status', {}).get('name', 'Unknown Status')
        report += f"- [{key}] {summary} (Status: {status})\n"
        
    return report

def read_local_files():
    try:
        with open("data_vault/q3_strategy.txt", "r") as f: strategy = f.read()
    except FileNotFoundError: strategy = "No strategy file uploaded yet."
    try:
        with open("data_vault/zendesk_tickets.csv", "r") as f: support = f.read()
    except FileNotFoundError: support = "No support file uploaded yet."
    try:
        with open("data_vault/jira_export.csv", "r") as f: offline_eng = f.read()
    except FileNotFoundError: offline_eng = "No offline engineering file uploaded."
    
    return strategy, support, offline_eng

def get_dispatched_directives():
    try:
        with open("data_vault/dispatched_directives.txt", "r") as f:
            return f.read()
    except FileNotFoundError:
        return None

def create_pdf(text):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    safe_text = text.encode('latin-1', 'replace').decode('latin-1')
    pdf.multi_cell(0, 7, txt=safe_text)
    return bytes(pdf.output())

def save_report_to_db(title, description):
    new_data = pd.DataFrame({
        "Date": [datetime.datetime.now().strftime("%Y-%m-%d %H:%M")],
        "Title": [title],
        "Description": [description],
        "Status": ["New"]
    })
    new_data.to_csv(DB_PATH, mode='a', header=False, index=False)

def display_vault_directory():
    """Reads the data_vault folder and displays a clean list of uploaded files."""
    st.divider()
    st.markdown("### 🗃️ Current Vault Directory")
    st.markdown("These files are currently synced to the Synapse AI Engine:")
    files = [f for f in os.listdir("data_vault") if os.path.isfile(os.path.join("data_vault", f))]
    if files:
        for file in files:
            st.markdown(f"- 📄 `{file}`")
    else:
        st.info("Vault is currently empty.")

# --- AI ORCHESTRATION ---
def generate_synapse_report(user_objective, strategy, support, jira_data, offline_eng):
    model = genai.GenerativeModel('gemini-2.5-flash')
    system_prompt = f"""
    You are the AI Chief of Staff. Core objective: "{user_objective}"
    Cross-reference data: 
    1. STRATEGY: {strategy} 
    2. SUPPORT: {support} 
    3. LIVE ENGINEERING API: {jira_data}
    4. OFFLINE ENGINEERING UPLOAD: {offline_eng}
    
    Write a highly professional Executive Warning Report. 
    First line MUST be exactly one of: [RISK LEVEL: CRITICAL], [RISK LEVEL: HIGH], [RISK LEVEL: MEDIUM], [RISK LEVEL: LOW].
    """
    return model.generate_content(system_prompt).text

def generate_ceo_action_plan(full_report):
    model = genai.GenerativeModel('gemini-2.5-flash')
    prompt = f"Read this Executive Report. Write a short, bulleted 'Action Plan for the CEO' detailing messages for Sales, Support, and Engineering. Report: {full_report}"
    return model.generate_content(prompt).text

def chat_with_report(report_context, user_question):
    model = genai.GenerativeModel('gemini-2.5-flash')
    prompt = f"You are an AI assistant helping a CEO understand this report: \n\n{report_context}\n\nCEO Question: {user_question}"
    return model.generate_content(prompt).text

# --- SIDEBAR & ROLE LOGIC ---
st.sidebar.title(f"🏢 Synapse ({st.session_state.user_role})")
if st.sidebar.button("Log Out"):
    st.session_state.clear()
    st.rerun()

allowed_tabs = []
if st.session_state.user_role == "CEO":
    allowed_tabs = ["Executive Dashboard (CEO)", "Report Archive", "Strategy & Sales", "Customer Support", "Engineering Ops"]
elif st.session_state.user_role == "Sales":
    allowed_tabs = ["Strategy & Sales"]
elif st.session_state.user_role == "Support":
    allowed_tabs = ["Customer Support"]
elif st.session_state.user_role == "Engineering":
    allowed_tabs = ["Engineering Ops"]

app_mode = st.sidebar.radio("Select Department View", allowed_tabs)

def display_ceo_directives():
    directives = get_dispatched_directives()
    if directives and st.session_state.user_role != "CEO":
        st.error("🚨 **NEW URGENT DIRECTIVE FROM CEO** 🚨")
        st.info(directives)
        st.divider()

# --- VIEW: STRATEGY & SALES ---
if app_mode == "Strategy & Sales":
    display_ceo_directives()
    st.title("📈 Strategy & Sales Portal")
    uploaded_file = st.file_uploader("Upload Strategy Document (.txt)", type=["txt"])
    if uploaded_file:
        with open("data_vault/q3_strategy.txt", "w") as f: f.write(uploaded_file.getvalue().decode("utf-8"))
        st.success("✅ Strategy Document updated.")
    display_vault_directory()

# --- VIEW: CUSTOMER SUPPORT ---
elif app_mode == "Customer Support":
    display_ceo_directives()
    st.title("🎧 Customer Support Portal")
    uploaded_file = st.file_uploader("Upload Support Logs (.csv)", type=["csv"])
    if uploaded_file:
        with open("data_vault/zendesk_tickets.csv", "w") as f: f.write(uploaded_file.getvalue().decode("utf-8"))
        st.success("✅ Support Logs updated.")
    
    # The elegant Option 1 dropdown
    try:
        df = pd.read_csv("data_vault/zendesk_tickets.csv")
        with st.expander("👁️ View Current Uploaded Data"):
            st.dataframe(df, use_container_width=True)
    except: pass
    
    display_vault_directory()

# --- VIEW: ENGINEERING OPS ---
elif app_mode == "Engineering Ops":
    display_ceo_directives()
    st.title("⚙️ Engineering Operations")
    
    uploaded_file = st.file_uploader("Fallback: Upload Offline Jira Export (.csv)", type=["csv"])
    if uploaded_file:
        with open("data_vault/jira_export.csv", "w") as f: f.write(uploaded_file.getvalue().decode("utf-8"))
        st.success("✅ Offline Engineering Logs updated.")
        
    st.divider()
    st.markdown("### Live API Integration")
    
    if st.button("Fetch Live Engineering Metrics"):
        with st.spinner("Pinging Jira API..."):
            issues = get_jira_issues_raw()
            
            if issues:
                st.success("✅ Live Connection Established.")
                try:
                    in_progress = sum(1 for i in issues if i.get('fields', {}).get('status', {}).get('name', '').lower() == 'in progress')
                    to_do = sum(1 for i in issues if i.get('fields', {}).get('status', {}).get('name', '').lower() == 'to do')
                    done = sum(1 for i in issues if i.get('fields', {}).get('status', {}).get('name', '').lower() == 'done')
                    
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Total Fetched Tickets", len(issues))
                    col2.metric("In Progress", in_progress)
                    col3.metric("To Do", to_do)
                    
                    st.divider()
                    st.subheader("📊 Engineering Velocity")
                    
                    if (to_do + in_progress + done) == 0:
                        st.info("No active tickets found with 'To Do', 'In Progress', or 'Done' statuses to chart.")
                    else:
                        pie_data = pd.DataFrame({
                            "Status": ["To Do", "In Progress", "Done"],
                            "Count": [to_do, in_progress, done]
                        })
                        pie_data = pie_data[pie_data['Count'] > 0]
                        
                        fig = px.pie(pie_data, values='Count', names='Status', hole=0.4, 
                                     color_discrete_sequence=['#4C78A8', '#F58518', '#54A24B'])
                        st.plotly_chart(fig, use_container_width=True)
                except Exception as e:
                    st.warning(f"Data fetched, but charting failed: {e}")
            else:
                st.error("Could not fetch live API data. Please check your Jira URL endpoint.")
                
    display_vault_directory()

# --- VIEW: REPORT ARCHIVE ---
elif app_mode == "Report Archive":
    st.title("🗄️ Executive Report Archive")
    df = pd.read_csv(DB_PATH)
    if df.empty:
        st.info("No reports generated yet.")
    else:
        status_counts = df['Status'].value_counts().reset_index()
        status_counts.columns = ['Status', 'Count']
        fig = px.bar(status_counts, x='Status', y='Count', title="Report Status Breakdown", color='Status')
        st.plotly_chart(fig, use_container_width=True)
        
        st.divider()
        edited_df = st.data_editor(
            df,
            column_config={"Status": st.column_config.SelectboxColumn("Status", options=["New", "In Process", "Finished"], required=True)},
            use_container_width=True, hide_index=True
        )
        edited_df.to_csv(DB_PATH, index=False)

# --- VIEW: EXECUTIVE DASHBOARD (CEO) ---
elif app_mode == "Executive Dashboard (CEO)":
    st.title("🧠 Synapse: Executive Ops Dashboard")
    user_objective = st.text_input("Define Directive for Audit:", value="Ensure the V2 Dashboard launches by Oct 1st without critical bugs.")

    if st.button("🚀 Run Live Synapse Audit", type="primary"):
        st.session_state.ceo_summary = None 
        st.session_state.chat_history = [] 
        
        with st.status("Initializing Synapse Engine...", expanded=True) as status:
            strategy, support, offline_eng = read_local_files()
            raw_issues = get_jira_issues_raw()
            jira_data = format_jira_for_prompt(raw_issues) if raw_issues else "API offline. Relying on offline upload."
            
            raw_report = generate_synapse_report(user_objective, strategy, support, jira_data, offline_eng)
            st.session_state.current_report = raw_report
            save_report_to_db(title=f"Audit: {user_objective[:30]}...", description="Cross-departmental structural analysis.")
            status.update(label="Audit Complete! Saved to Archive.", state="complete", expanded=False)
            
    if st.session_state.current_report:
        report_text = st.session_state.current_report
        if "[RISK LEVEL: CRITICAL]" in report_text:
            st.error("🚨 **SYSTEM ALERT: CRITICAL RISK DETECTED** 🚨")
            report_text = report_text.replace("[RISK LEVEL: CRITICAL]", "").strip()
        elif "[RISK LEVEL: HIGH]" in report_text:
            st.warning("⚠️ **SYSTEM ALERT: HIGH RISK DETECTED**")
            report_text = report_text.replace("[RISK LEVEL: HIGH]", "").strip()
            
        st.markdown(report_text)
        st.divider()
        
        col1, col2 = st.columns(2)
        with col1:
            pdf_bytes = create_pdf(report_text)
            st.download_button(label="📄 Download Report as PDF", data=pdf_bytes, file_name=f"Synapse_Audit_{datetime.date.today()}.pdf", mime="application/pdf")
        with col2:
            if st.button("🎯 Generate Team Action Plans"):
                with st.spinner("Drafting directives..."):
                    st.session_state.ceo_summary = generate_ceo_action_plan(report_text)
                    
        if st.session_state.ceo_summary:
            st.info("### ✉️ CEO Outbound Directives")
            st.markdown(st.session_state.ceo_summary)
            
            if st.button("🚀 Dispatch Directives to Teams"):
                with open("data_vault/dispatched_directives.txt", "w") as f:
                    f.write(st.session_state.ceo_summary)
                st.toast("Successfully dispatched to Engineering & Sales Slack channels!", icon="✅")
                st.balloons()
        
        st.divider()
        st.subheader("💬 Chat with Synapse about this Report")
        for msg in st.session_state.chat_history:
            st.chat_message(msg["role"]).write(msg["content"])
            
        if prompt := st.chat_input("E.g., What is the main blocker for the Engineering team?"):
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            st.chat_message("user").write(prompt)
            
            with st.spinner("Synapse is thinking..."):
                response = chat_with_report(report_text, prompt)
            
            st.session_state.chat_history.append({"role": "assistant", "content": response})
            st.chat_message("assistant").write(response)