# SentinelFlow Safety and Security

## Purpose

SentinelFlow is a defensive security analysis tool. It helps users examine suspicious messages, emails, and URLs and understand potential security risks.

It is intended for investigation and awareness, not offensive security activity.

## Tool Access Controls

SentinelFlow uses an explicit tool allowlist. Only registered tools approved by the security guard can execute.

The approved tools are:

- text_analyzer
- url_parser
- email_analyzer
- domain_inspector
- virustotal
- urlhaus

Unknown or unregistered tools are rejected.

## Input Validation

Before tool execution, SentinelFlow checks:

- The requested tool is permitted.
- Arguments are provided as a dictionary.
- Argument names exactly match the tool's expected schema.
- Argument values are non-empty strings.

Invalid tool requests are rejected before execution.

## External Lookup Permission

External threat-intelligence lookups are disabled by default.

VirusTotal and URLhaus require explicit user permission through the investigation setting.

- VirusTotal checks an existing URL reputation report. It does not submit URLs for scanning.
- URLhaus checks whether a public URL is already listed in its malware database.

Optional API credentials are loaded through environment configuration and should never be committed to the repository.

## URL Analysis

The URL parser extracts and analyzes URLs without visiting their destinations.

The domain inspector examines URL and hostname characteristics without contacting the destination.

External threat-intelligence services are separate operations and are subject to the permission control described above.

## Auditability

SentinelFlow records tool execution outcomes and investigation events.

Execution traces help users review which tools were executed and how an investigation progressed.

Audit logging failures are reported through application logging where handled by the tool guard.

## Cancellation and Execution Limits

Investigations support cooperative cancellation.

Cancellation is checked by the agent during its execution workflow. It does not guarantee interruption of an external request that is already in progress.

Agent iteration limits and tool timeout settings are configurable.

## API Key and Data Handling

- Store API keys in the local `.env` file.
- Never commit `.env` or share API keys publicly.
- Use `.env.example` as the configuration template.
- Treat submitted messages, URLs, and investigation reports as potentially sensitive.
- Review external service privacy policies before enabling threat-intelligence lookups.

## Known Limitations

- Automated analysis can produce false positives and false negatives.
- A low-risk result does not guarantee that a URL or message is safe.
- Threat-intelligence results depend on the coverage and availability of external services.
- Gemini-generated decisions may be incomplete or incorrect.
- Cancellation is cooperative rather than an immediate interruption of every operation.

Human review is recommended before acting on investigation results.

## Deployment Guidance

Run SentinelFlow in a trusted environment.

Do not expose the API publicly without appropriate authentication, access controls, and deployment security measures.

## Security Principle

SentinelFlow is designed to assist human-led defensive investigation. It does not guarantee threat detection or replace professional security review.
