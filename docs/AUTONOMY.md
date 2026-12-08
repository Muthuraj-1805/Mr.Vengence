# AUTONOMY

Future execution separates planning from enforcement. The executor checks scoped grants, requires human approval for high-risk activity, writes audit events and supports emergency stop.

The planner proposes actions with their targets and arguments. A policy layer resolves scope and risk, and an approval record binds an owner decision to the reviewed action. The executor revalidates the grant immediately before performing the action. Audit events should record the decision and outcome with sensitive arguments redacted. The emergency stop should prevent new executions and request cancellation of work in progress.

Phase 0 registers only an infrastructure verification task. Beat starts with an empty schedule.
