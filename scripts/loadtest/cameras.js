import http from 'k6/http';
import { check } from 'k6';

const baseUrl = (__ENV.API_BASE_URL || 'http://127.0.0.1:2500').replace(/\/+$/, '');
const rate = Number(__ENV.API_RPS || 10);

if (!Number.isInteger(rate) || rate < 1) {
  throw new Error('Set API_RPS to a positive integer.');
}

export const options = {
  scenarios: {
    camera_list: {
      executor: 'constant-arrival-rate',
      rate,
      timeUnit: '1s',
      duration: __ENV.TEST_DURATION || '60s',
      preAllocatedVUs: rate,
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<500'],
    checks: ['rate>0.99'],
    dropped_iterations: ['count<1'],
  },
};

export default function () {
  const response = http.get(`${baseUrl}/cameras`, { timeout: '3s' });
  check(response, {
    'status is 200': (result) => result.status === 200,
    'response contains a camera list': (result) => result.status === 200
      && Array.isArray(result.json('cameras')),
  });
}
