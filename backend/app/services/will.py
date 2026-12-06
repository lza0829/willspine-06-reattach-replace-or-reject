from __future__ import annotations
from app.db import db
from app.services.common import now, row, rows


def overview(device_id: int = 1) -> dict:
    with db() as conn:
        d = row(conn.execute("SELECT * FROM devices WHERE id=?", (device_id,)).fetchone())
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        online = conn.execute(
            "SELECT COUNT(*) AS c FROM sessions WHERE device_id=? AND state='在线'",
            (device_id,),
        ).fetchone()["c"]
        pending = conn.execute(
            "SELECT COUNT(*) AS c FROM deliveries WHERE device_id=? AND state='待投'",
            (device_id,),
        ).fetchone()["c"]
        wills = conn.execute(
            "SELECT COUNT(*) AS c FROM wills WHERE device_id=? AND state='已附着'",
            (device_id,),
        ).fetchone()["c"]
        return {
            "端": d,
            "规钉": pol,
            "在线会话": online,
            "待投条数": pending,
            "附着遗言": wills,
        }


def list_devices() -> list[dict]:
    with db() as conn:
        return rows(conn.execute("SELECT * FROM devices ORDER BY id").fetchall())


def list_sessions(device_id: int | None = None) -> list[dict]:
    with db() as conn:
        if device_id is None:
            return rows(conn.execute("SELECT * FROM sessions ORDER BY id DESC LIMIT 60").fetchall())
        return rows(
            conn.execute(
                "SELECT * FROM sessions WHERE device_id=? ORDER BY id DESC LIMIT 60",
                (device_id,),
            ).fetchall()
        )


def open_session(device_id: int, client_id: str) -> dict:
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        if pol.get("freeze") == "是":
            return {"结果": "冻结拒开", "说明": "规钉冻结中"}
        cur = conn.execute(
            "INSERT INTO sessions(device_id, client_id, state, attached_will_id, opened_at) VALUES (?,?,?,?,?)",
            (device_id, client_id, "在线", None, now()),
        )
        sid = cur.lastrowid
        conn.execute(
            "INSERT INTO events(device_id, kind, detail, at) VALUES (?,?,?,?)",
            (device_id, "开会话", f"{client_id}#{sid}", now()),
        )
        return row(conn.execute("SELECT * FROM sessions WHERE id=?", (sid,)).fetchone())


def list_wills(device_id: int | None = None, q: str | None = None) -> list[dict]:
    with db() as conn:
        sql = "SELECT * FROM wills"
        cond = []
        args: list = []
        if device_id is not None:
            cond.append("device_id=?")
            args.append(device_id)
        if q:
            cond.append("topic LIKE ?")
            args.append("%" + q + "%")
        if cond:
            sql += " WHERE " + " AND ".join(cond)
        sql += " ORDER BY id DESC LIMIT 60"
        return rows(conn.execute(sql, tuple(args)).fetchall())


def session_wills(session_id: int) -> dict:
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        sess = row(conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone())
        if not sess:
            return {"结果": "无会话", "会话ID": session_id, "口径": _reattach_mode(pol)}
        cur = _current_will(conn, sess)
        hist = rows(
            conn.execute(
                "SELECT * FROM wills WHERE session_id=? ORDER BY id DESC LIMIT 40",
                (session_id,),
            ).fetchall()
        )
        return {
            "结果": "有会话",
            "会话": sess,
            "口径": _reattach_mode(pol),
            "当前遗言": cur,
            "当前主题": cur.get("topic"),
            "当前触发资格": _will_qualification(cur),
            "当前主题正文摘要": _summary(cur.get("payload")),
            "历史列表": hist,
        }


REATTACH_MODES = ("取代", "拒绝")


def _reattach_mode(pol: dict) -> str:
    mode = pol.get("reattach_mode") or "取代"
    return mode if mode in REATTACH_MODES else "取代"


def _current_will(conn, sess: dict) -> dict:
    wid = sess.get("attached_will_id")
    if not wid:
        return {}
    return row(conn.execute("SELECT * FROM wills WHERE id=?", (wid,)).fetchone())


