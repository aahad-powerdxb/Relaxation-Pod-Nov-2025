# test_osc_server.py
from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import BlockingOSCUDPServer

def handler(address, *args):
    print("OSC received:", address, args)

disp = Dispatcher()
disp.set_default_handler(handler)

host = "127.0.0.1"
port = 8000
print(f"Listening for OSC on {host}:{port} ...")
server = BlockingOSCUDPServer((host, port), disp)
server.serve_forever()