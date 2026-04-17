import os
import requests
import google.generativeai as genai
from dotenv import load_dotenv

# 1. Load Environment Variables securely from the .env file
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
JIRA_DOMAIN = os.getenv("JIRA_DOMAIN")
JIRA_EMAIL = os.getenv("JIRA_EMAIL")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")

def get_jira_issues():
    """Fetches live tickets from your Jira Kanban board."""
    print("Fetching live Engineering data from Jira...")
    url = f"https://{JIRA_DOMAIN}/rest/api/3/search"
    auth = (JIRA_EMAIL, JIRA_API_TOKEN)
    headers = {"Accept": "application/json"}
    
    # We want to pull all unresolved tickets to see what is currently happening
    query = {"jql": "resolution = Unresolved", "maxResults": 10}
    
    response = requests.get(url, headers=headers, auth=auth, params=query)
    
    if response.status_code != 200:
        return f"Error fetching Jira data: {response.text}"
        
    issues = response.json().get('issues', [])
    report = "LIVE JIRA TICKETS:\n"
    for issue in issues:
        key = issue['key']
        summary = issue['fields']['summary']
        status = issue['fields']['status']['name']
        report += f"- [{key}] {summary} (Status: {status})\n"
    return report

def read_local_files():
    """Reads the strategy and support files from the data vault."""
    print("Reading Business Strategy and Support Logs...")
    with open("data_vault/q3_strategy.txt", "r") as f:
        strategy = f.read()
    with open("data_vault/zendesk_tickets.csv", "r") as f:
        support = f.read()
    return strategy, support

def generate_synapse_report(strategy, support, jira_data):
    """Sends all data to Gemini 1.5 Pro to act as the Chief of Staff."""
    print("Synapse AI is analyzing cross-departmental data...")
    
    model = genai.GenerativeModel('gemini-1.5-pro')
    
    system_prompt = f"""
    You are the AI Chief of Staff. Your job is to find 'Structural Gaps' by cross-referencing three sources of company data.
    
    1. BUSINESS STRATEGY (What Sales promised):
    {strategy}
    
    2. CUSTOMER SUPPORT (What customers are screaming about):
    {support}
    
    3. ENGINEERING REALITY (What devs are actually working on right now):
    {jira_data}
    
    Task: Write an aggressive, highly professional Executive Warning Report. 
    Point out EXACTLY why the Q3 strategy (V2 Dashboard) will fail based on the fact that engineers are distracted by the bugs found in the support logs. 
    Output in clean Markdown with professional formatting, bullet points, and an 'Action Plan'.
    """
    
    response = model.generate_content(system_prompt)
    return response.text

def main():
    print("--- PROJECT SYNAPSE INITIALIZED ---\n")
    
    # 1. Gather Data
    jira_data = get_jira_issues()
    strategy, support = read_local_files()
    
    # 2. Generate Report
    final_report = generate_synapse_report(strategy, support, jira_data)
    
    # 3. Save Report
    with open("FINAL_SYNAPSE_REPORT.md", "w") as f:
        f.write(final_report)
        
    print("\nSUCCESS! Check FINAL_SYNAPSE_REPORT.md for the output.")

if __name__ == "__main__":
    main()