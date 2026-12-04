import childProcess from "node:child_process";
import http from "node:http";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import workerThreads from "node:worker_threads";
import { syncBuiltinESMExports } from "node:module";
import { promisify } from "node:util";

const address = "http://127.0.0.1:17898";
const sandbox = "/usr/bin/sandbox-exec";
const policy = '(version 1)(allow default)(deny network-outbound)(allow network-outbound (remote tcp "localhost:17898"))';
const proxyEnv = {
  HTTP_PROXY: address, HTTPS_PROXY: address, ALL_PROXY: address,
  http_proxy: address, https_proxy: address, all_proxy: address,
  NO_PROXY: "localhost,127.0.0.1,::1", no_proxy: "localhost,127.0.0.1,::1",
  NODE_USE_ENV_PROXY: "1"
};

function childOptions(opts) {
  if (opts !== undefined && opts !== null && (typeof opts !== "object" || Array.isArray(opts))) {
    throw new TypeError("Expected a child_process options object");
  }
  return { ...opts, env: { ...(opts?.env ?? process.env), ...proxyEnv } };
}

function prepare(file, args, opts) {
  if (typeof file !== "string" || !file) throw new TypeError("Expected a nonempty executable name");
  if (!Array.isArray(args)) {
    opts = args ?? opts;
    args = [];
  }
  const options = childOptions(opts);
  let command = [file, ...args];
  if (options.shell) {
    const shell = options.shell === true ? "/bin/sh" : options.shell;
    command = [shell, "-c", command.join(" ")]; // Matches Node's explicit shell option.
  }
  if (options.argv0 !== undefined) {
    command = ["/bin/bash", "-c", 'exec -a "$0" "$@"', options.argv0, ...command];
    delete options.argv0;
  }
  options.shell = false;
  return { args: ["-p", policy, ...command], options };
}

// Ego's embedded helper exits with SIGTRAP when invoked as a standalone
// node binary. Prefer a local matching-major Node for fork() without execPath.
function forkExecutable() {
  const versions = path.join(os.homedir(), ".nvm", "versions", "node");
  const major = process.versions.node.split(".")[0];
  let available = [];
  try { available = fs.readdirSync(versions); } catch { /* nvm is optional */ }
  const matching = available.filter(v => new RegExp("^v" + major + "[.][0-9]+[.][0-9]+$").test(v))
    .sort((a, b) => b.localeCompare(a, "en", { numeric: true }));
  const candidates = [
    ...matching.map(v => path.join(versions, v, "bin", "node")),
    "/opt/homebrew/bin/node", "/usr/local/bin/node",
    ...(process.env.PATH ?? "").split(path.delimiter).filter(path.isAbsolute).map(dir => path.join(dir, "node"))
  ];
  for (const file of candidates) {
    try {
      fs.accessSync(file, fs.constants.X_OK);
      if (fs.statSync(file).isFile()) return file;
    } catch { /* try the next installed runtime */ }
  }
  throw Object.assign(new Error("未找到可独立启动的 Node。请为 fork 指定受信任的 execPath。"), {
    code: "EGO_RESIDENTIAL_NODE_NOT_FOUND"
  });
}

function withPromise(fn) {
  Object.defineProperty(fn, promisify.custom, { value: (...args) => {
    let child;
    const result = new Promise((resolve, reject) => {
      child = fn(...args, (error, stdout, stderr) => {
        if (error) {
          error.stdout = stdout;
          error.stderr = stderr;
          reject(error);
        } else {
          resolve({ stdout, stderr });
        }
      });
    });
    result.child = child;
    return result;
  } });
  return fn;
}

function install() {
  const mark = Symbol.for("local.ego.residential.child-process.v1");
  if (childProcess[mark]) return;
  const original = { ...childProcess };
  const nativeSpawn = childProcess.ChildProcess.prototype.spawn;
  let creatingGuardedChild = false;
  function launch(fn, ...args) {
    const wasCreating = creatingGuardedChild;
    creatingGuardedChild = true;
    try { return fn(...args); }
    finally { creatingGuardedChild = wasCreating; }
  }
  childProcess.ChildProcess.prototype.spawn = function (...args) {
    const normalized = args[0];
    if (!creatingGuardedChild || normalized?.file !== sandbox ||
        normalized?.args?.[1] !== "-p" || normalized.args[2] !== policy) {
      throw Object.assign(new Error("请使用受保护的 child_process.spawn 启动程序。"), {
        code: "EGO_RESIDENTIAL_RAW_SPAWN_UNAVAILABLE"
      });
    }
    return Reflect.apply(nativeSpawn, this, args);
  };
  if (typeof process.execve === "function") {
    process.execve = function () {
      throw Object.assign(new Error("住宅保护不支持进程替换。请使用 child_process.spawn。"), {
        code: "EGO_RESIDENTIAL_EXECVE_UNAVAILABLE"
      });
    };
  }
  http.setGlobalProxyFromEnv(proxyEnv);
  Object.assign(process.env, proxyEnv);
  function spawn(file, args, opts) {
    const p = prepare(file, args, opts);
    return launch(original.spawn, sandbox, p.args, p.options);
  }
  function spawnSync(file, args, opts) {
    const p = prepare(file, args, opts);
    return original.spawnSync(sandbox, p.args, p.options);
  }
  function execFile(file, args, opts, cb) {
    if (typeof args === "function") { cb = args; args = []; }
    if (typeof opts === "function") { cb = opts; opts = undefined; }
    const p = prepare(file, args, opts);
    return launch(original.execFile, sandbox, p.args, p.options, cb);
  }
  function execFileSync(file, args, opts) {
    const p = prepare(file, args, opts);
    return original.execFileSync(sandbox, p.args, p.options);
  }
  function exec(command, opts, cb) {
    if (typeof opts === "function") { cb = opts; opts = undefined; }
    return execFile(command, [], { ...opts, shell: opts?.shell || true }, cb);
  }
  function execSync(command, opts) {
    return execFileSync(command, [], { ...opts, shell: opts?.shell || true });
  }
  function fork(modulePath, args, opts) {
    if (!Array.isArray(args)) { opts = args ?? opts; args = []; }
    const options = childOptions(opts);
    const node = options.execPath ?? forkExecutable();
    const execArgv = options.execArgv ?? process.execArgv;
    return launch(original.fork, modulePath, args, {
      ...options, execPath: sandbox, execArgv: ["-p", policy, node, ...execArgv]
    });
  }
  Object.assign(childProcess, {
    spawn, spawnSync, execFile: withPromise(execFile), execFileSync,
    exec: withPromise(exec), execSync, fork
  });
  const OriginalWorker = workerThreads.Worker;
  workerThreads.Worker = class Worker extends OriginalWorker {
    constructor() {
      throw Object.assign(new Error("Ego 的内置 Node 无法可靠预加载住宅网络限制。请使用受保护的 child_process.fork 运行独立的 Node 子进程。"), {
        code: "EGO_RESIDENTIAL_WORKER_UNAVAILABLE"
      });
    }
  };
  Object.defineProperty(childProcess, mark, { value: true });
  syncBuiltinESMExports();
}

install();
