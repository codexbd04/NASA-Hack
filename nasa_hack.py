import math
import os
import select
import shutil
import sys
import termios
import time
import tty

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
BG_BLACK = "\033[40m"

BOX_COLORS = [
    "\033[92m",
    "\033[96m",
    "\033[95m",
    "\033[93m",
    "\033[91m",
    "\033[94m",
    "\033[36m",
    "\033[33m",
    "\033[32m",
    "\033[35m",
    "\033[34m",
    "\033[31m",
]

RAINBOW = [
    "\033[91m", "\033[93m", "\033[92m", "\033[96m", "\033[94m", "\033[95m"
]

HEX_POOL = "0123456789ABCDEF"
ALIEN_POOL = "◈◇⟐⟑⟡⟜⟝⟞⟟✦✧✶✷⌖⌬"
WAVE_POOL = "▁▂▃▄▅▆▇█"
BRANCHES = ["main", "net-sec", "xeno-link", "root-core", "cipher-ops", "onion-gw"]

MODULES = [
    {"num": 1,  "code": "01", "logo": "[#]", "title": "HEX BUS",     "task": "LIVE RAM STREAM"},
    {"num": 2,  "code": "02", "logo": "[~]", "title": "NET RADAR",   "task": "PORT & NODE SCAN"},
    {"num": 3,  "code": "03", "logo": "[◈]", "title": "XENO LINK",   "task": "ALIEN GLYPH SYNC"},
    {"num": 4,  "code": "04", "logo": "[*]", "title": "CIPHER",      "task": "KEY DECRYPT LOOP"},
    {"num": 5,  "code": "05", "logo": "[>]", "title": "ONION NET",   "task": "RELAY TUNNELING"},
    {"num": 6,  "code": "06", "logo": "[=]", "title": "PULSE WAVE",  "task": "SIGNAL SPECTRUM"},
    {"num": 7,  "code": "07", "logo": "[+]", "title": "SYS CORE",    "task": "CPU & THREAD LOAD"},
    {"num": 8,  "code": "08", "logo": "[!]", "title": "FIREWALL",    "task": "PACKET GUARDING"},
    {"num": 9,  "code": "09", "logo": "[%]", "title": "DNS TRACE",   "task": "RESOLVER QUERY"},
    {"num": 10, "code": "10", "logo": "[@]", "title": "MEM MAP",     "task": "SECTOR ALLOCATION"},
    {"num": 11, "code": "11", "logo": "[&]", "title": "UPLINK",      "task": "SATELLITE SYNC"},
    {"num": 12, "code": "12", "logo": "[/]", "title": "KERNEL",      "task": "SYSCALL MONITOR"},
]


def read_input_bytes():
    data = b""
    while select.select([sys.stdin], [], [], 0)[0]:
        chunk = os.read(sys.stdin.fileno(), 64)
        if not chunk:
            break
        data += chunk
    return data


