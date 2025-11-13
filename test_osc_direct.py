from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import BlockingOSCUDPServer
import threading
import time

def handler(address, *args):
    print(f"\nReceived {address}: {args}")

def run_server():
    """Run a basic OSC server"""
    dispatcher = Dispatcher()
    dispatcher.set_default_handler(handler)

    print("\nStarting test OSC server...")
    server = BlockingOSCUDPServer(("0.0.0.0", 8000), dispatcher)
    print("Server ready!")
    server.serve_forever()

if __name__ == "__main__":
    # Start server in thread
    server_thread = threading.Thread(target=run_server)
    server_thread.daemon = True
    server_thread.start()

    # Wait for server to start
    time.sleep(1)
    print("\nServer should be running. Try running external_sender.py in another terminal.")
    
    # Keep main thread alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down...")