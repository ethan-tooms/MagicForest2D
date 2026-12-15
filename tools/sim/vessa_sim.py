"""G-4 queue item 14: a multiweek economy comparison with and without Vessa's diversion (a test harness: report only,
no tuning). Wraps the G-2/G-3 economy sim (economy_sim.py) and reads the same game/data/economy.json.

    python tools/sim/vessa_sim.py

Model, on top of economy_sim's careful player (G-3 rules on):
- Vessa arrives 7 nights after Ivette (the sim's "met" night). Her reputation starts at rep_start and grows
  rep_growth_week each full week; each cook-off win knocks it back win_setback.
- Diversion: ordinary customers x (1 - share), share = clamp(mid + slope x (her rep - yours), 0, max).
- Cook-off nights (every 7th night after she arrives) replace the market: a win pays prize_coins + prize_per_week x
  week and +prize_rep reputation; a loss costs nothing. The win chance is a scenario input (the bot wins easily; a
  human's rate is unknown until playtests).
- Staff: one cook is hired when the Help Wanted board is open (6 seats) and coins >= 150; from then the stove stops
  being the bottleneck and the wage is paid every market night (not cook-off nights).
"""
import random
import statistics
import economy_sim as es

E = es.E
V = E["vessa"]
WAGE = 14


def scenario(divert=True, win_p=0.5, seed=1, nights=120):
    rng = random.Random(seed * 7919)
    vs = {"arrived": None, "rep": V["rep_start"], "weeks": 0, "contests": 0, "wins": 0}
    log = {"lost_customers": [], "win_effect": [], "first_hire": None, "neg_nights": 0, "coins": {}, "share": []}
    hired = {"on": False}
    orig_market = es.market
    orig_m = dict(es.M)

    def market(state, pantry, r):
        night = state["night"]
        met = state.get("met")
        if met is not None and vs["arrived"] is None and night >= met + V["arrive_after_days"]:
            vs["arrived"] = night
        share = 0.0
        if vs["arrived"] is not None:
            weeks = (night - vs["arrived"]) // 7
            while vs["weeks"] < weeks:
                vs["rep"] = min(V["rep_max"], vs["rep"] + V["rep_growth_week"])
                vs["weeks"] += 1
            if night > vs["arrived"] and (night - vs["arrived"]) % V["contest_every_days"] == 0:
                vs["contests"] += 1
                if rng.random() < win_p:
                    before = es.M["base_customers"] + es.M["per_reputation"] * state["rep"]
                    s0 = min(V["share_max"], max(0.0, V["share_mid"] + V["share_slope"] * (vs["rep"] - state["rep"])))
                    vs["wins"] += 1
                    vs["rep"] = max(0.0, vs["rep"] - V["win_setback"])
                    state["rep"] = min(1.0, state["rep"] + V["prize_rep"])
                    s1 = min(V["share_max"], max(0.0, V["share_mid"] + V["share_slope"] * (vs["rep"] - state["rep"])))
                    after = es.M["base_customers"] + es.M["per_reputation"] * state["rep"]
                    log["win_effect"].append((after * (1 - s1) - before * (1 - s0)) * 6)   # customers over the next 6 nights
                    return V["prize_coins"] + V["prize_per_week"] * (vs["contests"] - 1)
                return 0.0
            if divert:
                share = min(V["share_max"], max(0.0, V["share_mid"] + V["share_slope"] * (vs["rep"] - state["rep"])))
        log["share"].append(share)
        base = round(orig_m["base_customers"] + orig_m["per_reputation"] * state["rep"] + orig_m["per_awning"] * state["gear"]["awning"])
        log["lost_customers"].append(base * share)
        for k in ("base_customers", "per_reputation", "per_awning"):
            es.M[k] = orig_m[k] * (1 - share)
        board = met is not None and state["gear"]["awning"] >= 1
        if not hired["on"] and board and state["coins"] >= 150:
            hired["on"] = True
            log["first_hire"] = night
        burners = state["gear"]["burners"]
        if hired["on"]:
            state["gear"]["burners"] = max(burners, 2)          # a cook: the stove is no longer the bottleneck
        coins = orig_market(state, pantry, r)
        state["gear"]["burners"] = burners
        es.M.update(orig_m)
        if hired["on"]:
            coins -= WAGE
        if coins < 0:
            log["neg_nights"] += 1
        return coins

    es.market = market
    es.G3["on"] = True
    try:
        first, income = es.run(False, seed=seed, nights=nights)
    finally:
        es.market = orig_market
        es.M.update(orig_m)
    total = 0.0
    for i, x in enumerate(income, 1):
        total += x
        if i in (30, 60, 90, 120):
            log["coins"][i] = total
    log["vessa_rep"] = vs["rep"]
    log["wins"] = vs["wins"]
    log["contests"] = vs["contests"]
    log["kit"] = first.get("kit")
    return log


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def main():
    print("Vessa multiweek comparison (20 seeds, 120 nights, median; simulated, not playtested)")
    rows = [("no Vessa diversion, wins 50%", False, 0.5), ("diversion, wins 90% (bot-like)", True, 0.9),
            ("diversion, wins 50%", True, 0.5), ("diversion, wins 10% (losing streak)", True, 0.1),
            ("diversion, never wins", True, 0.0)]
    for name, div, p in rows:
        logs = [scenario(div, p, s) for s in range(1, 21)]
        earned = {n: med([l["coins"].get(n) for l in logs]) for n in (30, 60, 120)}
        lost = med([sum(l["lost_customers"]) for l in logs])
        late_share = med([statistics.mean(l["share"][-21:]) for l in logs])
        hire = med([l["first_hire"] for l in logs])
        neg = sum(l["neg_nights"] for l in logs)
        eff = [e for l in logs for e in l["win_effect"]]
        print(f"- {name}: total earned by night 30/60/120 = {earned[30]:.0f}/{earned[60]:.0f}/{earned[120]:.0f}; "
              f"customers diverted over 120 nights {lost:.0f}; her share in the last 3 weeks {late_share * 100:.0f}%; "
              f"first hire night {hire}; nights with negative takings {neg} (all seeds); "
              f"one win = {statistics.mean(eff) if eff else 0:+.1f} customers over the next 6 nights; "
              f"her rep at the end {med([l['vessa_rep'] for l in logs]):.2f}; kit done night {med([l['kit'] for l in logs])}")


if __name__ == "__main__":
    main()
