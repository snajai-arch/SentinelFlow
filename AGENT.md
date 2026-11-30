# SentinelFlow Agent Architecture

## Overview

SentinelFlow is an AI-assisted cybersecurity investigation agent designed to analyze suspicious messages, emails, and URLs.

It uses a planning-and-execution workflow to investigate submitted content, collect evidence, assess potential risks, and generate structured reports.

## Agent Workflow

1. Receive suspicious text or URLs from the user.
2. Initialize an investigation and create its state.
3. Build a planning prompt using the investigation context and available tools.
4. Ask Gemini to generate a structured investigation decision.
5. Validate the decision against the expected schema.
6. Check the requested tool and arguments against the security guard.
7. Execute approved tools and collect their evidence.
8. Record execution events in the SQLite database.
9. Repeat the planning and execution cycle within the configured iteration limit.
10. Generate a final investigation report with findings, risk assessment, recommendations, and limitations.

## Available Analysis Tools

- Text Analyzer: identifies suspicious phrases and message indicators.
- URL Parser: extracts and analyzes URLs.
- Domain Inspector: examines domain-related indicators.
- VirusTotal: optional external threat-intelligence lookup.
- URLhaus: optional external threat-intelligence lookup.

External lookups are disabled by default and require explicit user permission.

## Safety and Execution Controls

- Tool execution is restricted through an allowlist.
- Tool arguments are validated before execution.
- Public URL validation is applied to external lookup operations.
- Investigation input and follow-up lengths are limited.
- Agent execution has a configurable iteration limit.
- Tool execution has a configurable timeout.
- Investigations support cooperative cancellation.
- Execution events are recorded for auditing.

## Configuration

Configuration is loaded through environment variables and the `.env` file.

Important settings:

- GEMINI_API_KEY
- GEMINI_MODEL
- VIRUSTOTAL_API_KEY
- URLHAUS_AUTH_KEY
- AGENT_MAX_ITERATIONS
- TOOL_TIMEOUT_SECONDS

Threat-intelligence API credentials are optional.

## Output

Each investigation produces a structured report containing:

- Investigation status
- Findings and supporting evidence
- Risk assessment
- Recommendations
- Investigation limitations
- Execution history

## Design Principle

The agent assists defensive security analysis. Its findings are indicators for human review, not guarantees that a message, URL, or domain is safe or malicious.
