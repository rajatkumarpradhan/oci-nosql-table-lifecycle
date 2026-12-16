# oci-nosql-table-lifecycle

Terraform for an OCI NoSQL table with provisioned limits, a TTL in the DDL and
one secondary index, plus a stdlib-only auditor that fails a review when the
table's lifecycle settings do not hold together: an on-demand table still
carrying provisioned units, provisioned units far above the review threshold, a
retention-marked table with no TTL, auto reclaim with nothing to reclaim, or
indexes that are unnamed, duplicated or piled up.

## What is in here

```
nosql_audit/audit.py                     table lifecycle auditor (stdlib only)
samples/table.json                       simulated sample document
tests/test_audit.py                      23 unittest cases
terraform/modules/table/                 table + secondary index
terraform/environments/dev/              dev wiring, providers, tfvars example
terraform/environments/dev/tests/        terraform test asserting the table shape
docs/lifecycle-model.md                  capacity, TTL, reclaim and index rules
.github/workflows/ci.yml                 CI: terraform + python 3.10/3.11/3.12
```

## The design

- `oci_nosql_table` with a DDL statement that carries `TTL(30 DAYS)`, so rows
  expire without a second job.
- Provisioned capacity with explicit read and write units, both variables so a
  review can see and change them.
- `oci_nosql_index` with a `keys` block, the shape the provider requires.
- `ttl_days` is validated between 1 and 3650 at plan time; a zero TTL fails
  before apply.
- The module emits `audit_document` in the shape the auditor reads, and
  `terraform test` asserts the capacity mode, the TTL in the DDL, the index
  count and the emitted document.

## Running it

```bash
python3 -m unittest discover -s tests -v
python3 nosql_audit/audit.py < samples/table.json
```

```bash
cd terraform/environments/dev
terraform init -backend=false
terraform validate
terraform test
```

For a real plan, copy `terraform.tfvars.example` to `terraform.tfvars`, fill in
your own OCIDs, and provide credentials through the provider's environment
variables. `terraform.tfvars` is gitignored.

## What the auditor checks

- Capacity: unknown mode; provisioned without positive units; units above the
  1000 review threshold; on-demand with provisioned units still set; bad
  storage size.
- Lifecycle: `retention_required` without `ttl_days`; non-integer, below one day
  or above 3650 days; auto reclaim with no TTL.
- Indexes: not a list, entries that are not objects, missing names, duplicate
  names, no keys, more than five indexes.
- A table document with no name.

## Deployment status

**Not deployed.** Nothing here has been applied to a real tenancy. The
Terraform is validated and asserted with a mocked provider; the auditor and its
tests run locally and in CI. No NoSQL table or index was created, no tenancy
credentials are included, and nothing here is an export from a live tenancy.
`samples/table.json` is a hand-written, simulated document and is labelled as
such.

## Tests

- Python: 23 unittest cases covering capacity modes, TTL and reclaim rules,
  index rules and malformed input.
- Terraform: 2 `terraform test` runs (an apply with 5 assertions and a plan
  expecting the zero-TTL validation to fail).

## License

MIT
