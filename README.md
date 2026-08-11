# Industrial AI Multi-Agent Investigation Platform

An enterprise-style **Industrial AI platform** for predictive maintenance, equipment condition monitoring, intelligent alarm investigation, failure prediction, Remaining Useful Life (RUL) estimation, sensor forecasting, RAG-based engineering knowledge retrieval, maintenance decision support, and multi-agent orchestration.

The platform combines **ASP.NET Core, FastAPI, Azure OpenAI, Azure AI Search, Machine Learning, Retrieval-Augmented Generation (RAG), Agentic AI, and Multi-Agent AI** to demonstrate an end-to-end industrial AI engineering solution.

---

## Overview

Industrial maintenance teams often need to investigate information distributed across multiple systems, including:

- Live sensor readings
- Equipment health information
- Historical telemetry
- Failure predictions
- Maintenance history
- Equipment manuals
- Standard Operating Procedures (SOPs)
- Maintenance requirements

This platform combines those information sources through specialised AI agents and generates **evidence-grounded maintenance recommendations and investigation reports**.

The current implementation uses **Machine M-101**, a simulated centrifugal process pump, to demonstrate the complete workflow without requiring access to a real industrial environment.

---

## Key Features

- Equipment condition monitoring
- Predictive maintenance
- Failure probability estimation
- Remaining Useful Life (RUL) estimation
- Sensor forecasting
- Intelligent alarm investigation
- Root-cause assistance
- Maintenance history analysis
- RAG-based manual and SOP search
- Maintenance planning
- Spare-parts recommendations
- Human-in-the-loop approval
- Evidence-grounded report generation
- Agent execution traceability
- Tool execution traceability
- Multi-agent orchestration

---

# Multi-Agent Architecture

The platform uses a **Multi-Agent Supervisor** to analyse the user's request and coordinate specialised AI agents.

```text
                         User
                          │
                          ▼
                Multi-Agent Supervisor
                          │
         ┌────────────────┼────────────────┐
         │                │                │
         ▼                ▼                ▼
    Sensor Agent    Prediction Agent   Knowledge Agent
         │                │                │
         ▼                ▼                ▼
  ReadSensorTool    PredictFailureTool  SearchKnowledgeTool
  EquipmentHealth   ForecastTool        Enterprise RAG
         │                │                │
         └────────────┬───┴───────┬────────┘
                      │           │
                      ▼           │
               Maintenance Agent │
                      │           │
                      ▼           │
             MaintenanceHistoryTool
                      │
                      ▼
                Reporting Agent
                      │
                      ▼
              GenerateReportTool
                      │
                      ▼
                Final AI Report
```

The Supervisor does not need to execute every agent for every request.

Instead, the planner selects only the agents required to answer the user's question.

---

# Specialised Agents

## Sensor Agent

The Sensor Agent is responsible for understanding the current physical condition of industrial equipment.

### Tools

```text
ReadSensorTool
EquipmentHealthTool
```

### Responsibilities

- Retrieve machine telemetry
- Analyse equipment condition
- Calculate equipment health
- Identify abnormal sensor readings
- Detect critical operating conditions
- Identify shutdown indicators

---

## Prediction Agent

The Prediction Agent performs predictive-maintenance analysis.

### Tools

```text
PredictFailureTool
ForecastTool
```

### Responsibilities

- Estimate failure probability
- Calculate prediction confidence
- Identify likely failure modes
- Estimate Remaining Useful Life
- Detect anomalies
- Forecast future sensor behaviour
- Identify deterioration trends

---

## Knowledge Agent

The Knowledge Agent retrieves engineering information from enterprise documents using RAG.

### Tools and Services

```text
SearchKnowledgeTool
Enterprise RAG
Azure AI Search
```

### Responsibilities

- Search equipment manuals
- Search Standard Operating Procedures
- Retrieve operating limits
- Retrieve shutdown procedures
- Retrieve inspection procedures
- Retrieve troubleshooting instructions
- Return relevant source citations

---

## Maintenance Agent

The Maintenance Agent analyses historical maintenance information and prepares maintenance recommendations.

### Tool

```text
MaintenanceHistoryTool
```

### Responsibilities

- Retrieve previous maintenance records
- Identify recurring equipment problems
- Identify previous component replacements
- Detect overdue maintenance
- Recommend inspection or replacement
- Determine maintenance priority
- Suggest required spare parts
- Support maintenance planning

---

## Reporting Agent

The Reporting Agent combines evidence collected by the specialised agents.

### Tool

