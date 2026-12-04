// 订阅级「扩展脚本」。已有 main 时，在原变换全部完成后调用 guardResidential(config)。
function main(config) {
  return guardResidential(config);
}

function guardResidential(config) {
  const front = "RR-FRONT";
  const home = "RR-HOME";
  const gate = "RR-GATE";
  let proxies = config.proxies || [];
  let groups = config["proxy-groups"] || [];
  function uniqueProxy(name) {
    const matches = proxies.filter(p => p.name === name);
    if (matches.length === 1 && !groups.some(g => g.name === name)) return matches[0];
  }

  const hop = uniqueProxy(front);
  const exit = uniqueProxy(home);
  const frontOK = hop && hop.type === "vless" && hop.tls === true &&
    hop["reality-opts"] && hop["reality-opts"]["public-key"] && !hop["dialer-proxy"];
  const homeOK = exit && exit.type === "socks5" && exit["dialer-proxy"] === front;
  const gateOK = groups.filter(g => g.name === gate).length === 1 &&
    !proxies.some(p => p.name === gate);
  const target = frontOK && homeOK && gateOK ? home : "REJECT";

  // 恢复固定名称的拒绝节点，让其他仍按名字引用它的组可以继续编译。
  function replaceWithReject(name) {
    proxies = proxies.filter(p => p.name !== name);
    groups = groups.filter(g => g.name !== name);
    proxies.push({name: name, type: "reject"});
  }
  if (!frontOK) replaceWithReject(front);
  if (!homeOK || !frontOK) replaceWithReject(home);
  proxies = proxies.filter(p => p.name !== gate);
  groups = groups.filter(g => g.name !== gate);
  groups.push({name: gate, type: "select", proxies: [target]});
  config.proxies = proxies;
  config["proxy-groups"] = groups;
  return config;
}
