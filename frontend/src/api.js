const BASE = "/api";

/** 端签上下文：端签页切换后，其它页面默认读取该端。 */
export function currentDeviceId() {
  try {
    const p = new URLSearchParams(window.location.search);
    const fromUrl = p.get("端ID");
    if (fromUrl) return +fromUrl || 1;
    const saved = window.localStorage.getItem("wsp.device");
    return saved ? +saved || 1 : 1;
  } catch {
    return 1;
  }
}

export function switchDevice(id) {
  try { window.localStorage.setItem("wsp.device", String(id)); } catch {}
}

export function querySessionId(def = 3) {
  try {
    const p = new URLSearchParams(window.location.search);
    return +p.get("会话ID") || def;
  } catch {
    return def;
  }
}

async function req(path, opts = {}) {
  const r = await fetch(BASE + path, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export const api = {
  health: () => req("/健康"),
  overview: (id = 1) => req("/总览?端ID=" + id),
  devices: () => req("/端签页"),
  sessions: (id) => req(id == null ? "/会话簿" : "/会话簿?端ID=" + id),
  openSession: (body) => req("/会话簿/开", { method: "POST", body: JSON.stringify(body) }),
  wills: (id, q) => {
    const p = new URLSearchParams();
    if (id != null) p.set("端ID", id);
    if (q) p.set("检索", q);
    const s = p.toString();
    return req("/遗言格" + (s ? "?" + s : ""));
  },
  willCurrent: (sid) => req("/遗言格/当前?会话ID=" + sid),
  attach: (body) => req("/附着条", { method: "POST", body: JSON.stringify(body) }),
  attachPrecheck: (sid) => req("/附着条/预检?会话ID=" + sid),
  offline: (body) => req("/离线槌", { method: "POST", body: JSON.stringify(body) }),
  deliveries: (id, topic) => {
    const p = new URLSearchParams();
    if (id != null) p.set("端ID", id);
    if (topic) p.set("检索", topic);
    const s = p.toString();
    return req("/投递廊" + (s ? "?" + s : ""));
  },
  flush: (body) => req("/投递廊/冲", { method: "POST", body: JSON.stringify(body) }),
  voidD: (body) => req("/投递廊/废", { method: "POST", body: JSON.stringify(body) }),
  receipts: (id) => req(id == null ? "/收条栏" : "/收条栏?端ID=" + id),
  reconnect: (body) => req("/重连口", { method: "POST", body: JSON.stringify(body) }),
  policy: () => req("/规钉页"),
  setPolicy: (body) => req("/规钉页", { method: "POST", body: JSON.stringify(body) }),
  half: (id) => req(id == null ? "/半投途" : "/半投途?端ID=" + id),
  halfStart: (body) => req("/半投途/起", { method: "POST", body: JSON.stringify(body) }),
  halfFinish: (body) => req("/半投途/收", { method: "POST", body: JSON.stringify(body) }),
  events: (id) => req(id == null ? "/事件读" : "/事件读?端ID=" + id),
  verify: (id = 1, sid) => req("/互证屏?端ID=" + id + (sid ? "&会话ID=" + sid : "")),
  verifyReattach: (id = 1, sid) => req("/互证屏/二次附着?端ID=" + id + "&会话ID=" + sid),
  setVerify: (body) => req("/互证屏", { method: "POST", body: JSON.stringify(body) }),
};