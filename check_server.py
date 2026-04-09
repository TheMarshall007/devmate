import json
import urllib.request

# Simple test to check if server is running
try:
    req = urllib.request.Request('http://localhost:8001/docs', method='GET')
    with urllib.request.urlopen(req) as response:
        print('Server is running! Status:', response.status)
        print('FastAPI docs available at http://localhost:8001/docs')
except Exception as e:
    print('Server not responding:', e)
