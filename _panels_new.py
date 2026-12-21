def owner_panel_text(d: dict) -> str:
    fbs = d.get("firebases", [])
    owners = d.get("owners", [])
    admins = d.get("admins", [])
    users = d.get("users", {})
    stats = d.get("stats", {})
    resellers = d.get("resellers", {})
    mode = "🟢 𝐅𝐑𝐄𝐄 𝐀𝐋𝐋" if d.get("free_mode") else "🔒 𝐏𝐀𝐈𝐃 𝐀𝐂𝐂𝐄𝐒𝐒"
    fj = d.get("force_join", {})
    fj_status = "🟢 𝐀𝐂𝐓𝐈𝐕𝐄" if fj.get("enabled") else "🔴 𝐎𝐅𝐅"
    active_sessions = len([s for s in USER_SESSIONS.values() if s.task and not s.task.done()])
    scan_info = get_scan_status()
    online_devs = len(get_cached_devices())
    user_access = d.get("user_access", {})
    now_ts = int(time.time())
    active_access_count = sum(1 for exp in user_access.values() if exp > now_ts)

    return (
        f"💣 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b>  {ui_spark()}\n"
        "<code>╭──────────────────────────╮</code>\n"
        "<code>│</code> 👑 <b>𝗠𝗔𝗜𝗡𝗙𝗥𝗔𝗠𝗘 — 𝗢𝗪𝗡𝗘𝗥 𝗥𝗢𝗢𝗠</b>\n"
        "<code>╰──────────────────────────╯</code>\n"
        f"\n⚡ <b>𝗟𝗜𝗩𝗘 𝗘𝗡𝗚𝗜𝗡𝗘</b>\n"
        f"  ▪ <b>Mode</b>    ▸ 🟢 𝗛𝗬𝗣𝗘𝗥 𝟭𝟱𝟬𝟬𝘅\n"
        f"  ▪ <b>Devices</b> ▸ <b>{online_devs:,}</b> 🟢  |  🔥 <b>{len(fbs):,}</b> DBs\n"
        f"  ▪ <b>Blasts</b>  ▸ <b>{active_sessions}</b> LIVE\n"
        f"\n👑 <b>𝗧𝗘𝗔𝗠</b>\n"
        f"  ▪ <b>Owners</b>  ▸ <b>{len(owners)}</b> / 6\n"
        f"  ▪ <b>Admins</b>  ▸ <b>{len(admins)}</b>\n"
        f"  ▪ <b>Users</b>   ▸ <b>{len(users):,}</b>  |  ⏳ <b>{active_access_count}</b> paid\n"
        f"  ▪ <b>Resell</b>  ▸ <b>{len(resellers)}</b> bots\n"
        f"\n📊 <b>𝗙𝗜𝗥𝗘 𝗦𝗧𝗔𝗧𝗦</b>\n"
        f"  ▪ <b>Delivered</b> ▸ <b>{stats.get('total_sent', 0):,}</b> ✅\n"
        f"  ▪ <b>Failed</b>    ▸ <b>{stats.get('total_failed', 0):,}</b> ❌\n"
        f"\n⚙️ <b>𝗦𝗪𝗜𝗧𝗖𝗛𝗘𝗦</b>\n"
        f"  ▪ <b>Access</b>  ▸ {mode}\n"
        f"  ▪ <b>F-Join</b>  ▸ {fj_status}\n"
        f"  ▪ <b>Scanner</b> ▸ {scan_info}\n"
        "<code>────────────────────────────</code>\n"
        "<i>👇 Control room se option uthao</i>"
    )

