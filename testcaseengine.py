import json
import re

class generate_testcases:
    def __init__(self):
        self.test_cases = []
    
    def get_test_cases(self):
        return self.test_cases
    
    def generate_test_cases(self, data):
        method = data.get('method', 'GET')
        endpoint = data.get('endpoint', '/api/test')
        payload_json = data.get('payload', '{}')
        field_name = data.get('field_name', '').strip()
        search_string = data.get('search_string', '')
        print("*******************" + search_string)
        if search_string and method.upper() in ['GET', 'DELETE']:
            self.test_cases = self._generate_query_param_testcases(endpoint, search_string, field_name, method)
        else:
            self.test_cases = self._generate_testcases_internal(method, endpoint, payload_json)
        return self.test_cases
    
    def _generate_testcases_internal(self, method, endpoint, payload_json):
        try:
            payload = json.loads(payload_json) if payload_json else {}
        except:
            payload = {}

        testcases = []
        counter = {"id": 1}
        
        if method.upper() == 'DELETE':
            testcases = self._generate_delete_testcases(endpoint, testcases, counter)
        elif method.upper() == 'POST':
            testcases = self._generate_post_testcases(endpoint, testcases, counter, payload)
        elif method.upper() == 'PUT':
            testcases = self._generate_put_testcases(endpoint, testcases, counter)
        elif method.upper() == 'PATCH':
            testcases = self._generate_patch_testcases(endpoint, testcases, counter)
        elif method.upper() == 'GET':
            testcases = self._generate_get_testcases(endpoint, testcases, counter, payload)
        else:
            testcases = self._generate_default_testcases(method, payload)
        
        if payload and method.upper() in ['POST', 'PUT', 'PATCH']:
            testcases.extend(self._generate_payload_specific_tests(payload, method.upper()))
        
        return testcases
    
    def _generate_payload_specific_tests(self, payload, method):
        tests = []
        counter = {"id": 100}
        
        flattened = flatten(payload)
        for field, value in flattened.items():
            field_type = detect_field_type(field, value)
            field_tests = generate_field_specific_tests(field, field_type, value, counter, method)
            tests.extend(field_tests)
        
        return tests
    
    def _generate_delete_testcases(self, endpoint, testcases, counter):
        # 1. Positive Tests (1 scenario)
        testcases.append({
            "id": "DELETE_POS_01",
            "type": "Positive",
            "scenario": "Valid DELETE request with valid resource ID",
            "input": f"DELETE {endpoint}/123",
            "expected": "204 No Content / 200 OK"
        })

        # 2. ID Validation - Negative Tests (9 scenarios)
        testcases.append({
            "id": "DELETE_NEG_01",
            "type": "Negative",
            "scenario": "Missing resource ID (invalid URL)",
            "input": f"DELETE {endpoint}",
            "expected": "400 Bad Request / 404 Not Found"
        })
        testcases.append({
            "id": "DELETE_NEG_02",
            "type": "Negative",
            "scenario": "Empty/null resource ID",
            "input": f"DELETE {endpoint}/null",
            "expected": "400 Bad Request / 404 Not Found"
        })
        testcases.append({
            "id": "DELETE_NEG_03",
            "type": "Negative",
            "scenario": "Invalid/malformed resource ID format",
            "input": f"DELETE {endpoint}/invalid-id-format",
            "expected": "400 Bad Request"
        })
        testcases.append({
            "id": "DELETE_NEG_04",
            "type": "Negative",
            "scenario": "Non-existent resource ID",
            "input": f"DELETE {endpoint}/999999",
            "expected": "404 Not Found"
        })
        testcases.append({
            "id": "DELETE_NEG_05",
            "type": "Negative",
            "scenario": "Negative resource ID",
            "input": f"DELETE {endpoint}/-1",
            "expected": "400 Bad Request / 404 Not Found"
        })
        testcases.append({
            "id": "DELETE_NEG_06",
            "type": "Negative",
            "scenario": "Extremely large resource ID (boundary)",
            "input": f"DELETE {endpoint}/99999999999999999999",
            "expected": "400 Bad Request / 422 Unprocessable Entity"
        })
        testcases.append({
            "id": "DELETE_NEG_07",
            "type": "Negative",
            "scenario": "Special characters in resource ID",
            "input": f"DELETE {endpoint}/@#$%^&*",
            "expected": "400 Bad Request"
        })
        testcases.append({
            "id": "DELETE_NEG_08",
            "type": "Negative/Security",
            "scenario": "SQL injection attempt in ID",
            "input": f"DELETE {endpoint}/123' OR '1'='1",
            "expected": "400 Bad Request / 403 Forbidden"
        })
        testcases.append({
            "id": "DELETE_NEG_09",
            "type": "Negative/Security",
            "scenario": "XSS attempt in ID",
            "input": f"DELETE {endpoint}/<script>alert(1)</script>",
            "expected": "400 Bad Request / 403 Forbidden"
        })

        # 3. Constraints & Dependencies (2 scenarios)
        testcases.append({
            "id": "DELETE_CON_01",
            "type": "Negative",
            "scenario": "DELETE resource with existing dependencies/references",
            "input": f"DELETE {endpoint}/123 (Resource has foreign key dependencies)",
            "expected": "409 Conflict / 422 Unprocessable Entity"
        })
        testcases.append({
            "id": "DELETE_CON_02",
            "type": "Negative",
            "scenario": "DELETE protected/system resource",
            "input": f"DELETE {endpoint}/system-config-001",
            "expected": "403 Forbidden / 409 Conflict"
        })

        # 4. State Management & Idempotency (4 scenarios)
        testcases.append({
            "id": "DELETE_STATE_01",
            "type": "Negative",
            "scenario": "DELETE resource in locked/inactive state",
            "input": f"DELETE {endpoint}/123 (Status: Locked)",
            "expected": "423 Locked / 409 Conflict"
        })
        testcases.append({
            "id": "DELETE_STATE_02",
            "type": "Positive/Idempotency",
            "scenario": "DELETE already deleted resource (idempotency test)",
            "input": f"DELETE {endpoint}/123 (Already deleted)",
            "expected": "404 Not Found / 204 No Content (idempotent)"
        })
        testcases.append({
            "id": "DELETE_STATE_03",
            "type": "Positive/Idempotency",
            "scenario": "Double DELETE - second request for same resource",
            "input": f"Two consecutive DELETE {endpoint}/123 requests",
            "expected": "404 Not Found / 204 No Content (idempotent)"
        })
        testcases.append({
            "id": "DELETE_STATE_04",
            "type": "Positive/Idempotency",
            "scenario": "Verify DELETE is idempotent (multiple same requests)",
            "input": f"Multiple identical DELETE {endpoint}/123 requests",
            "expected": "All requests succeed identically (204 or 404)"
        })

        # 5. Authentication & Authorization (9 scenarios)
        testcases.append({
            "id": "DELETE_AUTH_01",
            "type": "Security",
            "scenario": "Missing Authorization Token",
            "input": "DELETE with no Authorization header",
            "expected": "401 Unauthorized"
        })
        testcases.append({
            "id": "DELETE_AUTH_02",
            "type": "Security",
            "scenario": "Invalid/Expired Token",
            "input": "DELETE with expired JWT token",
            "expected": "401 Unauthorized"
        })
        testcases.append({
            "id": "DELETE_AUTH_03",
            "type": "Security",
            "scenario": "Malformed Authorization header",
            "input": "Authorization: Bearer malformed-token-string",
            "expected": "401 Unauthorized"
        })
        testcases.append({
            "id": "DELETE_AUTH_04",
            "type": "Security",
            "scenario": "Insufficient permissions (no delete permission)",
            "input": "DELETE with user having 'Read-Only' role",
            "expected": "403 Forbidden"
        })
        testcases.append({
            "id": "DELETE_AUTH_05",
            "type": "Security",
            "scenario": "Attempting to delete resource owned by another user",
            "input": "DELETE {endpoint}/other-user-resource-id",
            "expected": "403 Forbidden / 404 Not Found"
        })
        testcases.append({
            "id": "DELETE_AUTH_06",
            "type": "Security",
            "scenario": "CORS violation (cross-origin DELETE)",
            "input": "DELETE request from unauthorized origin",
            "expected": "403 Forbidden"
        })
        testcases.append({
            "id": "DELETE_AUTH_07",
            "type": "Security/Stability",
            "scenario": "Rate limiting exceeded",
            "input": "100+ DELETE requests in 1 second",
            "expected": "429 Too Many Requests"
        })
        testcases.append({
            "id": "DELETE_AUTH_08",
            "type": "Security",
            "scenario": "IP whitelisting violation",
            "input": "DELETE request from unauthorized IP address",
            "expected": "403 Forbidden"
        })
        testcases.append({
            "id": "DELETE_AUTH_09",
            "type": "Security",
            "scenario": "Invalid API key/client credentials",
            "input": "X-API-Key: invalid-key",
            "expected": "401 Unauthorized / 403 Forbidden"
        })

        # 6. Performance & Timeouts (6 scenarios)
        testcases.append({
            "id": "DELETE_PERF_01",
            "type": "Performance",
            "scenario": "Single DELETE response time < 200ms",
            "input": f"DELETE {endpoint}/123",
            "expected": "Response time within SLA (< 200ms)"
        })
        testcases.append({
            "id": "DELETE_PERF_02",
            "type": "Performance",
            "scenario": "Concurrent DELETE requests (10 simultaneous)",
            "input": "10 simultaneous DELETE requests",
            "expected": "All complete successfully within 2 seconds"
        })
        testcases.append({
            "id": "DELETE_PERF_03",
            "type": "Performance",
            "scenario": "Load test (50-100 DELETE requests/sec)",
            "input": "Sustained DELETE load",
            "expected": "Response time < 500ms, no 5xx errors"
        })
        testcases.append({
            "id": "DELETE_PERF_04",
            "type": "Performance",
            "scenario": "Cascading DELETE performance",
            "input": f"DELETE {endpoint}/parent-id (Has 100+ children)",
            "expected": "Completes within acceptable SLA"
        })
        testcases.append({
            "id": "DELETE_PERF_05",
            "type": "Performance/Stability",
            "scenario": "DELETE timeout - cascading deletes take too long",
            "input": "DELETE on extremely large dependency tree",
            "expected": "504 Gateway Timeout (if exceeds server limit)"
        })
        testcases.append({
            "id": "DELETE_PERF_06",
            "type": "Performance/Stability",
            "scenario": "Connection timeout during DELETE operation",
            "input": "Simulate network drop during DELETE",
            "expected": "Resource state remains consistent"
        })

        # 7. Headers & Body Validation (4 scenarios)
        testcases.append({
            "id": "DELETE_HEAD_01",
            "type": "Negative",
            "scenario": "DELETE with invalid Content-Type header",
            "input": "Content-Type: application/xml (expects json)",
            "expected": "415 Unsupported Media Type"
        })
        testcases.append({
            "id": "DELETE_HEAD_02",
            "type": "Negative",
            "scenario": "DELETE with extra request body",
            "input": 'DELETE with body {"id": 123}',
            "expected": "400 Bad Request / 204 (ignores body)"
        })
        testcases.append({
            "id": "DELETE_HEAD_03",
            "type": "Negative",
            "scenario": "DELETE multiple resources in single request",
            "input": f"DELETE {endpoint}/1,2,3",
            "expected": "400 Bad Request / Not allowed"
        })
        testcases.append({
            "id": "DELETE_HEAD_04",
            "type": "Negative",
            "scenario": "DELETE with query parameters",
            "input": f"DELETE {endpoint}?id=123",
            "expected": "400 Bad Request (unintended bulk delete)"
        })

        # 8. Advanced Scenarios (3 scenarios)
        testcases.append({
            "id": "DELETE_ADV_01",
            "type": "Advanced/Logic",
            "scenario": "Soft DELETE - resource marked as deleted but data remains",
            "input": f"DELETE {endpoint}/123",
            "expected": "204 No Content / 200 OK (IsDeleted flag set to true)"
        })
        testcases.append({
            "id": "DELETE_ADV_02",
            "type": "Advanced/Security",
            "scenario": "DELETE with audit trail - verify deletion is logged",
            "input": f"DELETE {endpoint}/123",
            "expected": "204 / 200 + audit log entry created in audit table"
        })
        testcases.append({
            "id": "DELETE_ADV_03",
            "type": "Advanced/Logic",
            "scenario": "DELETE with transaction rollback on dependency error",
            "input": "DELETE with simulated database error halfway",
            "expected": "409 Conflict / Transaction rolled back"
        })

        return testcases
    
    def _generate_post_testcases(self, endpoint, testcases, counter, payload):
        tests = []
        test_counter = {"id": 1}
        
        if not payload:
            return [{
                "id": "POST_01",
                "type": "Positive",
                "scenario": "Create record with valid payload",
                "input": "{}",
                "expected": "201 Created / 200 OK"
            }]
        
        flattened = flatten(payload)
        fields_list = list(flattened.keys())
        
        tests.append({
            "id": f"POST_{test_counter['id']:02d}",
            "type": "Positive",
            "scenario": "Create record with all valid fields",
            "input": json.dumps(payload),
            "expected": "201 Created / 200 OK"
        })
        test_counter['id'] += 1
        
        partial_payload = {k: flattened[k] for k in fields_list[:max(1, len(fields_list)//2)]}
        tests.append({
            "id": f"POST_{test_counter['id']:02d}",
            "type": "Positive",
            "scenario": f"Create with required fields only",
            "input": json.dumps(partial_payload),
            "expected": "201 Created / 200 OK"
        })
        test_counter['id'] += 1
        
        for field, value in flattened.items():
            field_type = detect_field_type(field, value)
            
            tests.append({
                "id": f"POST_{test_counter['id']:02d}",
                "type": "Positive",
                "scenario": f"Create with {field}",
                "input": json.dumps({field: value}),
                "expected": "201 Created / 200 OK"
            })
            test_counter['id'] += 1
            
            tests.append({
                "id": f"POST_{test_counter['id']:02d}",
                "type": "Negative",
                "scenario": f"Missing required field {field}",
                "input": json.dumps({k: v for k, v in flattened.items() if k != field}),
                "expected": "400 Bad Request"
            })
            test_counter['id'] += 1
            
            tests.append({
                "id": f"POST_{test_counter['id']:02d}",
                "type": "Negative",
                "scenario": f"Null value for {field}",
                "input": json.dumps({field: None}),
                "expected": "400 Bad Request"
            })
            test_counter['id'] += 1
            
            tests.append({
                "id": f"POST_{test_counter['id']:02d}",
                "type": "Negative",
                "scenario": f"Empty string for {field}",
                "input": json.dumps({field: ""}),
                "expected": "400 Bad Request"
            })
            test_counter['id'] += 1
            
            if field_type == 'email':
                tests.append({
                    "id": f"POST_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Invalid email format for {field}",
                    "input": json.dumps({field: "invalid-email"}),
                    "expected": "400 Invalid email"
                })
                test_counter['id'] += 1
                tests.append({
                    "id": f"POST_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Missing @ in {field}",
                    "input": json.dumps({field: "user.example.com"}),
                    "expected": "400 Invalid email"
                })
                test_counter['id'] += 1
                tests.append({
                    "id": f"POST_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Duplicate email {field}",
                    "input": json.dumps({field: value}),
                    "expected": "409 Conflict"
                })
                test_counter['id'] += 1
                    
            elif field_type == 'phone':
                tests.append({
                    "id": f"POST_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Invalid phone format for {field}",
                    "input": json.dumps({field: "123"}),
                    "expected": "400 Invalid phone"
                })
                test_counter['id'] += 1
                tests.append({
                    "id": f"POST_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Phone with letters in {field}",
                    "input": json.dumps({field: "123-ABC-DEFG"}),
                    "expected": "400 Invalid phone"
                })
                test_counter['id'] += 1
                    
            elif field_type == 'date':
                tests.append({
                    "id": f"POST_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Invalid date format for {field}",
                    "input": json.dumps({field: "2024/12/08"}),
                    "expected": "400 Invalid date format"
                })
                test_counter['id'] += 1
                tests.append({
                    "id": f"POST_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Future date for {field}",
                    "input": json.dumps({field: "2099-12-31"}),
                    "expected": "400 Invalid date"
                })
                test_counter['id'] += 1
                    
            elif field_type == 'integer':
                tests.append({
                    "id": f"POST_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Negative value for {field}",
                    "input": json.dumps({field: -999}),
                    "expected": "400 Invalid value"
                })
                test_counter['id'] += 1
                tests.append({
                    "id": f"POST_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Non-integer value for {field}",
                    "input": json.dumps({field: "not_a_number"}),
                    "expected": "400 Invalid integer"
                })
                test_counter['id'] += 1
                    
            elif field_type == 'number':
                tests.append({
                    "id": f"POST_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Negative number for {field}",
                    "input": json.dumps({field: -99.99}),
                    "expected": "400 Invalid value"
                })
                test_counter['id'] += 1
            
            tests.append({
                "id": f"POST_{test_counter['id']:02d}",
                "type": "Security",
                "scenario": f"SQL injection in {field}",
                "input": json.dumps({field: "'; DROP TABLE; --"}),
                "expected": "400 Bad Request"
            })
            test_counter['id'] += 1
            
            tests.append({
                "id": f"POST_{test_counter['id']:02d}",
                "type": "Security",
                "scenario": f"XSS attempt in {field}",
                "input": json.dumps({field: "<script>alert(1)</script>"}),
                "expected": "400 Bad Request"
            })
            test_counter['id'] += 1
            
            tests.append({
                "id": f"POST_{test_counter['id']:02d}",
                "type": "Security",
                "scenario": f"Very long value in {field}",
                "input": json.dumps({field: "x" * 1000}),
                "expected": "400 Bad Request"
            })
            test_counter['id'] += 1
        
        tests.append({
            "id": f"POST_{test_counter['id']:02d}",
            "type": "Validation",
            "scenario": "Empty JSON payload",
            "input": "{}",
            "expected": "400 Bad Request"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"POST_{test_counter['id']:02d}",
            "type": "Validation",
            "scenario": "Malformed JSON",
            "input": "{invalid json}",
            "expected": "400 Bad Request"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"POST_{test_counter['id']:02d}",
            "type": "Validation",
            "scenario": "Extra unknown fields",
            "input": json.dumps({**payload, "unknown_field": "value"}),
            "expected": "400 Bad Request"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"POST_{test_counter['id']:02d}",
            "type": "Header",
            "scenario": "Missing Content-Type header",
            "input": json.dumps(payload),
            "expected": "415 Unsupported Media Type"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"POST_{test_counter['id']:02d}",
            "type": "Auth",
            "scenario": "Missing authorization token",
            "input": json.dumps(payload),
            "expected": "401 Unauthorized"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"POST_{test_counter['id']:02d}",
            "type": "Auth",
            "scenario": "Invalid token",
            "input": json.dumps(payload),
            "expected": "401 Unauthorized"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"POST_{test_counter['id']:02d}",
            "type": "RateLimit",
            "scenario": "Exceed rate limit",
            "input": json.dumps(payload),
            "expected": "429 Too Many Requests"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"POST_{test_counter['id']:02d}",
            "type": "Performance",
            "scenario": "Normal load response time",
            "input": json.dumps(payload),
            "expected": "<300 ms latency"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"POST_{test_counter['id']:02d}",
            "type": "Integration",
            "scenario": "Create and verify record",
            "input": json.dumps(payload),
            "expected": "201 Created with ID"
        })
        test_counter['id'] += 1
        
        return tests
    
    def _generate_put_testcases(self, endpoint, testcases, counter):
        tests = []
        
        tests.append({
            "id": "PUT_POS_01",
            "type": "Positive",
            "category": "Positive",
            "scenario": "Update pet with full valid payload",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [{"id": 1, "name": "tag1"}], "status": "available"}',
            "expected": "200 OK"
        })
        
        tests.append({
            "id": "PUT_POS_02",
            "type": "Positive",
            "category": "Positive",
            "scenario": "Update pet name only",
            "input": '{"id": 1, "name": "doggie_updated", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "200 OK"
        })
        
        tests.append({
            "id": "PUT_POS_03",
            "type": "Positive",
            "category": "Positive",
            "scenario": "Update pet status to pending",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "pending"}',
            "expected": "200 OK"
        })
        
        tests.append({
            "id": "PUT_POS_04",
            "type": "Positive",
            "category": "Positive",
            "scenario": "Update pet status to sold",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "sold"}',
            "expected": "200 OK"
        })
        
        tests.append({
            "id": "PUT_POS_05",
            "type": "Positive",
            "category": "Positive",
            "scenario": "Update category name",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "cats"}, "tags": [], "status": "available"}',
            "expected": "200 OK"
        })
        
        tests.append({
            "id": "PUT_POS_06",
            "type": "Positive",
            "category": "Positive",
            "scenario": "Update category id",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 10, "name": "birds"}, "tags": [], "status": "available"}',
            "expected": "200 OK"
        })
        
        tests.append({
            "id": "PUT_POS_07",
            "type": "Positive",
            "category": "Positive",
            "scenario": "Update tags list",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [{"id": 2, "name": "friendly"}, {"id": 3, "name": "active"}], "status": "available"}',
            "expected": "200 OK"
        })
        
        tests.append({
            "id": "PUT_POS_08",
            "type": "Positive",
            "category": "Positive",
            "scenario": "Update photoUrls with multiple values",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo1.jpg", "https://example.com/photo2.jpg", "https://example.com/photo3.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "200 OK"
        })
        
        tests.append({
            "id": "PUT_POS_09",
            "type": "Positive",
            "category": "Positive",
            "scenario": "Update with long valid name",
            "input": '{"id": 1, "name": "' + 'a'*255 + '", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "200 OK"
        })
        
        tests.append({
            "id": "PUT_POS_10",
            "type": "Positive",
            "category": "Positive",
            "scenario": "Update existing pet ID",
            "input": '{"id": 999, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "200 OK"
        })
        
        tests.append({
            "id": "PUT_NEG_01",
            "type": "Negative",
            "category": "Negative",
            "scenario": "Missing id",
            "input": '{"name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_02",
            "type": "Negative",
            "category": "Negative",
            "scenario": "id is null",
            "input": '{"id": null, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_03",
            "type": "Negative",
            "category": "Negative",
            "scenario": "id as string",
            "input": '{"id": "abc", "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_04",
            "type": "Negative",
            "category": "Negative",
            "scenario": "id negative",
            "input": '{"id": -1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_05",
            "type": "Negative",
            "category": "Negative",
            "scenario": "Missing name",
            "input": '{"id": 1, "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_06",
            "type": "Negative",
            "category": "Negative",
            "scenario": "Empty name",
            "input": '{"id": 1, "name": "", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_07",
            "type": "Negative",
            "category": "Negative",
            "scenario": "Name as number",
            "input": '{"id": 1, "name": 123, "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_08",
            "type": "Negative",
            "category": "Negative",
            "scenario": "Missing photoUrls",
            "input": '{"id": 1, "name": "doggie", "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_09",
            "type": "Negative",
            "category": "Negative",
            "scenario": "Empty photoUrls array",
            "input": '{"id": 1, "name": "doggie", "photoUrls": [], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_10",
            "type": "Negative",
            "category": "Negative",
            "scenario": "photoUrls not array",
            "input": '{"id": 1, "name": "doggie", "photoUrls": "abc", "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_11",
            "type": "Negative",
            "category": "Negative",
            "scenario": "Missing category.id",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_12",
            "type": "Negative",
            "category": "Negative",
            "scenario": "category.id as string",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": "one", "name": "dogs"}, "tags": [], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_13",
            "type": "Negative",
            "category": "Negative",
            "scenario": "Empty category.name",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": ""}, "tags": [], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_14",
            "type": "Negative",
            "category": "Negative",
            "scenario": "tags.id as string",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [{"id": "tag1", "name": "friendly"}], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_15",
            "type": "Negative",
            "category": "Negative",
            "scenario": "Empty tags.name",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [{"id": 1, "name": ""}], "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_16",
            "type": "Negative",
            "category": "Negative",
            "scenario": "tags not array",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": "tag", "status": "available"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_17",
            "type": "Negative",
            "category": "Negative",
            "scenario": "Invalid status value",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "active"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_18",
            "type": "Negative",
            "category": "Negative",
            "scenario": "Uppercase status",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "AVAILABLE"}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_19",
            "type": "Negative",
            "category": "Negative",
            "scenario": "Status is null",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": null}',
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": "PUT_NEG_20",
            "type": "Negative",
            "category": "Negative",
            "scenario": "Malformed JSON",
            "input": '{"id": 1, "name": "doggie", "photoUrls": ["https://example.com/photo.jpg"], "category": {"id": 1, "name": "dogs"}, "tags": [], "status": "available"',
            "expected": "400 Bad Request"
        })
        
        return tests
    
    def _generate_patch_testcases(self, endpoint, testcases, counter):
        return [{"id": "PATCH_01", "type": "Positive", "scenario": "Partial update", "input": "Valid JSON", "expected": "200 OK"}]
    
    def _generate_get_testcases(self, endpoint, testcases, counter, payload):
        tests = []
        test_counter = {"id": 1}
        
        if not payload:
            return [{
                "id": "GET_01",
                "type": "Positive",
                "scenario": "Get existing record",
                "input": "Valid query",
                "expected": "200 OK"
            }]
        
        flattened = flatten(payload)
        fields_list = list(flattened.keys())
        
        tests.append({
            "id": f"GET_{test_counter['id']:02d}",
            "type": "Positive",
            "scenario": "Get with all valid filter fields",
            "input": "&".join([f"{f}={flattened[f]}" for f in fields_list]),
            "expected": "200 OK, records returned"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"GET_{test_counter['id']:02d}",
            "type": "Positive",
            "scenario": "Get with first filter field only",
            "input": f"{fields_list[0]}={flattened[fields_list[0]]}",
            "expected": "200 OK, filtered results"
        })
        test_counter['id'] += 1
        
        for field, value in flattened.items():
            field_type = detect_field_type(field, value)
            
            tests.append({
                "id": f"GET_{test_counter['id']:02d}",
                "type": "Positive",
                "scenario": f"Filter by {field}",
                "input": f"{field}={value}",
                "expected": "200 OK"
            })
            test_counter['id'] += 1
            
            tests.append({
                "id": f"GET_{test_counter['id']:02d}",
                "type": "Negative",
                "scenario": f"Empty value for {field}",
                "input": f"{field}=",
                "expected": "400 Bad Request"
            })
            test_counter['id'] += 1
            
            tests.append({
                "id": f"GET_{test_counter['id']:02d}",
                "type": "Negative",
                "scenario": f"Null value for {field}",
                "input": f"{field}=null",
                "expected": "400 Bad Request"
            })
            test_counter['id'] += 1
            
            if field_type == 'email':
                tests.append({
                    "id": f"GET_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Invalid email format in {field}",
                    "input": f"{field}=invalid-email",
                    "expected": "400 Invalid email"
                })
                test_counter['id'] += 1
                tests.append({
                    "id": f"GET_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Missing @ in email {field}",
                    "input": f"{field}=user.example.com",
                    "expected": "400 Invalid email"
                })
                test_counter['id'] += 1
                    
            elif field_type == 'phone':
                tests.append({
                    "id": f"GET_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Invalid phone format in {field}",
                    "input": f"{field}=123",
                    "expected": "400 Invalid phone"
                })
                test_counter['id'] += 1
                tests.append({
                    "id": f"GET_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Phone with letters in {field}",
                    "input": f"{field}=123-ABC-DEFG",
                    "expected": "400 Invalid phone"
                })
                test_counter['id'] += 1
                    
            elif field_type == 'date':
                tests.append({
                    "id": f"GET_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Invalid date format in {field}",
                    "input": f"{field}=2024/12/08",
                    "expected": "400 Invalid date format"
                })
                test_counter['id'] += 1
                tests.append({
                    "id": f"GET_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Future date in {field}",
                    "input": f"{field}=2099-12-31",
                    "expected": "400 Invalid date"
                })
                test_counter['id'] += 1
                    
            elif field_type == 'integer':
                tests.append({
                    "id": f"GET_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Negative value for {field}",
                    "input": f"{field}=-999",
                    "expected": "400 Invalid value"
                })
                test_counter['id'] += 1
                tests.append({
                    "id": f"GET_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Non-integer value for {field}",
                    "input": f"{field}=abc",
                    "expected": "400 Invalid integer"
                })
                test_counter['id'] += 1
                    
            elif field_type == 'number':
                tests.append({
                    "id": f"GET_{test_counter['id']:02d}",
                    "type": "Validation",
                    "scenario": f"Negative number for {field}",
                    "input": f"{field}=-99.99",
                    "expected": "400 Invalid value"
                })
                test_counter['id'] += 1
            
            tests.append({
                "id": f"GET_{test_counter['id']:02d}",
                "type": "Security",
                "scenario": f"SQL injection in {field}",
                "input": f"{field}='; DROP TABLE; --",
                "expected": "400 Bad Request"
            })
            test_counter['id'] += 1
            
            tests.append({
                "id": f"GET_{test_counter['id']:02d}",
                "type": "Security",
                "scenario": f"XSS attempt in {field}",
                "input": f"{field}=<script>alert(1)</script>",
                "expected": "400 Bad Request"
            })
            test_counter['id'] += 1
            
            tests.append({
                "id": f"GET_{test_counter['id']:02d}",
                "type": "Security",
                "scenario": f"Path traversal in {field}",
                "input": f"{field}=../../etc/passwd",
                "expected": "400 Bad Request"
            })
            test_counter['id'] += 1
            
            tests.append({
                "id": f"GET_{test_counter['id']:02d}",
                "type": "Security",
                "scenario": f"Very long value in {field}",
                "input": f"{field}={'x' * 1000}",
                "expected": "400 Bad Request"
            })
            test_counter['id'] += 1
        
        if len(fields_list) > 1:
            tests.append({
                "id": f"GET_{test_counter['id']:02d}",
                "type": "Functional",
                "scenario": "Multiple field filters combined",
                "input": "&".join([f"{f}={flattened[f]}" for f in fields_list]),
                "expected": "200 OK"
            })
            test_counter['id'] += 1
            
            for i in range(len(fields_list)):
                partial_input = "&".join([f"{fields_list[j]}={flattened[fields_list[j]]}" for j in range(i+1)])
                tests.append({
                    "id": f"GET_{test_counter['id']:02d}",
                    "type": "Functional",
                    "scenario": f"Partial filter with first {i+1} fields",
                    "input": partial_input,
                    "expected": "200 OK"
                })
                test_counter['id'] += 1
        
        tests.append({
            "id": f"GET_{test_counter['id']:02d}",
            "type": "Auth",
            "scenario": "Missing authorization token",
            "input": "No Authorization header",
            "expected": "401 Unauthorized"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"GET_{test_counter['id']:02d}",
            "type": "Auth",
            "scenario": "Invalid token",
            "input": "Invalid JWT token",
            "expected": "401 Unauthorized"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"GET_{test_counter['id']:02d}",
            "type": "Header",
            "scenario": "Missing Accept header",
            "input": "No Accept header",
            "expected": "406 Not Acceptable"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"GET_{test_counter['id']:02d}",
            "type": "RateLimit",
            "scenario": "Exceed rate limit",
            "input": ">100 requests/min",
            "expected": "429 Too Many Requests"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"GET_{test_counter['id']:02d}",
            "type": "Performance",
            "scenario": "Normal load response time",
            "input": "100 rps",
            "expected": "<200 ms latency"
        })
        test_counter['id'] += 1
        
        tests.append({
            "id": f"GET_{test_counter['id']:02d}",
            "type": "Integration",
            "scenario": "GET non-existing filtered result",
            "input": f"{fields_list[0]}=nonexistent_value",
            "expected": "200 OK empty array"
        })
        test_counter['id'] += 1
        
        return tests
    
    def _generate_default_testcases(self, method, payload):
        return [{
            "id": f"{method}_01",
            "type": "Positive",
            "scenario": "Default test case",
            "input": payload,
            "expected": "Success response"
        }]
    
    def _generate_query_param_testcases(self, endpoint, search_string, field_name='', method='GET'):
        tests = []
        
        if field_name:
            param_name = field_name
        else:
            param_name = self._extract_param_name(search_string)
        print("*******************" + param_name)
        param_values = self._extract_param_values(search_string)
        print("*******************" + str(param_values))
        
        if not param_name:
            return tests
        
        test_counter = {"id": 1}
        method_upper = method.upper()
        method_prefix = method_upper[:3]
        expected_response = "204 No Content" if method_upper == 'DELETE' else "200 OK"
        action_verb = "Delete" if method_upper == 'DELETE' else "Get"
        
        if param_values:
            for value in param_values:
                tests.append({
                    "id": f"{method_prefix}_POS_{test_counter['id']:02d}",
                    "type": "Positive",
                    "category": "Positive",
                    "scenario": f"{action_verb} with {param_name}={value}",
                    "input": f"?{param_name}={value}",
                    "expected": expected_response
                })
                test_counter['id'] += 1
            
            next_pos_id = test_counter['id']
            tests.append({
                "id": f"{method_prefix}_POS_{next_pos_id:02d}",
                "type": "Positive",
                "category": "Positive",
                "scenario": f"{action_verb} multiple {param_name} values",
                "input": f"?{param_name}={param_values[0]}&{param_name}={param_values[-1] if len(param_values) > 1 else param_values[0]}",
                "expected": expected_response
            })
            next_pos_id += 1
            
            tests.append({
                "id": f"{method_prefix}_POS_{next_pos_id:02d}",
                "type": "Positive",
                "category": "Positive",
                "scenario": f"Case-insensitive {param_name}",
                "input": f"?{param_name}={param_values[0].capitalize()}",
                "expected": expected_response
            })
            next_pos_id += 1
            
            tests.append({
                "id": f"{method_prefix}_POS_{next_pos_id:02d}",
                "type": "Positive",
                "category": "Positive",
                "scenario": f"Trimmed whitespace in {param_name}",
                "input": f"?{param_name}= {param_values[0]}",
                "expected": expected_response
            })
            next_pos_id += 1
            
            tests.append({
                "id": f"{method_prefix}_POS_{next_pos_id:02d}",
                "type": "Positive",
                "category": "Positive",
                "scenario": f"URL encoded space in {param_name}",
                "input": f"?{param_name}={param_values[0]}%20",
                "expected": expected_response
            })
            next_pos_id += 1
            
            tests.append({
                "id": f"{method_prefix}_POS_{next_pos_id:02d}",
                "type": "Positive",
                "category": "Positive",
                "scenario": "With Accept header",
                "input": f"?{param_name}={param_values[0]}",
                "expected": expected_response
            })
        else:
            tests.append({
                "id": f"{method_prefix}_POS_01",
                "type": "Positive",
                "category": "Positive",
                "scenario": f"Valid {param_name} parameter",
                "input": f"?{param_name}=available",
                "expected": expected_response + (", list returned" if method_upper == 'GET' else "")
            })
            
            tests.append({
                "id": f"{method_prefix}_POS_02",
                "type": "Positive",
                "category": "Positive",
                "scenario": f"{action_verb} with {param_name}=pending",
                "input": f"?{param_name}=pending",
                "expected": expected_response
            })
            
            tests.append({
                "id": f"{method_prefix}_POS_03",
                "type": "Positive",
                "category": "Positive",
                "scenario": f"{action_verb} with {param_name}=sold",
                "input": f"?{param_name}=sold",
                "expected": expected_response
            })
            
            tests.append({
                "id": f"{method_prefix}_POS_04",
                "type": "Positive",
                "category": "Positive",
                "scenario": f"{action_verb} multiple {param_name} values",
                "input": f"?{param_name}=available&{param_name}=pending",
                "expected": expected_response
            })
            
            tests.append({
                "id": f"{method_prefix}_POS_05",
                "type": "Positive",
                "category": "Positive",
                "scenario": f"Case-insensitive {param_name}",
                "input": f"?{param_name}=Available",
                "expected": expected_response
            })
            
            tests.append({
                "id": f"{method_prefix}_POS_06",
                "type": "Positive",
                "category": "Positive",
                "scenario": f"Trimmed whitespace in {param_name}",
                "input": f"?{param_name}= available",
                "expected": expected_response
            })
            
            tests.append({
                "id": f"{method_prefix}_POS_07",
                "type": "Positive",
                "category": "Positive",
                "scenario": f"URL encoded space in {param_name}",
                "input": f"?{param_name}=available%20",
                "expected": expected_response
            })
            
            tests.append({
                "id": f"{method_prefix}_POS_08",
                "type": "Positive",
                "category": "Positive",
                "scenario": "With Accept header",
                "input": f"?{param_name}=available",
                "expected": expected_response
            })
        
        tests.append({
            "id": f"{method_prefix}_NEG_01",
            "type": "Negative",
            "category": "Negative",
            "scenario": f"Invalid {param_name} value",
            "input": f"?{param_name}=xyz",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_NEG_02",
            "type": "Negative",
            "category": "Negative",
            "scenario": f"Empty {param_name} value",
            "input": f"?{param_name}=",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_NEG_03",
            "type": "Negative",
            "category": "Negative",
            "scenario": f"Missing {param_name} parameter",
            "input": endpoint,
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_NEG_04",
            "type": "Negative",
            "category": "Negative",
            "scenario": f"Multiple invalid {param_name} values",
            "input": f"?{param_name}=abc&{param_name}=hello",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_NEG_05",
            "type": "Negative",
            "category": "Negative",
            "scenario": f"Special character {param_name}",
            "input": f"?{param_name}=@#$%",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_NEG_06",
            "type": "Negative",
            "category": "Negative",
            "scenario": f"Numeric {param_name}",
            "input": f"?{param_name}=123",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_NEG_07",
            "type": "Negative",
            "category": "Negative",
            "scenario": f"Boolean {param_name}",
            "input": f"?{param_name}=true",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_NEG_08",
            "type": "Negative",
            "category": "Negative",
            "scenario": f"Null-like string {param_name}",
            "input": f"?{param_name}=null",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_NEG_09",
            "type": "Negative",
            "category": "Negative",
            "scenario": f"Long string {param_name}",
            "input": f"?{param_name}={'x' * 1000}",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_NEG_10",
            "type": "Negative",
            "category": "Negative",
            "scenario": f"Mixed valid+invalid {param_name}",
            "input": f"?{param_name}=available&{param_name}=hello",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_FUN_01",
            "type": "Functional",
            "category": "Functional",
            "scenario": f"Response contains only requested {param_name}",
            "input": f"?{param_name}=available",
            "expected": f"Verify each pet.{param_name}=available"
        })
        
        tests.append({
            "id": f"{method_prefix}_FUN_02",
            "type": "Functional",
            "category": "Functional",
            "scenario": "Schema validation",
            "input": f"?{param_name}=available",
            "expected": "Matches Swagger schema"
        })
        
        tests.append({
            "id": f"{method_prefix}_FUN_03",
            "type": "Functional",
            "category": "Functional",
            "scenario": f"No records found",
            "input": f"?{param_name}=sold",
            "expected": "200 OK empty list"
        })
        
        tests.append({
            "id": f"{method_prefix}_FUN_04",
            "type": "Functional",
            "category": "Functional",
            "scenario": "Pagination behavior",
            "input": f"?{param_name}=sold&page=1&pageSize=5",
            "expected": "Verify page correctness"
        })
        
        tests.append({
            "id": f"{method_prefix}_FUN_05",
            "type": "Functional",
            "category": "Functional",
            "scenario": "Case-insensitive consistency",
            "input": f"?{param_name}=available",
            "expected": "Response identical for different cases"
        })
        
        tests.append({
            "id": f"{method_prefix}_FUN_06",
            "type": "Functional",
            "category": "Functional",
            "scenario": "Duplicate ID check",
            "input": f"?{param_name}=available",
            "expected": "No duplicate IDs"
        })
        
        tests.append({
            "id": f"{method_prefix}_FUN_07",
            "type": "Functional",
            "category": "Functional",
            "scenario": "Sorting check",
            "input": f"?{param_name}=available",
            "expected": "Sorted results"
        })
        
        tests.append({
            "id": f"{method_prefix}_AUTH_01",
            "type": "Auth",
            "category": "Auth",
            "scenario": "Missing token",
            "input": f"?{param_name}=available",
            "expected": "401 Unauthorized"
        })
        
        tests.append({
            "id": f"{method_prefix}_AUTH_02",
            "type": "Auth",
            "category": "Auth",
            "scenario": "Invalid token",
            "input": f"?{param_name}=available",
            "expected": "401 Unauthorized"
        })
        
        tests.append({
            "id": f"{method_prefix}_AUTH_03",
            "type": "Auth",
            "category": "Auth",
            "scenario": "Expired token",
            "input": f"?{param_name}=available",
            "expected": "401 Unauthorized"
        })
        
        tests.append({
            "id": f"{method_prefix}_AUTH_04",
            "type": "Auth",
            "category": "Auth",
            "scenario": "Wrong role",
            "input": f"?{param_name}=available",
            "expected": "403 Forbidden"
        })
        
        tests.append({
            "id": f"{method_prefix}_AUTH_05",
            "type": "Auth",
            "category": "Auth",
            "scenario": "Malformed token",
            "input": f"?{param_name}=available",
            "expected": "401 Unauthorized"
        })
        
        tests.append({
            "id": f"{method_prefix}_HDR_01",
            "type": "Header",
            "category": "Header",
            "scenario": "Missing Accept header",
            "input": f"?{param_name}=available",
            "expected": "200 OK"
        })
        
        tests.append({
            "id": f"{method_prefix}_HDR_02",
            "type": "Header",
            "category": "Header",
            "scenario": "Unsupported Accept",
            "input": f"?{param_name}=available",
            "expected": "406 Not Acceptable"
        })
        
        tests.append({
            "id": f"{method_prefix}_HDR_03",
            "type": "Header",
            "category": "Header",
            "scenario": "Invalid Content-Type",
            "input": f"?{param_name}=available",
            "expected": "415 Unsupported Media Type"
        })
        
        tests.append({
            "id": f"{method_prefix}_HDR_04",
            "type": "Header",
            "category": "Header",
            "scenario": "Invalid charset",
            "input": f"?{param_name}=available",
            "expected": "406 Not Acceptable"
        })
        
        tests.append({
            "id": f"{method_prefix}_HDR_05",
            "type": "Header",
            "category": "Header",
            "scenario": "Extra unknown headers",
            "input": f"?{param_name}=available",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_SEC_01",
            "type": "Security",
            "category": "Security",
            "scenario": "SQL injection",
            "input": f"?{param_name}=available;DROP TABLE pets",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_SEC_02",
            "type": "Security",
            "category": "Security",
            "scenario": "XSS injection",
            "input": f"?{param_name}=<script>alert(1)</script>",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_SEC_03",
            "type": "Security",
            "category": "Security",
            "scenario": "HTML injection",
            "input": f"?{param_name}=<b>available</b>",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_SEC_04",
            "type": "Security",
            "category": "Security",
            "scenario": "Path traversal",
            "input": f"?{param_name}=../../etc/passwd",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_SEC_05",
            "type": "Security",
            "category": "Security",
            "scenario": "Command injection",
            "input": f"?{param_name}=`rm -rf /`",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_SEC_06",
            "type": "Security",
            "category": "Security",
            "scenario": "Buffer overflow attempt",
            "input": f"?{param_name}={'A' * 10000}",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_CNT_01",
            "type": "Contract",
            "category": "Contract",
            "scenario": "POST method not allowed",
            "input": f"?{param_name}=available",
            "expected": "405 Method Not Allowed"
        })
        
        tests.append({
            "id": f"{method_prefix}_CNT_02",
            "type": "Contract",
            "category": "Contract",
            "scenario": "PUT not allowed",
            "input": f"?{param_name}=available",
            "expected": "405 Method Not Allowed"
        })
        
        tests.append({
            "id": f"{method_prefix}_CNT_03",
            "type": "Contract",
            "category": "Contract",
            "scenario": "Wrong path",
            "input": f"?{param_name}=available",
            "expected": "404 Not Found"
        })
        
        tests.append({
            "id": f"{method_prefix}_CNT_04",
            "type": "Contract",
            "category": "Contract",
            "scenario": "Incorrect casing",
            "input": f"?{param_name}=available",
            "expected": "404 Not Found"
        })
        
        tests.append({
            "id": f"{method_prefix}_CNT_05",
            "type": "Contract",
            "category": "Contract",
            "scenario": "Malformed query param",
            "input": "?=available",
            "expected": "400 Bad Request"
        })
        
        tests.append({
            "id": f"{method_prefix}_INT_01",
            "type": "Integration",
            "category": "Integration",
            "scenario": "Create → findByStatus",
            "input": f"?{param_name}=available",
            "expected": "Pet appears in results"
        })
        
        tests.append({
            "id": f"{method_prefix}_INT_02",
            "type": "Integration",
            "category": "Integration",
            "scenario": f"Update → findByStatus",
            "input": f"?{param_name}=pending",
            "expected": "Updated pet appears"
        })
        
        tests.append({
            "id": f"{method_prefix}_INT_03",
            "type": "Integration",
            "category": "Integration",
            "scenario": "Delete → findByStatus",
            "input": f"?{param_name}=available",
            "expected": "Deleted pet not returned"
        })
        
        tests.append({
            "id": f"{method_prefix}_INT_04",
            "type": "Integration",
            "category": "Integration",
            "scenario": "Create multiple pets",
            "input": f"?{param_name}=available",
            "expected": "All appear under expected status"
        })
        
        tests.append({
            "id": f"{method_prefix}_PERF_01",
            "type": "Performance",
            "category": "Performance",
            "scenario": "Normal load",
            "input": f"?{param_name}=available",
            "expected": "<200ms"
        })
        
        tests.append({
            "id": f"{method_prefix}_PERF_02",
            "type": "Performance",
            "category": "Performance",
            "scenario": "High load",
            "input": f"?{param_name}=available",
            "expected": "<400ms"
        })
        
        tests.append({
            "id": f"{method_prefix}_PERF_03",
            "type": "Performance",
            "category": "Performance",
            "scenario": "Stress test",
            "input": f"?{param_name}=available",
            "expected": "Server stable"
        })
        
        tests.append({
            "id": f"{method_prefix}_PERF_04",
            "type": "Performance",
            "category": "Performance",
            "scenario": "Spike test",
            "input": f"?{param_name}=available",
            "expected": "No crash"
        })
        
        tests.append({
            "id": f"{method_prefix}_PERF_05",
            "type": "Performance",
            "category": "Performance",
            "scenario": "Endurance test",
            "input": f"?{param_name}=available",
            "expected": "No memory leaks"
        })
        
        tests.append({
            "id": f"{method_prefix}_PERF_06",
            "type": "Performance",
            "category": "Performance",
            "scenario": "Large dataset",
            "input": f"?{param_name}=available",
            "expected": "Acceptable response time"
        })
        
        tests.append({
            "id": f"{method_prefix}_RATE_01",
            "type": "RateLimit",
            "category": "Rate Limit",
            "scenario": "Exceed rate limit",
            "input": f"?{param_name}=available",
            "expected": "429 Too Many Requests"
        })
        
        tests.append({
            "id": f"{method_prefix}_RATE_02",
            "type": "RateLimit",
            "category": "Rate Limit",
            "scenario": "Parallel requests",
            "input": f"?{param_name}=available",
            "expected": "429 Too Many Requests"
        })
        
        tests.append({
            "id": f"{method_prefix}_RATE_03",
            "type": "RateLimit",
            "category": "Rate Limit",
            "scenario": "Retry after cooldown",
            "input": f"?{param_name}=available",
            "expected": "200 OK"
        })
        
        tests.append({
            "id": f"{method_prefix}_RATE_04",
            "type": "RateLimit",
            "category": "Rate Limit",
            "scenario": "Burst requests",
            "input": f"?{param_name}=available",
            "expected": "Throttled safely"
        })
        
        tests.append({
            "id": f"{method_prefix}_EDGE_01",
            "type": "Edge",
            "category": "Edge Case",
            "scenario": "Upper boundary condition",
            "input": f"?{param_name}=available",
            "expected": "200 OK"
        })
        
        tests.append({
            "id": f"{method_prefix}_EDGE_02",
            "type": "Edge",
            "category": "Edge Case",
            "scenario": "Lower boundary condition",
            "input": f"?{param_name}=available",
            "expected": "200 OK"
        })
        
        tests.append({
            "id": f"{method_prefix}_EDGE_03",
            "type": "Edge",
            "category": "Edge Case",
            "scenario": "Extreme network latency",
            "input": f"?{param_name}=available",
            "expected": "Handles gracefully"
        })
        
        tests.append({
            "id": f"{method_prefix}_EDGE_04",
            "type": "Edge",
            "category": "Edge Case",
            "scenario": "Special pet names with Unicode",
            "input": f"?{param_name}=available",
            "expected": "Handles UTF-8 safely"
        })
        
        return tests
    
    def _extract_param_name(self, search_string):
        search_string = search_string.strip()
        if '=' in search_string:
            param_name = search_string.split('=')[0].strip('?').strip()
            return param_name if param_name else 'status'
        return 'status'
    
    def _extract_param_values(self, search_string):
        search_string = search_string.strip()
        
        if not search_string:
            return []
        
        if '=' in search_string:
            values_part = search_string.split('=', 1)[1].strip()
        else:
            values_part = search_string
        
        if not values_part:
            return []
        
        values = [v.strip() for v in values_part.split(',') if v.strip()]
        return values


