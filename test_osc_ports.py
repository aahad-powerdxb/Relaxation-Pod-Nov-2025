import time
from pythonosc.udp_client import SimpleUDPClient
from pythonosc.osc_server import BlockingOSCUDPServer
from pythonosc.dispatcher import Dispatcher
import threading
import sys

def test_handler(address, *args):
    print(f"\nTest server received: {address} {args}")

def run_test_server():
    """Run a test OSC server on port 8001"""
    dispatcher = Dispatcher()
    dispatcher.set_default_handler(test_handler)
    
    try:
        server = BlockingOSCUDPServer(("0.0.0.0", 8001), dispatcher)
        print("\nTest OSC server listening on 0.0.0.0:8001")
        server.serve_forever()
    except Exception as e:
        print(f"\nError starting test server: {e}")

def send_test_messages():
    """Send test messages to both ports to see which one responds"""
    
    # Create clients for both potential ports
    client_8000 = SimpleUDPClient("127.0.0.1", 8000)
    client_8001 = SimpleUDPClient("127.0.0.1", 8001)
    
    # Try sending to port 8000 (Flask's OSC server)
    print("\nTesting Flask OSC server (port 8000)...")
    try:
        client_8000.send_message("/test", ["Testing Flask OSC"])
        print("Message sent to port 8000")
    except Exception as e:
        print(f"Error sending to port 8000: {e}")
    
    time.sleep(1)
    
    # Try sending to port 8001 (our test server)
    print("\nTesting backup OSC server (port 8001)...")
    try:
        client_8001.send_message("/test", ["Testing backup OSC"])
        print("Message sent to port 8001")
    except Exception as e:
        print(f"Error sending to port 8001: {e}")

if __name__ == "__main__":
    # Start test server in a thread
    server_thread = threading.Thread(target=run_test_server)
    server_thread.daemon = True
    server_thread.start()
    
    # Wait a moment for server to start
    time.sleep(1)
    
    # Send test messages
    send_test_messages()
    
    # Keep running for a few seconds to see responses
    time.sleep(3)
    print("\nTest complete")