```text
GenerateReportTool
```

### Responsibilities

- Combine structured evidence
- Generate the final investigation report
- Explain model uncertainty
- Include evidence limitations
- Include verified citations
- Present maintenance recommendations
- Present human approval requirements

---

# Agent vs Tool

A **tool** performs a specific bounded operation.

Example:

```text
ReadSensorTool
      │
      ▼
Retrieve machine telemetry
```

An **agent** owns a larger responsibility and can use multiple tools.

Example:

```text
          Sensor Agent
               │
        ┌──────┴──────┐
        ▼             ▼
 ReadSensorTool   EquipmentHealthTool
        │             │
        ▼             ▼
   Telemetry      Health Analysis
```

This separation allows the platform to scale by adding new tools without placing all responsibilities inside one large agent.

---

# End-to-End Request Flow

The complete request path is:

```text
User
 │
 ▼
ASP.NET Core MVC Frontend
 │
 ▼
IndustrialAI.API
 │
 ▼
AgentController
 │
 ▼
AgentService
 │
 ▼
FastAPI AI Service
 │
 ▼
Multi-Agent Supervisor
 │
 ▼
Planner / Reasoning
 │
 ▼
Specialised Agents
 │
 ▼
Agent Tools
 │
 ▼
Shared Evidence
 │
 ▼
Reporting Agent
 │
 ▼
Final AI Report
 │
 ▼
IndustrialAI.API
 │
 ▼
ASP.NET MVC
 │
 ▼
Investigation Result
```

---

# Technology Stack

## Backend

- ASP.NET Core
- .NET
- FastAPI
- Python
- REST APIs

## Artificial Intelligence

- Azure OpenAI
- Large Language Models
- Agentic AI
- Multi-Agent Orchestration
- Retrieval-Augmented Generation
- Prompt Engineering
- Tool Calling
- Evidence-grounded generation

## Machine Learning

- Python
- scikit-learn
- Failure prediction
- Anomaly detection
- Remaining Useful Life estimation
- Time-series forecasting

## Microsoft Azure

- Azure OpenAI
- Azure AI Search
- Azure Blob Storage
- Azure SQL
- Azure Container Apps
- Azure Key Vault
- Azure Monitor

## Frontend

- ASP.NET Core MVC
- Razor Views
- HTML
- CSS
- JavaScript

## DevOps

- Docker
- Git
- GitHub
- GitHub Actions

---

# Solution Structure

The .NET solution follows a Clean Architecture style.

```text
IndustrialAIPlatform
│
├── src
│   │
│   ├── IndustrialAI.API
│   ├── IndustrialAI.Application
│   ├── IndustrialAI.Contracts
│   ├── IndustrialAI.Domain
│   ├── IndustrialAI.Infrastructure
│   ├── IndustrialAI.Shared
│   ├── IndustrialAI.Worker
│   └── IndustrialAI.AIService
│
└── IndustrialAI.Web
```

---

# Python AI Service Structure

The Python AI service contains the Agentic AI and Multi-Agent implementation.

```text
IndustrialAI.AIService
│
├── app
│   │
│   ├── agents
│   │   ├── supervisor_agent.py
│   │   ├── planner.py
│   │   ├── reasoning.py
│   │   ├── memory.py
│   │   ├── tool_registry.py
│   │   ├── sensor_agent.py
│   │   ├── prediction_agent.py
│   │   ├── knowledge_agent.py
│   │   ├── maintenance_agent.py
│   │   └── reporting_agent.py
│   │
│   ├── tools
│   │   ├── read_sensor_tool.py
│   │   ├── equipment_health_tool.py
│   │   ├── predict_failure_tool.py
│   │   ├── forecast_tool.py
│   │   ├── search_knowledge_tool.py
│   │   ├── maintenance_history_tool.py
│   │   └── generate_report_tool.py
│   │
│   ├── services
│   ├── prediction
│   ├── maintenance
│   ├── schemas
│   ├── models
│   ├── api
│   └── main.py
│
├── trained_models
│   ├── anomaly_model.pkl
│   └── failure_model.pkl
│
└── requirements.txt
```

---

# Example Machine — M-101

Machine M-101 is used as a simulated industrial asset for demonstrating the platform.

## Equipment

```text
Machine ID:        M-101
Equipment Type:    Centrifugal Process Pump
Service:           Cooling-water circulation
Criticality:       High
Nominal Speed:     1450 RPM
```

The pump circulates cooling water through a process heat-exchanger loop.

Loss of cooling-water flow may result in process overheating and production shutdown.