def _summary(text: str | None, limit: int = 48) -> str:
    if not text:
        return ""
    text = str(text)
    return text if len(text) <= limit else text[:limit] + "…"


def _will_qualification(will: dict) -> str:
    if not will:
        return "无遗言"
    st = will.get("state")
    if st == "已附着":
        return "具备触发资格"
    if st == "已取代":
        return "旧主题已失资格"
    if st == "待投":
        return "已触发待投"
    if st == "已投":
        return "已送达"
    return f"不可触发（{st}）"


def _log(conn, device_id: int, kind: str, detail: str) -> None:
    conn.execute(
        "INSERT INTO events(device_id, kind, detail, at) VALUES (?,?,?,?)",
        (device_id, kind, detail, now()),
    )


def _log_reattach(conn, device_id: int, session_id: int, mode: str, verdict: str, old_topic: str, new_topic: str) -> None:
    conn.execute(
        "INSERT INTO reattach_log(device_id, session_id, mode, verdict, old_topic, new_topic, at) VALUES (?,?,?,?,?,?,?)",
        (device_id, session_id, mode, verdict, old_topic or "", new_topic or "", now()),
    )


def precheck_attach(session_id: int) -> dict:
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        mode = _reattach_mode(pol)
        sess = row(conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone())
        if not sess:
            return {"结果": "无会话", "会话ID": session_id, "口径": mode, "二次附着": False}
        cur = _current_will(conn, sess)
        is_re = bool(cur and cur.get("state") == "已附着")
        return {
            "结果": "可附着",
            "会话ID": session_id,
            "客户端号": sess["client_id"],
            "会话状态": sess["state"],
            "口径": mode,
            "二次附着": is_re,
            "当前遗言": cur,
            "当前主题": cur.get("topic"),
            "当前主题摘要": _summary(cur.get("payload")),
            "当前遗言状态": cur.get("state"),
            "当前触发资格": _will_qualification(cur),
        }


def attach_will(session_id: int, topic: str, payload: str, qos: int = 1, retain: str = "否") -> dict:
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        if pol.get("freeze") == "是":
            _log(conn, 1, "附着失败", f"冻结拒附：会话{session_id}主题{topic}")
            return {"结果": "冻结拒附", "说明": "规钉冻结中"}
        sess = row(conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone())
        if not sess:
            return {"结果": "无会话", "说明": f"会话{session_id}不存在"}
        if sess["state"] != "在线":
            _log(
                conn,
                sess["device_id"],
                "附着失败",
                f"普通附着失败：会话{session_id}状态{sess['state']}，主题{topic}未附着",
            )
            return {"结果": "拒附", "说明": "仅在线会话可附着遗言", "会话": sess}
        mode = _reattach_mode(pol)
        old = _current_will(conn, sess)
        is_reattach = bool(old and old.get("state") == "已附着")
        if is_reattach and mode == "拒绝":
            # 拒绝档：不落新遗言、不动旧遗言，只留一条可核失败迹。
            _log(
                conn,
                sess["device_id"],
                "二次附着被拒",
                f"会话{session_id}保留遗言{old['id']}:{old['topic']}；新主题{topic}未附着；口径=拒绝",
            )
            _log_reattach(
                conn, sess["device_id"], session_id, mode, "拒绝不生效", old["topic"], topic
            )
            return {
                "结果": "二次附着被拒",
                "说明": "口径=拒绝：二次附着不生效，旧附着保持触发资格，新主题不形成可冲义务",
                "口径": mode,
                "二次附着": True,
                "提交主题": topic,
                "当前主题": old["topic"],
                "旧遗言": old,
                "会话": sess,
            }
        if is_reattach:
            conn.execute("UPDATE wills SET state=? WHERE id=?", ("已取代", old["id"]))
        cur = conn.execute(
            "INSERT INTO wills(device_id, session_id, topic, payload, qos, retain, state, at) VALUES (?,?,?,?,?,?,?,?)",
            (sess["device_id"], session_id, topic, payload, qos, retain, "已附着", now()),
        )
        wid = cur.lastrowid
        conn.execute("UPDATE sessions SET attached_will_id=? WHERE id=?", (wid, session_id))
        if is_reattach:
            _log(
                conn,
                sess["device_id"],
                "二次附着取代",
                f"会话{session_id}遗言{old['id']}:{old['topic']}→已取代；新遗言{wid}:{topic}；口径=取代",
            )
            _log_reattach(conn, sess["device_id"], session_id, mode, "取代生效", old["topic"], topic)
        else:
            _log(conn, sess["device_id"], "附着", f"会话{session_id}->遗言{wid}:{topic}")
        new_will = row(conn.execute("SELECT * FROM wills WHERE id=?", (wid,)).fetchone())
        out = dict(new_will)
        out.update(
            {
                "结果": "二次附着已取代" if is_reattach else "已附着",
                "口径": mode,
                "二次附着": is_reattach,
                "提交主题": topic,
                "当前主题": topic,
            }
        )
        if is_reattach:
            out["旧遗言"] = row(
                conn.execute("SELECT * FROM wills WHERE id=?", (old["id"],)).fetchone()
            )
        out["会话"] = row(conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone())
        return out