def get_box_color(idx, color_shift, rainbow_mode, tick):
    if rainbow_mode:
        return RAINBOW[(idx + tick // 2) % len(RAINBOW)]
    return BOX_COLORS[(idx + color_shift) % len(BOX_COLORS)]


def fit_plain(text, width):
    if width <= 0:
        return ""
    if len(text) > width:
        return text[:width]
    return text.ljust(width)


def sharp_border(inner_w, bc, fill_ch="-"):
    w = max(1, inner_w)
    return f"{RESET}{BG_BLACK}{BOLD}{bc}+{fill_ch * w}+{RESET}"


def build_module_anim(mod_idx, inner_w, body_h, tick, col_main):
    rows_out = []
    for r in range(body_h):
        if mod_idx == 0:
            addr = f"{((r * 16 + tick * 8) & 0xFFFF):04X}:"
            rem = max(0, inner_w - len(addr) - 1)
            pairs = rem // 3
            hexs = " ".join(
                f"{HEX_POOL[(r * 5 + i + tick) % 16]}{HEX_POOL[(r * 9 + i * 3 + tick * 2) % 16]}"
                for i in range(pairs)
            )
            plain = fit_plain(f"{addr} {hexs}", inner_w)

        elif mod_idx == 1:
            sweep = ["|", "/", "-", "\\"][(tick + r) % 4]
            port = 1024 + ((r * 173 + tick * 37) % 64000)
            st = ["OPEN", "ACK", "SYN", "LOCK"][(r + tick // 2) % 4]
            plain = fit_plain(f"{sweep} 10.{r % 255}.{(tick + r * 3) % 255}:{port} {st}", inner_w)

        elif mod_idx == 2:
            chars = []
            for i in range(inner_w):
                w = math.sin(i * 0.55 + tick * 0.35 + r * 0.8) + math.cos(i * 0.25 - tick * 0.2)
                if w > 0.72:
                    chars.append(ALIEN_POOL[(i + r + tick) % len(ALIEN_POOL)])
                elif w < -0.72:
                    chars.append("◈")
                else:
                    chars.append("·" if (i + r + tick) % 4 == 0 else " ")
            plain = fit_plain("".join(chars), inner_w)

        elif mod_idx == 3:
            key_id = f"K{(r + tick // 5) % 99:02d}"
            rem = max(0, inner_w - len(key_id) - 2)
            stream = "".join(
                HEX_POOL[(r * 7 + i * 2 + tick) % 16] if (i + tick + r) % 3 != 0 else "*"
                for i in range(rem)
            )
            plain = fit_plain(f"{key_id}>{stream}", inner_w)

        elif mod_idx == 4:
            pct = ((r * 19 + tick * 8) % 95) + 5
            tag = f"R{(r % 9) + 1} "
            tail = f" {pct:2d}%"
            bw = max(1, inner_w - len(tag) - len(tail) - 2)
            fl = int((pct / 100.0) * bw)
            plain = fit_plain(f"{tag}[{'#' * fl}{'-' * max(0, bw - fl)}]{tail}", inner_w)

        elif mod_idx == 5:
            chars = []
            for i in range(inner_w):
                lvl = int(((math.sin(i * 0.5 + tick * 0.3 + r) + 1.0) * 0.5) * (len(WAVE_POOL) - 1))
                if (body_h - 1 - r) <= max(1, (lvl * body_h // len(WAVE_POOL))):
                    chars.append(WAVE_POOL[lvl])
                else:
                    chars.append(" ")
            plain = fit_plain("".join(chars), inner_w)

        elif mod_idx == 6:
            load = ((r * 23 + tick * 6) % 92) + 8
            pulse_ch = ["+", "x", "#", "~"][(tick + r) % 4]
            bar_w = max(1, inner_w - 8)
            fl = int((load / 100.0) * bar_w)
            plain = fit_plain(f"T{r + 1} {pulse_ch * fl}{'.' * max(0, bar_w - fl)} {load:2d}%", inner_w)

        elif mod_idx == 7:
            pkt = f"0x{((r * 2654435761 + tick * 997) & 0xFFFF):04X}"
            verdict = ["PASS", "SHLD", "DROP", "AUTH"][(r * 3 + tick) % 4]
            guard = "<" if (tick + r) % 2 == 0 else ">"
            plain = fit_plain(f"{guard} {pkt} [{verdict}]", inner_w)

        elif mod_idx == 8:
            dom = ["ns1.bd", "cdn.io", "net.org", "sys.gov"][(r + tick // 3) % 4]
            ms = 4 + ((r * 13 + tick * 5) % 85)
            plain = fit_plain(f"QRY {dom} -> {ms}ms", inner_w)

        elif mod_idx == 9:
            sec = ((r * 31 + tick * 4) & 0xFF)
            state_c = ["#", "+", ".", "*"][(r + tick + sec) % 4]
            plain = fit_plain(f"S{sec:02X}: {state_c * max(1, min(inner_w - 5, 8))}", inner_w)

        elif mod_idx == 10:
            freq = 120.0 + ((r * 7.5 + tick * 1.3) % 80.0)
            arrow = "^" if (tick + r) % 2 == 0 else "v"
            plain = fit_plain(f"SAT-{r + 1:02d} {freq:5.1f}M {arrow}", inner_w)

        else:
            call = ["read()", "mmap()", "poll()", "ioctl"][(r + tick) % 4]
            code = 200 + ((r * 7 + tick) % 55)
            plain = fit_plain(f"#{code} {call} OK", inner_w)

        styled = []
        for idx, ch in enumerate(plain):
            if ch == " ":
                styled.append(f"{RESET}{BG_BLACK} ")
            elif ch in ("#", "*", "!", ">", "<", "◈", "◇", "⟐", "✦", "^", "v") or ch in WAVE_POOL:
                styled.append(f"{RESET}{BG_BLACK}{BOLD}\033[97m{ch}")
            else:
                wt = BOLD if (idx + tick + r) % 5 == 0 else DIM
                styled.append(f"{RESET}{BG_BLACK}{wt}{col_main}{ch}")
        rows_out.append("".join(styled) + RESET)

    return rows_out


def build_module_box(mod, mod_idx, w_total, h_total, col_main, tick, focused):
    inner_w = max(6, w_total - 2)
    b_col = "\033[97m" if focused else col_main
    top_b = sharp_border(inner_w, b_col, "-")
    bot_b = sharp_border(inner_w, b_col, "-")
    sep_b = sharp_border(inner_w, b_col, "-")

    def wrap(inner_s):
        return (
            f"{RESET}{BG_BLACK}{BOLD}{b_col}|{RESET}"
            f"{BG_BLACK}{inner_s}{RESET}"
            f"{BG_BLACK}{BOLD}{b_col}|{RESET}"
        )

    hdr_plain = fit_plain(f"[{mod['code']}]{mod['logo']} {mod['title']}", inner_w)
    task_plain = fit_plain(f" {mod['task']}", inner_w)

    hdr_s = "".join(
        f"{RESET}{BG_BLACK}{BOLD}\033[97m{ch}" if i < 4 else f"{RESET}{BG_BLACK}{BOLD}{col_main}{ch}"
        for i, ch in enumerate(hdr_plain)
    ) + RESET
    task_s = f"{RESET}{BG_BLACK}{DIM}\033[97m{task_plain}{RESET}"

    lines = [
        top_b,
        wrap(hdr_s),
        wrap(task_s),
        sep_b,
    ]

    anim_h = max(1, h_total - 5)
    for al in build_module_anim(mod_idx, inner_w, anim_h, tick, col_main):
        lines.append(wrap(al))

    lines.append(bot_b)
    return lines[:h_total]


def build_center_nethunter_box(w_total, h_total, cmd_buf, branch_idx, preview_mod, color_shift, rainbow_mode, tick):
    inner_w = max(8, w_total - 2)
    c1 = get_box_color(0, color_shift, rainbow_mode, tick)
    c2 = get_box_color(1, color_shift, rainbow_mode, tick)
    c3 = get_box_color(3, color_shift, rainbow_mode, tick)

    top_b = sharp_border(inner_w, c2, "-")
    bot_b = sharp_border(inner_w, c1, "-")
    sep_b = sharp_border(inner_w, c2, "=")

    def wrap(inner_s, bc):
        return (
            f"{RESET}{BG_BLACK}{BOLD}{bc}|{RESET}"
            f"{BG_BLACK}{inner_s}{RESET}"
            f"{RESET}{BG_BLACK}{BOLD}{bc}|{RESET}"
        )

    banners = [
        "<< Codex BD >>",
        "[#] Codex BD [#]",
        "◈ Codex BD ◈",
        "** Codex BD **",
    ]
    raw_banner = banners[(tick // 4) % len(banners)]
    banner_p = raw_banner[:inner_w].center(inner_w)

    sub_raw = f"[{preview_mod['code']}] Codex BD" if preview_mod is not None else "Codex BD"
    sub_p = sub_raw[:inner_w].center(inner_w)

    lines = [
        top_b,
        wrap(f"{RESET}{BG_BLACK}{BOLD}\033[97m{banner_p}{RESET}", c2),
        wrap(f"{RESET}{BG_BLACK}{BOLD}{c3}{sub_p}{RESET}", c2),
        sep_b,
    ]

    mid_rows = max(2, h_total - 7)
    for r in range(mid_rows):
        wave_chars = []
        pos = (tick + r * 3) % max(1, inner_w)
        for i in range(inner_w):
            if i == pos:
                wave_chars.append("#")
            elif abs(i - pos) == 1:
                wave_chars.append("+")
            elif (i + r + tick) % 9 == 0:
                wave_chars.append(ALIEN_POOL[(i + r + tick) % len(ALIEN_POOL)])
            elif (r + tick + i) % 11 == 0:
                wave_chars.append(HEX_POOL[(r * 3 + i + tick) % 16])
            else:
                wave_chars.append("-" if r % 2 == 0 else "·")
        row_p = fit_plain("".join(wave_chars), inner_w)
        row_s = []
        for idx, ch in enumerate(row_p):
            if ch in ("#", "+"):
                row_s.append(f"{RESET}{BG_BLACK}{BOLD}\033[97m{ch}")
            elif ch in ALIEN_POOL:
                row_s.append(f"{RESET}{BG_BLACK}{BOLD}{c3}{ch}")
            else:
                row_s.append(f"{RESET}{BG_BLACK}{DIM}{c1 if idx % 2 == 0 else c2}{ch}")
        lines.append(wrap("".join(row_s) + RESET, c1 if r >= mid_rows // 2 else c2))

    # Compact Kali NetHunter shell: only Codex BD + NetHunter logo inside prompt
    nh_logo = "☠" if (tick // 4) % 2 == 0 else "🐉"
    hunter_hdr = fit_plain(f"┌──(Codex BD {nh_logo})", inner_w)

    cursor = "_" if (tick // 3) % 2 == 0 else " "
    prompt_head = "└─# "
    max_t = max(1, inner_w - len(prompt_head) - 1)
    shown = cmd_buf[-max_t:]
    cmd_line_p = fit_plain(f"{prompt_head}{shown}{cursor}", inner_w)
    cmd_line_s = "".join(
        f"{RESET}{BG_BLACK}{BOLD}{c3}{ch}" if i < len(prompt_head) else f"{RESET}{BG_BLACK}{BOLD}\033[97m{ch}"
        for i, ch in enumerate(cmd_line_p)
    ) + RESET

    lines.append(wrap(f"{RESET}{BG_BLACK}{BOLD}{c2}{hunter_hdr}{RESET}", c3))
    lines.append(wrap(cmd_line_s, c3))
    lines.append(bot_b)
    return lines[:h_total]


def execute_user_command(raw_cmd, state):
    cmd = raw_cmd.strip()
    if not cmd:
        return True

    low = cmd.lower()
    if low in ("exit", "quit"):
        return False

    if cmd == "00":
        state["preview_idx"] = None
        return True

    if cmd.isdigit():
        num = int(cmd)
        if 1 <= num <= len(MODULES):
            state["preview_idx"] = num - 1
            return True
        return True

    parts = cmd.split()
    verb = parts[0].lower()

    if verb in ("branch", "br"):
        state["branch_idx"] = (state["branch_idx"] + 1) % len(BRANCHES)
    elif verb == "theme":
        if not state["rainbow_mode"] and state["color_shift"] == len(BOX_COLORS) - 1:
            state["rainbow_mode"] = True
            state["color_shift"] = 0
        elif state["rainbow_mode"]:
            state["rainbow_mode"] = False
            state["color_shift"] = 0
        else:
            state["color_shift"] = (state["color_shift"] + 1) % len(BOX_COLORS)

    return True


def run_codexbd_deck_v8():
    state = {
        "preview_idx": None,
        "branch_idx": 0,
        "color_shift": 0,
        "rainbow_mode": False,
        "cmd_buf": "",
    }
    tick = 0

    fd = sys.stdin.fileno()
    old_attr = termios.tcgetattr(fd)

    sys.stdout.write("\033[?25l\033[?7l\033[2J\033[H")
    sys.stdout.flush()

    try:
        tty.setcbreak(fd)
        cols, rows = shutil.get_terminal_size((80, 24))
        cols = max(36, cols)
        rows = max(18, rows - 1)

        running = True
        while running:
            raw_bytes = read_input_bytes()
            if raw_bytes:
                i = 0
                while i < len(raw_bytes):
                    b = raw_bytes[i]
                    if b == 3:
                        running = False
                        break
                    elif b in (10, 13):
                        running = execute_user_command(state["cmd_buf"], state)
                        state["cmd_buf"] = ""
                        sys.stdout.write("\033[2J")
                    elif b in (8, 127):
                        state["cmd_buf"] = state["cmd_buf"][:-1]
                    elif b == 27:
                        while i + 1 < len(raw_bytes) and raw_bytes[i + 1] not in (10, 13, 3, 8, 127, 27):
                            i += 1
                    elif 32 <= b <= 126:
                        if len(state["cmd_buf"]) < 120:
                            state["cmd_buf"] += chr(b)
                    i += 1

            if not running:
                break

            new_cols, new_rows = shutil.get_terminal_size((cols, rows))
            new_cols = max(36, new_cols)
            new_rows = max(18, new_rows - 1)
            if new_cols != cols or new_rows != rows:
                cols, rows = new_cols, new_rows
                sys.stdout.write("\033[2J")

            top_c = get_box_color(0, state["color_shift"], state["rainbow_mode"], tick)
            logos = ["<< Codex BD >>", "[#] Codex BD [#]", "◈ Codex BD ◈"]
            brand_top = logos[(tick // 5) % len(logos)]
            top_line = fit_plain(f"{brand_top} | 01-12 00 branch theme", cols)
            out = [
                f"\033[1;1H{RESET}{BG_BLACK}{BOLD}{top_c}{top_line}{RESET}"
            ]

            body_top = 2
            body_bot = rows - 1
            avail_h = max(8, body_bot - body_top + 1)
            p_idx = state["preview_idx"]
            preview_mod = MODULES[p_idx] if p_idx is not None else None

            if p_idx is not None:
                box_w = max(24, min(cols - 2, 54))
                box_left = max(1, (cols - box_w) // 2 + 1)
                c_main = get_box_color(p_idx, state["color_shift"], state["rainbow_mode"], tick)

                cmd_h = max(8, min(11, avail_h // 2))
                mod_h = max(6, avail_h - cmd_h)

                m_lines = build_module_box(MODULES[p_idx], p_idx, box_w, mod_h, c_main, tick, True)
                blank_b = f"{RESET}{BG_BLACK}{' ' * box_w}{RESET}"
                for r_off, ml in enumerate(m_lines):
                    rp = body_top + r_off
                    if body_top <= rp <= body_bot:
                        out.append(f"\033[{rp};{box_left}H{blank_b}\033[{rp};{box_left}H{ml}")

                cmd_top = body_top + len(m_lines)
                c_lines = build_center_nethunter_box(
                    box_w, cmd_h, state["cmd_buf"], state["branch_idx"],
                    preview_mod, state["color_shift"], state["rainbow_mode"], tick
                )
                for r_off, cl in enumerate(c_lines):
                    rp = cmd_top + r_off
                    if body_top <= rp <= body_bot:
                        out.append(f"\033[{rp};{box_left}H{blank_b}\033[{rp};{box_left}H{cl}")

            elif cols >= 54 and avail_h >= 12:
                side_w = max(13, min(20, (cols - 16) // 2))
                mid_w = max(14, cols - (side_w * 2) - 2)
                left_c = 1
                mid_c = left_c + side_w + 1
                right_c = mid_c + mid_w + 1

                left_indices = [0, 2, 4, 6, 8, 10]
                right_indices = [1, 3, 5, 7, 9, 11]
                each_h = max(4, avail_h // 6)
                rem_h = avail_h - (each_h * 6)

                cur_y = body_top
                for idx_pos, m_idx in enumerate(left_indices):
                    bh = each_h + (1 if idx_pos < rem_h else 0)
                    c_main = get_box_color(m_idx, state["color_shift"], state["rainbow_mode"], tick)
                    b_lines = build_module_box(MODULES[m_idx], m_idx, side_w, bh, c_main, tick, False)
                    blank_s = f"{RESET}{BG_BLACK}{' ' * side_w}{RESET}"
                    for r_off, bl in enumerate(b_lines):
                        rp = cur_y + r_off
                        if body_top <= rp <= body_bot:
                            out.append(f"\033[{rp};{left_c}H{blank_s}\033[{rp};{left_c}H{bl}")
                    cur_y += bh

                cur_y = body_top
                for idx_pos, m_idx in enumerate(right_indices):
                    bh = each_h + (1 if idx_pos < rem_h else 0)
                    c_main = get_box_color(m_idx, state["color_shift"], state["rainbow_mode"], tick)
                    b_lines = build_module_box(MODULES[m_idx], m_idx, side_w, bh, c_main, tick, False)
                    blank_s = f"{RESET}{BG_BLACK}{' ' * side_w}{RESET}"
                    for r_off, bl in enumerate(b_lines):
                        rp = cur_y + r_off
                        if body_top <= rp <= body_bot:
                            out.append(f"\033[{rp};{right_c}H{blank_s}\033[{rp};{right_c}H{bl}")
                    cur_y += bh

                cmd_h = min(avail_h, max(10, int(avail_h * 0.84)))
                cmd_top = body_top + (avail_h - cmd_h) // 2
                c_lines = build_center_nethunter_box(
                    mid_w, cmd_h, state["cmd_buf"], state["branch_idx"],
                    None, state["color_shift"], state["rainbow_mode"], tick
                )
                blank_m = f"{RESET}{BG_BLACK}{' ' * mid_w}{RESET}"
                for r_off, cl in enumerate(c_lines):
                    rp = cmd_top + r_off
                    if body_top <= rp <= body_bot:
                        out.append(f"\033[{rp};{mid_c}H{blank_m}\033[{rp};{mid_c}H{cl}")

            else:
                box_w = max(24, min(cols - 2, 44))
                box_left = max(1, (cols - box_w) // 2 + 1)
                cmd_h = max(8, avail_h // 2)
                c_lines = build_center_nethunter_box(
                    box_w, cmd_h, state["cmd_buf"], state["branch_idx"],
                    None, state["color_shift"], state["rainbow_mode"], tick
                )
                blank_b = f"{RESET}{BG_BLACK}{' ' * box_w}{RESET}"
                for r_off, cl in enumerate(c_lines):
                    rp = body_top + r_off
                    if body_top <= rp <= body_bot:
                        out.append(f"\033[{rp};{box_left}H{blank_b}\033[{rp};{box_left}H{cl}")

                mod_top = body_top + len(c_lines)
                mod_h = max(5, body_bot - mod_top + 1)
                c_main = get_box_color(0, state["color_shift"], state["rainbow_mode"], tick)
                m_lines = build_module_box(MODULES[0], 0, box_w, mod_h, c_main, tick, True)
                for r_off, ml in enumerate(m_lines):
                    rp = mod_top + r_off
                    if body_top <= rp <= body_bot:
                        out.append(f"\033[{rp};{box_left}H{blank_b}\033[{rp};{box_left}H{ml}")

            br_name = BRANCHES[state["branch_idx"] % len(BRANCHES)]
            if preview_mod is not None:
                f_col = get_box_color(p_idx, state["color_shift"], state["rainbow_mode"], tick)
                foot_plain = fit_plain(
                    f" Codex BD | [{preview_mod['code']}] {preview_mod['title']} | br:{br_name} | 00=ALL",
                    cols,
                )
            else:
                f_col = get_box_color(0, state["color_shift"], state["rainbow_mode"], tick)
                foot_plain = fit_plain(
                    f" Codex BD | br:{br_name} | 01-12:BOX | 00:ALL | branch | theme | exit",
                    cols,
                )

            out.append(f"\033[{rows};1H{RESET}{BG_BLACK}{BOLD}{f_col}{foot_plain}{RESET}")

            sys.stdout.write("".join(out))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.05)

    except KeyboardInterrupt:
        pass
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_attr)
        sys.stdout.write("\033[?7h\033[0m\033[?25h\033[2J\033[H")
        sys.stdout.flush()
        print("\033[92m[OK] Codex BD\033[0m")


if __name__ == "__main__":
    run_codexbd_deck_v8()
