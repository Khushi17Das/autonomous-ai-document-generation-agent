import time
import requests
import os
import sys

# Configuration
API_URL = "http://127.0.0.1:8000/agent"

# Example 1: Professional Project Proposal
REQUEST_1 = {
    "request": "A business proposal for implementing an AI customer service chatbot for a medium-sized e-commerce website."
}

# Example 2: Marketing Campaign Strategy
REQUEST_2 = {
    "request": "A quarterly marketing plan for a new plant-based organic meal delivery subscription service named GreenFeast, targeting busy urban professionals."
}

def check_server_running():
    try:
        response = requests.get("http://127.0.0.1:8000/health")
        if response.status_code == 200:
            print("Successfully connected to document agent server!")
            print(f"Server configuration: {response.json()}\n")
            return True
    except requests.exceptions.ConnectionError:
        pass
    print("Error: FastAPI server is not running on http://127.0.0.1:8000")
    print("Please start the server first using: uvicorn app.main:app --reload")
    return False

def run_example(example_payload, example_num):
    print("=" * 60)
    print(f"RUNNING EXAMPLE {example_num}")
    print(f"Request: {example_payload['request']}")
    print("=" * 60)
    print("Sending request to agent. Please wait (this can take 30-60s as LLM writes & reviews)...")
    
    start_time = time.time()
    try:
        response = requests.post(API_URL, json=example_payload, timeout=180)
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            print(f"Success! Agent completed in {elapsed:.2f} seconds.")
            print(f"Generated DOCX Path: {data['docx_path']}")
            print(f"Audience: {data['audience']}")
            print(f"Tone: {data['tone']}")
            print(f"Assumptions generated ({len(data['assumptions'])}):")
            for assumption in data['assumptions']:
                print(f"  - {assumption}")
            
            print("\nExecution Workflow Steps:")
            for log_step in data['workflow_log']:
                print(f"  > {log_step}")
                
            print("\nGenerated Document Sections:")
            for task in data['tasks']:
                status_text = "[OK]" if task['status'] == "completed" else "[ERROR]"
                word_count = len(task['content'].split()) if task['content'] else 0
                print(f"  {status_text} [{task['id']}] {task['title']} ({word_count} words)")
            
            print(f"\nAPI response contains all fields successfully. Output saved to disk.")
        else:
            print(f"Failed with status code: {response.status_code}")
            print(f"Details: {response.text}")
    except Exception as e:
        print(f"Request failed: {str(e)}")
    print("\n")

if __name__ == "__main__":
    print("Starting API Test Client...\n")
    if not check_server_running():
        sys.exit(1)
        
    # Run first example
    run_example(REQUEST_1, 1)
    
    # Run second example
    run_example(REQUEST_2, 2)
