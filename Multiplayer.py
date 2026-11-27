import socket
import os
import threading
from urllib.parse import parse_qsl
import subprocess
import re
import atexit

public_url = None
tunnel_process = None
import io
import time
import pygame
from PIL import Image
connected = False

latest_frame = None
frame_lock = threading.Lock()
last_frame_time = 0

WEBROOT = r"C:\networks\SOCCER\webroot"
PORT = 8000

server_started = False
inputs_lock = threading.Lock()
inputs = {"left": False, "right": False, "jump": False, "kick": False, "dash": False}

def handle_client(client_socket, client_address):
    global connected
    try:
        print(f"Client connected from {client_address}")
        connected = True
        data_bytes = client_socket.recv(4096)

        if not data_bytes:
            return

        if b'\r\n\r\n' in data_bytes:
            headers_bytes, body_bytes = data_bytes.split(b'\r\n\r\n', 1)
        else:
            headers_bytes = data_bytes
            body_bytes = b""

        headers_str = headers_bytes.decode('utf-8', errors='ignore')
        first_line = headers_str.split('\r\n')[0]
        words = first_line.split(' ')

        if len(words) < 3 or not words[2].startswith("HTTP/"):
            print("Request is not valid.")
            return

        method = words[0]
        full_path = words[1]
        if '?' in full_path:
            path, query_string = full_path.split('?', 1)
        else:
            path, query_string = full_path, ""

        params = dict(parse_qsl(query_string))
        print(f"Received {method} request for path: {path}")

        if path == "/":
            path = "/index.html"

        if path == "/input":
            key = params.get("key")
            down = params.get("down") == "1"

            with inputs_lock:
                if key in ("ArrowLeft", "KeyA"):
                    inputs["left"] = down
                elif key in ("ArrowRight", "KeyD"):
                    inputs["right"] = down
                elif key in ("ArrowUp", "KeyW") and down:
                    inputs["jump"] = True
                elif key in ("ArrowDown", "KeyS", "Space") and down:
                    inputs["kick"] = True
                elif key in ("ShiftLeft", "ShiftRight") and down:
                    inputs["dash"] = True

            response = "HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK"
            client_socket.sendall(response.encode())
            return

        if path == "/stream":
            headers = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: multipart/x-mixed-replace; boundary=frame\r\n"
                "Cache-Control: no-cache\r\n"
                "Connection: close\r\n\r\n"
            )
            client_socket.sendall(headers.encode())

            while True:
                with frame_lock:
                    frame = latest_frame

                if frame is None:
                    time.sleep(0.05)
                    continue

                part = (
                           f"--frame\r\n"
                           f"Content-Type: image/jpeg\r\n"
                           f"Content-Length: {len(frame)}\r\n\r\n"
                       ).encode() + frame + b"\r\n"

                try:
                    client_socket.sendall(part)
                except OSError:
                    break

                time.sleep(1 / 30)
            return

        if path == "/join":
            code = params.get("code")
            print(f"JOIN -> code entered: {code}")

            response = "HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK"
            client_socket.sendall(response.encode())
            return

        filename = path.lstrip('/')
        filepath = os.path.join(WEBROOT, filename)

        if os.path.isfile(filepath):
            try:
                with open(filepath, 'rb') as file:
                    file_content = file.read()

                if filepath.endswith(".html") or filepath.endswith(".txt"):
                    content_type = "text/html; charset=utf-8"
                elif filepath.endswith(".jpg") or filepath.endswith(".jpeg"):
                    content_type = "image/jpeg"
                elif filepath.endswith(".png"):
                    content_type = "image/png"
                elif filepath.endswith(".js"):
                    content_type = "text/javascript; charset=utf-8"
                elif filepath.endswith(".css"):
                    content_type = "text/css"
                elif filepath.endswith(".ico"):
                    content_type = "image/x-icon"
                else:
                    content_type = "application/octet-stream"

                headers = (
                    f"HTTP/1.1 200 OK\r\n"
                    f"Content-Length: {len(file_content)}\r\n"
                    f"Content-Type: {content_type}\r\n"
                    f"Connection: close\r\n\r\n"
                )
                client_socket.sendall(headers.encode() + file_content)
            except Exception as e:
                print(f"Error reading file: {e}")
                error_500 = "HTTP/1.1 500 Internal Server Error\r\nConnection: close\r\n\r\n"
                client_socket.sendall(error_500.encode())
        else:
            print(f"404 Not Found: {filepath}")
            error_404 = "HTTP/1.1 404 Not Found\r\nConnection: close\r\n\r\n"
            client_socket.sendall(error_404.encode())
    finally:
        client_socket.close()

def update_frame(surface):
    global latest_frame, last_frame_time

    now = time.time()
    if now - last_frame_time < 1 / 30:
        return
    last_frame_time = now

    small = pygame.transform.scale(surface, (1024, 577))
    raw = pygame.image.tobytes(small, "RGB")
    img = Image.frombytes("RGB", (1024, 577), raw)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=60)
    jpeg_bytes = buf.getvalue()

    with frame_lock:
        latest_frame = jpeg_bytes

def get_inputs():
    with inputs_lock:
        actions = inputs.copy()
        inputs["jump"] = False
        inputs["kick"] = False
        inputs["dash"] = False
        return actions

def _server_loop():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind(('0.0.0.0', PORT))
    server_socket.listen()
    local_ip = _get_local_ip()
    print(f"Local URL (This PC):   http://localhost:{PORT}")
    print(f"LAN URL (Same Wi-Fi):  http://{local_ip}:{PORT}")

    while True:
        client_socket, client_address = server_socket.accept()
        thread = threading.Thread(target=handle_client, args=(client_socket, client_address), daemon=True)
        thread.start()

def start_server():
    global server_started
    if server_started:
        return
    server_started = True
    threading.Thread(target=_server_loop, daemon=True).start()
    threading.Thread(target=_start_tunnel, daemon=True).start()

def _get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()

def _start_tunnel():
    global public_url, tunnel_process
    cmd = [
        "ssh",
        "-p", "443",
        "-T",
        "-o", "StrictHostKeyChecking=no",
        "-o", "ServerAliveInterval=30",
        f"-R0:localhost:{PORT}",
        "a.pinggy.io",
    ]
    tunnel_process = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )

    for line in tunnel_process.stdout:
        if public_url is None:
            match = re.search(r"https://[a-zA-Z0-9._-]+\.pinggy\.[a-zA-Z]+", line)
            if match:
                public_url = match.group(0)
                print(f"Public URL (Internet): {public_url}")

def stop_tunnel():
    if tunnel_process is not None and tunnel_process.poll() is None:
        tunnel_process.terminate()

atexit.register(stop_tunnel)

if __name__ == "__main__":
    _server_loop()