def detect_field_type(field_name, value):
    field_lower = field_name.lower()
    
    if value is None:
        return 'null'
    elif isinstance(value, bool):
        return 'boolean'
    elif isinstance(value, int):
        return 'integer'
    elif isinstance(value, float):
        return 'number'
    elif isinstance(value, list):
        return 'array'
    elif isinstance(value, dict):
        return 'object'
    elif isinstance(value, str):
        if re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', value):
            return 'email'
        elif re.match(r'^\d{10}$|^\+\d{1,3}\d{9,14}$|^\d{3}-\d{3}-\d{4}$', value):
            return 'phone'
        elif re.match(r'^\d{4}-\d{2}-\d{2}', value):
            return 'date'
        elif re.match(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}', value):
            return 'datetime'
        elif re.match(r'^[A-Z0-9]{8,}$', value):
            return 'id'
        elif 'password' in field_lower or 'pwd' in field_lower or 'secret' in field_lower:
            return 'password'
        elif 'url' in field_lower or 'link' in field_lower:
            return 'url'
        elif 'uuid' in field_lower or 'guid' in field_lower:
            return 'uuid'
        else:
            return 'string'
    else:
        return 'string'

def generate_nested_array_tests(field_name, array_value, counter, method):
    tests = []
    
    if not isinstance(array_value, list) or len(array_value) == 0:
        return tests
    
    first_element = array_value[0]
    
    if isinstance(first_element, dict):
        tests.append({
            "id": f"{method}_NESTED_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Array with object missing required fields - {field_name}",
            "input": {field_name: [{}]},
            "expected": "400 Object in array missing required fields"
        })
        counter['id'] += 1
        
        tests.append({
            "id": f"{method}_NESTED_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Array with object having extra fields - {field_name}",
            "input": {field_name: [{**first_element, "extra_field": "unexpected"}]},
            "expected": "200 Success or 400 Unknown field in array object"
        })
        counter['id'] += 1
        
        tests.append({
            "id": f"{method}_NESTED_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Array with invalid nested field types - {field_name}",
            "input": {field_name: [{**{k: None for k in first_element.keys()}}]},
            "expected": "400 Invalid field type in nested array object"
        })
        counter['id'] += 1
        
        tests.append({
            "id": f"{method}_NESTED_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Array with duplicate objects - {field_name}",
            "input": {field_name: [first_element, first_element]},
            "expected": "200 Success or 400 Duplicate objects not allowed"
        })
        counter['id'] += 1
        
        for key, val in first_element.items():
            if isinstance(val, str) and '@' in val:
                tests.append({
                    "id": f"{method}_NESTED_{counter['id']:03d}",
                    "type": "Validation",
                    "scenario": f"Array of objects with invalid email in nested field {key} - {field_name}",
                    "input": {field_name: [{**first_element, key: "invalid-email"}]},
                    "expected": "400 Invalid email in nested array object field"
                })
                counter['id'] += 1
                
    elif isinstance(first_element, list):
        tests.append({
            "id": f"{method}_NESTED_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Array of arrays - {field_name}",
            "input": {field_name: [[1, 2], [3, 4]]},
            "expected": "200 Success or 400 Nested arrays not allowed"
        })
        counter['id'] += 1
        
        tests.append({
            "id": f"{method}_NESTED_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Array of arrays with null - {field_name}",
            "input": {field_name: [[1, None]]},
            "expected": "400 Null values in nested array"
        })
        counter['id'] += 1
        
    else:
        tests.append({
            "id": f"{method}_NESTED_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Array with duplicate values - {field_name}",
            "input": {field_name: [first_element, first_element]},
            "expected": "200 Success or 400 Duplicate values not allowed"
        })
        counter['id'] += 1
        
        tests.append({
            "id": f"{method}_NESTED_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Array with mixed types - {field_name}",
            "input": {field_name: [first_element, "string", 123, True]},
            "expected": "400 Mixed types in array not allowed"
        })
        counter['id'] += 1
        
        if isinstance(first_element, int):
            tests.append({
                "id": f"{method}_NESTED_{counter['id']:03d}",
                "type": "Validation",
                "scenario": f"Array of integers with string value - {field_name}",
                "input": {field_name: [first_element, "not_a_number"]},
                "expected": "400 Invalid type in numeric array"
            })
            counter['id'] += 1
    
    return tests

