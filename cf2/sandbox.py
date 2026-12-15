"""In-container transport. The host treats all replies (including archives) as untrusted."""

import subprocess
import sys
import tempfile


def serve():
    source = sys.stdin.buffer
    while line := source.readline(80):
        op, n = line.split()
        body = source.read(int(n))
        if op == b"load":
            argv = ["tar", "-xf", "-", "--no-same-owner"]
        elif op == b"save":
            argv = ["tar", "-cf", "-", "."]
        elif op == b"exec":
            argv = ["sh", "-c", body.decode()]
        else:
            raise ValueError("operation")
        with tempfile.TemporaryFile() as output:
            code = subprocess.run(
                ["timeout", "-k", "2", "40", *argv],
                input=body if op == b"load" else b"",
                check=False,
                stdout=output,
                stderr=subprocess.STDOUT,
            ).returncode
            output.seek(0)
            data = output.read(16777217 if op == b"save" else 32768)
        sys.stdout.buffer.write(f"{code} {len(data)}\n".encode() + data)
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    serve()
