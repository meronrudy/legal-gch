const { process: contractsProcess } = require('./contracts');
const { process: esgProcess } = require('./esg');

const plugins = {
  contracts: contractsProcess,
  esg: esgProcess
};

module.exports = { plugins };