#!/usr/bin/env python3
"""本地预览服务器（禁用浏览器缓存版）。

python -m http.server 不发送 Cache-Control，浏览器会凭“启发式缓存”长期复用旧的
JS 模块，导致改完代码刷新后仍看到旧内容。本脚本给每个响应加上 no-store。

用法：python cool01/scripts/dev_server.py [端口，默认 7101]
"""

import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NoCacheHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 7101
    handler = partial(NoCacheHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        print(f"Serving {ROOT} at http://127.0.0.1:{port}/ (no-cache)")
        httpd.serve_forever()


if __name__ == "__main__":
    main()
