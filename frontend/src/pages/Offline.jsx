import React, { useState } from "react";
import { Link } from "react-router-dom";
import { api, currentDeviceId, querySessionId } from "../api";
import { formatResult } from "../format";

export default function Offline() {
  const [sid, setSid] = useState(querySessionId(currentDeviceId() === 2 ? 4 : 3));
  const [topic, setTopic] = useState("old/topic");
  const [abn, setAbn] = useState("是");
  const [msg, setMsg] = useState("");
  const go = async () => {
    setMsg(formatResult(await api.offline({ 会话ID: sid, 异常: abn === "是", 主题: topic || null })));
  };
  return (
    <div>
      <h1>离线槌</h1>
      <p className="lead">标记会话离线。异常断开且规钉允许自动投递时，只把该会话当前所挂、且具触发资格的遗言推进投递廊。指定主题时按主题核触发资格：旧主题已失资格则冲不出并留下可核事件。</p>
      <div className="row">
        <label>会话ID<input type="number" value={sid} onChange={(e) => setSid(+e.target.value || 1)} /></label>
        <label>主题<input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="按主题试冲" data-testid="offline-topic" /></label>
        <label>异常断开
          <select value={abn} onChange={(e) => setAbn(e.target.value)}>
            <option value="是">是</option>
            <option value="否">否（主动卸线）</option>
          </select>
        </label>
        <button onClick={go}>打离线</button>
        <Link className="jump" to="/deliveries">去投递廊</Link>
        <Link className="jump" to="/wills">去遗言格</Link>
      </div>
      {msg && <div className="msg" data-testid="offline-msg">{msg}</div>}
    </div>
  );
}