---

# Example M-101 Telemetry

| Parameter | Example Value |
|---|---:|
| Bearing Temperature | 96.5 °C |
| Motor Temperature | 101.0 °C |
| Vibration | 13.2 mm/s RMS |
| Pressure | 5.8 bar |
| Flow Rate | 118.0 m³/h |
| RPM | 1447 |
| Humidity | 48% |
| Motor Current | 72.5 A |
| Power Demand | 38.4 kW |

Example health assessment:

```text
Machine:       M-101
Health Score:  10/100
Condition:     Critical
Priority:      P1 - Immediate
```

---

# Example Queries

The MVC frontend can submit natural-language investigation requests.

### Equipment Information

```text
What is the operating purpose of Machine M-101?
```

### Condition Monitoring

```text
Assess the current condition of Machine M-101.
```

### Predictive Maintenance

```text
Predict failure and remaining useful life for Machine M-101.
```

### Sensor Forecasting

```text
Forecast M-101 temperature and vibration for the next six hours.
```

### Alarm Investigation

```text
Investigate the high-vibration alarm for Machine M-101 using sensor
data, prediction, manuals and maintenance history.
```

### Full Investigation

```text
Should we stop Machine M-101?

Assess its current condition, predict failure and remaining useful life,
check the manual and maintenance history, prepare a maintenance plan
with required spare parts, and generate a final report.
```

---

# Dynamic Agent Selection

The Supervisor selects agents according to the request.

## Knowledge Request

Input:

```text
What is the operating purpose of Machine M-101?
```

Execution:

```text
User Request
     │
     ▼
Knowledge Agent
     │
     ▼
SearchKnowledgeTool
     │
     ▼
Reporting Agent
     │
     ▼
Final Answer
```

Agents:

```text
knowledge_agent
reporting_agent
```

Tools:

```text
search_knowledge
generate_report
```

---

## Condition Monitoring Request

Input:

```text
Assess the current condition of Machine M-101.
```

Execution:

```text
User Request
     │
     ▼
Sensor Agent
     │
     ├── ReadSensorTool
     │
     └── EquipmentHealthTool
     │
     ▼
Reporting Agent
     │
     ▼
Condition Report
```

---

## Predictive Maintenance Request

Input:

```text
Predict failure and remaining useful life for Machine M-101.
```

Execution:

```text
User Request
     │
     ▼
Sensor Agent
     │
     ▼
Prediction Agent
     │
     ▼
Reporting Agent
     │
     ▼
Prediction Report
```

---

## Forecast Request

Input:

```text
Forecast M-101 temperature and vibration for the next six hours.
```

Execution:

```text
User Request
     │
     ▼
Sensor Agent
     │
     ▼
Prediction Agent
     │
     ├── PredictFailureTool
     │
     └── ForecastTool
     │
     ▼
Reporting Agent
     │
     ▼
Forecast Report
```

---

# Full Multi-Agent Investigation

Example request:

```text
Should we stop Machine M-101?

Assess its current condition, predict failure and remaining useful life,
check the manual and maintenance history, prepare a maintenance plan
with required spare parts, and generate a final report.
```

The Supervisor coordinates all five specialised agents.

```text
                       User Request
                            │
                            ▼
                 Multi-Agent Supervisor
                            │
                            ▼
                      Sensor Agent
                            │
               ┌────────────┴────────────┐
               ▼                         ▼
        ReadSensorTool           EquipmentHealthTool
               │                         │
               └────────────┬────────────┘
                            │
                            ▼
                    Prediction Agent
                            │
                            ▼
                  PredictFailureTool
                            │
                            ▼
                     Knowledge Agent
                            │
                            ▼
                  SearchKnowledgeTool
                            │
                            ▼
                    Maintenance Agent
                            │
                            ▼
                MaintenanceHistoryTool
                            │
                            ▼
                     Reporting Agent
                            │
                            ▼
                   GenerateReportTool
                            │
                            ▼
                Final Investigation Report
```

---

# Example Investigation Result

A full M-101 investigation may produce:

```text
Machine:
M-101

Condition:
Critical

Health Score:
10/100

ML Failure Probability:
49%

Prediction Confidence:
51%

Leading Suspected Failure:
Drive-end bearing degradation

Rule-based Remaining Useful Life:
2–8 hours

Maintenance Priority:
P1 - Immediate

Recommended Decision:
Immediate shutdown

Proposed Spare Parts:
- Drive-end bearing
- Bearing seals
- Approved bearing lubricant

Human Approval:
Required
```

