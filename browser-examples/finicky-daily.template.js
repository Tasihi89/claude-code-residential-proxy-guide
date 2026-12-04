// Generated placeholders are filled by prepare.py on the reader's Mac.
const dailyDirectory = DAILY_DIRECTORY;
const residentialLauncher = RESIDENTIAL_LAUNCHER;
const dedicatedDomains = [...GUARDED_DOMAINS, "api.ipify.org", "ping0.cc"];
const knownSenders = ["com.apple.mail", "com.apple.notes", "com.apple.ichat", "com.tencent.xinwechat"];

function privateHost(host) {
  const name = host.toLowerCase().replace(/\.+$/, "");
  return dedicatedDomains.some(d => name === d || name.endsWith("." + d));
}

function useResidential(url, { opener }) {
  if (privateHost(url.hostname)) return true;
  if (url.hostname === "accounts.google.com") {
    for (const key of ["redirect_uri", "continue"]) {
      const redirect = url.searchParams.get(key);
      if (!redirect) continue;
      try {
        if (privateHost(new URL(redirect).hostname)) return true;
      } catch { return true; }
    }
  }
  return !knownSenders.includes((opener?.bundleId || "").toLowerCase());
}

export default {
  options: { logRequests: false },
  defaultBrowser: null,
  handlers: [{
    match: (url, info) => ["http:", "https:"].includes(url.protocol) && useResidential(url, info),
    browser: url => ({ name: residentialLauncher, appType: "path", args: ["-n", "--args", url.href] })
  }, {
    match: url => ["http:", "https:"].includes(url.protocol),
    browser: url => ({ name: "/Applications/Google Chrome.app", appType: "path",
      args: ["-n", "--args", "--user-data-dir=" + dailyDirectory, url.href] })
  }]
};
