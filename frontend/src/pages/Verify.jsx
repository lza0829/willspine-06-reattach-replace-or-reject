import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, currentDeviceId, querySessionId } from "../api";
import { formatResult } from "../format";

export default function Verify() {
  const [did, setDid] = useState(currentDeviceId());
  const [sid, setSid] = useState(querySessionId(currentDeviceId() === 2 ? 4 : 3));
  const [data, setData] = useState(null);
  const [tra, setTra] = useState(null);
  const [kind, setKind] = useState("二次附着口径");
  const [proj, setProj] = useState("甲会话二次附着后新主题具触发资格");
  const [msg, setMsg] = useState("");
  const load = async () => {
    const [a, b] = await Promise.all([api.verify(did), api.verifyReattach(did, sid)]);
    setData(a);
    setTra(b);
  };
  useEffect(() => { load().catch(console.error); }, [did, sid]);
  const save = async () => {
    setMsg(formatResult(await api.setVerify({ 端ID: did, 种类: kind, 投影: proj })));
    await load();
  };
  const topics = tra?.主题对照 || {};
  return (
    <div>
      <h1>互证屏</h1>
      <p className="lead">会话册投影与收条实测对照。二次附着三处同窗对账：裁决、旧主题冲投、新主题冲投。</p>
      <div className="row">
        <label>端ID<input type="number" value={did} onChange={(e) => setDid(+e.target.value || 1)} /></label>
        <label>会话ID<input type="number" value={sid} onChange={(e) => setSid(+e.target.value || 1)} /></label>
        <label>种类<input value={kind} onChange={(e) => setKind(e.target.value)} /></label>
        <label>投影<input value={proj} onChange={(e) => setProj(e.target.value)} style={{ minWidth: 260 }} /></label>
        <button onClick={save}>写投影</button>
        <button className="secondary" onClick={load}>刷新</button>
        <Link className="jump" to="/deliveries">去投递廊</Link>
        <Link className="jump" to="/events">去事件读</Link>
      </div>
      {data && (
        <div className="kpi">
          <div className="cell"><div className="n">{data.在线}</div><div className="l">在线</div></div>
          <div className="cell"><div className="n">{data.在途}</div><div className="l">在途</div></div>
          <div className="cell"><div className="n">{data.收条数}</div><div className="l">收条数</div></div>
          <div className="cell"><div className="n">{data.二次附着口径}</div><div className="l">二次附着口径</div></div>
          <div className="cell"><div className="n" style={{ fontSize: 16 }}>{data.实测}</div><div className="l">实测串</div></div>
        </div>
      )}
      {tra && (
        <div className="panel">
          <h3>二次附着对账 · 会话 {sid}</h3>
          <table>
            <tbody>
              <tr><th>二次附着口径</th><td><span className="tag">{tra.二次附着口径}</span></td></tr>
              <tr><th>当前主题</th><td data-testid="verify-current-topic">{tra.当前主题 || "-"}</td></tr>
              <tr><th>当前触发资格</th><td>{tra.当前触发资格 || "-"}</td></tr>
            </tbody>
          </table>
          <table style={{ marginTop: 10 }}>
            <thead><tr><th>主题</th><th>遗言状态</th><th>触发资格</th><th>投递</th><th>成功收条</th></tr></thead>
            <tbody>
              {Object.values(topics).map((t) => (
                <tr key={t.遗言ID} data-topic={t.主题}>
                  <td>{t.主题}</td><td>{t.遗言状态}</td><td>{t.触发资格}</td>
                  <td>{t.投递.length ? t.投递.map((d) => `${d.id}:${d.state}`).join("，") : "无"}</td>
                  <td>{t.成功收条数}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <table style={{ marginTop: 10 }}>
            <thead><tr><th>裁决</th><th>口径</th><th>旧主题</th><th>新主题</th><th>时间</th></tr></thead>
            <tbody>
              {(tra.裁决列表 || []).map((e) => (
                <tr key={e.id} data-verdict={e.kind}>
                  <td>{e.kind}</td><td>{e.口径}</td><td>{e.旧主题}</td><td>{e.新主题}</td><td>{e.at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>种类</th><th>投影</th><th>时间</th></tr></thead>
          <tbody>
            {(data?.投影列表 || []).map((p) => (
              <tr key={p.id}>
                <td>{p.id}</td><td>{p.kind}</td><td>{p.projection}</td><td>{p.at}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {msg && <div className="msg">{msg}</div>}
    </div>
  );
}