The ML failure probability does not override deterministic safety limits.

For example, if documented temperature or vibration shutdown thresholds have already been exceeded, the platform can recommend shutdown even when ML confidence is low.

---

# Predictive Maintenance Workflow

```text
Current Telemetry
       │
       ▼
Equipment Health Analysis
       │
       ▼
Failure Prediction
       │
       ▼
Remaining Useful Life
       │
       ▼
Historical Maintenance
       │
       ▼
Manual / SOP Evidence
       │
       ▼
Maintenance Decision
       │
       ▼
Human Review
```

The platform can assist with:

- Detecting equipment degradation
- Estimating failure probability
- Estimating Remaining Useful Life
- Identifying maintenance priorities
- Recommending inspections
- Recommending component replacement
- Reducing investigation time
- Supporting planned maintenance

---

# Intelligent Alarm Investigation

Traditional alarm systems typically identify only a threshold violation.

The platform can combine multiple evidence sources.

```text
High-Vibration Alarm
         │
         ▼
Current Sensor Readings
         +
Historical Trend
         +
Failure Prediction
         +
Maintenance History
         +
Equipment Manual
         │
         ▼
Multi-Agent Investigation
         │
         ▼
Probable Root Cause
         │
         ▼
Maintenance Recommendation
```

Example:

```text
Severe Vibration
       +
High Bearing Temperature
       +
Previous Bearing Wear
       +
Darkened Lubricant
       │
       ▼
Possible Drive-End Bearing Degradation
```

The result remains a decision-support recommendation and should be reviewed by qualified personnel.

---

# RAG-Based Engineering Knowledge

The Knowledge Agent integrates with the existing Enterprise RAG service.

```text
Engineering Documents
         │
         ▼
Azure Blob Storage
         │
         ▼
Document Ingestion
         │
         ▼
Azure AI Search
         │
         ▼
Hybrid / Vector Retrieval
         │
         ▼
Knowledge Agent
         │
         ▼
Grounded Answer + Citations
```

Documents may include:

- Equipment manuals
- Standard Operating Procedures
- Maintenance procedures
- Troubleshooting guides
- Inspection procedures
- Shutdown instructions
- Restart procedures

Example question:

```text
What is the operating purpose of Machine M-101?
```

Example response:

```text
Machine M-101 is a centrifugal process pump used for circulating
cooling water through the process heat-exchanger loop.

Source:
IndustrialAI_M101_Test_Manual.pdf, page 3
```

---

# Evidence Grounding and Guardrails

The Reporting Agent is **not treated as the source of operational facts**.

The platform follows evidence-grounding rules.

- Sensor values must come from Sensor Agent evidence.
- Equipment-health scores must come from `EquipmentHealthTool`.
- Failure probabilities must come from Prediction Agent evidence.
- Manual guidance requires Knowledge Agent evidence.
- Maintenance claims require Maintenance Agent evidence.
- Forecast claims require `ForecastTool` evidence.
- Numeric confidence values must not be invented.
- Rule-based RUL must be labelled as rule-based.
- Historical trends require historical evidence.
- Citations must originate from retrieved document metadata.
- Missing evidence must be explicitly reported.
- Critical recommendations require human review.

This architecture is intended to reduce hallucination and improve **groundedness, explainability, auditability, and traceability**.

---

# Human-in-the-Loop Safety

The platform is designed as an **industrial decision-support system**.

It does not autonomously control industrial machinery.

```text
AI Detects Critical Condition
            │
            ▼
AI Collects Supporting Evidence
            │
            ▼
AI Generates Recommendation
            │
            ▼
Maintenance Engineer Reviews
            │
            ▼
Supervisor / Authorised Engineer Approves
            │
            ▼
Work Order Created
            │
            ▼
Authorised Personnel Perform Maintenance
            │
            ▼
Inspection / Verification
            │
            ▼
Restart Approval
```

Existing PLC, SCADA, safety interlocks, operating procedures, and authorised engineering personnel remain authoritative.

---

# Virtual Industrial Environment

The project does not require access to a real factory.

Synthetic and simulated industrial data are used while maintaining interfaces that could later connect to production systems.

## Development Sensor Source

```text
Machine Simulator
       │
       ▼
Synthetic Telemetry
       │
       ▼
ReadSensorTool
       │
       ▼
Sensor Agent
```

## Potential Production Sensor Source