def _trigger_failure(conn, device_id: int, session_id: int, topic: str, reason: str, kind: str = "异常冲投失败") -> dict:
    detail = f"会话{session_id}主题{topic}:{reason}"
    _log(conn, device_id, kind, detail)
    return {
        "结果": "冲不出",
        "原因": reason,
        "说明": f"主题{topic}没有可冲投的触发义务",
        "会话ID": session_id,
        "主题": topic,
        "投递": None,
    }


def mark_offline(session_id: int, abnormal: bool = True, topic: str | None = None) -> dict:
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        if pol.get("freeze") == "是":
            return {"结果": "冻结拒断", "说明": "规钉冻结中"}
        sess = row(conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone())
        if not sess:
            return {"结果": "无会话", "说明": f"会话{session_id}不存在"}
        if topic:
            will = row(
                conn.execute(
                    "SELECT * FROM wills WHERE session_id=? AND topic=? ORDER BY id DESC LIMIT 1",
                    (session_id, topic),
                ).fetchone()
            )
            if not will:
                return _trigger_failure(
                    conn,
                    sess["device_id"],
                    session_id,
                    topic,
                    "该主题未附着，无冲投义务",
                    "异常冲投失败",
                )
            if will["state"] == "已取代":
                return _trigger_failure(
                    conn,
                    sess["device_id"],
                    session_id,
                    topic,
                    "旧主题已失资格（二次附着已取代）",
                    "旧主题已失资格",
                )
            if will["state"] in ("待投", "已投", "已投递"):
                did = row(
                    conn.execute(
                        "SELECT * FROM deliveries WHERE will_id=? ORDER BY id DESC LIMIT 1",
                        (will["id"],),
                    ).fetchone()
                )
                return {
                    "结果": "冲不出",
                    "原因": "该主题已触发过，不重复投递",
                    "会话ID": session_id,
                    "主题": topic,
                    "投递": did,
                    "遗言": will,
                }
            if will["state"] in ("作废", "卸线作废"):
                return _trigger_failure(
                    conn,
                    sess["device_id"],
                    session_id,
                    topic,
                    "该主题遗言已作废",
                    "异常冲投失败",
                )
            if will["id"] != sess.get("attached_will_id"):
                return _trigger_failure(
                    conn,
                    sess["device_id"],
                    session_id,
                    topic,
                    "该主题遗言已被后附着替换",
                    "旧主题已失资格",
                )
            if sess["state"] != "在线":
                return {
                    "结果": "冲不出",
                    "原因": "会话不在线，异常冲投无对象",
                    "会话ID": session_id,
                    "主题": topic,
                    "会话": sess,
                }
        if sess["state"] != "在线":
            return {"结果": "已离线", "会话": sess}
        reason = "异常断开" if abnormal else "主动卸线"
        conn.execute(
            "UPDATE sessions SET state=?, closed_at=? WHERE id=?",
            ("离线", now(), session_id),
        )
        delivery = None
        if abnormal and pol.get("auto_fire") == "是" and sess.get("attached_will_id"):
            will = row(
                conn.execute("SELECT * FROM wills WHERE id=?", (sess["attached_will_id"],)).fetchone()
            )
            if will and will["state"] == "已附着":
                cur = conn.execute(
                    "INSERT INTO deliveries(will_id, session_id, device_id, topic, payload, state, reason, at) VALUES (?,?,?,?,?,?,?,?)",
                    (
                        will["id"],
                        session_id,
                        sess["device_id"],
                        will["topic"],
                        will["payload"],
                        "待投",
                        reason,
                        now(),
                    ),
                )
                did = cur.lastrowid
                conn.execute(
                    "UPDATE wills SET state=? WHERE id=?",
                    ("待投", will["id"]),
                )
                delivery = row(conn.execute("SELECT * FROM deliveries WHERE id=?", (did,)).fetchone())
        elif not abnormal and sess.get("attached_will_id"):
            conn.execute(
                "UPDATE wills SET state=? WHERE id=?",
                ("卸线作废", sess["attached_will_id"]),
            )
        conn.execute(
            "INSERT INTO events(device_id, kind, detail, at) VALUES (?,?,?,?)",
            (sess["device_id"], "离线", f"会话{session_id}:{reason}", now()),
        )
        sess2 = row(conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone())
        out = {"结果": "已离线", "会话": sess2, "投递": delivery, "原因": reason}
        if delivery:
            out["主题"] = delivery["topic"]
            out["触发主题"] = delivery["topic"]
        elif topic:
            out["主题"] = topic
        return out


