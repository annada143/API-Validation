from flask import Flask, render_template, request, jsonify, send_file
import os
from werkzeug.utils import secure_filename
from flask_cors import CORS
from testcaseengine import generate_testcases
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from io import BytesIO
import json
import re
import requests
from urllib.parse import urljoin
from datetime import datetime

app = Flask(__name__)
CORS(app)

generator = generate_testcases()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/generate', methods=['POST'])
def generate_test_cases():
    try:
        data = request.get_json()
        test_cases = generator.generate_test_cases(data)
        return jsonify({
            'success': True,
            'test_cases': test_cases,
            'count': len(test_cases)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/test-cases', methods=['GET'])
def get_test_cases():
    try:
        test_cases = generator.get_test_cases()
        return jsonify({
            'success': True,
            'test_cases': test_cases,
            'count': len(test_cases)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'healthy',
        'app': 'API Test Case Generator v3'
    })

def extract_response_code(expected_str):
    if not expected_str:
        return "N/A"
    # Look for a 3-digit number starting with 1-5 (standard HTTP status codes)
    match = re.search(r'\b([1-5]\d{2})\b', str(expected_str))
    if match:
        return match.group(1)
    
    # Fallback to keywords if no 3-digit code is found
    expected_lower = str(expected_str).lower()
    if 'created' in expected_lower:
        return "201"
    if 'no content' in expected_lower:
        return "204"
    if 'success' in expected_lower or 'ok' in expected_lower:
        return "200"
    if 'bad request' in expected_lower or 'invalid' in expected_lower or 'missing' in expected_lower:
        return "400"
    if 'unauthorized' in expected_lower:
        return "401"
    if 'forbidden' in expected_lower:
        return "403"
    if 'not found' in expected_lower:
        return "404"
    if 'conflict' in expected_lower:
        return "409"
    if 'too many' in expected_lower or 'rate limit' in expected_lower:
        return "429"
    return "N/A"

def format_input_body(input_data):
    if isinstance(input_data, dict):
        return json.dumps(input_data, indent=2)
    elif isinstance(input_data, list):
        return json.dumps(input_data, indent=2)
    else:
        return str(input_data)

@app.route('/api/export-excel', methods=['POST'])
def export_excel():
    try:
        data = request.get_json()
        test_cases = generator.generate_test_cases(data)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "API Test Cases"

        header_fill = PatternFill(start_color="667EEA", end_color="667EEA", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

        headers = ["ID", "HTTP Method", "Test Case Name", "Test Type", "Endpoint", "Request Body", "Expected Response Code", "Expected Status", "Status"]
        ws.append(headers)

        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center_align
            cell.border = border

        http_method = data.get('method', 'GET')
        
        for tc in test_cases:
            request_body = format_input_body(tc.get("input", {}))
            response_code = extract_response_code(tc.get("expected", ""))
            
            ws.append([
                tc.get("id"),
                http_method,
                tc.get("scenario"),
                tc.get("type"),
                data.get("endpoint", "/api/test"),
                request_body,
                response_code,
                tc.get("expected")
            ])

        for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
            for cell in row:
                cell.border = border
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

        ws.column_dimensions['A'].width = 12
        ws.column_dimensions['B'].width = 12
        ws.column_dimensions['C'].width = 35
        ws.column_dimensions['D'].width = 12
        ws.column_dimensions['E'].width = 20
        ws.column_dimensions['F'].width = 50
        ws.column_dimensions['G'].width = 16
        ws.column_dimensions['H'].width = 30
        ws.column_dimensions['I'].width = 10

        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        endpoint = data.get('endpoint', '/api/test')
        endpoint_clean = endpoint.strip('/').replace('/', '_').replace(' ', '_').upper()
        now = datetime.now()
        date_str = now.strftime('%Y-%m-%d')
        time_str = now.strftime('%H-%M-%S')
        filename = f"{http_method}_{endpoint_clean}_TestCases_{date_str}_{time_str}.xlsx"
        
        return send_file(
            output,
            download_name=filename,
            as_attachment=True,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/download-excel', methods=['POST'])
def download_excel():
    try:
        data = request.get_json()
        test_cases = data.get('test_cases', [])
        endpoint = data.get('endpoint', '/api/test')
        method = data.get('method', 'GET')
        
        if not test_cases:
            return jsonify({
                'success': False,
                'error': 'No test cases provided'
            }), 400

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "API Test Cases"

        header_fill = PatternFill(start_color="667EEA", end_color="667EEA", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

        headers = ["ID", "HTTP Method", "Test Case Name", "Test Type", "Endpoint", "Request Body", "Expected Response Code", "Expected Status"]
        ws.append(headers)

        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center_align
            cell.border = border

        for tc in test_cases:
            request_body = format_input_body(tc.get("input", {}))
            response_code = extract_response_code(tc.get("expected", ""))
            
            ws.append([
                tc.get("id"),
                method,
                tc.get("scenario"),
                tc.get("type"),
                endpoint,
                request_body,
                response_code,
                tc.get("expected")
            ])

        for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
            for cell in row:
                cell.border = border
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

        ws.column_dimensions['A'].width = 12
        ws.column_dimensions['B'].width = 12
        ws.column_dimensions['C'].width = 35
        ws.column_dimensions['D'].width = 12
        ws.column_dimensions['E'].width = 20
        ws.column_dimensions['F'].width = 50
        ws.column_dimensions['G'].width = 16
        ws.column_dimensions['H'].width = 30
        ws.column_dimensions['I'].width = 10

        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        endpoint_clean = endpoint.strip('/').replace('/', '_').replace(' ', '_').upper()
        now = datetime.now()
        date_str = now.strftime('%Y-%m-%d')
        time_str = now.strftime('%H-%M-%S')
        filename = f"{method}_{endpoint_clean}_TestCases_{date_str}_{time_str}.xlsx"
        return send_file(
            output,
            download_name=filename,
            as_attachment=True,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/upload-excel', methods=['POST'])
def upload_excel():
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file part'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No selected file'}), 400
        
        if file and file.filename.endswith(('.xlsx', '.xls')):
            wb = openpyxl.load_workbook(file)
            ws = wb.active
            
            test_cases = []
            headers = [cell.value for cell in ws[1]]
            
            # Find column indices
            col_map = {
                'id': -1, 'method': -1, 'scenario': -1, 'type': -1, 
                'endpoint': -1, 'input': -1, 'expected': -1
            }
            
            for i, header in enumerate(headers):
                if not header: continue
                h = header.lower()
                if 'id' in h: col_map['id'] = i
                elif 'method' in h: col_map['method'] = i
                elif 'name' in h or 'scenario' in h: col_map['scenario'] = i
                elif 'type' in h: col_map['type'] = i
                elif 'endpoint' in h: col_map['endpoint'] = i
                elif 'body' in h or 'input' in h: col_map['input'] = i
                elif 'expected status' in h or 'expected response' in h or 'expected' in h: 
                    if col_map['expected'] == -1 or 'status' in h:
                        col_map['expected'] = i

            for row in ws.iter_rows(min_row=2, values_only=True):
                tc = {}
                if col_map['id'] != -1: tc['id'] = str(row[col_map['id']]) if row[col_map['id']] else f"TC_{len(test_cases)+1}"
                else: tc['id'] = f"TC_{len(test_cases)+1}"
                
                tc['method'] = str(row[col_map['method']]) if col_map['method'] != -1 and row[col_map['method']] else "GET"
                tc['scenario'] = str(row[col_map['scenario']]) if col_map['scenario'] != -1 and row[col_map['scenario']] else "Test Case"
                tc['type'] = str(row[col_map['type']]) if col_map['type'] != -1 and row[col_map['type']] else "Positive"
                tc['endpoint'] = str(row[col_map['endpoint']]) if col_map['endpoint'] != -1 and row[col_map['endpoint']] else "/"
                
                input_val = row[col_map['input']] if col_map['input'] != -1 else "{}"
                try:
                    if isinstance(input_val, str):
                        tc['input'] = json.loads(input_val)
                    else:
                        tc['input'] = input_val if input_val else {}
                except:
                    tc['input'] = input_val if input_val else {}
                    
                tc['expected'] = str(row[col_map['expected']]) if col_map['expected'] != -1 and row[col_map['expected']] else "200 OK"
                
                test_cases.append(tc)

            return jsonify({
                'success': True,
                'test_cases': test_cases,
                'count': len(test_cases)
            })
        
        return jsonify({'success': False, 'error': 'Invalid file format'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/execute-tests', methods=['POST'])
def execute_tests():
    try:
        data = request.get_json()
        endpoint = data.get('endpoint', '').strip()
        method = data.get('method', 'GET').upper()
        test_cases = data.get('testCases', [])
        environment = data.get('environment', 'mock')
        base_url = data.get('baseUrl', 'mock')

        if not endpoint:
            return jsonify({
                'success': False,
                'error': 'Endpoint is required'
            }), 400

        if not test_cases:
            return jsonify({
                'success': False,
                'error': 'No test cases provided'
            }), 400

        results = []
        for test_case in test_cases:
            result = execute_single_test(endpoint, method, test_case, environment, base_url)
            results.append(result)

        return jsonify({
            'success': True,
            'results': results
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

def generate_mock_response(test_case, method):
    expected = test_case.get('expected', 'Success response')
    test_type = test_case.get('type', 'Positive')
    scenario = test_case.get('scenario', '')
    
    # Extract expected status code if available
    expected_code = extract_response_code(expected)
    
    if expected_code != "N/A":
        try:
            status_code = int(expected_code)
            
            # Select appropriate mock body based on status code
            if 200 <= status_code < 300:
                if status_code == 204:
                    body = ""
                elif method in ['POST', 'PUT', 'PATCH']:
                    body = json.dumps({"message": "Resource processed successfully", "id": "mock_001", "status": "success"})
                else:
                    body = json.dumps({"status": "success", "data": []})
            elif status_code == 401:
                body = json.dumps({"error": "Unauthorized", "message": "Missing or invalid authentication token"})
            elif status_code == 403:
                body = json.dumps({"error": "Forbidden", "message": "You do not have permission to access this resource"})
            elif status_code == 404:
                body = json.dumps({"error": "Not Found", "message": "The requested resource was not found"})
            elif status_code == 409:
                body = json.dumps({"error": "Conflict", "message": "Resource already exists or state conflict"})
            elif status_code == 415:
                body = json.dumps({"error": "Unsupported Media Type", "message": "Content-Type header is missing or invalid"})
            elif status_code == 429:
                body = json.dumps({"error": "Too Many Requests", "message": "Rate limit exceeded"})
            elif 400 <= status_code < 500:
                body = json.dumps({"error": "Bad Request", "message": expected})
            elif status_code >= 500:
                body = json.dumps({"error": "Internal Server Error", "message": "An unexpected error occurred on the server"})
            else:
                body = json.dumps({"status": "mock_response", "code": status_code})
                
            return {
                'statusCode': status_code,
                'body': body,
                'expected': expected
            }
        except:
            pass

    # Fallback to legacy logic based on test type if extraction fails
    if test_type in ['Positive', 'Integration', 'Performance']:
        if method == 'POST':
            return {'statusCode': 201, 'body': json.dumps({"message": "Resource created successfully", "id": "mock_001"}), 'expected': expected}
        elif method == 'DELETE':
            return {'statusCode': 204, 'body': '', 'expected': expected}
        else:
            return {'statusCode': 200, 'body': json.dumps({"status": "success", "data": []}), 'expected': expected}
    
    elif test_type in ['Negative', 'Validation', 'Security', 'Header', 'Auth', 'RateLimit']:
        status_code = 400
        error_msg = "Bad Request"
        
        if test_type == 'Auth' or 'Authorization' in scenario or 'token' in scenario.lower():
            status_code = 401
            error_msg = "Unauthorized"
        elif 'Forbidden' in scenario or 'Role' in scenario or 'Permission' in scenario:
            status_code = 403
            error_msg = "Forbidden"
        elif 'Not Found' in scenario or 'non-existing' in scenario:
            status_code = 404
            error_msg = "Not Found"
        elif 'Rate' in scenario or 'Limit' in scenario:
            status_code = 429
            error_msg = "Too Many Requests"
        elif 'Content-Type' in scenario or 'Header' in test_type:
            status_code = 415
            error_msg = "Unsupported Media Type"
            
        return {
            'statusCode': status_code, 
            'body': json.dumps({"error": error_msg, "message": scenario}), 
            'expected': expected
        }
        
    return {
        'statusCode': 200, 
        'body': json.dumps({"status": "mock_response", "scenario": scenario}), 
        'expected': expected
    }

def execute_single_test(endpoint, method, test_case, environment='mock', base_url='mock'):
    test_id = test_case.get('id', 'Unknown')
    expected = test_case.get('expected', 'N/A')
    
    # Use method and endpoint from test case if available (important for Excel uploads)
    method = test_case.get('method', method).upper()
    endpoint = test_case.get('endpoint', endpoint)
    
    if environment == 'mock' or base_url == 'mock':
        return execute_mock_test(test_id, method, test_case, expected)
    
    try:
        url = build_url(endpoint, base_url)
        headers = {'Content-Type': 'application/json'}
        payload = test_case.get('input', {})
        
        try:
            if isinstance(payload, dict):
                payload_json = json.dumps(payload)
            elif isinstance(payload, list):
                payload_json = json.dumps(payload)
            elif payload is None:
                payload_json = None
            else:
                payload_json = str(payload)
        except:
            payload_json = str(payload)

        timeout = 10

        if method == 'GET':
            response = requests.get(url, headers=headers, timeout=timeout)
        elif method == 'POST':
            response = requests.post(url, data=payload_json, headers=headers, timeout=timeout)
        elif method == 'PUT':
            response = requests.put(url, data=payload_json, headers=headers, timeout=timeout)
        elif method == 'PATCH':
            response = requests.patch(url, data=payload_json, headers=headers, timeout=timeout)
        elif method == 'DELETE':
            response = requests.delete(url, headers=headers, timeout=timeout)
        else:
            response = requests.request(method, url, data=payload_json, headers=headers, timeout=timeout)

        expected_code = extract_response_code(expected)
        actual_code = str(response.status_code)
        status = 'pass' if expected_code == 'N/A' or actual_code == expected_code else 'fail'
        response_text = response.text[:500] if response.text else '(No response body)'

        return {
            'testCaseId': test_id,
            'status': status,
            'statusCode': response.status_code,
            'details': f"Expected: {expected}\nActual: HTTP {response.status_code}\n\nResponse:\n{response_text}"
        }
    except requests.exceptions.Timeout:
        return {
            'testCaseId': test_id,
            'status': 'fail',
            'statusCode': 0,
            'details': f"❌ Connection Error: Request timeout after 10 seconds\n\nThe API endpoint took too long to respond. Check if the server is running and accessible."
        }
    except requests.exceptions.ConnectionError as e:
        error_msg = str(e).lower()
        if 'getaddrinfo failed' in error_msg or 'name resolution' in error_msg:
            friendly_msg = f"❌ DNS Resolution Failed\n\nCannot resolve hostname. Verify:\n• Endpoint URL is correct\n• Network connection is active\n• DNS settings are configured properly"
        elif 'connection refused' in error_msg:
            friendly_msg = f"❌ Connection Refused\n\nThe server is not accepting connections. Verify:\n• Server is running on the specified port\n• Firewall rules allow the connection\n• Correct URL and port are configured"
        else:
            friendly_msg = f"❌ Connection Failed\n\n{str(e)[:200]}"
        
        return {
            'testCaseId': test_id,
            'status': 'fail',
            'statusCode': 0,
            'details': friendly_msg
        }
    except Exception as e:
        return {
            'testCaseId': test_id,
            'status': 'fail',
            'statusCode': 0,
            'details': f"❌ Unexpected Error\n\n{str(e)[:300]}"
        }

def execute_mock_test(test_id, method, test_case, expected):
    mock_response = generate_mock_response(test_case, method)
    status_code = mock_response['statusCode']
    expected_code = extract_response_code(expected)
    actual_code = str(status_code)
    
    status = 'pass' if expected_code == 'N/A' or actual_code == expected_code else 'fail'
    
    return {
        'testCaseId': test_id,
        'status': status,
        'statusCode': status_code,
        'details': f"[MOCK MODE]\nExpected: {expected}\nActual: HTTP {status_code}\n\nResponse:\n{mock_response['body']}"
    }

def build_url(endpoint, base_url):
    if endpoint.startswith('http'):
        return endpoint
    if base_url.startswith('http'):
        return base_url.rstrip('/') + endpoint
    return f'http://localhost:3000{endpoint}'

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=3000)
