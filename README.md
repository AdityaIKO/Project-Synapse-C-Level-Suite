

# 🧠 Project Synapse: Enterprise AI Operations Platform

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red.svg)](https://streamlit.io/)
[![Google Gemini](https://img.shields.io/badge/AI-Google_Gemini_2.5_Flash-orange.svg)](https://deepmind.google/technologies/gemini/)
[![Jira API](https://img.shields.io/badge/Integration-Atlassian_Jira-blue.svg)](https://developer.atlassian.com/cloud/jira/platform/rest/v3/intro/)

**Synapse** is a multi-tenant, AI-powered Executive Dashboard that autonomously cross-references live engineering velocity, customer support logs, and corporate strategy to identify structural alignment risks before they become critical failures. 

### 🚀 1-Minute Walkthrough


https://github.com/user-attachments/assets/00d000d6-7641-4609-9541-d110fe9374d8


---

## 💡 The Problem & The Benefit

**The Problem:** In large organizations, departments operate in silos. Sales promises features to secure enterprise deals, Customer Support battles legacy platform crashes, and Engineering is blind to the shifting revenue priorities. By the time the CEO realizes these teams are misaligned, the deadline is missed and the contract is lost.

**The Synapse Benefit:** * **Instant Gap Analysis:** Replaces weeks of cross-departmental sync meetings with a 10-second AI audit.
* **Proactive Risk Mitigation:** Detects when engineering velocity does not support the current executive strategy.
* **Automated Directives:** Eliminates managerial bottleneck by instantly drafting and dispatching corrective action plans to specific teams.
* **Single Source of Truth:** Centralizes offline documents and live API data into one secure, executive-level view.

---

## 🏗️ System Architecture

```mermaid
graph TD
    A[CEO / User] -->|Defines Objective| B(Streamlit Multi-Role Dashboard)
    
    subgraph Data Vault    
    C[Strategy & Sales .txt] -.->|Read| B
    D[Support Logs .csv] -.->|Read| B
    end
    
    subgraph Live Integrations
    E[Atlassian Jira API] -.->|Live JQL Fetch| B
    end
    
    B -->|Cross-References Data| F{Google Gemini 2.5 Flash}
    F -->|Synthesizes Structural Gaps| B
    
    B -->|Exports| G[Markdown / PDF Report]
    B -->|State Management| H[(Report Archive DB)]
    B -->|Internal Comms| I[One-Click Dispatch to Teams]
