import json
import urllib.request

url = 'http://localhost:8001/chat/session'
data = {'user_id': 'test_user', 'project_path': 'C:/dev/PythonProject/local-dev-copilot'}
headers = {'Content-Type': 'application/json'}

req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers=headers, method='POST')
try:
    with urllib.request.urlopen(req) as response:
        result = json.loads(response.read().decode('utf-8'))
        print('Create session success:', result)
        session_id = result['session_id']
        
        # Now test sending a message
        message_url = 'http://localhost:8001/chat/message'
        message_data = {'session_id': session_id, 'message': 'Hello, can you help me with Python?', 'task_type': 'chat'}
        message_req = urllib.request.Request(message_url, data=json.dumps(message_data).encode('utf-8'), headers=headers, method='POST')
        
        with urllib.request.urlopen(message_req) as message_response:
            message_result = json.loads(message_response.read().decode('utf-8'))
            print('Send message success:', message_result)
            
            # Test getting history
            history_url = f'http://localhost:8001/chat/history?session_id={session_id}'
            history_req = urllib.request.Request(history_url, headers=headers, method='GET')
            
            with urllib.request.urlopen(history_req) as history_response:
                history_result = json.loads(history_response.read().decode('utf-8'))
                print('Get history success:', history_result)
                
except Exception as e:
    print('Error:', e)
