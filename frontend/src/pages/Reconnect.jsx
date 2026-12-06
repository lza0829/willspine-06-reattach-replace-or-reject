import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api";
import { formatResult } from "../format";

export default function Reconnect() {
  const nav = useNavigate();
  const [sid, setSid] = useState(3);
  const [ncid, setNcid] = useState("cli-re-01");
  const [msg, setMsg] = useState("");
  const [newSid, setNewSid] = useState(null);
  const go = async () => {
    const r = await api.reconnect({ 会话ID: sid, 新客户端号: ncid || null });
    setMsg(formatResult(r));
    setNewSid(r?.新会话?.id ?? null);
  };
  const back = () => nav(`/attach?会话ID=${newSid}`);
  return (
    <div>
      <h1>重连口</h1>
      <p className="lead">旧会话离线后重新拉起。规钉若开「重连作废」，待投遗言会被废掉；否则仍待投。会话身份不换，也不新开同端在线会话。</p>
      <div className="row">
        <label>旧会话ID<input type="number" value={sid} onChange={(e) => setSid(+e.target.value || 1)} /></label>
        <label>新客户端号<input value={ncid} onChange={(e) => setNcid(e.target.value)} /></label>
        <button onClick={go}>重连</button>
        {newSid != null && (
          <Link className="jump" to={`/attach?会话ID=${newSid}`}>回附着条续附着</Link>
        )}
        <Link className="jump" to="/wills">去遗言格</Link>
      </div>
      {msg && <div className="msg">{msg}</div>}
    </div>
  );
}
