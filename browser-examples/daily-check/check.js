const cases = [
  ["Claude 网页", {url:"https://claude.ai/",type:"main_frame"}, true],
  ["Anthropic API", {url:"https://api.anthropic.com/v1/messages",type:"xmlhttprequest"}, true],
  ["Claude 文件", {url:"https://files.claudeusercontent.com/file",type:"sub_frame"}, true],
  ["Claude WebSocket", {url:"wss://bridge.claudeusercontent.com/",type:"websocket"}, true],
  ["Claude 页面发起的第三方请求", {url:"https://example.net/p",initiator:"https://claude.ai/",type:"image"}, true],
  ["Claude 登录回调", {url:"https://accounts.google.com/o/oauth2/v2/auth?redirect_uri=https%3A%2F%2Fclaude.ai%2Fauth",type:"main_frame"}, true],
  ["带句点的完整域名", {url:"https://api.anthropic.com./",type:"main_frame"}, true],
  ["Claude 页面内嵌的第三方请求", {url:"https://example.net/p",initiator:"https://example.org/",topUrl:"https://claude.ai/",type:"xmlhttprequest"}, true],
  ["相似但独立的域名", {url:"https://notclaude.ai/",type:"main_frame"}, false],
  ["普通网站", {url:"https://example.org/",type:"main_frame"}, false],
  ["普通 Google 登录", {url:"https://accounts.google.com/",type:"main_frame"}, false]
];
async function check() {
  let passed=0;
  for (const [label, request, shouldBlock] of cases) {
    const result = await chrome.declarativeNetRequest.testMatchOutcome(request);
    const blocked = result.matchedRules.length !== 0;
    const correct = blocked === shouldBlock;
    if (correct) passed++;
    const item = document.createElement("li");
    item.textContent = label+"　"+(blocked?"拦截":"允许")+(correct?"":"（与预期不符）");
    document.getElementById("cases").append(item);
  }
  const rules = await (await fetch(chrome.runtime.getURL("rules.json"))).json();
  const callbackRules = rules.filter(rule => rule.condition.regexFilter);
  for (const rule of callbackRules) {
    const result = await chrome.declarativeNetRequest.isRegexSupported({regex:rule.condition.regexFilter});
    if (!result.isSupported) throw new Error("Unsupported callback rule");
  }
  document.getElementById("status").textContent="通过 "+passed+" / "+cases.length+" 项";
}
check().catch(() => document.getElementById("status").textContent="无法完成本地规则自检");