def admin_panel_text(d: dict) -> str:
    users = d.get("users", {})
    stats = d.get("stats", {})
    banned = d.get("banned", [])
    mode = "🟢 𝐅𝐑𝐄𝐄 𝐀𝐋𝐋" if d.get("free_mode") else "🔒 𝐏𝐀𝐈𝐃 𝐀𝐂𝐂𝐄𝐒𝐒"
    active_sessions = len([s for s in USER_SESSIONS.values() if s.task and not s.task.done()])
    scan_info = get_scan_status()
    user_access = d.get("user_access", {})
    now_ts = int(time.time())
    active_access_count = sum(1 for exp in user_access.values() if exp > now_ts)

    return (
        f"🛡 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b>  {ui_spark()}\n"
        "<code>╭──────────────────────────╮</code>\n"
        "<code>│</code> 🎖 <b>𝗢𝗣𝗘𝗥𝗔𝗧𝗢𝗥 𝗖𝗢𝗡𝗦𝗢𝗟𝗘</b>\n"
        "<code>╰──────────────────────────╯</code>\n"
        f"\n⚡ <b>𝗨𝗡𝗜𝗧 𝗦𝗧𝗔𝗧𝗨𝗦</b>\n"
        f"  ▪ <b>Blasts</b>  ▸ <b>{active_sessions}</b> LIVE\n"
        f"  ▪ <b>Devices</b> ▸ <b>{len(get_cached_devices()):,}</b> 🟢\n"
        f"  ▪ <b>Scanner</b> ▸ {scan_info}\n"
        f"\n👥 <b>𝗧𝗘𝗔𝗠 𝗦𝗧𝗔𝗧𝗦</b>\n"
        f"  ▪ <b>Users</b>   ▸ <b>{len(users):,}</b>\n"
        f"  ▪ <b>Paid</b>    ▸ <b>{active_access_count}</b> active\n"
        f"  ▪ <b>Banned</b>  ▸ <b>{len(banned)}</b> 🚫\n"
        f"\n📊 <b>𝗙𝗜𝗥𝗘 𝗦𝗧𝗔𝗧𝗦</b>\n"
        f"  ▪ <b>Delivered</b> ▸ <b>{stats.get('total_sent', 0):,}</b> ✅\n"
        f"  ▪ <b>Failed</b>    ▸ <b>{stats.get('total_failed', 0):,}</b> ❌\n"
        f"  ▪ <b>Firebase</b>  ▸ <b>{len(d.get('firebases', [])):,}</b> DBs 🔥\n"
        f"  ▪ <b>Mode</b>      ▸ {mode}\n"
        "<code>────────────────────────────</code>\n"
        "<i>👇 Panel se command chuno</i>"
    )

def user_home_text(uid: int, d: dict) -> str:
    udata = d["users"].get(str(uid), {})
    fbs = d.get("firebases", [])
    credits = udata.get("credits", 0)
    scan_info = get_scan_status()
    online_devs = len(get_cached_devices())
    exp = get_user_expiry(uid, d)
    now_ts = int(time.time())
    if is_admin(uid, d):
        exp_info = "♛ 𝗟𝗜𝗙𝗘𝗧𝗜𝗠𝗘 (𝗔𝗗𝗠𝗜𝗡) ♛"
    elif exp > now_ts:
        exp_info = f"🟢 {fmt_duration_left(exp)}"
    elif exp > 0:
        exp_info = "🔴 𝗘𝗫𝗣𝗜𝗥𝗘𝗗"
    elif d.get("free_mode"):
        exp_info = "🎁 𝗙𝗥𝗘𝗘 𝗠𝗢𝗗𝗘"
    else:
        exp_info = "🔒 𝗡𝗢 𝗔𝗖𝗖𝗘𝗦𝗦"

    return (
        f"💣 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b>  {ui_spark()}\n"
        "<code>╭──────────────────────────╮</code>\n"
        "<code>│</code> 👤 <b>𝗠𝗬 𝗔𝗥𝗦𝗘𝗡𝗔𝗟</b>\n"
        "<code>╰──────────────────────────╯</code>\n"
        f"\n🆔 <b>ID</b> ▸ <code>{uid}</code>\n"
        f"👑 <b>Rank</b> ▸ {role_tag(uid, d)}\n"
        f"⏳ <b>Access</b> ▸ <b>{exp_info}</b>\n"
        f"💰 <b>Credits</b> ▸ <b>{credits:,}</b>\n"
        f"🔢 <b>Uses</b> ▸ <b>{udata.get('uses', 0):,}</b> SMS\n"
        f"\n🌐 <b>𝗛𝗬𝗣𝗘𝗥 𝗘𝗡𝗚𝗜𝗡𝗘</b>\n"
        f"  ▪ <b>Devices</b> ▸ <b>{online_devs:,}</b> 🟢\n"
        f"  ▪ <b>DBs</b>     ▸ <b>{len(fbs):,}</b> 🔥\n"
        f"  ▪ <b>Bulk Cap</b>▸ <b>{MAX_BULK_NUMBERS:,}</b> numbers\n"
        f"  ▪ <b>Scanner</b> ▸ {scan_info}\n"
        f"  ▪ <b>Status</b>  ▸ 🟢 𝗢𝗡𝗟𝗜𝗡𝗘 &amp; 𝗔𝗥𝗠𝗘𝗗\n"
        "<code>────────────────────────────</code>\n"
        "<i>👇 Apna blast launch karo</i>"
    )
 launch karo</i>"
    )
