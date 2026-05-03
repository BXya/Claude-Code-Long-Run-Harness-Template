# Cost Scenarios

This file contains accounting policy, not a bill.

The harness records `cost_estimate_usd` as a conservative local accounting
value. `governor.json` now uses a budgeted cap:

```json
"cost_tracking": {
  "mode": "budgeted_cap",
  "budgeted_cap_per_iteration_usd": 2.0
}
```

That means each completed Claude invocation is counted at the configured
per-iteration budget ceiling until measured usage is available. This avoids a
false precision problem where a hard-coded nominal value looks like actual
spend.

Future measured reporting should switch `cost_tracking.mode` to
`usage_report` and record the source field in each eval record. Keep scenario
estimates separate from verified provider billing records.
