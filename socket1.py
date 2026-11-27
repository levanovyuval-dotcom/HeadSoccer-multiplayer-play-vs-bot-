import socket
import os

WEBROOT = r"C:\networks\PythonProject4\webroot" #library that holds site data



server_socket = socket.socket()
server_socket.bind(('0.0.0.0', 80)) #server is looking for any ip on port 80
server_socket.listen() #activate listening
print("Server is up and running on port 80")

def handle_image_upload(client_socket, headers_str, body_bytes, WEBROOT):
    print("Handling POST image upload...")

    content_length = 0
    for line in headers_str.split('\r\n'):
        if line.lower().startswith("content-length:"):
            content_length = int(line.split(":")[1].strip()) #find the length of the content

    while len(body_bytes) < content_length: #take all the bytes using 1024 byte chunks
        chunk = client_socket.recv(1024)
        if not chunk:
            break
        body_bytes += chunk

    boundary = body_bytes.split(b'\r\n')[0]
    parts = body_bytes.split(boundary) #clean parts that represent the picture

    if len(parts) > 1:

        content = parts[1]
        file_headers, file_data = content.split(b'\r\n\r\n', 1)


        if file_data.endswith(b'\r\n'):
            file_data = file_data[:-2]

        #now we have the bytes stored in file_data

        filename = "uploaded_image.jpg" #defult name
        file_headers_str = file_headers.decode('utf-8', errors='ignore') #bytes to name
        for header in file_headers_str.split('\r\n'):
            if 'filename="' in header:
                filename = header.split('filename="')[1].split('"')[0] #finding filename in header

        #saving image:
        save_path = os.path.join(WEBROOT, filename)
        with open(save_path, 'wb') as f:
            f.write(file_data)
        print(f"Successfully saved image to: {save_path}")

        #sending to client that image was loaded
        response_body = "Upload successful"
        response_headers = f"HTTP/1.0 200 OK\r\nContent-Length: {len(response_body)}\r\nContent-Type: text/plain\r\n\r\n"
        client_socket.send(response_headers.encode() + response_body.encode())

    else:
        print("Failed to Upload image.")
        error_500 = "HTTP/1.0 500 Internal Server Error\r\n\r\n"
        client_socket.send(error_500.encode())

def handle_calculations(client_socket, filename):
    try:
        if filename.startswith("calculate-next?"):
            parts = filename.split('=')
            num_str = parts[1]
            result = str(int(num_str) + 1)

        elif filename.startswith("calculate-area?"):
            params_str = filename.split('?')[1]
            params_list = params_str.split('&')
            height_str = params_list[0].split('=')[1]
            width_str = params_list[1].split('=')[1]
            result = str(int(height_str) * int(width_str))

        content_type = "text/plain"
        headers = f"HTTP/1.0 200 OK\r\nContent-Length: {len(result)}\r\nContent-Type: {content_type}\r\n\r\n"
        client_socket.send(headers.encode() + result.encode())

    except Exception as e:
        print(f"Calculation Error: {e}")
        error_500 = "HTTP/1.0 500 Internal Server Error\r\n\r\n"
        client_socket.send(error_500.encode())

def return_file(client_socket, filename, WEBROOT):
    # special codes:
    if filename == "forbidden.html":
        response = "HTTP/1.0 403 Forbidden\r\n\r\n"
        client_socket.send(response.encode())
        return

    if filename == "page1.html":
        response = "HTTP/1.0 302 Moved Temporarily\r\nLocation: /page2.html\r\n\r\n"
        client_socket.send(response.encode())
        return

    #handle image request:
    if filename.startswith("image?image-name="):
        image_name = filename.split('=')[1]
        filepath = os.path.join(WEBROOT, image_name)
    else:
        filepath = os.path.join(WEBROOT, filename)


    if os.path.isfile(filepath): #checking if the file exists
        try:
            with open(filepath, 'rb') as file:
                file_content = file.read()


            if filepath.endswith(".html") or filepath.endswith(".txt"):
                content_type = "text/html; charset=utf-8"
            elif filepath.endswith(".jpg") or filepath.endswith(".jpeg"):
                content_type = "image/jpeg"
            elif filepath.endswith(".js"):
                content_type = "text/javascript; charset=UTF-8"
            elif filepath.endswith(".css"):
                content_type = "text/css"
            elif filepath.endswith(".ico"):
                content_type = "image/x-icon"
            else:
                content_type = "application/octet-stream"

            headers = f"HTTP/1.0 200 OK\r\nContent-Length: {len(file_content)}\r\nContent-Type: {content_type}\r\n\r\n"
            client_socket.send(headers.encode())
            client_socket.send(file_content)
        except:
            print(f"Error reading file.")
            error_500 = "HTTP/1.0 500 Internal Server Error\r\n\r\n"
            client_socket.send(error_500.encode())
    else:
        #file was not found
        print(f"404 Not Found: {filepath}")
        error_404 = "HTTP/1.0 404 Not Found\r\n\r\n"
        client_socket.send(error_404.encode())

def handle_get_request(client_socket, path, WEBROOT):
    print(f"Handling GET request for path: {path}")

    if path == '/':
        path = '/index.html'  #defult path

    filename = path.lstrip('/') #removes '/'

    #calculate function
    if filename.startswith("calculate-"):
        handle_calculations(client_socket, filename)

    else:
        return_file(client_socket, filename, WEBROOT)

while True:
    (client_socket, client_address) = server_socket.accept()
    print(f"Client connected from {client_address}")

    data_bytes = client_socket.recv(1024)

    if len(data_bytes) == 0:
        client_socket.close()
        continue

    if b'\r\n\r\n' in data_bytes:
        headers_bytes, body_bytes = data_bytes.split(b'\r\n\r\n', 1)
    else:
        headers_bytes = data_bytes
        body_bytes = b""

    headers_str = headers_bytes.decode('utf-8', errors='ignore')
    first_line = headers_str.split('\r\n')[0]
    words = first_line.split(' ')
    method = words[0]
    path = words[1]
    if words[2].startswith("HTTP/"):
        print(f"Received GET request for path: {path}")
    else:
        client_socket.close()
        print("Request is not valid.")
        continue



    if method == "GET":
        handle_get_request(client_socket, path, WEBROOT)

    elif method == "POST" and path == "/upload":
        handle_image_upload(client_socket, headers_str, body_bytes, WEBROOT)

    else:
        #if it's not post or get
        print(f"Unsupported request: {method} {path}")
        error_response = "HTTP/1.0 405 Method Not Allowed\r\n\r\n"
        client_socket.send(error_response.encode())

    client_socket.close()

