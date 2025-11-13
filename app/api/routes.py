# app/api/routes.py
from flask import jsonify, current_app, request, Response, stream_with_context
from . import api
from ..simple_osc import SimpleOSCServer

import uuid
import time
from pythonosc.udp_client import SimpleUDPClient
from concurrent.futures import Future
from typing import Dict
import threading
import queue
import json
import signal

from ..osc_commands import get_commands

@api.route('/osc/commands')
def osc_commands():
    """Returns the mapping of command keys to OSC addresses."""
    # The get_commands function handles the import and serialization
    return jsonify(get_commands())

# Global variable to store the OSC server instance
osc_server = None
osc_server_thread = None

# in-memory job registry (dev only)
jobs: Dict[str, Future] = {}

# simple in-process pub/sub for Server-Sent Events (SSE)
# each connected client gets a queue.Queue instance; 1er puts events
listeners: list[queue.Queue] = []
listeners_lock = threading.Lock()


def publish_event(payload: dict):
    """Publish a JSON-serializable payload to all connected SSE clients."""
    print(f"Publishing event to {len(listeners)} listeners: {payload}")  # Use print for thread-safety
    
    with listeners_lock:
        dead_listeners = []
        for q in list(listeners):
            try:
                print(f"Attempting to send to queue: {payload}")
                q.put_nowait(payload)
                print("Successfully queued event")
            except Exception as e:
                print(f"Failed to publish to queue: {e}")
                dead_listeners.append(q)
        
        # Clean up dead listeners
        for q in dead_listeners:
            if q in listeners:
                listeners.remove(q)
                print(f"Removed dead listener. Remaining: {len(listeners)}")
    
    print("Finished publishing event")


@api.route('/events')
def sse_events():
    """SSE endpoint that streams published events to the browser."""
    current_app.logger.info("SSE connection established")
    
    def gen():
        q: queue.Queue = queue.Queue(maxsize=100)  # Limit queue size
        with listeners_lock:
            listeners.append(q)
            current_app.logger.info(f"New SSE listener added. Total listeners: {len(listeners)}")
        try:
            # Send test events immediately upon connection
            test_event = json.dumps({"action": "test", "message": "SSE Connected", "timestamp": time.time()})
            yield f"data: {test_event}\n\n"
            current_app.logger.info("Sent initial test event to new client")
            
            while True:
                data = q.get()
                current_app.logger.info(f"Sending SSE event: {data}")
                yield f"data: {json.dumps(data)}\n\n"
        except GeneratorExit:
            current_app.logger.info("SSE connection closed by client")
            return
        finally:
            with listeners_lock:
                if q in listeners:
                    listeners.remove(q)
                    current_app.logger.info(f"Listener removed. Remaining listeners: {len(listeners)}")

    return Response(stream_with_context(gen()), mimetype='text/event-stream')


def _send_osc_task(host, port, address, args):
    """Worker function to send an OSC message. Runs inside a ThreadPoolExecutor."""
    client = SimpleUDPClient(host, port)
    client.send_message(address, args)
    return {'status': 'ok', 'address': address, 'args': args}


@api.route('/health')
def health():
    return jsonify(status='ok')


@api.route('/osc/send-async', methods=['POST'])
def osc_send_async():
    # Public endpoint: No login required. If you want to restrict access,
    # re-enable authentication and admin checks here.

    data = request.get_json() or {}
    address = data.get('address')
    args = data.get('args', [])
    if not address:
        return jsonify(error='missing address'), 400

    # Use the configured OSC send target (where this app will send TO)
    # Sending to 0.0.0.0 is invalid; use OSC_SEND_HOST for remote target.
    host = current_app.config.get('OSC_SEND_HOST', current_app.config.get('OSC_HOST', '127.0.0.1'))
    port = current_app.config.get('OSC_SEND_PORT', 8000)

    job_id = str(uuid.uuid4())
    # capture the real app object now so callbacks running in worker threads can
    # safely use the app (can't use `current_app` inside worker threads).
    app_obj = current_app._get_current_object()
    future = app_obj.executor.submit(_send_osc_task, host, port, address, args)
    jobs[job_id] = future

    # attach callback for logging / cleanup (optional)
    def _on_done(fut):
        try:
            result = fut.result()
            # use the captured app object to log from the worker thread
            app_obj.logger.info("OSC job %s finished: %s", job_id, result)
        except Exception:
            # if you need to interact with the DB here, wrap work in an app
            # context: `with app_obj.app_context(): ...`
            app_obj.logger.exception("OSC job %s failed", job_id)

    future.add_done_callback(_on_done)

    return jsonify(accepted=True, job_id=job_id), 202

