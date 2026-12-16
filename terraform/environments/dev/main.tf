module "table" {
  source = "../../modules/table"

  compartment_ocid = var.compartment_ocid
  ttl_days         = var.ttl_days
}
