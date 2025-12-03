# Agentic Sales Pipeline Architecture

```mermaid
graph TD
    %% Nodes
    User([User Input])
    Supervisor{Supervisor Agent<br/>(LLM)}
    
    subgraph "Backend API (FastAPI)"
        WS[WebSocket Endpoint]
        
        subgraph "LangGraph Workflow"
            Start((Start))
            LeadNode[Lead Research Node<br/>(Google Search, Scraper, Hunter.io)]
            
            subgraph "Parallel Execution (One per Lead)"
                DeepNode[Deep Research Node<br/>(News, Deep Scraper)]
                OutreachNode[Outreach Node<br/>(Email Generator)]
            end
            
            End((End))
        end
    end
    
    DB[(SQLite Database)]
    Frontend[Frontend UI<br/>(React + Sidebar)]

    %% Flow
    User --> WS
    WS --> Supervisor
    
    Supervisor -- "Action: execute_workflow" --> Start
    Supervisor -- "Action: greeting/ask_info" --> WS
    
    Start --> LeadNode
    LeadNode -- "Found Leads" --> DeepNode
    DeepNode -- "Research Data" --> OutreachNode
    OutreachNode --> End
    
    %% Database Interactions
    LeadNode -. "Save Leads" .-> DB
    OutreachNode -. "Save Emails" .-> DB
    
    %% Real-time Updates
    LeadNode -. "Stream Events" .-> WS
    DeepNode -. "Stream Events" .-> WS
    OutreachNode -. "Stream Events" .-> WS
    
    WS -. "WebSocket JSON Updates" .-> Frontend

    %% Styling
    style Supervisor fill:#f9f,stroke:#333,stroke-width:2px
    style LeadNode fill:#bbf,stroke:#333,stroke-width:2px
    style DeepNode fill:#dfd,stroke:#333,stroke-width:2px
    style OutreachNode fill:#dfd,stroke:#333,stroke-width:2px
    style DB fill:#ff9,stroke:#333,stroke-width:2px
```

## Component Description

1.  **Supervisor Agent**: The entry point. It analyzes user messages to decide if it should chat, ask for more info, or trigger the sales workflow.
2.  **Lead Research Node**:
    *   Takes the user's query (e.g., "Fintech in Bangalore").
    *   Uses **Google Search** to find company lists.
    *   Uses **Company Extractor** to scrape domains.
    *   Uses **Email Finder** (Hunter.io) to find contact details.
    *   **Persists** found leads to the Database immediately.
3.  **Parallel Execution**:
    *   The workflow splits (fans out) based on the number of leads found.
    *   Each lead is processed independently in a **Subgraph**.
4.  **Deep Research Node**:
    *   Searches for recent news and scrapes the company website.
    *   Updates the lead's status to `researched`.
5.  **Outreach Node**:
    *   Uses the research data and product description to generate a personalized email.
    *   **Persists** the generated email to the Database.
    *   Updates the lead's status to `completed`.
6.  **Frontend**:
    *   Receives real-time state updates via WebSocket.
    *   Displays leads in an interactive Sidebar.
