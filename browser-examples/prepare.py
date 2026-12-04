#!/usr/bin/env python3
"""Build a local Chrome launcher or generate Ego configuration in a new staging directory."""
import argparse
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import uuid

SOURCE = Path(__file__).resolve().parent
SUPPORT = Path.home() / "Library/Application Support/ResidentialRoute"
APP_NAME = "Residential Chrome.app"
EGO_PORT = 17898


def plist_at(path, data):
    with path.open("xb") as stream:
        plistlib.dump(data, stream, sort_keys=False)


def chrome(out):
    app = out / APP_NAME / "Contents"
    resources = app / "Resources"
    macos = app / "MacOS"
    resources.mkdir(parents=True)
    macos.mkdir()
    shutil.copy2(SOURCE / "ChromeFlags.json", resources)
    plist_at(app / "Info.plist", {
        "CFBundleExecutable": "ResidentialChrome", "CFBundlePackageType": "APPL",
        "CFBundleIdentifier": "local.residentialroute.chrome", "CFBundleVersion": "1",
        "CFBundleName": "Residential Chrome", "LSUIElement": True,
    })
    subprocess.run(["/usr/bin/xcrun", "clang", "-fobjc-arc", "-framework", "Cocoa",
                    str(SOURCE / "ResidentialChrome.m"), "-o", str(macos / "ResidentialChrome")],
                   check=True)
    # Finicky sends web URLs as individual argv entries via open(1).
    launcher = json.dumps(str(SUPPORT / APP_NAME), ensure_ascii=False)
    (out / "finicky.js").write_text(
        "export default {\n"
        "  options: { logRequests: false },\n"
        "  defaultBrowser: null,\n"
        "  handlers: [{\n"
        '    match: url => ["http:", "https:"].includes(url.protocol),\n'
        f'    browser: url => ({{ name: {launcher}, appType: "path",\n'
        '      args: ["-n", "--args", url.href] })\n'
        "  }]\n};\n", encoding="utf-8")


    rules_source = (SOURCE.parent / "examples/known-rules.yaml").read_text()
    domains = re.findall(r"^\s*- DOMAIN-SUFFIX,([a-z0-9.-]+),RR-GATE\s*$", rules_source, re.M)
    if not domains or len(set(domains)) != len(domains):
        raise ValueError("Expected a unique list of protected domain suffixes.")
    split_config = (SOURCE / "finicky-daily.template.js").read_text()
    split_config = split_config.replace("DAILY_DIRECTORY", json.dumps(str(Path.home() / "Library/Application Support/Google/Chrome")))
    split_config = split_config.replace("RESIDENTIAL_LAUNCHER", launcher).replace("GUARDED_DOMAINS", json.dumps(domains))
    (out / "finicky-daily.js").write_text(split_config)

    ext = out / "daily-block"
    shutil.copytree(SOURCE / "daily-check", ext)
    types = ["main_frame", "sub_frame", "stylesheet", "script", "image", "font",
             "object", "xmlhttprequest", "ping", "csp_report", "media", "websocket",
             "webtransport", "webbundle", "other"]
    conditions = [
        {"requestDomains": [*domains, "claude-block-check.localhost"], "resourceTypes": types},
        {"initiatorDomains": domains, "resourceTypes": types}, {"topDomains": domains, "resourceTypes": types},
    ]
    for domain in domains:
        # Bound the suffix at labels and delimiters; accept plain or once-encoded HTTPS callback URLs.
        host = r"([a-z0-9-]+\.)*" + domain.replace(".", r"\.")
        conditions.append({"requestDomains": ["accounts.google.com"], "resourceTypes": ["main_frame", "sub_frame"],
                           "regexFilter": r"[?&](continue|redirect_uri)=https?(:|%3a)(/|%2f){2}" +
                                          host + r"\.?([/%?#:&]|$)"})
    rules = [{"id": i, "action": {"type": "block"}, "condition": c} for i, c in enumerate(conditions, start=1)]
    (ext / "rules.json").write_text(json.dumps(rules, indent=2) + "\n")

