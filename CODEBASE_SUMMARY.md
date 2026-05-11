# Codebase Summary: Visual Agent Flow Builder

This document provides a technical overview of the Visual Agent Flow Builder codebase, a system designed to visually create, configure, and execute AI agent workflows using the Strands Agent SDK.

## 1. Project Overview
The application allows users to build complex AI agent systems through a drag-and-drop interface. It automatically generates Python code based on the visual flow and provides a real-time execution environment with streaming support and persistent execution history.

## 2. Architecture

### 2.1 Frontend
- **Framework**: React 19 with TypeScript.
- **Visual Editor**: Powered by **XYFlow/React** (formerly React Flow) for node-based orchestration.
- **Styling**: Tailwind CSS v4 and shadcn/ui components.
- **Code Editing**: Monaco Editor for a rich code-viewing and editing experience.
- **State Management**: React state and hooks, with WebSocket integration for real-time execution feedback.

### 2.2 Backend
- **Framework**: **FastAPI** (Python 3.12+), managed via **uv**.
- **Execution Engine**: Executes generated Python code using the Strands Agent SDK. Supports both synchronous and streaming (SSE) execution.
- **Storage**: A file-based system located in `backend/storage/`. It organizes data by project, version, and execution ID, storing artifacts like `generate.py`, `flow.json`, and `result.json`.
- **Deployment Services**: Orchestrates deployments to AWS Bedrock AgentCore, AWS Lambda, and AWS ECS Fargate using CloudFormation.

### 2.3 Networking & Proxy
- **Vite Proxy**: The development and preview servers act as a secure proxy, routing all `/api`, `/health`, and `/ws` requests to the backend (port 8000).
- **Security**: The backend is bound to `127.0.0.1` by default, ensuring it is only accessible through the frontend proxy.

## 3. Key Components & Features

### 3.1 Visual Flow Editor (`src/components/flow-editor.tsx`)
The main canvas where users interact with various node types:
- **Agent Nodes**: Individual AI agents with configurable LLM parameters.
- **Orchestrator Agent Nodes**: Specialized nodes for coordinating multiple sub-agents.
- **Tool Nodes**: Built-in, custom Python functions, or MCP (Model Context Protocol) tools.
- **Input/Output Nodes**: Entry and exit points for data in the workflow.

### 3.2 Graph Mode
A specialized orchestration mode that enables DAG-based multi-agent workflows using the Strands Agent SDK's `GraphBuilder`. It includes:
- **Validation**: Cycle detection and entry point analysis (`src/lib/graph-validator.ts`).
- **Code Generation**: Specialized logic for graph-based execution (`src/lib/graph-code-generator.ts`).

### 3.3 Code Generation (`src/lib/code-generator.ts`)
Converts the visual graph into production-ready Python code. It handles:
- **Agents-as-Tools**: Automatically converting connected agents into tool-decorated functions.
- **MCP Integration**: Managing context managers and timeouts for MCP clients.
- **Streaming Detection**: Automatically identifying if the workflow requires streaming capabilities.

### 3.4 Execution Panel (`src/components/execution-panel.tsx`)
Provides a real-time interface for:
- Triggering agent execution.
- Viewing live streaming logs via WebSockets.
- Browsing historical execution artifacts and metadata.

## 4. Tech Stack Summary
- **Frontend**: React 19, Vite, TypeScript, Tailwind CSS, shadcn/ui, XYFlow, Monaco Editor.
- **Backend**: FastAPI, Uvicorn, Pydantic, Strands Agent SDK.
- **Tooling**: `uv` (Python dependency management), `npm` (Frontend), CloudFormation (Infrastructure).

## 5. Directory Structure
- `/src/components/`: React components (Nodes, Panels, Layout).
- `/src/lib/`: Core business logic (Code generation, Validation, API client).
- `/backend/`: FastAPI application, deployment scripts, and storage.
- `/backend/app/`: Backend models, routers, and services.
- `/backend/deployment/`: Infrastructure templates and deployment logic for AWS.

## 6. Critical Implementation Rules
- **MCP Constraints**: Each MCP server node can only connect to one agent node to prevent resource conflicts.
- **Indentation**: Generated Python code must follow strict indentation rules (4 spaces base, 8 spaces inside context managers).
- **Streaming**: Empty SSE chunks represent newlines (`\n`).
- **Safety**: Input sanitization and path traversal prevention are enforced in both frontend and backend.
