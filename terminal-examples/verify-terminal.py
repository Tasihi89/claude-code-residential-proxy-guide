#!/usr/bin/env python3
"""Run inside the terminal window being checked, with online or offline."""
import argparse
import errno
import os
import socket
import subprocess
from ipaddress import IPv4Address
from pathlib import Path


def require(condition, message):
    if not condition:
        raise SystemExit("失败：" + message)


def tcp_result(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(2)
        return probe.connect_ex((host, port))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["online", "offline"])
    parser.add_argument("--port", type=int, default=17897)
    parser.add_argument("--daily-port", type=int,
                        help="实际日常代理的回环 TCP 端口（先在普通窗口确认已监听）")
    args = parser.parse_args()
    for port in (args.port, args.daily_port):
        if port is not None and not 1 <= port <= 65535:
            parser.error("端口需在 1 到 65535 之间。")
    if args.port == args.daily_port:
        parser.error("住宅端口与日常端口必须不同。")
    denied = (errno.EACCES, errno.EPERM)
    # Both negative controls stay local even when accidentally run outside a guard.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as control:
        control.bind(("127.0.0.1", 0))
        control.listen()
        require(tcp_result("127.0.0.1", control.getsockname()[1]) in denied,
                "进程可连接其他本机 TCP 端口，或错误类型不是权限拒绝。")
    with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as udp:
        try:
            udp.sendto(b".", ("::1", 9))
        except OSError as error:
            require(error.errno in denied, "IPv6 UDP 测试未得到权限拒绝。")
        else:
            raise SystemExit("失败：进程可发送 IPv6 UDP。")
    # Only after both local controls passed, try a numeric TEST-NET-1 address.
    # TCP connect carries no application data; timeout/refusal is not a policy denial.
    require(tcp_result("192.0.2.1", 443) in denied, "尝试直接连接文档保留 IPv4 时未得到系统权限拒绝。")
    if args.daily_port is not None:
        require(tcp_result("127.0.0.1", args.daily_port) in denied,
                "尝试连接实际日常代理端口时未得到系统权限拒绝。")
        print("通过：实际日常代理端口被系统拒绝。")
    else:
        print("未测：实际日常代理端口（可用 --daily-port 指定）。")
    if args.mode == "offline":
        require(tcp_result("127.0.0.1", args.port) in denied, "离线窗口仍可尝试连接专用端口。")
        print("通过：当前进程的文档保留 IPv4 直连、其他本机 TCP、UDP 和专用端口均被系统拒绝。")
        return

    expected_proxy = f"http://127.0.0.1:{args.port}"
    for name in ("http_proxy", "https_proxy", "all_proxy",
                 "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        require(os.getenv(name) == expected_proxy, f"{name} 没有指向专用 HTTP 入口。")
    for name in ("no_proxy", "NO_PROXY"):
        require(os.getenv(name) == "localhost,127.0.0.1,::1", f"{name} 的本机例外不符。")
    require(tcp_result("127.0.0.1", args.port) == 0, "专用入口无法建立 TCP 连接。")
    ip_file = Path.home() / "Library/Application Support/ResidentialRoute/expected-ip"
    expected = str(IPv4Address(ip_file.read_text().strip()))
    probe = subprocess.run(["/usr/bin/curl", "-qfsS", "--proto", "=https",
                            "--max-time", "10", "https://api.ipify.org"],
                           capture_output=True, text=True)
    require(probe.returncode == 0 and probe.stdout.rstrip("\n") == expected,
            "经实际终端环境查询的出口与本机记录不符，或查询失败。")
    print("通过：出口精确匹配，文档保留 IPv4 直连、其他本机 TCP 与 IPv6 UDP 均被系统拒绝。")


if __name__ == "__main__":
    main()
