resource "oci_nosql_table" "this" {
  compartment_id = var.compartment_ocid
  name           = var.name

  ddl_statement = "CREATE TABLE IF NOT EXISTS ${var.name} (id LONG, userId STRING, payload JSON, PRIMARY KEY(id)) TTL(${var.ttl_days} DAYS)"

  table_limits {
    capacity_mode      = var.capacity_mode
    max_read_units     = var.max_read_units
    max_write_units    = var.max_write_units
    max_storage_in_gbs = var.max_storage_in_gbs
  }

  freeform_tags = {
    project = "oci-nosql-table-lifecycle"
  }
}

resource "oci_nosql_index" "by_user" {
  table_name_or_id = oci_nosql_table.this.id
  name             = "by_user"
  is_if_not_exists = true

  keys {
    column_name = "userId"
  }
}
