mock_provider "oci" {}

variables {
  tenancy_ocid     = "ocid1.tenancy.oc1..tftestplaceholder"
  compartment_ocid = "ocid1.compartment.oc1..tftestplaceholder"
}

run "table_has_ttl_and_provisioned_limits" {
  command = apply

  assert {
    condition     = output.review_surface.capacity_mode == "PROVISIONED"
    error_message = "Expected provisioned capacity."
  }

  assert {
    condition     = output.review_surface.ttl_days == 30
    error_message = "Expected a 30 day TTL."
  }

  assert {
    condition     = output.review_surface.has_ttl_in_ddl
    error_message = "The DDL statement must carry the TTL clause."
  }

  assert {
    condition     = output.review_surface.index_count == 1
    error_message = "Expected one secondary index."
  }

  assert {
    condition     = jsondecode(output.audit_document).retention_required == true
    error_message = "The emitted audit document must mark retention as required."
  }
}

run "rejects_a_zero_ttl" {
  command = plan

  variables {
    ttl_days = 0
  }

  expect_failures = [var.ttl_days]
}
