import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, currentDeviceId, querySessionId } from "../api";

export default function Wills() {
  const [did, setDid] = useState(currentDeviceId());
  const [sid, setSid] = useState(querySessionId(currentDeviceId() === 2 ? 4 : 3));
  const [q, setQ] = useState("");
  const [list, setList] = useState([]);
  const [cur, setCur] = useState(null);
  const [msg, setMsg] = useState("");

  const load = async () => {
    const [a, b] = await Promise.all([api.wills(did, q), api.willCurrent(sid)]);
    setList(a.列表 || []);
    setCur(b);
  };
  useEffect(() => { load().catch(console.error); }, [did, sid]);

  const search = async () => {
    const a = await api.wills(did, q);
    setList(a.列表 || []);
    if (!(a.列表 || []).length) setMsg(`主题检索「${q}」无结果，先停`);
    else setMsg("");
  };

  return (
    <div>
      <h1>遗言格</h1>
      <p className="lead">已登记遗言主题、载荷与附着状态。当前主题旁读以会话所挂遗言为准，不随列表刷新跳动。</p>
      <div className="row">
        <label>端ID<input type="number" value={did} onChange={(e) => setDid(+e.target.value || 1)} /></label>
        <label>会话ID<input type="number" value={sid} onChange={(e) => setSid(+e.target.value || 1)} /></label>
        <label>主题检索<input value={q} onChange={(e) => setQ(e.target.value)} placeholder="old/topic" data-testid="wills-search" /></label>
        <button className="secondary" onClick={search}>检索</button>
        <button className="secondary" onClick={load}>刷新</button>
        <Link className="jump" to="/deliveries">去投递廊</Link>
        <Link className="jump" to="/policy">去规钉页</Link>
      </div>
      {cur && (
        <div className="panel">
          <table>
            <tbody>
              <tr><th>会话</th><td>{cur.会话ID ?? sid} · {cur.会话?.client_id || "-"}</td></tr>
              <tr><th>当前主题（旁读）</th><td data-testid="current-topic">{cur.当前主题 || "-"}</td></tr>
              <tr><th>当前正文摘要</th><td data-testid="current-summary">{cur.当前主题正文摘要 || "-"}</td></tr>
              <tr><th>当前触发资格</th><td data-testid="current-eligibility">{cur.当前触发资格 || "-"}</td></tr>
              <tr><th>二次附着口径（旁读）</th><td><span className="tag">{cur.口径}</span></td></tr>
            </tbody>
          </table>
        </div>
      )}
      {msg && <div className="msg">{msg}</div>}
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>会话</th><th>主题</th><th>载荷</th><th>QoS</th><th>状态</th><th>时间</th></tr></thead>
          <tbody>
            {list.map((w) => (
              <tr key={w.id} data-topic={w.topic}>
                <td>{w.id}</td><td>{w.session_id}</td><td>{w.topic}</td>
                <td>{w.payload}</td><td>{w.qos}</td><td>{w.state}</td><td>{w.at}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
