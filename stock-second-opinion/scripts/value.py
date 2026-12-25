#!/usr/bin/env python3
"""Value per share from inputs.json. Python standard library only. Format: see reference.md."""
import copy, json, os, sys

N = 10  # forecast years
TOP = ("beta", "tax", "shares_m", "net_cash_items", "long_run_growth", "return_on_new_investment", "normal_year", "first_year_cash")
PATH = ("sales", "margin", "net_investment", "multiple")


def beta(d):
    """Published betas are noisy, so pull them a third of the way to 1 (Blume adjustment)."""
    return 1 / 3 + 2 / 3 * d["beta"]


def rate(d):
    ke = d["risk_free"] + beta(d) * d["equity_premium"]
    eq = d["price"] * d["shares_m"] / 1000
    debt = max(d.get("debt", 0), 0)
    kd = d.get("cost_of_debt", d["risk_free"] + 1) * (1 - d["tax"] / 100)
    return (ke * eq + kd * debt) / (eq + debt) / 100


def run(d, p, r=None, boost=1.0):
    """One path. Returns value per share and its parts. boost multiplies profit from the normal year on."""
    r = rate(d) if r is None else r
    g_end = d["long_run_growth"] / 100
    roi = d["return_on_new_investment"] / 100
    sh, left, tax = d["shares_m"], d["first_year_left"], d["tax"] / 100
    sales, margin, inv = list(p["sales"]), list(p["margin"]), list(p["net_investment"])
    k = len(sales)
    g0 = sales[-1] / sales[-2] - 1
    normal = p.get("normal_year", d["normal_year"])
    n = normal - d["first_year"]
    rows = []
    for i in range(N):
        if i < k:
            s, m, ni = sales[i], margin[i] / 100, inv[i]
        else:
            g = g0 + (g_end - g0) * (i - k + 1) / (N - k)
            s, m = rows[-1]["sales"] * (1 + g), margin[-1] / 100
            ni = None
        profit = s * m * (1 - tax if m > 0 else 1) * (boost if i >= n else 1)
        if ni is None:
            ni = max(profit, 0) * g / roi
        t_end = left + i
        t_mid = left / 2 if i == 0 else t_end - 0.5
        cash = (profit - ni) * (left if i == 0 else 1)
        if i == 0 and "first_year_cash" in d:
            cash = d["first_year_cash"]
        rows.append(dict(year=d["first_year"] + i, sales=s, margin=m * 100, profit=profit,
                         net_investment=ni, cash=cash, pv=cash / (1 + r) ** t_mid, t_end=t_end))
    last = rows[-1]
    after = last["profit"] * (1 + g_end) * (1 - g_end / roi) / (r - g_end) / (1 + r) ** last["t_end"]
    net = sum(x["amount"] for x in d["net_cash_items"])
    ps = 1000 / sh
    dcf = (sum(x["pv"] for x in rows) + after + net) * ps
    multiple_part = p["multiple"] * rows[n]["profit"] / (1 + r) ** rows[n]["t_end"] * ps
    cash_part = sum(x["pv"] for x in rows[: n + 1]) * ps
    earn = multiple_part + cash_part + net * ps
    return dict(value=max((dcf + earn) / 2, 0), dcf=dcf, earnings=earn, rows=rows, net_ps=net * ps,
                multiple_part=multiple_part, cash_part=cash_part, normal=rows[n],
                model_multiple=(sum(x["pv"] for x in rows[n + 1:]) + after) * (1 + r) ** rows[n]["t_end"] / rows[n]["profit"] if rows[n]["profit"] > 0 else 0, normal_eps=rows[n]["profit"] * ps,
                later_share=after / (sum(x["pv"] for x in rows) + after) if after else 0)


def shift(p, margin=0, sales=1.0, multiple=1.0):
    q = copy.deepcopy(p)
    q["margin"] = [m + margin for m in q["margin"]]
    q["sales"] = [s * sales for s in q["sales"]]
    q["multiple"] *= multiple
    return q


