"""Human-readable recommendation text (FR-09, SRS 6.3). Uses actual metrics only."""
from __future__ import annotations

CURRENCY_SYMBOLS = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£"}


def money(value, currency):
    sym = CURRENCY_SYMBOLS.get(currency, currency + " ")
    value = float(value)
    return f"{sym}{value:,.0f}" if value.is_integer() else f"{sym}{value:,.2f}"


def _plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def _join(items):
    if len(items) <= 1:
        return "".join(items)
    if len(items) == 2:
        return " and ".join(items)
    return ", ".join(items[:-1]) + ", and " + items[-1]


def explain(ranked, priority):
    top = ranked.iloc[0]
    cur = top["currency"]
    name = f"Route {top['route_id']} ({top['route_name']})"
    t, c, n = top["travel_time_min"], top["cost"], int(top["transfers"])
    min_t, min_c, min_n = ranked["travel_time_min"].min(), ranked["cost"].min(), int(ranked["transfers"].min())

    def lead(col, minimum, phrase):
        tied = (ranked[col] == minimum).sum() > 1
        return f"is tied for the {phrase}" if tied else f"has the {phrase}"

    rest = []
    if priority == "Fastest":
        adv = f"It {lead('travel_time_min', min_t, 'shortest estimated travel time')} at {t:g} minutes"
        rest = [f"costs {money(c, cur)}", f"requires {_plural(n, 'transfer')}"]
    elif priority == "Cheapest":
        adv = f"It {lead('cost', min_c, 'lowest estimated fare')} at {money(c, cur)}"
        rest = [f"takes {t:g} minutes", f"requires {_plural(n, 'transfer')}"]
    else:
        adv = f"It {lead('transfers', min_n, 'fewest transfers')} with {_plural(n, 'transfer')}"
        rest = [f"takes {t:g} minutes", f"costs {money(c, cur)}"]

    text = f"{name} is recommended for {priority}. {adv}, {_join(rest)}."

    trade = []
    if t > min_t:
        trade.append(f"takes {t - min_t:g} minutes longer than the fastest option")
    if c > min_c:
        trade.append(f"costs {money(c - min_c, cur)} more than the cheapest option")
    if n > min_n:
        trade.append(f"has {_plural(n - min_n, 'more transfer')} than the option with the fewest transfers")
    if trade:
        text += " Trade-offs: it " + "; it ".join(trade) + "."
    else:
        text += " On this sample data it is also at least as good as every other route on time, cost, and transfers."

    if len(ranked) > 1:
        r2 = ranked.iloc[1]
        gap = r2["score"] - top["score"]
        text += (
            f" Runner-up: Route {r2['route_id']} ({r2['route_name']}), "
            f"{gap:.3f} score points behind (lower score is better)."
        )
    return text
