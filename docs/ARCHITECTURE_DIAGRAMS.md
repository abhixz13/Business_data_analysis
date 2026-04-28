# System Architecture Diagram

This document contains visual diagrams of the Universal QBR Analytics System architecture.

---

## High-Level System Flow

```mermaid
graph TD
    A[User: Natural Language Query] --> B[Query Parser]
    B --> C{Term Recognized?}
    C -->|Yes| D[Build Query Intent]
    C -->|No| E[Ask Clarifying Question]
    E --> F[Learn Mapping]
    F --> D
    D --> G[DuckDB Engine]
    G --> H[Execute SQL Query]
    H --> I[Insight Generator]
    I --> J[Output Formatter]
    J --> K[Display Results]
    K --> L[📊 Insights]
    K --> M[📋 Data Table]
    K --> N[📈 Chart]
    
    style A fill:#e1f5ff
    style K fill:#d4edda
    style L fill:#fff3cd
    style M fill:#fff3cd
    style N fill:#fff3cd
```

---

## Module Architecture

```mermaid
graph LR
    subgraph "Data Layer"
        A1[DuckDB Cache]
        A2[Knowledge Files]
        A3[Session State]
    end
    
    subgraph "Processing Layer"
        B1[knowledge_loader.py]
        B2[query_parser.py]
        B3[duckdb_engine.py]
        B4[insight_generator.py]
        B5[output_formatter.py]
        B6[session_memory.py]
    end
    
    subgraph "Interface Layer"
        C1[Jupyter Notebook]
        C2[run_analysis function]
    end
    
    A2 --> B1
    A1 --> B3
    A3 --> B6
    B1 --> B2
    B2 --> B3
    B3 --> B4
    B4 --> B5
    B6 --> B2
    C1 --> C2
    C2 --> B1
    C2 --> B2
    
    style A1 fill:#ffe6e6
    style A2 fill:#ffe6e6
    style A3 fill:#ffe6e6
    style B1 fill:#e6f3ff
    style B2 fill:#e6f3ff
    style B3 fill:#e6f3ff
    style B4 fill:#e6f3ff
    style B5 fill:#e6f3ff
    style B6 fill:#e6f3ff
    style C1 fill:#e6ffe6
    style C2 fill:#e6ffe6
```

---

## Query Processing Pipeline

```mermaid
sequenceDiagram
    participant U as User
    participant N as Notebook
    participant P as Query Parser
    participant K as Knowledge Config
    participant S as Session Memory
    participant D as DuckDB Engine
    participant I as Insight Generator
    participant O as Output Formatter
    
    U->>N: Enter query
    N->>P: parse_query(query)
    P->>K: Load aliases & metrics
    P->>S: Check learned mappings
    
    alt Term not recognized
        P->>U: Ask clarifying question
        U->>P: Provide answer
        P->>S: Store learned mapping
    end
    
    P->>N: Return QueryIntent
    N->>D: execute_query(intent)
    D->>D: Build SQL
    D->>D: Execute query
    D->>N: Return DataFrame
    N->>I: generate_insights(df)
    I->>N: Return insights list
    N->>O: format_output(df, insights)
    O->>U: Display Insights + Table + Chart
```

---

## Knowledge File Structure

```mermaid
graph TB
    A[Knowledge File<br/>YAML in Markdown]
    
    subgraph "Required Sections"
        B1[dataset]
        B2[columns]
        B3[aliases]
        B4[metrics]
        B5[time]
        B6[dimensions]
    end
    
    subgraph "Optional Sections"
        C1[data_quality]
        C2[derived_metrics]
        C3[business_rules]
        C4[extensions]
    end
    
    A --> B1
    A --> B2
    A --> B3
    A --> B4
    A --> B5
    A --> B6
    A -.-> C1
    A -.-> C2
    A -.-> C3
    A -.-> C4
    
    B1 --> D1[name, paths, active]
    B2 --> D2[type, description, samples]
    B3 --> D3[user_term → column]
    B4 --> D4[aggregation, format]
    B5 --> D5[primary_column, type]
    B6 --> D6[grouping columns]
    
    style A fill:#ffd700
    style B1 fill:#90ee90
    style B2 fill:#90ee90
    style B3 fill:#90ee90
    style B4 fill:#90ee90
    style B5 fill:#90ee90
    style B6 fill:#90ee90
    style C1 fill:#add8e6
    style C2 fill:#add8e6
    style C3 fill:#add8e6
    style C4 fill:#add8e6
```

