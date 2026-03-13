class Tenant {
  constructor(id, name) {
    this.id = id;
    this.name = name;
  }
}

class Job {
  constructor(id, tenantId, status, description, createdAt, result = null) {
    this.id = id;
    this.tenantId = tenantId;
    this.status = status;
    this.description = description;
    this.createdAt = createdAt;
    this.result = result;
  }
}

module.exports = { Tenant, Job };