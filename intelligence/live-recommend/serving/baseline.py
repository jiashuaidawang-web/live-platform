def latest(rooms):
    """按开播时刻倒序，房间号打破平局。"""
    live = (r for r in rooms if r["state"] == "LIVE")
    return sorted(live, key=lambda r: (-r["started_ms"], r["room_id"]))
