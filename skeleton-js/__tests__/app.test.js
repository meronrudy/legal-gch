const request = require('supertest');
const app = require('../main');

/**
 * Comprehensive smoke test suite for the FastAPI skeleton
 * Tests all endpoints and components: tenants, jobs, verifier, plugins
 */
describe('FastAPI Skeleton API', () => {
  // Reset stores before each test for isolation
  beforeEach(() => {
    // Clear in-memory stores
    // Note: In a real app, you'd have a reset function
    // For this test, we'll rely on test isolation
  });

  describe('Tenant Management', () => {
    test('POST /tenants - should create a tenant', async () => {
      const response = await request(app)
        .post('/tenants')
        .send({ id: 'test-tenant', name: 'Test Tenant' })
        .expect(200);

      expect(response.body.message).toBe('Tenant created');
      expect(response.body.tenant.id).toBe('test-tenant');
      expect(response.body.tenant.name).toBe('Test Tenant');
    });

    test('GET /tenants/:tenantId - should retrieve existing tenant', async () => {
      // First create tenant
      await request(app)
        .post('/tenants')
        .send({ id: 'test-tenant-2', name: 'Test Tenant 2' });

      const response = await request(app)
        .get('/tenants/test-tenant-2')
        .expect(200);

      expect(response.body.id).toBe('test-tenant-2');
      expect(response.body.name).toBe('Test Tenant 2');
    });

    test('GET /tenants/:tenantId - should return 404 for non-existent tenant', async () => {
      const response = await request(app)
        .get('/tenants/non-existent')
        .expect(404);

      expect(response.body.detail).toBe('Tenant not found');
    });
  });

  describe('Job Management', () => {
    test('POST /jobs - should create a job for existing tenant', async () => {
      // Create tenant first
      await request(app)
        .post('/tenants')
        .send({ id: 'job-tenant', name: 'Job Tenant' });

      const response = await request(app)
        .post('/jobs')
        .send({ tenant_id: 'job-tenant', description: 'Test job' })
        .expect(200);

      expect(response.body.message).toBe('Job created');
      expect(response.body.job.tenantId).toBe('job-tenant');
      expect(response.body.job.status).toBe('pending');
      expect(response.body.job.description).toBe('Test job');
    });

    test('POST /jobs - should return 400 for non-existent tenant', async () => {
      const response = await request(app)
        .post('/jobs')
        .send({ tenant_id: 'non-existent', description: 'Test job' })
        .expect(400);

      expect(response.body.detail).toBe('Tenant not found');
    });

    test('GET /jobs/:tenantId - should retrieve jobs for tenant', async () => {
      // Create tenant and job
      await request(app)
        .post('/tenants')
        .send({ id: 'jobs-tenant', name: 'Jobs Tenant' });

      await request(app)
        .post('/jobs')
        .send({ tenant_id: 'jobs-tenant', description: 'Test job 1' });

      const response = await request(app)
        .get('/jobs/jobs-tenant')
        .expect(200);

      expect(Array.isArray(response.body.jobs)).toBe(true);
      expect(response.body.jobs.length).toBe(1);
      expect(response.body.jobs[0].description).toBe('Test job 1');
    });

    test('GET /jobs/:tenantId - should return empty array for tenant with no jobs', async () => {
      await request(app)
        .post('/tenants')
        .send({ id: 'empty-tenant', name: 'Empty Tenant' });

      const response = await request(app)
        .get('/jobs/empty-tenant')
        .expect(200);

      expect(Array.isArray(response.body.jobs)).toBe(true);
      expect(response.body.jobs.length).toBe(0);
    });
  });

  describe('Coq Verifier', () => {
    test('POST /verify - should return success for valid code', async () => {
      const response = await request(app)
        .post('/verify')
        .send({ code: 'valid coq code' })
        .expect(200);

      expect(response.body.result).toBe('Verification successful');
    });

    test('POST /verify - should return failure for code with error', async () => {
      const response = await request(app)
        .post('/verify')
        .send({ code: 'code with error' })
        .expect(200);

      expect(response.body.result).toBe('Verification failed: error found in code');
    });
  });

  describe('Plugin System', () => {
    test('POST /plugins/contracts - should process data with contracts plugin', async () => {
      const response = await request(app)
        .post('/plugins/contracts')
        .send({ data: 'contract data' })
        .expect(200);

      expect(response.body.result).toBe('Analyzing contract: contract data');
    });

    test('POST /plugins/esg - should process data with ESG plugin', async () => {
      const response = await request(app)
        .post('/plugins/esg')
        .send({ data: 'esg data' })
        .expect(200);

      expect(response.body.result).toBe('Evaluating ESG: esg data');
    });

    test('POST /plugins/:pluginName - should return 404 for unknown plugin', async () => {
      const response = await request(app)
        .post('/plugins/unknown')
        .send({ data: 'some data' })
        .expect(404);

      expect(response.body.detail).toBe('Plugin not found');
    });
  });

  describe('Integration Scenarios', () => {
    test('Full workflow: create tenant, job, verify, use plugins', async () => {
      // Create tenant
      await request(app)
        .post('/tenants')
        .send({ id: 'workflow-tenant', name: 'Workflow Tenant' })
        .expect(200);

      // Create job
      await request(app)
        .post('/jobs')
        .send({ tenant_id: 'workflow-tenant', description: 'Workflow job' })
        .expect(200);

      // Verify code
      await request(app)
        .post('/verify')
        .send({ code: 'workflow code' })
        .expect(200);

      // Use contracts plugin
      await request(app)
        .post('/plugins/contracts')
        .send({ data: 'workflow contract' })
        .expect(200);

      // Use ESG plugin
      await request(app)
        .post('/plugins/esg')
        .send({ data: 'workflow esg' })
        .expect(200);

      // Retrieve tenant
      await request(app)
        .get('/tenants/workflow-tenant')
        .expect(200);

      // Retrieve jobs
      const jobsResponse = await request(app)
        .get('/jobs/workflow-tenant')
        .expect(200);

      expect(jobsResponse.body.jobs.length).toBe(1);
    });
  });
});