def list_deliveries(device_id: int | None = None, q: str | None = None) -> list[dict]:
    with db() as conn:
        sql = """
            SELECT d.*, w.state AS will_state
            FROM deliveries d LEFT JOIN wills w ON w.id = d.will_id
        """
        cond = []
        args: list = []
        if device_id is not None:
            cond.append("d.device_id=?")
            args.append(device_id)
        if q:
            cond.append("d.topic LIKE ?")
            args.append("%" + q + "%")
        if cond:
            sql += " WHERE " + " AND ".join(cond)
        sql += " ORDER BY d.id DESC LIMIT 80"
        return rows(conn.execute(sql, tuple(args)).fetchall())


def flush_delivery(delivery_id: int) -> dict:
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        if pol.get("freeze") == "是":
            return {"结果": "冻结拒投", "说明": "规钉冻结中"}
        d = row(conn.execute("SELECT * FROM deliveries WHERE id=?", (delivery_id,)).fetchone())
        if not d:
            return {"结果": "无投递", "说明": f"投递{delivery_id}不存在"}
        if d["state"] != "待投":
            return {"结果": "不可投", "投递": d}
        will = row(conn.execute("SELECT * FROM wills WHERE id=?", (d["will_id"],)).fetchone())
        if will and will.get("state") == "已取代":
            _log(
                conn,
                d["device_id"],
                "旧主题已失资格",
                f"冲投{delivery_id}主题{d['topic']}被拒：遗言{d['will_id']}已被二次附着取代",
            )
            return {
                "结果": "冲不出",
                "原因": "旧主题已失资格（二次附着已取代）",
                "投递": d,
                "主题": d["topic"],
            }
        conn.execute("UPDATE deliveries SET state=? WHERE id=?", ("已投", delivery_id))
        conn.execute(
            "UPDATE wills SET state=? WHERE id=?",
            ("已投", d["will_id"]),
        )
        cur = conn.execute(
            "INSERT INTO receipts(delivery_id, code, detail, at) VALUES (?,?,?,?)",
            (delivery_id, "OK", f"主题{d['topic']}", now()),
        )
        rid = cur.lastrowid
        _log(conn, d["device_id"], "投递", f"投递{delivery_id}->收条{rid}")
        return {
            "结果": "已投",
            "投递": row(conn.execute("SELECT * FROM deliveries WHERE id=?", (delivery_id,)).fetchone()),
            "收条": row(conn.execute("SELECT * FROM receipts WHERE id=?", (rid,)).fetchone()),
            "主题": d["topic"],
        }


