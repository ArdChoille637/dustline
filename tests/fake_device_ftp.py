"""A stand-in for Picoware's ftp-server app, reproducing its quirks, for testing tools/push.py on the host:
one command per recv() (no pipelining), one transfer at a time, fixed passive data port, any USER/PASS accepted,
no MLSD (-> 500), MKD of an existing dir -> 550, paths rooted at a temp dir standing in for the device FS."""
import os
import socket
import threading


class FakeDevice:
    def __init__(self, root):
        self.root = root
        self.srv = socket.socket()
        self.srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(1)
        self.port = self.srv.getsockname()[1]
        self.log = []
        self.stop = False
        threading.Thread(target=self.serve, daemon=True).start()

    def path(self, p):
        return os.path.join(self.root, p.lstrip("/"))

    def serve(self):
        while not self.stop:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            self.session(c)

    def session(self, c):
        send = lambda m: c.sendall((m + "\r\n").encode())
        send("220 Picoware Dynamic FTP Server Ready.")
        pasv = None
        while True:
            data = c.recv(512)
            if not data:
                return
            line = data.decode().strip()
            cmd, _, arg = line.partition(" ")
            cmd = cmd.upper()
            self.log.append(line)
            if cmd == "USER":
                send("331 User okay, need password.")
            elif cmd == "PASS":
                send("230 Logged in.")
            elif cmd == "TYPE":
                send("200 Type set to I.")
            elif cmd == "MKD":
                try:
                    os.mkdir(self.path(arg))
                    send("257 Directory created.")
                except OSError:
                    send("550 Create directory failed.")
            elif cmd == "PASV":
                if pasv:
                    pasv.close()
                pasv = socket.socket()
                pasv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                pasv.bind(("127.0.0.1", 0))
                pasv.listen(1)
                p = pasv.getsockname()[1]
                send("227 Entering Passive Mode (127,0,0,1,%d,%d)." % (p >> 8, p & 255))
            elif cmd == "STOR":
                try:
                    f = open(self.path(arg), "wb")
                except OSError:
                    send("550 Failed to open file.")
                    continue
                d, _ = pasv.accept()
                send("150 Ok to send data.")
                while True:
                    chunk = d.recv(4096)
                    if not chunk:
                        break
                    f.write(chunk)
                f.close()
                d.close()
                send("226 Transfer complete.")
            elif cmd == "RETR":
                try:
                    f = open(self.path(arg), "rb")
                except OSError:
                    send("550 Failed to open file.")
                    continue
                d, _ = pasv.accept()
                send("150 Opening binary mode data connection.")
                d.sendall(f.read())
                f.close()
                d.close()
                send("226 Transfer complete.")
            elif cmd == "QUIT":
                send("221 Goodbye.")
                c.close()
                return
            else:
                send("500 Unknown command.")
