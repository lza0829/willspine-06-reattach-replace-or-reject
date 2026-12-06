import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, currentDeviceId, switchDevice } from "../api";

export default function Devices() {
  const [list, setList] = useState([]);
  const [active, setActive] = useState(currentDeviceId());
  const load = async () => setList((await api.devices()).列表 || []);
  useEffect(() => { load().catch(console.error); }, []);
  const use = (id) => { switchDevice(id); setActive(id); };
  return (
    <div>
      <h1>端签页</h1>
      <p className="lead">边端登记。会话、遗言、投递都挂在端下面。切换端签后，其余页面默认读该端。</p>
      <div className="row">
        <label>当前端签<input value={active} readOnly /></label>
        <button className="secondary" onClick={load}>刷新</button>
        <Link className="jump" to="/wills">去遗言格</Link>
        <Link className="jump" to="/verify">去互证屏</Link>
      </div>
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>名称</th><th>站点</th><th>启用</th><th>操作</th></tr></thead>
          <tbody>
            {list.map((d) => (
              <tr key={d.id}>
                <td>{d.id}</td><td>{d.name}</td><td>{d.site}</td><td>{d.active}</td>
                <td>
                  <button
                    className={d.id === active ? "" : "secondary"}
                    onClick={() => use(d.id)}
                    data-testid={`switch-device-${d.id}`}
                  >
                    {d.id === active ? "当前" : "切到此端"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
