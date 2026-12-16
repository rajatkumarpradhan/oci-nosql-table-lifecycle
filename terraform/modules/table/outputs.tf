output "table_id" {
  value = oci_nosql_table.this.id
}

output "index_name" {
  value = oci_nosql_index.by_user.name
}

output "audit_document" {
  description = "The document nosql_audit.audit reads, built from the same values."
  value = jsonencode({
    name               = oci_nosql_table.this.name
    capacity_mode      = oci_nosql_table.this.table_limits[0].capacity_mode
    max_read_units     = oci_nosql_table.this.table_limits[0].max_read_units
    max_write_units    = oci_nosql_table.this.table_limits[0].max_write_units
    max_storage_in_gbs = oci_nosql_table.this.table_limits[0].max_storage_in_gbs
    ttl_days           = var.ttl_days
    retention_required = true
    indexes            = [{ name = oci_nosql_index.by_user.name, keys = ["userId"] }]
  })
}

output "review_surface" {
  value = {
    capacity_mode  = oci_nosql_table.this.table_limits[0].capacity_mode
    ttl_days       = var.ttl_days
    has_ttl_in_ddl = can(regex("TTL\\([0-9]+ DAYS\\)", oci_nosql_table.this.ddl_statement))
    index_count    = 1
  }
}