@api.route('/set-language', methods=['POST'])
def set_language():
    """Set the client's current language preference using Flask session.
    Values can be 'english' or 'arabic'.
    """
    from flask import session
    
    data = request.get_json() or {}
    lang = data.get('lang')
    
    # Map API values to session values
    lang_map = {'en': 'english', 'ar': 'arabic'}
    
    if lang not in ('en', 'ar'):
        return jsonify(error='invalid language'), 400
        
    try:
        session['language'] = lang_map[lang]
        current_app.logger.info('Set session language to %s', session['language'])
        return jsonify(ok=True, language=session['language'])
    except Exception as e:
        current_app.logger.exception('Failed to set session language')
        return jsonify(error=str(e)), 500


@api.route('/jobs/<job_id>', methods=['GET'])
def job_status(job_id):
    future = jobs.get(job_id)
    if future is None:
        return jsonify(error='not found'), 404
    if future.done():
        try:
            result = future.result()
            return jsonify(done=True, result=result)
        except Exception as e:
            return jsonify(done=True, error=str(e)), 500
    else:
        return jsonify(done=False), 202


# Import OSC LISTENER (can be started from create_app)
from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import ThreadingOSCUDPServer
import logging
import socket  # For testing port availability


def shutdown_osc_server():
    """Gracefully shutdown the OSC server if it's running."""
    global osc_server, osc_server_thread
    
    if osc_server:
        print("[OSC] Shutting down OSC server...")
        osc_server.shutdown()
        osc_server.server_close()
        osc_server = None
        
    if osc_server_thread:
        print("[OSC] Waiting for OSC server thread to finish...")
        osc_server_thread.join(timeout=2)
        osc_server_thread = None
    
    print("[OSC] Shutdown complete")

def start_osc_server(host='0.0.0.0', port=8000, app_obj=None):
    """Start an OSC UDP server bound to host:port.

    Accepts an optional `app_obj` (Flask application object). When provided
    the server's handlers can use `app_obj` safely from worker threads.
    """
    global osc_server, osc_server_thread
    try:
        print(f"[OSC] Starting server on {host}:{port}")
        logging.basicConfig(level=logging.INFO)

        # Test if port is available first
        try:
            test_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            test_socket.bind((host, port))
            test_socket.close()
            print(f"[OSC] Port {port} is available")
        except Exception as e:
            print(f"[OSC] Warning: Port {port} might be in use: {e}")

        dispatcher = Dispatcher()

        # Retrieve app object: prefer provided app_obj, otherwise try current_app
        if app_obj is None:
            try:
                app_obj = current_app._get_current_object()
            except Exception:
                # No app context available; log and continue — handlers will fail
                print("[OSC] Warning: start_osc_server has no app context; pass app_obj to avoid this warning.")

        # Store reference to the app object (may be None)
        dispatcher.app_ref = (lambda: app_obj) if app_obj is not None else (lambda: None)

        def generic_handler(address, *args):
            try:
                print(f"\n[OSC] 📨 Message received on {host}:{port}")
                print(f"[OSC] Address: {address}")
                print(f"[OSC] Args: {args}")
                
                # Map incoming OSC addresses to app-level events
                event = None
                # if address == '/start':
                #     print("[OSC] Creating navigation event")
                #     event = {
                #         'action': 'navigate',
                #         'target': 'selection',
                #         'timestamp': time.time(),
                #         'source': 'osc'
                #     }
                
                # 🚀 NEW: /end Handler for Session Teardown 🚀
                if address == '/end':
                    print("[OSC] Creating session end navigation event")
                    event = {
                        'action': 'navigate',
                        'target': 'selection',
                        'timestamp': time.time(),
                        'source': 'osc'
                    }

                elif address == '/ping':
                    print("[OSC] Creating ping event")
                    event = {
                        'action': 'ping',
                        'args': args,
                        'timestamp': time.time(),
                        'source': 'osc'
                    }
                
                if event:
                    logging.info(f"Publishing event: {event}")
                    # Use the app object directly, not current_app
                    app = dispatcher.app_ref()
                    if app is not None:
                        with app.app_context():
                            publish_event(event)
                            app.logger.info("Event published successfully")
                    else:
                        print("[OSC] No app context available to publish event")
            except Exception as e:
                logging.exception(f'Failed to publish OSC event: {e}')

        print("[OSC] Setting up handler...")
        dispatcher.set_default_handler(generic_handler)

        try:
            print(f"[OSC] Creating server instance on {host}:{port}")
            osc_server = ThreadingOSCUDPServer((host, port), dispatcher)
            print("[OSC] Server created successfully")
            
            # Create a thread to run the server
            osc_server_thread = threading.Thread(
                target=osc_server.serve_forever,
                name="OSCServerThread"
            )
            osc_server_thread.daemon = True  # Allow the thread to be terminated when the main process exits
            
            print("[OSC] Starting server thread...")
            osc_server_thread.start()
            print("[OSC] Server thread started successfully")
        except Exception as e:
            print(f"[OSC] ❌ Error starting server: {e}")
            logging.exception("Failed to start OSC server")
    except Exception as exc:
        # Catch top-level exceptions so they are visible in the logs
        print(f"[OSC] ❌ start_osc_server failed early: {exc}")
        logging.exception("start_osc_server unexpected failure")
        