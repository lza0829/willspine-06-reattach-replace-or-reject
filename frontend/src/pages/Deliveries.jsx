import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, currentDeviceId } from "../api";
import { formatResult } from "../format";

export default function Deliveries() {
  const [did, setDid] = useState(currentDeviceId());
  const [q, setQ] = useState("");
  const [list, setList] = useState([]);
  const [tid, setTid] = useState(1);
  const [msg, setMsg] = useState("");
  const load = async () => setList((await api.deliveries(did, q)).列表 || []);
  useEffect(() => { load().catch(console.error); }, [did]);
  const flush = async () => {
    setMsg(formatResult(await api.flush({ 投递ID: tid })));
    await load();
  };
  const voidD = async () => {
    setMsg(formatResult(await api.voidD({ 投递ID: tid, 原因: "人工作废" })));
    await load();
  };
  return (
    <div>
      <h1>投递廊</h1>
      <p className="lead">异常断开触发的遗言投递队列。可冲成已投，也可作废。旧主题若被二次附着取代，冲投会被拒并写明「旧主题已失资格」。</p>
      <div className="row">
        <label>端ID<input type="number" value={did} onChange={(e) => setDid(+e.target.value || 1)} /></label>
        <label>投递ID<input type="number" value={tid} onChange={(e) => setTid(+e.target.value || 1)} /></label>
        <label>主题检索<input value={q} onChange={(e) => setQ(e.target.value)} /></label>
        <button className="secondary" onClick={load}>刷新</button>
        <button onClick={flush}>冲投</button>
        <button className="secondary" onClick={voidD}>作废</button>
        <Link className="jump" to="/wills">去遗言格</Link>
        <Link className="jump" to="/receipts">去收条栏</Link>
        <Link className="jump" to="/events">去事件读</Link>
      </div>
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>遗言</th><th>会话</th><th>主题</th><th>状态</th><th>遗言状态</th><th>原因</th><th>时间</th></tr></thead>
          <tbody>
            {list.map((d) => (
              <tr key={d.id} data-topic={d.topic}>
                <td>{d.id}</td><td>{d.will_id}</td><td>{d.session_id}</td>
                <td>{d.topic}</td><td>{d.state}</td><td>{d.will_state || "-"}</td>
                <td>{d.reason}</td><td>{d.at}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {msg && <div className="msg" data-testid="deliveries-msg">{msg}</div>}
    </div>
  );
}
