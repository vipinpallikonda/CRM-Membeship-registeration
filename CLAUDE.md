# CRM Membership Registration & Church Attendance System

## Project Overview

A comprehensive membership management and attendance tracking system for a multi-campus church organization. The system integrates Salesforce CRM, RFID card readers, and facial recognition technology to manage member registrations and track attendance.

**Current Stage:** Specification and Planning Phase — no source code has been implemented yet.

## Key Specification Document

The full requirements are in:
`docs/epics/CRM_Membership_Church_Attendance_System_Documentation.pdf`

## Project Structure

```
.
├── docs/
│   ├── epics/                   # Full system specification (PDF)
│   └── stories/                 # User story templates (empty)
├── _bmad/                       # B-MAD framework structure
│   ├── agents/                  # Individual agent definitions
│   ├── agent-teams/             # Agent team definitions
│   ├── data/                    # Data models and schemas
│   ├── tasks/                   # Task definitions
│   ├── templates/               # Development templates
│   ├── workflows/               # Workflow definitions
│   └── core-architecture.md    # Architecture doc (to be populated)
├── _bmad-output/                # Generated analysis outputs
│   ├── architecture.md          # Architecture analysis
│   └── project-context.md      # Project context
└── .claude/
    └── agents/
        └── bmad-project-analyzer.md  # B-MAD orchestrator agent
```

## Technology Stack

| Layer | Technology |
|---|---|
| CRM Backend | Salesforce CRM |
| Hardware | RFID card readers |
| Biometrics | Facial recognition |
| Methodology | B-MAD (Business, Methodology, Architecture, Development) |
| Analysis | Claude AI multi-specialist agents |

## Core Features

### Membership Management
- 4-step membership registration wizard
- Verification workflow (pastor/Life Group leader via home visit)
- Salesforce CRM integration for member profiles
- RFID membership card issuance after approval
- Member photo storage for facial recognition

### Attendance Tracking
- Primary: RFID card tap
- Fallback: Facial recognition (for members without cards)
- Multi-device/campus support
- Automatic timestamp recording
- Duplicate entry prevention

### Reporting & Dashboard
- Real-time attendance insights
- Metrics: total members, current attendance, missing members, unregistered attendees, new seekers, testimonials
- Export formats: Excel, CSV, PDF, Print
- Report verification by Bishop and pastors

### Access Control (RBAC)
- Roles: Bishop, Pastor, Staff, Life Group Leader
- Multi-campus scope per role

## Domain Data Models

| Entity | Key Fields |
|---|---|
| Member | ID, personal info, photo, RFID card ID, campus, approval status |
| Attendance | ID, member ID, event ID, timestamp, method (RFID/facial/manual), campus |
| Event/Service | ID, name, date/time, campus, type |
| Users | ID, role, campus assignment, credentials |

## API Surface (Proposed)

- `POST/GET /api/members` — membership CRUD
- `PATCH /api/members/{id}/approve` — registration approval
- `POST /api/attendance/rfid` — RFID check-in
- `POST /api/attendance/facial` — facial recognition check-in
- `GET /api/attendance/missing-members` — absent members
- `GET /api/reports/dashboard` — dashboard data
- `GET /api/reports/attendance?format=excel|csv|pdf` — exports
- `POST /api/auth/login|logout|refresh-token` — authentication

## B-MAD Analysis Framework

The `.claude/agents/bmad-project-analyzer.md` agent orchestrates 8 specialist roles:

1. **Security Architect** — auth, authorization, data security
2. **Product Owner** — feature completeness, business value
3. **Business Analyst** — requirements traceability, domain modeling
4. **Java/Spring Boot Developer** — code quality, design patterns
5. **QA/Test Engineer** — testing strategy, coverage
6. **Backend Developer** — API design, data architecture
7. **Cloud Architect** — deployment, infrastructure
8. **UI Developer** — frontend integration, API usability

To run a full B-MAD analysis: invoke the `bmad-project-analyzer` agent.

## Next Steps

1. Populate agent definitions in `_bmad/agents/`
2. Create workflow definitions in `_bmad/workflows/`
3. Define data models in `_bmad/data/`
4. Create task breakdowns in `_bmad/tasks/`
5. Populate `_bmad-output/architecture.md` and `project-context.md`
6. Begin implementation based on finalized architecture

## Context Notes

- System is designed for 4–6 church campuses (distributed architecture)
- Integration-heavy: Salesforce + RFID hardware + facial recognition must all coordinate
- Real-time attendance processing is a core constraint
- Deduplication is required at multiple system levels