def generate_field_specific_tests(field_name, field_type, value, counter, method):
    tests = []
    
    field_id = field_name.replace('.', '_')
    
    if field_type == 'email':
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Invalid email format for {field_name}",
            "input": {field_name: "invalid-email"},
            "expected": "400 Invalid email format"
        })
        counter['id'] += 1
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Missing @ symbol in email {field_name}",
            "input": {field_name: "invalidemail.com"},
            "expected": "400 Invalid email format"
        })
        counter['id'] += 1
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Missing domain in email {field_name}",
            "input": {field_name: "test@"},
            "expected": "400 Invalid email format"
        })
        counter['id'] += 1
        
    elif field_type == 'phone':
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Invalid phone format for {field_name}",
            "input": {field_name: "123"},
            "expected": "400 Invalid phone format"
        })
        counter['id'] += 1
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Phone with invalid characters {field_name}",
            "input": {field_name: "123-ABC-DEFG"},
            "expected": "400 Invalid phone format"
        })
        counter['id'] += 1
        
    elif field_type == 'date':
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Invalid date format for {field_name}",
            "input": {field_name: "2024/12/08"},
            "expected": "400 Invalid date format (YYYY-MM-DD)"
        })
        counter['id'] += 1
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Future date for {field_name}",
            "input": {field_name: "2099-12-31"},
            "expected": "400 Invalid date - future date not allowed"
        })
        counter['id'] += 1
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Invalid day in date for {field_name}",
            "input": {field_name: "2024-02-30"},
            "expected": "400 Invalid date - day out of range"
        })
        counter['id'] += 1
        
    elif field_type == 'integer':
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Zero value for {field_name}",
            "input": {field_name: 0},
            "expected": "400 Invalid value - must be positive"
        })
        counter['id'] += 1
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Boundary: Max integer for {field_name}",
            "input": {field_name: 2147483647},
            "expected": "200 Success or 400 Overflow"
        })
        counter['id'] += 1
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Float value for integer field {field_name}",
            "input": {field_name: 123.45},
            "expected": "400 Invalid data type - integer expected"
        })
        counter['id'] += 1
        
    elif field_type == 'number':
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"String value for number field {field_name}",
            "input": {field_name: "not a number"},
            "expected": "400 Invalid data type - number expected"
        })
        counter['id'] += 1
        
    elif field_type == 'string':
        min_length = max(1, len(str(value)) // 2)
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Whitespace only for {field_name}",
            "input": {field_name: "   "},
            "expected": "400 Invalid value - whitespace only"
        })
        counter['id'] += 1
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Minimum length boundary for {field_name}",
            "input": {field_name: "a"},
            "expected": f"200 Success or 400 Too short (min: {min_length})"
        })
        counter['id'] += 1
        
    elif field_type == 'uuid':
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Invalid UUID format for {field_name}",
            "input": {field_name: "invalid-uuid-format"},
            "expected": "400 Invalid UUID format"
        })
        counter['id'] += 1
        
    elif field_type == 'url':
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Invalid URL format for {field_name}",
            "input": {field_name: "not a valid url"},
            "expected": "400 Invalid URL format"
        })
        counter['id'] += 1
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"URL with invalid protocol for {field_name}",
            "input": {field_name: "ftp://invalid.com"},
            "expected": "400 Invalid URL - only HTTP/HTTPS allowed"
        })
        counter['id'] += 1
        
    elif field_type == 'password':
        tests.append({
            "id": f"{method}_SEC_{counter['id']:03d}",
            "type": "Security",
            "scenario": f"Weak password for {field_name}",
            "input": {field_name: "123"},
            "expected": "400 Password too weak (min 8 chars, numbers, letters)"
        })
        counter['id'] += 1
        tests.append({
            "id": f"{method}_SEC_{counter['id']:03d}",
            "type": "Security",
            "scenario": f"Password without special chars {field_name}",
            "input": {field_name: "validpass123"},
            "expected": "400 Password must contain special characters"
        })
        counter['id'] += 1
        
    elif field_type == 'array':
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Empty array for {field_name}",
            "input": {field_name: []},
            "expected": "200 Success or 400 Empty array not allowed"
        })
        counter['id'] += 1
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Null element in array {field_name}",
            "input": {field_name: [None]},
            "expected": "400 Array contains null elements"
        })
        counter['id'] += 1
        
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Non-array value for {field_name}",
            "input": {field_name: "not an array"},
            "expected": "400 Invalid data type - array expected"
        })
        counter['id'] += 1
        
        tests.append({
            "id": f"{method}_VAL_{counter['id']:03d}",
            "type": "Validation",
            "scenario": f"Array exceeds max length for {field_name}",
            "input": {field_name: list(range(10000))},
            "expected": "400 Array size exceeds maximum limit"
        })
        counter['id'] += 1
        
        nested_tests = generate_nested_array_tests(field_name, value, counter, method)
        tests.extend(nested_tests)
        
    return tests

def flatten(data, parent_key="", sep="."):
    items = {}
    for k, v in data.items():
        new_key = parent_key + sep + k if parent_key else k
        if isinstance(v, dict):
            items.update(flatten(v, new_key, sep=sep))
        else:
            items[new_key] = v
    return items

def remove_field(data, field_path):
    new_data = json.loads(json.dumps(data))
    keys = field_path.split(".")
    d = new_data
    for k in keys[:-1]:
        d = d.get(k, {})
    d.pop(keys[-1], None)
    return new_data

def set_field(data, field_path, value):
    new_data = json.loads(json.dumps(data))
    keys = field_path.split(".")
    d = new_data
    for k in keys[:-1]:
        d = d.get(k, {})
    d[keys[-1]] = value
    return new_data
