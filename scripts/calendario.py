from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen


class ContributionCalendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs and "data-level" in attrs:
            day = date.fromisoformat(attrs["data-date"])
            level = int(attrs["data-level"])
            if level not in range(5):
                raise ValueError(f"Nível inesperado de contribuição em {day}")
            self.days[day] = level


MONTHS = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
COLORS = ("#62544c", "#a48a76", "#dbb89d", "#a14650", "#941e2b")


def public_calendar():
    request = Request(
        "https://github.com/users/Ryanluskas/contributions",
        headers={"User-Agent": "Ryanluskas-profile-calendar", "Accept-Language": "en"},
    )
    with urlopen(request, timeout=30) as response:
        calendar = ContributionCalendar()
        calendar.feed(response.read().decode("utf-8"))

    days = calendar.days
    if not 350 <= len(days) <= 380 or (max(days) - min(days)).days + 1 != len(days):
        raise ValueError("O GitHub não retornou um calendário anual contínuo.")
    return days


def render(days, weeks):
    last_day = max(days)
    first_sunday = last_day - timedelta(days=(last_day.weekday() + 1) % 7, weeks=weeks - 1)
    step, side, margin = 14, 10, 5
    width = margin * 2 + weeks * step
    height = 148
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="titulo">',
        f'<title id="titulo">Contribuições públicas no GitHub nas últimas {weeks} semanas</title>',
        '<g fill="#877766" font-family="Arial, sans-serif" font-size="11">',
    ]
    last_label = None
    last_label_week = -2
    for week in range(weeks):
        label_day = first_sunday + timedelta(weeks=week, days=6)
        if label_day.month != last_label and week - last_label_week >= 2:
            x = margin + week * step
            if x + 21 < width:
                svg.append(f'<text x="{x}" y="14">{MONTHS[label_day.month - 1]}</text>')
                last_label = label_day.month
                last_label_week = week
    svg.append("</g>")

    for day, level in sorted(days.items()):
        delta = (day - first_sunday).days
        if delta < 0 or delta >= weeks * 7:
            continue
        week, weekday = divmod(delta, 7)
        x, y = margin + week * step, 24 + weekday * step
        opacity = ' fill-opacity=".24"' if level == 0 else ""
        svg.append(
            f'<rect x="{x}" y="{y}" width="{side}" height="{side}" rx="2" '
            f'fill="{COLORS[level]}" stroke="#786355" stroke-width=".4"{opacity}>'
            f'<title>{day.isoformat()} · nível {level} de contribuição</title></rect>'
        )

    svg.append('<g fill="#877766" font-family="Arial, sans-serif" font-size="10">')
    svg.append(f'<text x="{width - 133}" y="137">Menos</text>')
    for level, fill in enumerate(COLORS):
        opacity = ' fill-opacity=".24"' if level == 0 else ""
        svg.append(f'<rect x="{width - 97 + 12 * level}" y="129" width="8" height="8" rx="1" fill="{fill}"{opacity}/>')
    svg.append(f'<text x="{width - 34}" y="137">Mais</text></g>')
    svg.append("</svg>")
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    assets = Path(__file__).resolve().parents[1] / "assets" / "gothic"
    days = public_calendar()
    for name, weeks in (("ano", 53), ("mobile", 26)):
        (assets / f"contribuicoes-{name}.svg").write_text(render(days, weeks), encoding="utf-8", newline="\n")
