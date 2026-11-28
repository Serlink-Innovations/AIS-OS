---
id: SOP-DEV-01
title: Web Development Workflow
version: 1.1
effective_date: 28 November 2026
status: Controlled
document_owner: Management
process_owner: Operations
system_of_record: ERPNext
classification: Internal Use
review_frequency: Annual
part.1: Daily Operations | 4
part.2: Requirements & Review | 5
part.3: Development & Engineering | 6, 7
part.4: Testing & Quality Assurance | 8, 9
part.5: Change & Deployment Control | 10, 11, 12
part.6: Management & Feedback | 13, 14, 15
part.7: Compliance & Governance | 16, 17, 18
part.8: Performance & Improvement | 19, 20
---

## 1. PURPOSE

This SOP establishes the standard daily workflow for the Web Developer.

Its purpose is to ensure that website and web application development is performed consistently, securely, within approved scope, properly tested, version controlled, documented, and traceable.

## 2. SCOPE

This procedure applies to:

- Website development
- Web application development
- Website maintenance
- Bug fixing
- Feature development
- Approved enhancements
- Testing
- Version control
- Deployment
- Technical documentation
- Post-deployment verification

The Web Developer is **not responsible for prospecting, sales negotiation, quotation approval, or commercial scope management**.

## 3. CORE WORKFLOW

**Review → Clarify → Plan → Develop → Version Control → Test → Review → Approve → Deploy → Verify → Document → Close**

## 4. DAILY START

At the beginning of each working day:

1. Log into ERPNext.
2. Review assigned Projects.
3. Review assigned Tasks.
4. Review Issues and defects.
5. Review due dates.
6. Review blockers.
7. Review pending approvals.
8. Review production incidents.
9. Prioritize development work.

**Priority Order**

1. Critical production issues
2. Customer-impacting defects
3. Committed deliverables
4. Approved feature development
5. Improvements/refactoring

## 5. REQUIREMENT REVIEW

Before beginning development:

1. Review the approved requirement.
2. Review the documented scope.
3. Confirm expected functionality.
4. Confirm acceptance criteria.
5. Confirm available assets.
6. Identify dependencies.
7. Identify technical risks.
8. Confirm the target completion date.

**If Requirements Are Unclear**

**STOP → Document Question → Return for Clarification → Update Requirement → Continue**

The Web Developer must not make material assumptions about customer requirements.

## 6. DEVELOPMENT

During development:

- Work only within approved scope.
- Follow company development standards.
- Follow approved architecture and coding practices.
- Use the approved source-code repository.
- Maintain version control.
- Associate material work with the relevant ERPNext Task, Project, Issue, or approved Change.
- Protect credentials and secrets.
- Avoid unauthorized production changes.
- Maintain appropriate technical documentation.

## 7. VERSION CONTROL

All production-bound source code must be maintained using an approved version-control system.

Each significant change should be traceable to:

- ERPNext Task
- Project
- Issue
- Change Request
- Release/version

Commit messages and release identifiers should be sufficiently descriptive to support future troubleshooting and auditability.

## 8. TESTING

Before requesting delivery or deployment, perform appropriate testing.

Verify, where applicable:

- Required functionality
- Forms
- Validation
- Navigation
- Links
- Responsive behaviour
- Error handling
- Authentication
- Authorization
- Security-sensitive functionality
- Integration functionality
- Existing functionality affected by the change
- Performance where relevant

**Defect Process**

**Identify → Record → Correct → Retest → Verify**

Known material defects should not be ignored or concealed.

## 9. CODE REVIEW / TECHNICAL REVIEW

Where required by project size or risk:

1. Submit the change for review.
2. Confirm scope alignment.
3. Review security considerations.
4. Review code quality.
5. Review testing evidence.
6. Confirm deployment readiness.
7. Record approval.

Approval must be traceable to the relevant task, project, or change.

## 10. CHANGE CONTROL

The Web Developer must not independently implement material customer scope changes received through informal communication.

**Change Process**

**Request Received → Document Request → Return to Business Development / Management → Scope / Cost / Timeline Assessment → Approval → ERPNext Updated → Development → Testing → Deployment**