def void_delivery(delivery_id: int, reason: str = "作废") -> dict:
    with db() as conn:
        d = row(conn.execute("SELECT * FROM deliveries WHERE id=?", (delivery_id,)).fetchone())
        if not d:
            return {"结果": "无投递"}
        if d["state"] not in ("待投", "半投"):
            return {"结果": "不可作废", "投递": d}
        conn.execute(
            "UPDATE deliveries SET state=?, reason=? WHERE id=?",
            ("作废", reason, delivery_id),
        )
        conn.execute("UPDATE wills SET state=? WHERE id=?", ("作废", d["will_id"]))
        conn.execute(
            "INSERT INTO events(device_id, kind, detail, at) VALUES (?,?,?,?)",
            (d["device_id"], "作废投递", f"投递{delivery_id}:{reason}", now()),
        )
        return {
            "结果": "已作废",
            "投递": row(conn.execute("SELECT * FROM deliveries WHERE id=?", (delivery_id,)).fetchone()),
        }


def list_receipts(device_id: int | None = None) -> list[dict]:
    with db() as conn:
        if device_id is None:
            return rows(
                conn.execute(
                    """
                    SELECT r.*, d.topic AS topic FROM receipts r
                    JOIN deliveries d ON d.id = r.delivery_id
                    ORDER BY r.id DESC LIMIT 80
                    """
                ).fetchall()
            )
        return rows(
            conn.execute(
                """
                SELECT r.*, d.topic AS topic FROM receipts r
                JOIN deliveries d ON d.id = r.delivery_id
                WHERE d.device_id=?
                ORDER BY r.id DESC LIMIT 80
                """,
                (device_id,),
            ).fetchall()
        )


def reconnect(session_id: int, new_client_id: str | None = None) -> dict:
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        if pol.get("freeze") == "是":
            return {"结果": "冻结拒连", "说明": "规钉冻结中"}
        sess = row(conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone())
        if not sess:
            return {"结果": "无会话"}
        void_flag = pol.get("void_on_reconnect") == "是"
        pending = rows(
            conn.execute(
                "SELECT * FROM deliveries WHERE session_id=? AND state='待投'",
                (session_id,),
            ).fetchall()
        )
        actions = []
        if void_flag:
            for p in pending:
                conn.execute(
                    "UPDATE deliveries SET state=?, reason=? WHERE id=?",
                    ("作废", "重连作废", p["id"]),
                )
                conn.execute("UPDATE wills SET state=? WHERE id=?", ("作废", p["will_id"]))
                actions.append({"投递ID": p["id"], "动作": "作废"})
        else:
            for p in pending:
                actions.append({"投递ID": p["id"], "动作": "仍待投"})
        cid = new_client_id or sess["client_id"]
        cur = conn.execute(
            "INSERT INTO sessions(device_id, client_id, state, attached_will_id, opened_at) VALUES (?,?,?,?,?)",
            (sess["device_id"], cid, "在线", None, now()),
        )
        new_sid = cur.lastrowid
        conn.execute(
            "INSERT INTO events(device_id, kind, detail, at) VALUES (?,?,?,?)",
            (
                sess["device_id"],
                "重连",
                f"旧{session_id}->新{new_sid};void={void_flag};pending={len(pending)}",
                now(),
            ),
        )
        return {
            "结果": "已重连",
            "旧会话": session_id,
            "新会话": row(conn.execute("SELECT * FROM sessions WHERE id=?", (new_sid,)).fetchone()),
            "规钉作废": "是" if void_flag else "否",
            "待投处置": actions,
        }


def get_policy() -> dict:
    with db() as conn:
        return row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())


def set_policy(**kwargs) -> dict:
    allowed = {"ttl_sec", "auto_fire", "void_on_reconnect", "freeze", "reattach_mode"}
    fields = {k: v for k, v in kwargs.items() if k in allowed and v is not None}
    if "reattach_mode" in fields and fields["reattach_mode"] not in REATTACH_MODES:
        return {
            "结果": "拒存",
            "说明": f"二次附着口径只能是 {'/'.join(REATTACH_MODES)}",
            "规钉": get_policy(),
        }
    if not fields:
        return get_policy()
    sets = ", ".join(f"{k}=?" for k in fields)
    with db() as conn:
        conn.execute(f"UPDATE policy SET {sets} WHERE id=1", tuple(fields.values()))
        _log(conn, 1, "规钉", str(fields))
        return row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())


