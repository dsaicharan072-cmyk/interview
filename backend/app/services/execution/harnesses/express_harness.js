/**
 * In-Process Express Request Injection Harness (SPEC.md §10.3, §11)
 * Evaluates candidate Express apps exporting `app` without opening network sockets.
 * Uses light-my-request if installed, or an embedded zero-dependency mock dispatcher.
 */

const fs = require('fs');
const http = require('http');
const { EventEmitter } = require('events');

async function runExpressTests(appModulePath, testSpec) {
  let app;
  try {
    app = require(appModulePath);
    // If exported as default or object with app property
    if (app && app.default) app = app.default;
  } catch (err) {
    return {
      status: 'runtime_error',
      error: `Failed to load candidate module: ${err.message}`,
      tests_passed: 0,
      tests_total: testSpec.requests ? testSpec.requests.length : 0,
    };
  }

  if (typeof app !== 'function') {
    return {
      status: 'runtime_error',
      error: 'Candidate module must export an Express application function (module.exports = app).',
      tests_passed: 0,
      tests_total: testSpec.requests ? testSpec.requests.length : 0,
    };
  }

  // Check if light-my-request is available
  let lightMyRequest;
  try {
    lightMyRequest = require('light-my-request');
  } catch (_) {
    lightMyRequest = null;
  }

  const requests = testSpec.requests || [];
  let passed = 0;
  const results = [];

  for (const reqConfig of requests) {
    try {
      let res;
      if (lightMyRequest) {
        res = await lightMyRequest(app, {
          method: reqConfig.method || 'GET',
          url: reqConfig.url || '/',
          headers: reqConfig.headers || {},
          payload: reqConfig.body || undefined,
        });
      } else {
        res = await inProcessDispatch(app, reqConfig);
      }

      const statusMatch = !reqConfig.expected_status || res.statusCode === reqConfig.expected_status;
      if (statusMatch) {
        passed++;
        results.push({ url: reqConfig.url, status: 'passed', statusCode: res.statusCode });
      } else {
        results.push({
          url: reqConfig.url,
          status: 'failed',
          expectedStatus: reqConfig.expected_status,
          actualStatus: res.statusCode,
          body: res.body,
        });
      }
    } catch (reqErr) {
      results.push({ url: reqConfig.url, status: 'error', error: reqErr.message });
    }
  }

  return {
    status: passed === requests.length ? 'passed' : 'wrong_answer',
    tests_passed: passed,
    tests_total: requests.length,
    results: results,
  };
}

/**
 * Zero-dependency in-process HTTP dispatcher.
 * Simulates incoming HTTP message stream and response buffering without TCP sockets.
 */
function inProcessDispatch(app, reqConfig) {
  return new Promise((resolve, reject) => {
    const req = new EventEmitter();
    req.method = (reqConfig.method || 'GET').toUpperCase();
    req.url = reqConfig.url || '/';
    req.headers = Object.assign({ 'content-type': 'application/json' }, reqConfig.headers || {});
    req.connection = {};
    req.socket = {};

    let responseBody = '';
    const res = new EventEmitter();
    res.statusCode = 200;
    res._headers = {};

    res.setHeader = (k, v) => { res._headers[k.toLowerCase()] = v; };
    res.getHeader = (k) => res._headers[k.toLowerCase()];
    res.status = function(code) { res.statusCode = code; return res; };
    res.json = function(data) {
      res.setHeader('content-type', 'application/json');
      responseBody = JSON.stringify(data);
      res.emit('finish');
      resolve({ statusCode: res.statusCode, body: responseBody, headers: res._headers });
      return res;
    };
    res.send = function(data) {
      responseBody = typeof data === 'object' ? JSON.stringify(data) : String(data);
      res.emit('finish');
      resolve({ statusCode: res.statusCode, body: responseBody, headers: res._headers });
      return res;
    };
    res.end = function(chunk) {
      if (chunk) responseBody += chunk;
      res.emit('finish');
      resolve({ statusCode: res.statusCode, body: responseBody, headers: res._headers });
    };

    try {
      app(req, res);
      // If request has a body, emit data event
      if (reqConfig.body) {
        const bodyStr = typeof reqConfig.body === 'string' ? reqConfig.body : JSON.stringify(reqConfig.body);
        req.emit('data', Buffer.from(bodyStr));
      }
      req.emit('end');
    } catch (dispatchErr) {
      reject(dispatchErr);
    }
  });
}

// CLI execution harness runner
if (require.main === module) {
  const args = process.argv.slice(2);
  const appPath = args[0];
  const specPath = args[1];

  if (!appPath || !specPath) {
    console.error('Usage: node express_harness.js <app_path> <spec_json_path>');
    process.exit(1);
  }

  const spec = JSON.parse(fs.readFileSync(specPath, 'utf-8'));
  runExpressTests(appPath, spec)
    .then((out) => {
      console.log(JSON.stringify(out));
      process.exit(out.status === 'passed' ? 0 : 1);
    })
    .catch((err) => {
      console.error(err);
      process.exit(1);
    });
}

module.exports = { runExpressTests, inProcessDispatch };
