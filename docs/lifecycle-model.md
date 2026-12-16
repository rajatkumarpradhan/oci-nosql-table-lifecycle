# Table lifecycle model

A NoSQL table has four settings that decide what it costs and what it keeps.
The auditor checks each one.

## Capacity

`PROVISIONED` reserves read and write units and bills for them whether or not
the workload uses them; `ON_DEMAND` bills per request and ignores the unit
fields. The failure modes are a provisioned table with units far above real
traffic, and an on-demand table that still carries provisioned numbers, which
reads like a decision nobody finished. Units above 1000 are flagged for review
rather than blocked: that is a cost conversation, not a bug.

## TTL

`ttl_days` is written into the DDL (`TTL(n DAYS)`). Without it rows stay
forever, so a table marked `retention_required` with no TTL is a finding. A TTL
below one day expires rows faster than a daily consumer can read them, and a TTL
above ten years is close enough to "forever" that it deserves a second look.

## Auto reclaim

`is_auto_reclaimable` only means something when rows expire, so enabling it
without a TTL is flagged: nothing ever becomes reclaimable.

## Indexes

Every index is extra write cost. The auditor checks that each index has a name
and at least one key, that names are unique, and that the table does not carry
more than five indexes without a review.

## Terraform side

`terraform/modules/table` creates the table with provisioned limits, a TTL in
the DDL and one secondary index, then emits `audit_document` in the shape the
auditor reads. `terraform test` asserts the capacity mode, the TTL in the DDL,
the index count and the emitted document, and a second run expects a zero TTL to
fail validation.
