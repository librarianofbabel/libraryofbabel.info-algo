"""Run the local CGI executable with a synthetic black image."""
import os
import subprocess
import sys

boundary = b"babelia-example"
parts = []
for name, value in (("fill", "s"), ("flip", "l"), ("frame", "1"), ("color", "black")):
    parts.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n{value}'.encode())
parts.append(b'Content-Disposition: form-data; name="title"; filename="black.ppm"\r\n'
             b'Content-Type: image/x-portable-pixmap\r\n\r\nP6\n640 416\n255\n'
             + bytes(640 * 416 * 3))
body = b"".join(b"--" + boundary + b"\r\n" + p + b"\r\n" for p in parts)
body += b"--" + boundary + b"--\r\n"
env = dict(os.environ, REQUEST_METHOD="POST", CONTENT_LENGTH=str(len(body)),
           CONTENT_TYPE="multipart/form-data; boundary=" + boundary.decode(),
           GATEWAY_INTERFACE="CGI/1.1", QUERY_STRING="")
result = subprocess.run([sys.argv[1]], input=body, env=env, stdout=subprocess.PIPE,
                        check=True, timeout=120)
if not result.stdout.startswith(b"Content-type: text/html\n\n"):
    raise ValueError("unexpected CGI headers")
sys.stdout.buffer.write(result.stdout)