```text
Industrial Equipment
        │
        ▼
PLC / Sensors
        │
        ▼
SCADA / OPC-UA / MQTT
        │
        ▼
Azure IoT Hub
        │
        ▼
Telemetry Service
        │
        ▼
Sensor Agent
```

---

# Maintenance Data Integration

Development:

```text
Synthetic Maintenance Records
             │
             ▼
MaintenanceHistoryTool
             │
             ▼
Maintenance Agent
```

Possible production architecture:

```text
SAP PM / IBM Maximo / Dynamics 365 / CMMS
                    │
                    ▼
             Integration API
                    │
                    ▼
         MaintenanceHistoryTool
                    │
                    ▼
            Maintenance Agent
```

---

# Production Data Sources

The architecture could later integrate with the following systems.

## Sensor Agent

```text
PLC
SCADA
OPC-UA
MQTT
Azure IoT Hub
Industrial Historians
```

## Prediction Agent

```text
Historical Telemetry
Failure Records
Maintenance Outcomes
Trained ML Models
Model Registry
```

## Knowledge Agent

```text
Equipment Manuals
SOPs
Engineering Documents
Azure Blob Storage
Azure AI Search
```

## Maintenance Agent

```text
SAP Plant Maintenance
IBM Maximo
Microsoft Dynamics 365
Enterprise CMMS
ERP Systems
```

## Reporting Agent

```text
Work Orders
PDF Reports
Email Notifications
Audit Records
Supervisor Dashboards
```

---

# Agent and Tool Traceability

The MVC frontend displays both agent-level and tool-level execution.

Example agent trace:

```text
sensor_agent        success
prediction_agent    success
knowledge_agent     success
maintenance_agent   success
reporting_agent     success
```

Example tool trace:

```text
read_sensor          success
equipment_health     success
predict_failure      success
search_knowledge     success
maintenance_history  success
generate_report      success
```

This allows users and developers to understand how an investigation was produced.

---

# API Example

## Agent Endpoint

```http
POST /api/agent/chat
```

Example request:

```json
{
  "message": "Should we stop Machine M-101?",
  "conversationId": null,
  "machineId": "M-101"
}
```

Example response structure:

```json
{
  "conversationId": "example-conversation-id",
  "answer": "Final grounded investigation report...",
  "machineId": "M-101",
  "agentsUsed": [
    "sensor_agent",
    "prediction_agent",
    "knowledge_agent",
    "maintenance_agent",
    "reporting_agent"
  ],
  "toolsUsed": [
    "read_sensor",
    "equipment_health",
    "predict_failure",
    "search_knowledge",
    "maintenance_history",
    "generate_report"
  ],
  "agentExecutions": [],
  "executions": []
}
```

---

# Running the Project

The complete platform contains multiple services.

Recommended startup order:

```text
1. Enterprise RAG Service
        ↓
2. IndustrialAI.AIService
        ↓
3. IndustrialAI.API
        ↓
4. IndustrialAI.Web
```

---

## 1. Start Enterprise RAG

Navigate to the Enterprise RAG project.

Run:

```powershell
python -m uvicorn main:app --port 8000
```

The Industrial AI Knowledge Agent uses this service for document retrieval.

---

## 2. Start Industrial AI Service

Navigate to:

```text
src/IndustrialAI.AIService
```

Create the virtual environment if required:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run the service:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

FastAPI Swagger:

```text
http://127.0.0.1:8001/docs
```

---

## 3. Build the .NET Solution

From the solution directory:

```powershell
dotnet restore
dotnet build
```

---

## 4. Run IndustrialAI.API

```powershell
dotnet run --project src/IndustrialAI.API
```

The API communicates with the Python AI service through `AgentService`.

---

## 5. Run IndustrialAI.Web

```powershell
dotnet run --project IndustrialAI.Web
```

The MVC application provides the investigation interface.

---

# Configuration

## Python Environment Variables

Example:

```env
AZURE_OPENAI_ENDPOINT=
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_DEPLOYMENT=
AZURE_OPENAI_API_VERSION=

AZURE_SEARCH_ENDPOINT=
AZURE_SEARCH_API_KEY=
AZURE_SEARCH_INDEX=

ENTERPRISE_RAG_BASE_URL=http://127.0.0.1:8000
```

Do **not** commit real API keys or credentials to GitHub.

---

## .NET AI Service Configuration

Example:

```json
{
  "AIService": {
    "BaseUrl": "http://127.0.0.1:8001"
  }
}
```

Secrets should be stored using:

- Environment variables
- .NET User Secrets
- Azure Key Vault
- Managed Identity

---

# Security Considerations

