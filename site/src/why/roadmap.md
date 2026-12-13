# Roadmap

**The Vision defines the destination. The Roadmap discovers the journey.**

This page is the current best path from today's DevSpark to its [Product Vision](vision.md). It is a
direction, not a commitment: items move, merge or drop as evidence arrives. What has shipped is in
the [Release Notes](../releases.md).

## Where DevSpark is today

- **One flow.** New work starts with `/devspark-specify` on a `work` or `fix` branch and converges on
  `/devspark-implement`, adding a plan, task list or review only when a risk justifies it.
- **Knowledge.** Current software and governance truth lives in `.knowledge/`, with drift detection
  between documents and code.
- **Roadmap and Vision.** `/devspark-roadmap` separates the product Vision from the journey toward
  it. This page was produced with it.
- **Platforms.** Every helper script ships as a PowerShell and Bash pair. CI runs the test
  suite on Linux, Windows and macOS.
- **Measurement.** An opt-in metrics channel exists, but how consistently live agents follow the
  prompts has not been measured yet.

## The gaps between today and the Vision

| Area | Direction | Gap |
| ---- | --------- | --- |
| Durable truth outlives the session | Add | A decision that a later change could get wrong has no path into Knowledge |
| Agents follow the prompts consistently | Add | Adherence of live agents is unmeasured |
| Predictable change for adopting teams | Add | No declared stable surface or standard way to announce removals |
| Small, smart skill surface | Investigate | Many narrow or overlapping skills, against a Vision of a few capable ones |
| Archived work lands where the team asked | Improve | Archivers do not share one destination |
| Knowledge drift is cheap to detect | Improve | DevSpark does not yet pin its own source claims, and reading claims needs a full build |

## Strategy

Evolve the existing toolkit; nothing calls for a replacement. Close the gaps that carry open design
questions first: durable decisions, measured adherence, and a stability contract. Consolidate the
skills only after the stability contract defines how removals are announced, so consolidation never
surprises an adopting team. Every step stays backward compatible and opt-in.

## Journey

- **Near term:** promote lasting decisions into Knowledge, measure whether agents follow the
  prompts, and declare the stable surface and how removals are announced. Alongside them: give
  every archiver one destination and pin DevSpark's own source claims.
  - *Promoting decisions:* when work finishes, sort its planning records with one test: would an
    agent planning the next change need this, or would it mislead them? What is needed becomes a
    current-truth statement in Knowledge once the developer agrees; the rest is archived. This
    belongs in the existing closeout and release flow, not in a new command or gate.
  - *Measuring adherence:* keep the recorded inputs and the approved result of real runs, free of
    private data. When a prompt changes, replay them and compare. Each difference is either a
    regression to fix or an improvement to record.
- **Medium term:** consolidate the skills under the stability contract, guided by evidence of which
  skills teams actually use.
- **Long term:** measured agent adherence across every supported agent, and a surface small enough
  that new teams adopt it without customizing.

## Open questions

- Which skills to merge or retire, and in what order. This depends on the stability contract and
  on usage evidence.
- Whether faster Knowledge-claim reading is worth building. A measurement on a large repository
  will decide.

## Related pages

- [Product Vision](vision.md)
- [Roadmap and Prospective Specs guide](../guides/roadmap-guide.md)
- [Release Notes](../releases.md)
