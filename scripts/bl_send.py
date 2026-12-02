"""MCPサーバーを通さず、Blenderアドオンのソケット(localhost:9876)に直接Pythonを送る確認用スクリプト。
使い方: python3 scripts/bl_send.py scripts/test_scene.py   (引数なしなら get_scene_info)
"""
import json, socket, sys

def send(cmd, params=None, host="localhost", port=9876, timeout=300):
    s = socket.create_connection((host, port), timeout=timeout)
    s.sendall(json.dumps({"type": cmd, "params": params or {}}).encode())
    buf = b""
    while True:
        chunk = s.recv(65536)
        if not chunk:
            break
        buf += chunk
        try:
            return json.loads(buf)
        except ValueError:
            continue
    return json.loads(buf)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        code = open(sys.argv[1], encoding="utf-8").read()
        print(json.dumps(send("execute_code", {"code": code}), ensure_ascii=False, indent=1))
    else:
        print(json.dumps(send("get_scene_info"), ensure_ascii=False, indent=1))
