# simple_osc.py
from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import ThreadingOSCUDPServer
import threading
import logging
import time

class SimpleOSCServer:
    def __init__(self, host='0.0.0.0', port=8000):
        self.host = host
        self.port = port
        self.server = None
        self.dispatcher = None
        self.callback = None
        self._running = False
        self._thread = None
    
    def set_callback(self, callback):
        """Set the callback function that will be called when messages are received"""
        self.callback = callback
    
    def _message_handler(self, address, *args):
        """Internal handler that calls the callback if set"""
        print(f"\nOSC received on {self.host}:{self.port}: {address} {args}")
        if self.callback:
            try:
                self.callback(address, *args)
            except Exception as e:
                print(f"Callback error: {e}")
    
    def start(self):
        """Start the OSC server in a background thread"""
        if self._running:
            print("Server already running")
            return
            
        def run_server():
            print(f"\nStarting OSC server on {self.host}:{self.port}")
            try:
                self.dispatcher = Dispatcher()
                self.dispatcher.set_default_handler(self._message_handler)
                
                self.server = ThreadingOSCUDPServer(
                    (self.host, self.port),
                    self.dispatcher
                )
                
                print(f"OSC server ready on {self.host}:{self.port}")
                self._running = True
                self.server.serve_forever()
                
            except Exception as e:
                print(f"OSC server error: {e}")
                self._running = False
        
        self._thread = threading.Thread(target=run_server)
        self._thread.daemon = True
        self._thread.start()
        
        # Give the server a moment to start
        time.sleep(0.5)
        
        return self._running
    
    def stop(self):
        """Stop the OSC server"""
        if self.server:
            self.server.shutdown()
            self._running = False
            print("OSC server stopped")