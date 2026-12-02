# Auditable Trade Event Ledger

## Taxonomy

- Observation/setup: `observation.received`, `setup.created`, `setup.expired`
- Decision/risk: `decision.proposed`, `decision.approved`, `decision.rejected`, `risk.approved`, `risk.rejected`
- Orders: `order.submitted`, `order.acknowledged`, `order.replaced`, `order.rejected`, `order.cancelled`
- Fills/positions: `fill.partial`, `fill.completed`, `position.opened`, `position.updated`, `position.closed`
- Intervention/reconciliation: `intervention.manual`, `risk.forced_liquidation`, `reconciliation.issue_detected`, `reconciliation.resolved`
- Learning: `postmortem.completed`, `counterfactual.completed`, `pattern.updated`

## Persistence checklist

- Append-only event table with immutable ID and schema version.
- Scoped idempotency and broker-event uniqueness constraints.
- Indexes for account+environment+sequence, case, order chain, position, symbol+time, type+time, and authority.
- Projection tables for cases, chains, positions, reconciliation, notes, flags, analysis jobs, and metric cache.
- Stable cursor pagination and bounded page/raw-payload sizes.
- WAL/busy timeout or equivalent concurrent-read configuration.

## Query and mutation surface

Read: filtered ledger, event, trade case, order/fill chain, position, reconciliation state, postmortem, approved counterfactual, similar trades, portfolio patterns, environment comparison, and bounded export.

Mutate: add note, flag for review, detect/resolve reconciliation, request analysis. Each mutation requires capability and creates an audit event.

## Performance rules

- Batch ingestion in one transaction.
- Reduce each affected aggregate once per batch.
- Keep expensive analysis in background jobs.
- Cache derived metrics with explicit source-watermark invalidation.
- Use stable cursor pagination and virtualized UI rendering.
- Never retrieve unbounded raw broker payloads.

## Migration order

1. Add the new store behind the established ledger interface.
2. Idempotently import historical events.
3. Preserve the legacy source as immutable evidence.
4. Verify counts and selected full chains.
5. Switch canonical reads/writes.
6. Keep semantic memory derived through an outbox.

## End-to-end definition of done

A deterministic fixture reproduces:

`observation → setup → multi-agent decision → risk → authority → order → acknowledgment → partial/multiple fills → position management → exit → reconciliation → postmortem → portfolio learning`.

Every step answers what happened, when, who/what caused it, account/environment, evidence, authority, actual execution, result, and learned outcome.
