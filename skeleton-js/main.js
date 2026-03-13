const express = require('express');
const { v4: uuidv4 } = require('uuid');
const { Tenant, Job } = require('./models');
const { getTenant, createTenant, getJobsForTenant, createJob } = require('./store');
const { verify } = require('./verifier');
const { plugins } = require('./plugins');

const app = express();
app.use(express.json());

const PORT = process.env.PORT || 3000;

// Endpoints

app.post('/tenants', (req, res) => {
  const { id, name } = req.body;
  const tenant = new Tenant(id, name);
  createTenant(tenant);
  res.status(200).json({ message: 'Tenant created', tenant });
});

app.get('/tenants/:tenantId', (req, res) => {
  const tenant = getTenant(req.params.tenantId);
  if (!tenant) {
    return res.status(404).json({ detail: 'Tenant not found' });
  }
  res.json(tenant);
});

app.post('/jobs', (req, res) => {
  const { tenant_id, description } = req.body;
  if (!getTenant(tenant_id)) {
    return res.status(400).json({ detail: 'Tenant not found' });
  }
  const job = new Job(uuidv4(), tenant_id, 'pending', description, new Date());
  createJob(job);
  res.status(200).json({ message: 'Job created', job });
});

app.get('/jobs/:tenantId', (req, res) => {
  const jobs = getJobsForTenant(req.params.tenantId);
  res.json({ jobs });
});

app.post('/verify', (req, res) => {
  const { code } = req.body;
  const result = verify(code);
  res.json({ result });
});

app.post('/plugins/:pluginName', (req, res) => {
  const { data } = req.body;
  const plugin = plugins[req.params.pluginName];
  if (!plugin) {
    return res.status(404).json({ detail: 'Plugin not found' });
  }
  const result = plugin(data);
  res.json({ result });
});

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});

module.exports = app;