---

## Data Flow for YoY Query

```mermaid
graph TD
    A[User Query:<br/>"Q3 FY26 vs Q3 FY25<br/>pApp bookings"] --> B[Parse Intent]
    B --> C[Extract Filters:<br/>- Product: pApp<br/>- Quarters: Q3'25, Q3'26]
    C --> D[Build SQL:<br/>SELECT geography,<br/>quarter, SUM]
    D --> E[Execute Query]
    E --> F[Raw Results<br/>Long Format]
    F --> G[Pivot by Quarter]
    G --> H[Calculate Deltas:<br/>Q3'26 - Q3'25]
    H --> I[Calculate Growth %:<br/>delta / Q3'25]
    I --> J[Detect Patterns:<br/>- Largest value<br/>- Best growth<br/>- Largest decline]
    J --> K[Format Output:<br/>- Insights bullets<br/>- Currency format<br/>- Color coding]
    K --> L[Display to User]
    
    style A fill:#e1f5ff
    style L fill:#d4edda
```

---

## Session Memory Flow

```mermaid
stateDiagram-v2
    [*] --> NewSession: Notebook starts
    NewSession --> LoadKnowledge: Load dataset
    LoadKnowledge --> LoadSession: Load learned mappings
    LoadSession --> Ready: Ready for queries
    
    Ready --> ParseQuery: User enters query
    ParseQuery --> CheckAlias: Term lookup
    
    CheckAlias --> Execute: Found in aliases
    CheckAlias --> CheckSession: Not in aliases
    CheckSession --> Execute: Found in session
    CheckSession --> AskUser: Not found
    
    AskUser --> LearnMapping: User answers
    LearnMapping --> SaveSession: Store in session
    SaveSession --> Execute: Continue with query
    
    Execute --> Display: Show results
    Display --> Ready: Wait for next query
    
    Ready --> [*]: Notebook closes
```

---

## Adding New Dataset Flow

```mermaid
graph LR
    A[New Dataset<br/>Excel File] --> B[Convert to<br/>DuckDB]
    B --> C[Create Knowledge<br/>File from Template]
    C --> D[Fill Required<br/>Sections]
    D --> E[Add Optional<br/>Sections]
    E --> F{Validate}
    F -->|Fail| G[Fix Errors]
    G --> F
    F -->|Pass| H[Update Dataset<br/>Registry]
    H --> I[Set Active]
    I --> J[Query in<br/>Notebook]
    
    style A fill:#ffe6e6
    style J fill:#e6ffe6
```

---

## Output Generation Pipeline

```mermaid
graph TD
    A[DataFrame from DuckDB] --> B{Generate Insights}
    
    B --> C1[Detect Largest Value]
    B --> C2[Detect Best Growth]
    B --> C3[Detect Largest Decline]
    B --> C4[Count Significant Changes]
    
    C1 --> D[Prioritize Top 3-4]
    C2 --> D
    C3 --> D
    C4 --> D
    
    D --> E[Format as Bullets<br/>with Icons]
    
    A --> F{Format Table}
    F --> G1[Apply Currency Format]
    F --> G2[Apply % Format]
    F --> G3[Color Coding]
    F --> G4[Enable Sorting]
    
    G1 --> H[Interactive Table<br/>via itables]
    G2 --> H
    G3 --> H
    G4 --> H
    
    A --> I{Chart Requested?}
    I -->|Yes| J[Auto-Select<br/>Chart Type]
    I -->|No| K[Skip Chart]
    J --> L[Generate Plotly<br/>Chart]
    
    E --> M[Display Section 1:<br/>Insights]
    H --> N[Display Section 2:<br/>Table]
    L --> O[Display Section 3:<br/>Chart]
    K --> O
    
    M --> P[Complete Output]
    N --> P
    O --> P
    
    style A fill:#e1f5ff
    style P fill:#d4edda
```