def problems(d):
    out = []
    for name in ("bear", "base", "bull"):
        p = d["paths"][name]
        k = {len(p["sales"]), len(p["margin"]), len(p["net_investment"])}
        if len(k) != 1 or not 3 <= len(p["sales"]) <= N:
            out.append(f"{name}: sales, margin and net_investment must have the same length, 3 to {N} years")
    if not 0 < d["first_year_left"] <= 1:
        out.append("first_year_left must be between 0 and 1")
    if any(not 0 <= y - d["first_year"] < N for y in [d["normal_year"]] + [p["normal_year"] for p in d["paths"].values() if "normal_year" in p]):
        out.append("normal_year must be inside the ten forecast years")
    if d["return_on_new_investment"] <= d["long_run_growth"]:
        out.append("return_on_new_investment must be above long_run_growth")
    if rate(d) * 100 - d["long_run_growth"] < 2:
        out.append("discount rate must be at least 2 points above long_run_growth")
    return out


def warnings(d, res, r):
    w, p = [], d["paths"]["base"]
    v = [res[k]["value"] for k in ("bear", "base", "bull")]
    if not v[0] < v[1] < v[2]:
        w.append("Values are not in the order bear < base < bull. Check the paths.")
    if d["long_run_growth"] > d["risk_free"]:
        w.append("Long-run growth is above the Treasury yield. No company outgrows the economy forever.")
    if d["return_on_new_investment"] > 25:
        w.append("Return on new investment is above 25%. Give a reason.")
    if d.get("last_sales") and abs(p["sales"][0] / d["last_sales"] - 1) > 0.4:
        w.append("First-year sales differ by more than 40% from last year. Check against company guidance.")
    b = res["base"]
    k = len(p["sales"])
    if k < N and b["rows"][k]["net_investment"] > 1.5 * max(p["net_investment"][-1], 0) and b["rows"][k]["net_investment"] > 0.1 * b["rows"][k]["profit"]:
        w.append("Net investment jumps after your last typed year. Type more years, or check return_on_new_investment.")
    if p["multiple"] > 1.5 * b["model_multiple"]:
        w.append(f"Your multiple of {p['multiple']} is far above the {b['model_multiple']:.1f} that your own cash path implies for that year. The multiple may come from years with lower interest rates, or the beta may be too high. Say which you trust more.")
    if b["later_share"] > 0.75:
        w.append(f"{b['later_share']:.0%} of the cash flow value comes after year ten. Say so in the answer.")
    if max(b["dcf"], b["earnings"]) > 1.5 * max(min(b["dcf"], b["earnings"]), 0.01):
        w.append("The two methods differ by more than half. Explain why, or check the multiple and the normal year.")
    return w


def solve_profit(d, path, r):
    """How many times the base profit, from the normal year on, makes the value equal the price."""
    lo, hi = 0.0, 20.0
    f = lambda x: run(d, path, r, boost=x)["value"]
    if f(lo) >= d["price"]:
        return None
    if f(hi) < d["price"]:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < d["price"] else (lo, mid)
    return hi