## 11. PRODUCTION DEPLOYMENT

Before production deployment:

1. Confirm development is complete.
2. Confirm testing is complete.
3. Confirm required approval.
4. Confirm deployment requirements.
5. Confirm backup/recovery or rollback capability where applicable.
6. Confirm production credentials are protected.
7. Deploy using the approved process.
8. Record release/version information.
9. Record deployment date.
10. Verify the production system.

## 12. POST-DEPLOYMENT VERIFICATION

After deployment:

1. Confirm the changed functionality works.
2. Check for obvious production errors.
3. Confirm relevant integrations.
4. Confirm customer-facing functionality.
5. Monitor for immediate issues where appropriate.
6. Record the deployment outcome.

If a significant deployment causes a failure:

**Stop → Assess → Escalate → Recover/Roll Back → Correct → Retest**

## 13. CUSTOMER FEEDBACK

Customer feedback received by the Web Developer must be classified appropriately.

**Defect**

Functionality does not operate according to approved requirements.

→ Correct and retest.

**In-Scope Correction**

Minor correction consistent with approved requirements.

→ Correct and test.

**New Requirement**

Customer requests functionality outside approved scope.

→ Return to Business Development / Management for change control.

## 14. TASK CLOSURE

A development task may only be closed when:

- Approved requirements are completed.
- Testing is completed.
- Material defects are resolved or formally accepted.
- Source code is version controlled.
- Documentation is updated where required.
- Deployment is completed where applicable.
- Production functionality is verified where applicable.
- ERPNext is updated.
- Required approvals or acceptance are recorded.

## 15. DAILY END-OF-DAY PROCESS

Before ending the workday:

- Update ERPNext tasks.
- Record development progress.
- Record blockers.
- Commit/version completed code.
- Update testing status.
- Document important technical changes.
- Update expected completion dates when necessary.
- Escalate production/customer-impacting issues.
- Identify the next day's priorities.

## 16. ESCALATION

Immediate escalation is required for:

- Security incidents
- Customer data exposure
- Production outage
- Critical defects
- Unauthorized access
- Significant delivery risk
- Material scope changes
- Data loss
- Failed deployment
- Issues outside the developer's authority

**Escalation Path**

**Web Developer → Management / Process Owner → CEO**

Commercial and scope-related matters should also be referred to Business Development.

## 17. INFORMATION SECURITY

The Web Developer shall:

- Use authorized accounts.
- Use least-privilege access.
- Use MFA where available.
- Protect passwords, API keys, tokens, and credentials.
- Never commit secrets to source code.
- Use approved repositories.
- Protect customer information.
- Avoid unnecessary production-data copies.
- Separate development/test and production environments where practical.
- Never perform unauthorized production changes.
- Report suspected security incidents immediately.

## 18. RECORD CONTROL

The following records must be maintained where applicable:

- ERPNext Projects
- ERPNext Tasks
- Issues
- Approved requirements
- Change requests
- Version-control history
- Release/version identifiers
- Test records
- Deployment records
- Technical documentation
- Customer acceptance records

All material technical work must be traceable to an approved task, project, issue, or change.

## 19. KEY PERFORMANCE INDICATORS

Management may monitor:

- On-time task completion
- Defect rate
- Rework rate
- Production incidents
- Issue resolution time
- Customer acceptance rate
- Change request volume
- Percentage of work traceable to approved tasks
- Deployment success rate

KPIs should be used to improve quality, reliability, and delivery performance.

## 20. QUALITY & CONTINUAL IMPROVEMENT

Recurring defects or process failures must be:

**Identified → Documented → Cause Investigated → Corrected → Verified → Prevented**

Where a process improvement is identified, the appropriate:

- Development standard
- Deployment procedure
- ERPNext workflow
- Role permission
- Security control
- SOP

should be updated.

## 21. DOCUMENT CONTROL

**Revision History**

| Version | Date | Description | Author | Approval |
| --- | --- | --- | --- | --- |
| 1.0 | 13-Sep-2026 | Initial release | Management | Pending |
| 1.1 | 28-Nov-2026 | Standard SOP format: header table, list formatting restored, Document Control added. No procedure changes. | Management | Pending |
