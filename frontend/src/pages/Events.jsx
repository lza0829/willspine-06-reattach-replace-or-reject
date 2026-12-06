import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, currentDeviceId } from "../api";

export default function Events() {
  const [did, setDid] = useState(currentDeviceId());
  const [q, setQ] = useState("");
  const [list, setList] = useState([]);
  const load = async () => setList((await api.events(did)).列表 || []);
  useEffect(() => { load().catch(console.error); }, [did]);
  const filtered = q ? list.filter((e) => (e.kind || "").includes(q) || (e.detail || "").includes(q)) : list;
  return (
    <div>
      <h1>事件读</h1>
      <p className="lead">附着、二次附着裁决及其失败迹、离线、投递、重连、规钉变更等流水，便于旁读主链。</p>
      <div className="row">
        <label>端ID<input type="number" value={did} onChange={(e) => setDid(+e.target.value || 1)} /></label>
        <label>过滤<input value={q} onChange={(e) => setQ(e.target.value)} placeholder="二次附着 / 旧主题" /></label>
        <button className="secondary" onClick={load}>刷新</button>
        <Link className="jump" to="/wills">去遗言格</Link>
        <Link className="jump" to="/verify">去互证屏</Link>
      </div>
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>种类</th><th>明细</th><th>时间</th></tr></thead>
          <tbody>
            {filtered.map((e) => (
              <tr key={e.id}>
                <td>{e.id}</td><td>{e.kind}</td><td>{e.detail}</td><td>{e.at}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