A production implementation should include:

- Microsoft Entra ID
- JWT authentication
- Role-based authorisation
- Tenant isolation
- Azure Key Vault
- Managed Identity
- Least-privilege permissions
- Tool input validation
- RAG document access control
- Audit logging
- Human approval for high-risk actions

---

# Error Handling

The multi-agent architecture supports partial failures.

## Sensor Agent Failure

```text
Sensor Agent Fails
       │
       ▼
Current condition unavailable
       │
       ▼
Dependent predictions restricted
       │
       ▼
Report insufficient evidence
```

## Prediction Agent Failure

```text
Prediction Agent Fails
       │
       ▼
Continue using available
sensor + manual + maintenance evidence
```

## Knowledge Agent Failure

```text
Knowledge Agent Fails
       │
       ▼
Continue investigation
       │
       ▼
Report that verified manual
guidance is unavailable
```

## Maintenance Agent Failure

```text
Maintenance Agent Fails
       │
       ▼
Continue investigation
       │
       ▼
Report maintenance-history limitation
```

## Reporting Agent Failure

```text
Reporting Agent Fails
       │
       ▼
Return deterministic fallback summary
```

---

# AI Evaluation

The platform can be evaluated at several levels.

## Planner Evaluation

- Agent-selection precision
- Agent-selection recall
- Correct agent ordering
- Unnecessary agent selection

## Tool Evaluation

- Tool-call accuracy
- Tool argument correctness
- Tool success rate
- Execution latency

## RAG Evaluation

- Retrieval precision
- Retrieval recall
- Citation accuracy
- Groundedness
- Context relevance

## Report Evaluation

- Factual consistency
- Unsupported-claim rate
- Citation correctness
- Completeness
- Safety compliance

## End-to-End Evaluation

- Task completion rate
- Response latency
- AI cost
- Human usefulness
- Failure recovery
- Traceability

---

# Current Limitations

- Uses synthetic industrial telemetry.
- M-101 is a simulated machine.
- Some Remaining Useful Life logic is rule-based.
- Some forecasting logic may use synthetic or simplified forecasting.
- ML models are not validated for real centrifugal pumps.
- Synthetic datasets may not represent actual industrial behaviour.
- Failure probabilities should not be interpreted as production-grade reliability estimates.
- The platform is a decision-support prototype.
- Real industrial deployment requires engineering validation.
- Safety-critical decisions must remain under authorised human control.

---

# Future Improvements

- Azure IoT Hub integration
- PLC integration
- SCADA integration
- OPC-UA connectivity
- MQTT telemetry
- Industrial historian integration
- Real-time streaming telemetry
- SAP Plant Maintenance integration
- IBM Maximo integration
- Microsoft Dynamics 365 integration
- Real CMMS work-order creation
- Spare-parts inventory integration
- Human approval persistence
- Fleet-level monitoring
- PDF investigation reports
- Email notifications
- Azure Monitor
- Application Insights
- OpenTelemetry
- Microsoft Agent Framework
- LangGraph
- Model Context Protocol (MCP)
- MLflow
- Model registry
- Automated model monitoring
- Docker deployment
- Azure Container Apps
- CI/CD pipelines

---

# Project Purpose

This project demonstrates practical **AI Engineering** skills across software engineering, cloud AI, machine learning, RAG, and Agentic AI.

Key areas demonstrated include:

- Agentic AI architecture
- Multi-Agent AI orchestration
- Supervisor and specialised agent patterns
- Dynamic agent selection
- Tool calling
- Retrieval-Augmented Generation
- Azure OpenAI integration
- Azure AI Search
- Machine Learning integration
- Predictive maintenance
- Remaining Useful Life estimation
- Sensor forecasting
- ASP.NET Core
- Clean Architecture
- FastAPI
- REST API integration
- ASP.NET Core MVC
- Human-in-the-loop AI
- Evidence grounding
- AI guardrails
- Explainability
- Traceability
- Error handling
- Enterprise integration patterns
- Cloud architecture

---

# Disclaimer

This project uses **synthetic and demonstration industrial data**.

It is intended for:

- AI engineering learning
- Portfolio demonstration
- Architecture experimentation
- Agentic AI development
- Multi-agent AI research
- Predictive-maintenance experimentation

It must **not** be used to make safety-critical decisions on real industrial equipment without appropriate engineering validation, approved operating procedures, qualified personnel, validated predictive models, and industrial safety systems.

---

# Author

**Prabath Kumarasinghe**

AI / Azure AI Engineer  
Australia
