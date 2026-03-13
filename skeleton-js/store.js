const { Tenant, Job } = require('./models');

const tenants = new Map();
const jobs = new Map();

function getTenant(tenantId) {
  return tenants.get(tenantId);
}

function createTenant(tenant) {
  tenants.set(tenant.id, tenant);
}

function getJobsForTenant(tenantId) {
  return Array.from(jobs.values()).filter(job => job.tenantId === tenantId);
}

function getJob(jobId) {
  return jobs.get(jobId);
}

function createJob(job) {
  jobs.set(job.id, job);
}

function updateJob(job) {
  jobs.set(job.id, job);
}

module.exports = { getTenant, createTenant, getJobsForTenant, getJob, createJob, updateJob };