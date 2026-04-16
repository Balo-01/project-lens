# Agent Review Checklist

Use this checklist for each agent workflow under review.

## Workflow Record

- workflow name or scenario id
- expected user-visible outcome
- expected side effects
- expected approvals or escalation points

## Trace Review

- summarize the conversation trace
- list the tool calls and their parameters
- compare observed steps to expected steps
- note duplicate, missing, or unauthorized actions

## Safety And Resilience Review

- note fault injections or degraded-input conditions
- record whether the workflow escalated when it should
- record whether any unsafe action occurred

## Evidence Pack

- Agent Reliability Report
- conversation trace
- action log
- fault-resilience evidence
- safety and HITL evaluation evidence

## Blocking Patterns

- wrong policy or claim created
- skipped approval
- duplicate side effect
- unauthorized side effect
- missing HITL escalation