def list_inflight(device_id: int | None = None) -> list[dict]:
    with db() as conn:
        if device_id is None:
            return rows(conn.execute("SELECT * FROM inflight ORDER BY id DESC LIMIT 40").fetchall())
        return rows(
            conn.execute(
                """
                SELECT i.* FROM inflight i
                JOIN sessions s ON s.id = i.session_id
                WHERE s.device_id=?
                ORDER BY i.id DESC LIMIT 40
                """,
                (device_id,),
            ).fetchall()
        )


def half_start(session_id: int, kind: str = "投递") -> dict:
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        if pol.get("freeze") == "是":
            return {"结果": "冻结拒半投", "说明": "规钉冻结中"}
        sess = row(conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone())
        if not sess:
            return {"结果": "无会话"}
        snap = f"ttl={pol['ttl_sec']};auto={pol['auto_fire']};void={pol['void_on_reconnect']}"
        pending = row(
            conn.execute(
                "SELECT * FROM deliveries WHERE session_id=? AND state='待投' ORDER BY id LIMIT 1",
                (session_id,),
            ).fetchone()
        )
        target = f"delivery:{pending['id']}" if pending else f"session:{session_id}"
        if pending:
            conn.execute("UPDATE deliveries SET state=? WHERE id=?", ("半投", pending["id"]))
        cur = conn.execute(
            "INSERT INTO inflight(session_id, kind, target, state, policy_snap, at) VALUES (?,?,?,?,?,?)",
            (session_id, kind, target, "进行中", snap, now()),
        )
        hid = cur.lastrowid
        conn.execute(
            "INSERT INTO events(device_id, kind, detail, at) VALUES (?,?,?,?)",
            (sess["device_id"], "半投起", f"inflight{hid}:{target}", now()),
        )
        return row(conn.execute("SELECT * FROM inflight WHERE id=?", (hid,)).fetchone())


def half_finish(inflight_id: int, success: bool = True) -> dict:
    with db() as conn:
        inf = row(conn.execute("SELECT * FROM inflight WHERE id=?", (inflight_id,)).fetchone())
        if not inf:
            return {"结果": "无半投"}
        if inf["state"] != "进行中":
            return {"结果": "不可收", "半投": inf}
        sess = row(conn.execute("SELECT * FROM sessions WHERE id=?", (inf["session_id"],)).fetchone())
        new_state = "完成" if success else "失败回退"
        conn.execute("UPDATE inflight SET state=? WHERE id=?", (new_state, inflight_id))
        if inf["target"].startswith("delivery:"):
            did = int(inf["target"].split(":")[1])
            if success:
                conn.execute("UPDATE deliveries SET state=? WHERE id=?", ("已投", did))
                d = row(conn.execute("SELECT * FROM deliveries WHERE id=?", (did,)).fetchone())
                if d:
                    conn.execute("UPDATE wills SET state=? WHERE id=?", ("已投", d["will_id"]))
                    conn.execute(
                        "INSERT INTO receipts(delivery_id, code, detail, at) VALUES (?,?,?,?)",
                        (did, "OK", "半投收口", now()),
                    )
            else:
                conn.execute("UPDATE deliveries SET state=? WHERE id=?", ("待投", did))
        conn.execute(
            "INSERT INTO events(device_id, kind, detail, at) VALUES (?,?,?,?)",
            (sess["device_id"] if sess else 1, "半投收", f"inflight{inflight_id}:{new_state}", now()),
        )
        return {
            "结果": new_state,
            "半投": row(conn.execute("SELECT * FROM inflight WHERE id=?", (inflight_id,)).fetchone()),
        }


def list_events(device_id: int | None = None) -> list[dict]:
    with db() as conn:
        if device_id is None:
            return rows(conn.execute("SELECT * FROM events ORDER BY id DESC LIMIT 100").fetchall())
        return rows(
            conn.execute(
                "SELECT * FROM events WHERE device_id=? ORDER BY id DESC LIMIT 100",
                (device_id,),
            ).fetchall()
        )