---

## Technology Stack

```mermaid
graph TB
    subgraph "User Interface"
        A1[Jupyter Notebook]
        A2[IPython Display]
        A3[ipywidgets]
    end
    
    subgraph "Visualization"
        B1[plotly]
        B2[itables]
    end
    
    subgraph "Processing"
        C1[Python 3.14]
        C2[pandas 3.0]
        C3[PyYAML]
    end
    
    subgraph "Data Storage"
        D1[DuckDB 1.5]
        D2[JSON Session State]
    end
    
    A1 --> C1
    A2 --> B2
    A2 --> B1
    C1 --> C2
    C1 --> C3
    C2 --> D1
    C1 --> D2
    
    style A1 fill:#90ee90
    style B1 fill:#add8e6
    style B2 fill:#add8e6
    style C1 fill:#ffd700
    style C2 fill:#ffd700
    style C3 fill:#ffd700
    style D1 fill:#ffb6c1
    style D2 fill:#ffb6c1
```

---

## Error Handling Flow

```mermaid
graph TD
    A[User Query] --> B{Validation}
    
    B -->|Invalid Dataset| C1[Error: Dataset not found]
    B -->|Invalid Column| C2[Error: Column not in schema]
    B -->|Invalid Metric| C3[Error: Metric undefined]
    B -->|Valid| D[Parse Query]
    
    C1 --> Z[Display Error + Fix Guidance]
    C2 --> Z
    C3 --> Z
    
    D --> E{SQL Generation}
    E -->|Syntax Error| F1[Error: Invalid SQL]
    E -->|Valid| G[Execute Query]
    
    F1 --> Z
    
    G --> H{Query Execution}
    H -->|Connection Error| I1[Error: DuckDB connection]
    H -->|No Results| I2[Warning: Empty result set]
    H -->|Success| J[Generate Insights]
    
    I1 --> Z
    I2 --> Y[Display Empty Table + Suggestion]
    
    J --> K{Insight Generation}
    K -->|No Patterns| L[Display Generic Insights]
    K -->|Patterns Found| M[Display Specific Insights]
    
    L --> N[Format Output]
    M --> N
    N --> O[Display to User]
    
    style A fill:#e1f5ff
    style O fill:#d4edda
    style Z fill:#ffcccc
    style Y fill:#fff3cd
```

---

## Deployment Architecture

```mermaid
graph TB
    subgraph "Development Environment"
        A1[Cursor IDE]
        A2[Local Jupyter Server]
        A3[Git Repository]
    end
    
    subgraph "File System"
        B1[.agents/datasets/<br/>Knowledge Files]
        B2[cache/<br/>DuckDB Files]
        B3[notebooks/<br/>User Notebooks]
        B4[src/qbr_analyzer/<br/>Python Modules]
        B5[.session/<br/>State Files]
    end
    
    subgraph "Runtime Components"
        C1[Python 3.14<br/>Virtual Environment]
        C2[Jupyter Kernel]
        C3[DuckDB Engine]
    end
    
    A1 --> A2
    A1 --> A3
    A2 --> C2
    C2 --> C1
    C1 --> B4
    C1 --> B1
    C1 --> B2
    C1 --> B5
    C3 --> B2
    A3 --> B1
    A3 --> B3
    A3 --> B4
    
    style A1 fill:#90ee90
    style B1 fill:#add8e6
    style B2 fill:#add8e6
    style B3 fill:#add8e6
    style B4 fill:#ffd700
    style B5 fill:#ffb6c1
```

---

These diagrams can be rendered in any markdown viewer that supports Mermaid syntax (including GitHub, GitLab, and many IDEs).
