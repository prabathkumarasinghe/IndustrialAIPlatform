# Industrial AI Multi-Agent Investigation Platform

Enterprise-style Industrial AI platform for predictive maintenance,
condition monitoring, RAG-based manual search, forecasting,
maintenance decision support, and multi-agent orchestration.

## Overview

Industrial maintenance teams often need to inspect sensor readings,
maintenance history, failure predictions, manuals, and SOPs across
different systems.

This platform combines those data sources through specialised AI agents
and generates evidence-grounded maintenance recommendations.

## Key Features

- Equipment condition monitoring
- Predictive maintenance
- Failure probability estimation
- Remaining Useful Life estimation
- Sensor forecasting
- Intelligent alarm investigation
- Root-cause assistance
- Maintenance history analysis
- RAG-based manual and SOP search
- Maintenance planning
- Spare-parts recommendations
- Human approval workflow
- Evidence-grounded report generation
- Agent and tool execution traceability

- ## Multi-Agent Architecture

Multi-Agent Supervisor
├── Sensor Agent
├── Prediction Agent
├── Knowledge Agent
├── Maintenance Agent
└── Reporting Agent

### Sensor Agent
Uses ReadSensorTool and EquipmentHealthTool.

### Prediction Agent
Uses PredictFailureTool and ForecastTool.

### Knowledge Agent
Uses SearchKnowledgeTool and Enterprise RAG.

### Maintenance Agent
Uses MaintenanceHistoryTool and prepares maintenance recommendations.

### Reporting Agent
Combines verified evidence into the final report.

## Agent vs Tool

A tool performs one bounded operation.

Example:
ReadSensorTool → retrieves telemetry.

An agent owns a responsibility and may use multiple tools.

Example:
Sensor Agent → reads telemetry and calculates equipment health.

## Request Flow

User
↓
ASP.NET MVC
↓
IndustrialAI.API
↓
FastAPI Multi-Agent Supervisor
↓
Planner
↓
Specialised Agents
↓
Tools
↓
Evidence Context
↓
Reporting Agent
↓
Final Response

## Technology Stack

### Backend
- ASP.NET Core
- FastAPI
- Python
- REST APIs

### AI
- Azure OpenAI
- Agentic AI
- Multi-Agent Orchestration
- RAG
- Prompt Engineering
- Tool Calling

### Azure
- Azure AI Search
- Azure Blob Storage
- Azure OpenAI
- Azure SQL
- Azure Container Apps
- Azure Key Vault

### Machine Learning
- scikit-learn
- Failure prediction
- Anomaly detection
- Forecasting
- Remaining Useful Life

### Frontend
- ASP.NET Core MVC
- Razor
- HTML
- CSS
- JavaScript

- ## Solution Structure

IndustrialAIPlatform
├── src
│   ├── IndustrialAI.API
│   ├── IndustrialAI.Application
│   ├── IndustrialAI.Contracts
│   ├── IndustrialAI.Domain
│   ├── IndustrialAI.Infrastructure
│   ├── IndustrialAI.Shared
│   ├── IndustrialAI.Worker
│   └── IndustrialAI.AIService
└── IndustrialAI.Web

IndustrialAI.AIService/app
├── agents
│   ├── supervisor_agent.py
│   ├── planner.py
│   ├── sensor_agent.py
│   ├── prediction_agent.py
│   ├── knowledge_agent.py
│   ├── maintenance_agent.py
│   └── reporting_agent.py
├── tools
├── services
├── prediction
├── maintenance
└── api

## Example Machine — M-101

M-101 is a simulated centrifugal process pump used for
cooling-water circulation.

Example telemetry:

- Temperature: 96.5°C
- Motor temperature: 101°C
- Vibration: 13.2 mm/s RMS
- Pressure: 5.8 bar
- Flow: 118 m³/h
- RPM: 1447
- Motor current: 72.5 A
- Power demand: 38.4 kW

- ## Example Queries

What is the operating purpose of Machine M-101?

Assess the current condition of Machine M-101.

Predict failure and remaining useful life for Machine M-101.

Forecast M-101 temperature and vibration for the next six hours.

Investigate the high-vibration alarm for Machine M-101.

Should we stop Machine M-101?

## Example Multi-Agent Workflow

Request:

Should we stop Machine M-101?

Execution:

Sensor Agent
→ Read sensor
→ Equipment health

Prediction Agent
→ Failure prediction

Knowledge Agent
→ Manual search

Maintenance Agent
→ Maintenance history and maintenance plan

Reporting Agent
→ Final report

## Evidence Grounding and Guardrails

- Sensor values are copied from Sensor Agent evidence.
- Health scores come from EquipmentHealthTool.
- ML probabilities come from Prediction Agent.
- Manual guidance requires Knowledge Agent evidence.
- Maintenance claims require Maintenance Agent evidence.
- Forecast claims require ForecastTool evidence.
- Numeric confidence values are not invented.
- Critical actions require human approval.

- ## Human-in-the-Loop Safety

The platform does not autonomously control machinery.

AI recommendation
↓
Maintenance engineer review
↓
Supervisor approval
↓
Work order
↓
Authorised action

## Running the Project

### Start Enterprise RAG
python -m uvicorn main:app --port 8000

### Start Industrial AI Service
python -m uvicorn app.main:app --port 8001

### Build .NET Solution
dotnet restore
dotnet build

### Run API
dotnet run --project src/IndustrialAI.API

### Run MVC
dotnet run --project IndustrialAI.Web

## Configuration

AZURE_OPENAI_ENDPOINT=
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_DEPLOYMENT=
AZURE_SEARCH_ENDPOINT=
AZURE_SEARCH_API_KEY=
ENTERPRISE_RAG_BASE_URL=http://127.0.0.1:8000

## Limitations

- Uses synthetic industrial data.
- M-101 is a simulated machine.
- Some RUL and forecast logic is rule-based or synthetic.
- ML models are not validated for real centrifugal pumps.
- The platform is decision support only.
- Real industrial use requires engineering validation.

- ## Future Improvements

- Azure IoT Hub integration
- PLC / SCADA / OPC-UA connectivity
- SAP / Maximo / Dynamics integration
- Real CMMS work orders
- Spare-parts inventory
- Approval persistence
- OpenTelemetry / Application Insights
- LangGraph or Microsoft Agent Framework
- MCP integration
- MLflow / model registry

- ## Author

Prabath Kumarasinghe

AI / Azure AI Engineer
Australia

## Disclaimer

This project uses synthetic and demonstration industrial data.

It is intended for learning, portfolio demonstration and AI engineering
experimentation. It must not be used for safety-critical decisions on
real industrial equipment without proper engineering validation and
approved industrial safety systems.
