"""Fetch real GitHub streak stats and render a matching obsidian SVG card."""

import datetime as dt
import html
import json
import pathlib
import urllib.request

USER = "subarnomondal"
API_URL = f"https://github-readme-streak-stats.herokuapp.com/?user={USER}&type=json"
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "streak.svg"


def fmt_date(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return d.strftime("%b ") + str(d.day) + f", {d.year}"


def fmt_range(start: str, end: str) -> str:
    if start == end:
        return fmt_date(start)
    s, e = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    s_txt = s.strftime("%b ") + str(s.day) + (f", {s.year}" if s.year != e.year else "")
    return f"{s_txt} – {fmt_date(end)}"


def render(data: dict) -> str:
    total = int(data["totalContributions"])
    first = fmt_date(data["firstContribution"])
    cur = data["currentStreak"]
    lng = data["longestStreak"]
    cur_len = int(cur["length"])
    lng_len = int(lng["length"])

    cur_range = fmt_range(cur["start"], cur["end"]) if cur_len > 0 else "No active streak"
    lng_range = fmt_range(lng["start"], lng["end"]) if lng_len > 0 else "—"

    # Subtle progress bar showing current streak relative to personal best
    bar_w = 240
    ratio = min(1.0, cur_len / lng_len) if lng_len > 0 else 0.0
    fill_w = max(8, round(bar_w * ratio)) if cur_len > 0 else 0
    day_word = "DAY" if cur_len == 1 else "DAYS"
    lng_word = "DAY BEST" if lng_len == 1 else "DAYS BEST"

    esc_total = html.escape(f"{total:,}")
    esc_first = html.escape(f"{first} – Present")
    esc_cur_range = html.escape(cur_range)
    esc_lng_range = html.escape(lng_range)
    aria = html.escape(
        f"GitHub streak for {USER}: {total} total contributions, "
        f"{cur_len}-day current streak, {lng_len}-day longest streak."
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 156" width="820" height="156" role="img" aria-label="{aria}">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#11161f"/>
      <stop offset="50%" stop-color="#0d1117"/>
      <stop offset="100%" stop-color="#10151e"/>
    </linearGradient>
    <linearGradient id="rail" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0"/>
      <stop offset="40%" stop-color="#38bdf8" stop-opacity="0.95"/>
      <stop offset="70%" stop-color="#818cf8" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="#34d399" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="55%" stop-color="#818cf8"/>
      <stop offset="100%" stop-color="#34d399"/>
    </linearGradient>
    <linearGradient id="flameGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="55%" stop-color="#38bdf8"/>
      <stop offset="100%" stop-color="#818cf8"/>
    </linearGradient>
    <filter id="glow" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="2.2" result="b"/>
      <feMerge>
        <feMergeNode in="b"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="cardClip">
      <rect x="1" y="1" width="818" height="154" rx="12" ry="12"/>
    </clipPath>
    <style>
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace; }}
      .spin {{ transform-origin: 410px 68px; }}
      .pulse-ring {{ transform-origin: 410px 68px; }}
      @media (prefers-reduced-motion: no-preference) {{
        .rail-top {{ animation: sweepR 4.6s linear infinite; }}
        .rail-bot {{ animation: sweepL 5.4s linear infinite; }}
        .spin {{ animation: rotateCW 16s linear infinite; }}
        .pulse-ring {{ animation: ping 2.6s ease-out infinite; }}
        .flame {{ animation: flicker 2.2s ease-in-out infinite; }}
      }}
      @keyframes sweepR {{ from {{ transform: translateX(-260px); }} to {{ transform: translateX(820px); }} }}
      @keyframes sweepL {{ from {{ transform: translateX(820px); }} to {{ transform: translateX(-260px); }} }}
      @keyframes rotateCW {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
      @keyframes ping {{ 0% {{ transform: scale(1); opacity: 0.65; }} 100% {{ transform: scale(1.24); opacity: 0; }} }}
      @keyframes flicker {{ 0%, 100% {{ opacity: 0.88; }} 50% {{ opacity: 1; }} }}
    </style>
  </defs>

  <g clip-path="url(#cardClip)">
    <rect x="0" y="0" width="820" height="156" fill="url(#bg)"/>

    <!-- Sweeping top & bottom glowing rails -->
    <rect x="0" y="0" width="820" height="2" fill="#1f2937" opacity="0.5"/>
    <rect class="rail-top" x="0" y="0" width="260" height="2" fill="url(#rail)"/>
    <rect class="rail-bot" x="0" y="154" width="260" height="2" fill="url(#rail)" opacity="0.8"/>

    <!-- Column dividers -->
    <line x1="268" y1="26" x2="268" y2="130" stroke="#21262d" stroke-width="1"/>
    <line x1="552" y1="26" x2="552" y2="130" stroke="#21262d" stroke-width="1"/>

    <!-- Left: Total Contributions -->
    <text x="134" y="42" text-anchor="middle" class="mono" font-size="10.5" font-weight="600" letter-spacing="1.2" fill="#8b949e">TOTAL CONTRIBUTIONS</text>
    <text x="134" y="88" text-anchor="middle" class="sans" font-size="40" font-weight="700" fill="#e6edf3">{esc_total}</text>
    <text x="134" y="114" text-anchor="middle" class="mono" font-size="11" fill="#6e7681">{esc_first}</text>

    <!-- Center: Current Daily Streak -->
    <circle class="pulse-ring" cx="410" cy="68" r="44" fill="none" stroke="#38bdf8" stroke-width="1.2" opacity="0"/>
    <circle cx="410" cy="68" r="44" fill="#0d1722" stroke="#1f2f42" stroke-width="1.2"/>
    <circle class="spin" cx="410" cy="68" r="44" fill="none" stroke="url(#ringGrad)" stroke-width="2.4" stroke-dasharray="14 8" stroke-linecap="round"/>

    <!-- Flame badge centered above ring -->
    <circle cx="410" cy="24" r="10" fill="#0d1117"/>
    <path class="flame" d="M410 14c1.2 2.8 4.6 4.7 4.6 8.3a4.6 4.6 0 0 1-9.2 0c0-1.9.8-3.5 1.9-4.7-.1 1.3.4 2.1 1.1 2.5-.1-2.1.4-4.2 1.6-6.1Z" fill="url(#flameGrad)" filter="url(#glow)"/>

    <text x="410" y="76" text-anchor="middle" class="sans" font-size="36" font-weight="700" fill="#f0f6fc">{cur_len}</text>
    <text x="410" y="94" text-anchor="middle" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.4" fill="#38bdf8">{day_word}</text>

    <text x="410" y="128" text-anchor="middle" class="mono" font-size="10.5" fill="#8b949e">CURRENT STREAK &#183; {esc_cur_range}</text>

    <!-- Progress bar vs personal best -->
    <rect x="290" y="138" width="{bar_w}" height="3" rx="1.5" fill="#1f2937"/>
    <rect x="290" y="138" width="{fill_w}" height="3" rx="1.5" fill="url(#ringGrad)"/>

    <!-- Right: Longest Streak -->
    <text x="686" y="42" text-anchor="middle" class="mono" font-size="10.5" font-weight="600" letter-spacing="1.2" fill="#8b949e">LONGEST STREAK</text>
    <text x="686" y="88" text-anchor="middle" class="sans" font-size="40" font-weight="700" fill="#a5b4fc">{lng_len}</text>
    <text x="686" y="114" text-anchor="middle" class="mono" font-size="11" fill="#6e7681">{lng_word} &#183; {esc_lng_range}</text>
  </g>

  <rect x="1" y="1" width="818" height="154" rx="12" ry="12" fill="none" stroke="#30363d" stroke-width="1"/>
</svg>
"""


def main() -> None:
    req = urllib.request.Request(API_URL, headers={"User-Agent": "subarnomondal-streak-updater"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    for key in ("totalContributions", "firstContribution", "currentStreak", "longestStreak"):
        assert key in data, f"Missing expected key: {key}"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(data), encoding="utf-8")
    print(
        f"Updated {OUT} ({OUT.stat().st_size} B) — "
        f"total={data['totalContributions']}, current={data['currentStreak']['length']}, "
        f"longest={data['longestStreak']['length']}"
    )


if __name__ == "__main__":
    main()
