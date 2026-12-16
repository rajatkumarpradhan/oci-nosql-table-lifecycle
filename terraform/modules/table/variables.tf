variable "compartment_ocid" {
  type = string
}

variable "name" {
  type    = string
  default = "events"
}

variable "capacity_mode" {
  type    = string
  default = "PROVISIONED"

  validation {
    condition     = contains(["PROVISIONED", "ON_DEMAND"], var.capacity_mode)
    error_message = "capacity_mode must be PROVISIONED or ON_DEMAND."
  }
}

variable "max_read_units" {
  type    = number
  default = 50
}

variable "max_write_units" {
  type    = number
  default = 50
}

variable "max_storage_in_gbs" {
  type    = number
  default = 25
}

variable "ttl_days" {
  type        = number
  default     = 30
  description = "Row time-to-live in days, written into the DDL statement."

  validation {
    condition     = var.ttl_days >= 1 && var.ttl_days <= 3650
    error_message = "ttl_days must be between 1 and 3650."
  }
}
