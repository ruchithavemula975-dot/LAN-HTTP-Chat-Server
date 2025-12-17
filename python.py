import socket
import threading
import os
import urllib.parse
import json

HOST = '0.0.0.0'
PORT = 8080
WEB_DIR = "www"
CHAT_FILE = os.path.join(WEB_DIR, "messages.json")

os.makedirs(WEB_DIR, exist_ok=True)

if not os.path.exists(CHAT_FILE):
    with open(CHAT_FILE, "w") as f:
        json.dump([], f)

def read_messages():
    with open(CHAT_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_messages(messages):
    with open(CHAT_FILE, "w", encoding="utf-8") as f:
        json.dump(messages, f)

def handle_client(conn, addr):
    try:
        request = conn.recv(4096).decode(errors="ignore")
        if not request:
            return

        method, path, _ = request.split("\r\n")[0].split()

        # SEND MESSAGE
        if method == "POST" and path == "/send":
            body = request.split("\r\n\r\n", 1)[1]
            msg = urllib.parse.parse_qs(body).get("msg", [""])[0]
            if msg.strip():
                messages = read_messages()
                messages.append(msg.strip())
                save_messages(messages)

            redirect(conn, "/chat.html")
            return

        # DELETE MESSAGE
        if path.startswith("/delete"):
            index = int(path.split("?i=")[1])
            messages = read_messages()
            if 0 <= index < len(messages):
                messages.pop(index)
                save_messages(messages)
            redirect(conn, "/chat.html")
            return

        # CLEAR CHAT
        if path == "/clear":
            save_messages([])
            redirect(conn, "/chat.html")
            return

        # API FOR AUTO REFRESH
        if path == "/messages":
            messages = read_messages()
            response = json.dumps(messages)
            send_response(conn, response, "application/json")
            return

        if path == "/":
            path = "/index.html"

        file_path = os.path.join(WEB_DIR, path.lstrip("/"))
        if os.path.exists(file_path):
            with open(file_path, "rb") as f:
                content = f.read()
            send_response(conn, content)
        else:
            send_response(conn, b"<h1>404 Not Found</h1>")

    finally:
        conn.close()

def send_response(conn, content, content_type="text/html"):
    header = f"HTTP/1.1 200 OK\r\nContent-Type: {content_type}\r\nConnection: close\r\n\r\n"
    conn.sendall(header.encode() + (content if isinstance(content, bytes) else content.encode()))

def redirect(conn, location):
    response = f"HTTP/1.1 303 See Other\r\nLocation: {location}\r\n\r\n"
    conn.sendall(response.encode())

def start_server():
    print(f"Server running at http://<LAN-IP>:{PORT}")
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen(5)

    while True:
        conn, addr = server.accept()
        threading.Thread(target=handle_client, args=(conn, addr)).start()

if __name__ == "__main__":
    start_server()
