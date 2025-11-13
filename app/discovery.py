import socket
import time
import threading
import os
from zeroconf import ServiceInfo, Zeroconf, InterfaceChoice
from flask import current_app

FLASK_PORT = 5000  # Default Flask port
SERVICE_TYPE = "_http._tcp.local."
SERVICE_NAME = "FlaskKioskService"  # The name the iPad will look for

def get_local_ip():
    """Attempt to find the local IP address."""
    # Since Flask is listening on 0.0.0.0, we need the actual network IP.
    # This creates a dummy socket to find the IP used for external connections.
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Does not actually send data, just finds the interface IP
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except Exception:
        # Fallback to localhost if no network interface is active
        IP = '127.0.0.1' 
    finally:
        s.close()
    return IP

def register_flask_service(app):
    """Registers and maintains the Zeroconf service."""
    
    # Define zeroconf and info outside the loop
    zeroconf = None
    info = None
    last_known_addr = None
    
    with app.app_context():
        app_logger = app.logger
        
        while True:
            current_addr = get_local_ip()
            
            # --- Condition 1: Initial Registration or IP Change Detected ---
            if current_addr != last_known_addr and current_addr != '127.0.0.1':
                
                # 1. CLEANUP previous instance (if it exists)
                if zeroconf:
                    try:
                        zeroconf.close()
                        app_logger.info("[Discovery] Closed old Zeroconf instance due to IP change.")
                    except Exception:
                        pass # Ignore errors during cleanup
                
                # 2. SETUP NEW REGISTRATION
                try:
                    zeroconf = Zeroconf(interfaces=InterfaceChoice.All) # Use All to handle dynamic interfaces
                    info = ServiceInfo(
                        SERVICE_TYPE,
                        name=f"{SERVICE_NAME}.{SERVICE_TYPE}",
                        addresses=[socket.inet_aton(current_addr)],
                        port=FLASK_PORT,
                        server=f"{socket.gethostname()}.local.",
                        properties={'path': '/'},
                    )
                    zeroconf.register_service(info)
                    last_known_addr = current_addr
                    app_logger.info(f"[Discovery] Registered {SERVICE_NAME} on NEW IP: {current_addr}:{FLASK_PORT}")
                    
                except Exception as e:
                    app_logger.error(f"[Discovery] Failed to register service on {current_addr}: {e}")
                    last_known_addr = None # Force re-attempt next loop
            
            # --- Condition 2: No Active Network (Fallback) ---
            elif current_addr == '127.0.0.1' and last_known_addr != '127.0.0.1':
                # Network adapter likely disabled or disconnected. Clean up active service.
                if zeroconf:
                    try:
                        zeroconf.close()
                        app_logger.info("[Discovery] Unregistered service due to network disconnect.")
                    except Exception:
                        pass
                    zeroconf = None
                    info = None
                last_known_addr = current_addr
                app_logger.warning("[Discovery] Network disconnected. Discovery paused.")

            # --- Wait before checking again ---
            time.sleep(5) # Check every 5 seconds for network status change

def start_discovery_thread(app):
    """Starts the service registration in a background thread."""
    # The registration needs the Flask app context, so we pass the app instance.
    t = threading.Thread(target=register_flask_service, args=(app,), daemon=True)
    t.start()
    app.logger.info("[Discovery] Zeroconf registration thread started.")

# We don't need shutdown logic here, as the thread is daemonized and will close when the app process exits.

import subprocess

def aggressive_network_cleanup(app_logger):
    """
    Forces a Windows-level cleanup of DNS/mDNS cache and socket status.
    This is necessary because Windows often holds stale network state.
    """
    app_logger.info("[Discovery] Attempting aggressive network cleanup...")
    
    # 1. Flush DNS cache (ipconfig /flushdns)
    try:
        subprocess.run(['ipconfig', '/flushdns'], check=True, capture_output=True, text=True)
        app_logger.info("[Discovery] Successfully flushed DNS cache.")
    except subprocess.CalledProcessError as e:
        app_logger.warning(f"[Discovery] Could not run ipconfig: {e.stderr.strip()}")
    except FileNotFoundError:
        app_logger.warning("[Discovery] ipconfig command not found.")
        
    # 2. Reset Winsock catalog (netsh winsock reset) - Requires restart but sometimes helps immediately
    try:
        # Note: This command is powerful and usually requires a system reboot to take full effect.
        # We run it here in case it helps clear some socket locks.
        subprocess.run(['netsh', 'winsock', 'reset'], check=True, capture_output=True, text=True)
        app_logger.info("[Discovery] Reset Winsock catalog (Restart may be required).")
    except Exception as e:
        app_logger.warning(f"[Discovery] Failed to reset Winsock: {e}")