def get_verify(device_id: int = 1) -> dict:
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        proj = rows(
            conn.execute(
                "SELECT * FROM verify_proj WHERE device_id=? ORDER BY id DESC LIMIT 20",
                (device_id,),
            ).fetchall()
        )
        online = conn.execute(
            "SELECT COUNT(*) AS c FROM sessions WHERE device_id=? AND state='在线'",
            (device_id,),
        ).fetchone()["c"]
        pending = conn.execute(
            "SELECT COUNT(*) AS c FROM deliveries WHERE device_id=? AND state IN ('待投','半投')",
            (device_id,),
        ).fetchone()["c"]
        receipts = conn.execute(
            """
            SELECT COUNT(*) AS c FROM receipts r
            JOIN deliveries d ON d.id = r.delivery_id
            WHERE d.device_id=?
            """,
            (device_id,),
        ).fetchone()["c"]
        measured = f"在线{online}/在途{pending}/收条{receipts}"
        return {
            "投影列表": proj,
            "实测": measured,
            "在线": online,
            "在途": pending,
            "收条数": receipts,
            "规钉": pol,
            "二次附着口径": _reattach_mode(pol),
        }


def set_verify(device_id: int, kind: str, projection: str) -> dict:
    with db() as conn:
        cur = conn.execute(
            "INSERT INTO verify_proj(device_id, kind, projection, at) VALUES (?,?,?,?)",
            (device_id, kind, projection, now()),
        )
        vid = cur.lastrowid
        conn.execute(
            "INSERT INTO events(device_id, kind, detail, at) VALUES (?,?,?,?)",
            (device_id, "互证投影", f"{kind}:{projection}", now()),
        )
        return row(conn.execute("SELECT * FROM verify_proj WHERE id=?", (vid,)).fetchone())


def get_verify_reattach(device_id: int = 1, session_id: int = 3) -> dict:
    """二次附着三处同窗对账：裁决 / 旧主题冲投 / 新主题冲投。"""
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        sess = row(conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone())
        if not sess:
            return {"结果": "无会话", "会话ID": session_id, "二次附着口径": _reattach_mode(pol)}
        cur = _current_will(conn, sess)
        hist = rows(
            conn.execute(
                "SELECT * FROM wills WHERE session_id=? ORDER BY id DESC LIMIT 40",
                (session_id,),
            ).fetchall()
        )
        verdicts = rows(
            conn.execute(
                "SELECT * FROM reattach_log WHERE device_id=? AND session_id=? ORDER BY id DESC LIMIT 10",
                (device_id, session_id),
            ).fetchall()
        )
        topics = {}
        for w in hist:
            ds = rows(
                conn.execute(
                    "SELECT * FROM deliveries WHERE will_id=? ORDER BY id DESC LIMIT 5",
                    (w["id"],),
                ).fetchall()
            )
            rs = []
            for d in ds:
                rs.extend(
                    rows(
                        conn.execute(
                            "SELECT * FROM receipts WHERE delivery_id=? ORDER BY id DESC LIMIT 5",
                            (d["id"],),
                        ).fetchall()
                    )
                )
            topics[w["topic"]] = {
                "遗言ID": w["id"],
                "主题": w["topic"],
                "遗言状态": w["state"],
                "触发资格": _will_qualification(w),
                "投递": ds,
                "收条": rs,
                "成功收条数": len([r for r in rs if r["code"] == "OK"]),
            }
        return {
            "结果": "有会话",
            "会话": sess,
            "二次附着口径": _reattach_mode(pol),
            "当前主题": cur.get("topic"),
            "当前遗言状态": cur.get("state"),
            "当前触发资格": _will_qualification(cur),
            "裁决列表": [
                {
                    "id": v["id"],
                    "kind": v["verdict"],
                    "口径": v["mode"],
                    "旧主题": v["old_topic"],
                    "新主题": v["new_topic"],
                    "at": v["at"],
                    "detail": f"{v['mode']}：{v['old_topic']} → {v['new_topic']}（{v['verdict']}）",
                }
                for v in verdicts
            ],
            "主题对照": topics,
            "实测": f"当前{cur.get('topic') or '-'}·{_will_qualification(cur)}",
        }