def ego(out):
    bundle = "com.citrolabs.ego.lite"
    identifier = "local.residentialroute.ego"
    # Stable UUIDs allow an administrator to identify the payload on retry.
    def uid(label):
        return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{identifier}.{label}")).upper()

    settings = {"ProxySettings": {"ProxyMode": "fixed_servers",
                                  "ProxyServer": f"socks5://127.0.0.1:{EGO_PORT}"},
                "QuicAllowed": False, "WebRtcIPHandling": "disable_non_proxied_udp",
                "NetworkPredictionOptions": 2}
    profile = {"PayloadType": "Configuration", "PayloadVersion": 1,
               "PayloadUUID": uid("config"), "PayloadIdentifier": identifier,
               "PayloadDisplayName": "Ego Residential Route", "PayloadScope": "User",
               "PayloadContent": [{"PayloadType": "com.apple.ManagedClient.preferences",
                                   "PayloadVersion": 1, "PayloadUUID": uid("preferences"),
                                   "PayloadIdentifier": identifier + ".preferences",
                                   "PayloadContent": {bundle: {"Forced": [
                                       {"mcx_preference_settings": settings}]}}}]}
    plist_at(out / "ego.mobileconfig", profile)
    proxy_id = uid("proxy")
    patterns = ";".join(("/Applications/ego lite.app/*", bundle,
                         "com.citrolabs.ego.*", "com.citrolabs.EgoUpdater", "com.citrolabs.EgoUpdater.*",
                         "/Library/Application Support/Citro Labs/EgoUpdater/*",
                         str(Path.home() / "Library/Application Support/Citro Labs/EgoUpdater/*")))
    rules = []
    def rule(name, protocol, hosts, ports, action):
        rules.append({"name": name, "processNames": patterns, "targetHosts": hosts,
                      "targetPorts": ports, "protocol": protocol, "action": action, "enabled": True})

    rule("Allow the local Ego listener", "TCP", "127.0.0.1", str(EGO_PORT), "DIRECT")
    rule("Block other loopback TCP", "TCP", "127.*.*.*;::1;::ffff:127.0.0.0-::ffff:127.255.255.255", "*", "BLOCK")
    rule("Block UDP", "UDP", "*", "*", "BLOCK")
    rule("Send external TCP to the Ego listener", "TCP", "*", "*", proxy_id)
    pbprofile = {"name": "Ego Residential Route", "trafficLoggingEnabled": False,
                 "closeToMenuBar": True, "runAtStartup": False, "dnsEnabled": False,
                 "defaultProxyId": proxy_id, "proxyConfigs": [
                     {"id": proxy_id, "name": "Ego local listener", "type": "socks5",
                      "host": "127.0.0.1", "port": EGO_PORT, "sendDomain": False}],
                 "proxyRules": rules}
    (out / "ego.pbprofile").write_text(json.dumps(pbprofile, indent=2) + "\n")
    label = "local.residentialroute.proxybridge"
    plist_at(out / (label + ".plist"), {
        "Label": label, "ProgramArguments": [
            "/Applications/ProxyBridge.app/Contents/MacOS/ProxyBridge", "--cli",
            "--profile", "-", "--verbose", "0"],
        "StandardInPath": str(SUPPORT / "ego.pbprofile"),
        "StandardOutPath": str(SUPPORT / "proxybridge-status.log"),
        "StandardErrorPath": str(SUPPORT / "proxybridge-error.log"),
        "KeepAlive": True, "RunAtLoad": True, "ThrottleInterval": 30,
        "LimitLoadToSessionType": "Aqua", "Umask": 0o077,
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", choices=["chrome", "ego"])
    parser.add_argument("new_directory", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    args.new_directory.mkdir(parents=True, exist_ok=False)
    {"chrome": chrome, "ego": ego}[args.component](args.new_directory)
    print("Prepared", args.component, "in", args.new_directory)


if __name__ == "__main__":
    main()
