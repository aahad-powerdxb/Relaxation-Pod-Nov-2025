# external_sender.py
import time
from pythonosc.udp_client import SimpleUDPClient

import os

# Determine the actual target host to send to. The app may bind its listener
# to 0.0.0.0 (all interfaces) which is NOT a valid remote destination. When
# that occurs, send to localhost (127.0.0.1) instead so packets reach the
# locally-bound listener.
listen_host = os.environ.get('OSC_LISTEN_HOST') or os.environ.get('OSC_HOST')
if not listen_host:
    listen_host = '127.0.0.1'
# If the configured listen host is a wildcard, use localhost as the destination
if listen_host in ('0.0.0.0', '::', ''):
    target_host = '127.0.0.1'
else:
    target_host = listen_host

# This script simulates an external sender that sends TO the app's listener.
# It targets the app's LISTEN port (OSC_LISTEN_PORT) by default.
target_port = int(os.environ.get('OSC_LISTEN_PORT', os.environ.get('OSC_PORT', '8001')))

print(f"external_sender: resolved target -> {target_host}:{target_port}")

client = SimpleUDPClient(target_host, target_port)

print(f"\nSending navigation -> selection to {target_host}:{target_port}")
try:
    client.send_message("/end", [])
    print("Navigation message sent successfully")
except Exception as e:
    print(f"Error sending navigation message: {e}")

time.sleep(1)

print(f"\nSending ping to {target_host}:{target_port}")
try:
    client.send_message("/ping", [1, 2, "hello"])
    print("Ping message sent successfully")
except Exception as e:
    print(f"Error sending ping message: {e}")