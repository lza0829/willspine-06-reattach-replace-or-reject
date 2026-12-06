import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api, currentDeviceId, querySessionId } from "../api";
import { formatResult } from "../format";

export default function Attach() {
  const [sid, setSid] = useState(querySessionId(currentDeviceId() === 2 ? 4 : 3));
  const [topic, setTopic] = useState("old/topic");
  const [payload, setPayload] = useState("旧附着正文：甲会话离线后要投出的第一段遗言。");
  const [qos, setQos] = useState(1);
  const [retain, setRetain] = useState("否");
  const [msg, setMsg] = useState("");
  const [pre, setPre] = useState(null);
  const [pending, setPending] = useState(null);
  const [inputEcho, setInputEcho] = useState("");
  const topicRef = useRef(null);

  const loadPre = async () => setPre(await api.attachPrecheck(sid));
  useEffect(() => { loadPre().catch(console.error); }, [sid]);

  const readInput = () => {
    const v = topicRef.current ? topicRef.current.value : topic;
    setInputEcho(v);
    return v;
  };

  const submit = async (value) => {
    setPending(null);
    setMsg(formatResult(await api.attach({
      会话ID: sid, 主题: value, 载荷: payload, QoS: qos, 保留: retain,
    })));
    await loadPre();
  };

  const go = async () => {
    // 提交前再读一遍输入框，防止粘贴的斜杠主题被截断
    const value = readInput();
    if (!value) {
      setMsg("主题为空，未提交");
      return;
    }
    if (pre && pre.二次附着) {
      setPending({ 主题: value, 旧主题: pre.当前主题 || "", 旧摘要: pre.当前主题摘要 || "", 口径: pre.口径 });
      return;
    }
    await submit(value);
  };

  return (
    <div>
      <h1>附着条</h1>
      <p className="lead">给在线会话钉一条遗言主题与载荷。只有在线会话允许附着。已有附着的会话再次附着按规钉「二次附着口径」裁决：取代则新主题生效、旧主题失资格；拒绝则提交失败、旧主题保持。</p>
      <div className="row">
        <label>会话ID<input type="number" value={sid} onChange={(e) => setSid(+e.target.value || 1)} /></label>
        <label>主题<input ref={topicRef} value={topic} onChange={(e) => { setTopic(e.target.value); setInputEcho(e.target.value); }} placeholder="new/topic" data-testid="topic-input" /></label>
        <label>载荷<input value={payload} onChange={(e) => setPayload(e.target.value)} /></label>
        <label>QoS<input type="number" value={qos} onChange={(e) => setQos(+e.target.value || 0)} /></label>
        <label>保留
          <select value={retain} onChange={(e) => setRetain(e.target.value)}>
            <option value="否">否</option>
            <option value="是">是</option>
          </select>
        </label>
        <button onClick={go}>附着</button>
        <button className="secondary" onClick={() => { readInput(); loadPre(); }}>读取当前</button>
        <Link className="jump" to="/wills">去遗言格</Link>
        <Link className="jump" to="/deliveries">去投递廊</Link>
      </div>
      {pre && (
        <div className="panel">
          <table>
            <tbody>
              <tr><th>会话</th><td>{pre.会话ID} · {pre.客户端号 || "-"} · {pre.会话状态 || "-"}</td></tr>
              <tr><th>二次附着口径</th><td><span className="tag">{pre.口径}</span></td></tr>
              <tr><th>当前主题（旁读）</th><td data-testid="current-topic">{pre.当前主题 || "-"}</td></tr>
              <tr><th>当前正文摘要</th><td data-testid="current-summary">{pre.当前主题摘要 || "-"}</td></tr>
              <tr><th>当前触发资格</th><td>{pre.当前触发资格}</td></tr>
              <tr><th>是否二次附着</th><td>{pre.二次附着 ? "是" : "否"}</td></tr>
              <tr><th>输入框回读（提交前）</th><td data-testid="input-echo">{inputEcho || "-"}</td></tr>
            </tbody>
          </table>
        </div>
      )}
      {pending && (
        <div className="panel confirm">
          <h3>二次附着确认</h3>
          <p>口径：<span className="tag">{pending.口径}</span></p>
          <p>旧主题 <b>{pending.旧主题}</b>（{pending.旧摘要}）→ 新主题 <b>{pending.主题}</b></p>
          <p className="lead">取代：新主题生效，旧主题失去触发资格。拒绝：本次提交失败，旧主题保持触发资格。未确认即退出，旧主题冲投资格保持提交前状态。</p>
          <div className="row">
            <button onClick={() => submit(pending.主题)} data-testid="confirm-attach">确认提交</button>
            <button className="secondary" onClick={() => { setPending(null); setMsg("已取消，未提交"); }} data-testid="cancel-attach">取消退出</button>
          </div>
        </div>
      )}
      {msg && <div className="msg" data-testid="attach-msg">{msg}</div>}
    </div>
  );
}