def main():
    d = json.load(open(sys.argv[1]))
    bad = problems(d)
    if bad:
        sys.exit("Fix inputs.json:\n- " + "\n- ".join(bad))
    r, price, base = rate(d), d["price"], d["paths"]["base"]
    res = {k: run(d, d["paths"][k], r) for k in ("bear", "base", "bull")}
    gap = lambda v: f"{(v / price - 1) * 100:+.0f}%"
    print(f"{d['company']}: price ${price:,.2f} on {d['price_date']}. Discount rate {r * 100:.1f}% (beta {d['beta']} pulled toward 1 = {beta(d):.2f}).\n")
    print("Net cash, $bn")
    for x in d["net_cash_items"]:
        print(f"  {x['amount']:+9.2f}  {x['item']}")
    print(f"  {sum(x['amount'] for x in d['net_cash_items']):+9.2f}  total = ${res['base']['net_ps']:,.2f} a share\n")
    print("Case   Value a share   vs price   Cash flow method   Earnings method")
    for k, v in res.items():
        print(f"{k:5}  ${v['value']:>10,.2f}   {gap(v['value']):>7}   ${v['dcf']:>13,.2f}   ${v['earnings']:>12,.2f}")
    b = res["base"]
    print(f"\nEarnings method, base: {base['multiple']}x normal profit of ${b['normal_eps']:,.2f} a share in "
          f"{b['normal']['year']}, today ${b['multiple_part']:,.2f}; cash earned until then ${b['cash_part']:,.2f}; "
          f"net cash ${b['net_ps']:,.2f}")
    print(f"Multiple of normal profit that the base cash path itself implies: {b['model_multiple']:.1f}x")
    print("\nBase path, $bn\nYear    Sales  Margin  Profit after tax  Net investment  Cash")
    for x in b["rows"]:
        print(f"{x['year']}  {x['sales']:7.1f}  {x['margin']:5.1f}%  {x['profit']:16.1f}  {x['net_investment']:14.1f}  {x['cash']:5.1f}")
    print("(cash in the first year covers only the part after the balance sheet date)")

    print("\nChange one thing in the base case")
    tests = [("Margin 5 points lower, every year", run(d, shift(base, margin=-5), r)),
             ("Margin 5 points higher, every year", run(d, shift(base, margin=5), r)),
             ("Sales 10% lower, every year", run(d, shift(base, sales=0.9), r)),
             ("Sales 10% higher, every year", run(d, shift(base, sales=1.1), r)),
             ("Multiple a fifth lower", run(d, shift(base, multiple=0.8), r)),
             ("Multiple a fifth higher", run(d, shift(base, multiple=1.2), r)),
             ("Discount rate 1 point lower", run(d, base, r - 0.01)),
             ("Discount rate 1 point higher", run(d, base, r + 0.01))]
    for t in d.get("tests", []):
        extra = set(t) - set(TOP) - set(PATH) - {"label", "path"}
        if extra:
            sys.exit(f"Test '{t['label']}': cannot change {sorted(extra)}")
        p = copy.deepcopy(d["paths"][t.get("path", "base")])
        p.update({k: v for k, v in t.items() if k in PATH})
        e = {**d, **{k: v for k, v in t.items() if k in TOP}}
        if len({len(p["sales"]), len(p["margin"]), len(p["net_investment"])}) != 1:
            sys.exit(f"Test '{t['label']}': sales, margin and net_investment must have the same length")
        tests.append((t["label"], run(e, p, rate(e))))
    for label, v in tests:
        print(f"  ${v['value']:>9,.2f}  {v['value'] - b['value']:+9,.2f}  {label}")

    x = solve_profit(d, base, r)
    n = b["normal"]
    if x is None:
        print("\nWhat the price needs: no profit level explains it. Check the inputs.")
    else:
        print(f"\nWhat the price needs: from {n['year']} on, {x:.2f} times the base profit. That is ${n['profit'] * x:,.1f}bn after tax in "
              f"{n['year']}, not ${n['profit']:,.1f}bn.")
        if n["margin"] * x <= 50:
            print(f"  With base sales the margin would be {n['margin'] * x:.1f}%, not {n['margin']:.1f}%.")
        else:
            print(f"  A better margin alone cannot do that. At a 50% margin, sales would be ${n['sales'] * n['margin'] * x / 50:,.0f}bn, not ${n['sales']:,.0f}bn.")
    w = warnings(d, res, r)
    if w:
        print("\nWarnings\n- " + "\n- ".join(w))
    json.dump({"discount_rate_pct": round(r * 100, 2), "values": {k: round(v["value"], 2) for k, v in res.items()},
               "tests": {l: round(v["value"], 2) for l, v in tests},
               "profit_needed_for_price_vs_base": None if x is None else round(x, 2), "warnings": w},
              open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "result.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
