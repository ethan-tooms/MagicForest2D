"""G-2 economy simulation: plays the night -> market -> cart loop with simple rules and reports how many nights each
milestone takes. Reads game/data/economy.json (the same numbers the game uses).

    python tools/sim/economy_sim.py            # stall most nights (the main target)
    python tools/sim/economy_sim.py --raw      # a player who only sells raw ingredients

Model (deliberately simple, tuned to a careful player):
- Oil: the tank gives B seconds bright; a careful player is bright about 40% of the time, so a night lasts about 1.6 B
  seconds of play. The Waystone refills half a tank once.
- Each clearing costs time to cross and to handle its creatures; each pick costs time; walking back costs less than
  going forward. From the Waystone and from the Deep there's a direct way home.
- The market sells one dish per customer; customers = base + reputation x k + awning x k. Leftovers are sold raw.
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
E = json.loads((ROOT / "game/data/economy.json").read_text(encoding="utf-8"))
M = E["market"]

ROUTE = {"fen": ["hollow_arch", "hollow_glowcap", "fen_1", "fen_2", "waystone", "deep_1"],
         "thorn": ["hollow_arch", "hollow_glowcap", "thorn_1", "thorn_2", "waystone", "deep_1"]}
AREA = {"hollow_arch": "hollow", "hollow_glowcap": "hollow", "fen_1": "fen", "fen_2": "fen", "thorn_1": "thorn",
        "thorn_2": "thorn", "waystone": "camp", "deep_1": "deep"}
ING = {"hollow": "glowcap", "fen": "fen_pearl_rice", "thorn": "thornberry", "deep": "moonroot_sap"}
MAT = {"hollow": "tallow", "fen": "mirror_glass", "thorn": "thorn_wire", "deep": "heartwood"}
SPAWNS = {"hollow_arch": 1, "camp": 0}
CROSS = 24.0                                                  # s to cross a clearing going forward
BACK = 16.0                                                   # s to walk back through one
PICK = 8.0                                                    # s per pick (walk to it + harvest)
DANGER = {"hollow": 6.0, "fen": 22.0, "thorn": 22.0, "camp": 0.0, "deep": 70.0}   # s of sneaking / waiting / detours
SEARCH = 12.0                                                 # s to search the edges for the material
BRIGHT_SHARE = 0.4
ING_Q = 0.75                                                  # average harvest quality
COOK_Q = 0.8                                                  # average cooking quality
FIND = 0.8                                                    # chance a careful player finds a present material
REFILL = E.get("waystone_refill", 0.5)                        # share of a full tank the Waystone gives back


def gear(state, line):
    return E["gear"][line]["values"][state["gear"][line]]


def night_seconds(state):
    b = gear(state, "oil")
    return b / (BRIGHT_SHARE + (1 - BRIGHT_SHARE) * (1 / 2.6667))


def plan_night(state, rng, side):
    """A careful player picks how deep to go first, then spends picks deepest-first (better ingredients) within the
    oil, keeping enough to get home. Returns (items, materials, depth)."""
    T0 = night_seconds(state)
    cap = gear(state, "basket")
    route = ROUTE[side]
    spawns = []
    for cid in route:
        n = SPAWNS.get(cid, SPAWNS.get(AREA[cid], 3.5))
        spawns.append(int(n) + (1 if rng.random() < n - int(n) else 0))
    mat_here = [AREA[c] in MAT and rng.random() < E["material_chance"] for c in route]
    found_roll = [rng.random() < FIND for c in route]
    needed = set()
    for l, g in E["gear"].items():
        t = state["gear"][l]
        if t < len(g["tiers"]):
            for m, n in g["tiers"][t].get("mat", {}).items():
                if state["mats"].get(m, 0) < n:
                    needed.add(m)
    best = None
    for target in range(len(route)):
        T = T0
        travel = 0.0
        for i in range(target + 1):
            k = E.get("deep_drain", 1.0) if AREA[route[i]] == "deep" else 1.0     # the Deep drinks light
            travel += (CROSS + DANGER[AREA[route[i]]]) * k
            if route[i] == "waystone":
                T += REFILL * T0
        travel += 0.0 if route[target] in ("waystone", "deep_1") else BACK * (target + 1)
        left = T - travel
        if left < 0:
            break
        mats = {}
        for wanted_first in (True, False):           # search first for what the next upgrades need
            for i in range(target + 1):
                if not mat_here[i] or left < SEARCH or (MAT[AREA[route[i]]] in needed) != wanted_first:
                    continue
                if not wanted_first:
                    break
                left -= SEARCH
                if found_roll[i]:
                    m = MAT[AREA[route[i]]]
                    mats[m] = mats.get(m, 0) + 1
        items = []
        for i in range(target, -1, -1):                 # deepest first
            area = AREA[route[i]]
            if area not in ING:
                continue
            kp = PICK * (E.get("deep_drain", 1.0) if area == "deep" else 1.0)
            for _ in range(spawns[i]):
                if len(items) >= cap or left < kp:
                    break
                left -= kp
                items.append(ING[area])
        for i in range(target + 1):
            m = MAT.get(AREA[route[i]])
            if m and mat_here[i] and m not in needed and left >= SEARCH:
                left -= SEARCH
                if found_roll[i]:
                    mats[m] = mats.get(m, 0) + 1
        value = sum(E["ingredients"][it]["raw"] for it in items) + 40.0 * sum(mats.values())
        if best is None or value > best[0]:
            best = (value, items, mats, target)
    return best[1], best[2], best[3]


def servings(pantry, rid):
    need = E["recipes"][rid]["needs"]
    return min(pantry.get(k, 0) // v for k, v in need.items())


def dish_price(state, rid):
    return E["recipes"][rid]["price"] * (1 + E["mastery"]["price_per_level"] * state["mastery"].get(rid, 0))


PHASES = ["new", "waxing", "first_half", "gibbous_wax", "full", "gibbous_wane", "last_half", "waning"]
G3 = {"on": False}


def conditions(night, rng):
    """G-3 (D-063/D-066): the same moon cycle and weather odds as Conditions.gd (weather rolled, not seeded)."""
    moon = PHASES[night % 8]
    w = "clear" if night <= 2 else rng.choices(["clear", "fog", "drizzle"], [55, 25, 20])[0]
    k = {"drizzle": 0.8, "fog": 0.7}.get(w, 1.0) * {"full": 1.2, "new": 0.85}.get(moon, 1.0)
    return moon, w, k


def market(state, pantry, rng):
    customers = round(M["base_customers"] + M["per_reputation"] * state["rep"] + M["per_awning"] * state["gear"]["awning"])
    craving_share = 0.0
    if G3["on"]:
        customers = max(1, round(customers * state["cond_k"]))
        day = state["night"]
        if day >= M["craving_from_day"]:
            craving_share = min(M["craving_share_max"], M["craving_share_per_day"] * (day - M["craving_from_day"] + 1))
    burners = gear(state, "burners")
    # throughput: a burner serves about one customer per arrival with 1, more with more burners; queue patience limits
    capacity = customers if burners >= 2 or customers <= 6 else 6 + (customers - 6) // 2
    known = [r for r in E["recipe_order"] if r in state["known"] and servings(pantry, r) > 0]
    by_price = sorted(known, key=lambda r: -dish_price(state, r))
    need = [r for r in known if state["mastery"].get(r, 0) < 5]
    menu = []
    if need:                                          # one slot goes to the least-served dish still to master
        menu.append(min(need, key=lambda r: state["served"].get(r, 0)))
    menu += [r for r in by_price if r not in menu][: M["max_menu"] - len(menu)]
    coins, served = 0.0, 0
    while served < capacity:
        opts = [r for r in menu if servings(pantry, r) > 0]
        if not opts:
            break
        r = opts[0] if opts[0] == menu[0] and served % 2 == 0 else max(opts, key=lambda x: dish_price(state, x))
        for k, v in E["recipes"][r]["needs"].items():
            pantry[k] -= v
        q = ING_Q * COOK_Q
        bonus = 1.0 + craving_share * 0.85 * M["craving_bonus"]     # most cravings get a fitting dish
        coins += dish_price(state, r) * q * (1 + M["tip_max"] * 0.5) * bonus
        state["served"][r] = state["served"].get(r, 0) + 1
        served += 1
    state["rep"] = min(1.0, state["rep"] + (M["rep_good"] if served >= 3 else 0.0))
    return coins


def sell_raw(pantry):
    c = 0.0
    for k, n in pantry.items():
        c += E["ingredients"][k]["raw"] * ING_Q * n
        pantry[k] = 0
    return c


def try_buy(state, line):
    g = E["gear"][line]
    t = state["gear"][line]
    if t >= len(g["tiers"]):
        return False
    cost = g["tiers"][t]
    if state["coins"] < cost["price"]:
        return False
    if G3["on"] and line == "lens" and t == 0 and state["night"] < state.get("lens_night", 10**9):
        return False                                  # D-061: Ivette's false-light study first
    for m, n in cost.get("mat", {}).items():
        if state["mats"].get(m, 0) < n:
            return False
    state["coins"] -= cost["price"]
    for m, n in cost.get("mat", {}).items():
        state["mats"][m] -= n
    state["gear"][line] += 1
    return True


PRIORITY = ["shutter", "oil", "basket", "lures", "burners", "awning", "boots", "lens"]
WEIGHT = {"shutter": 0.5, "oil": 1.0, "basket": 1.0, "lures": 1.6, "burners": 1.3, "awning": 1.3, "boots": 1.6, "lens": 1.6}


def kit_done(state):
    return all(state["gear"][l] >= len(E["gear"][l]["tiers"]) for l in E["gear"])


def run(raw_only=False, seed=1, nights=400):
    rng = random.Random(seed)
    state = {"coins": 0.0, "rep": M["rep_start"], "gear": {l: 0 for l in E["gear"]}, "mats": {}, "mastery": {},
             "served": {}, "known": [r for r in E["recipe_order"] if E["recipes"][r].get("start")], "seen": set()}
    first = {}
    income = []
    carried = {}                                       # leftovers kept one day (D-055), then sold raw
    for night in range(1, nights + 1):
        state["night"] = night
        if G3["on"]:
            state["moon"], state["weather"], state["cond_k"] = conditions(night, rng)
        side = "fen" if night % 2 else "thorn"
        items, mats, depth = plan_night(state, rng, side)
        names = ["arch", "grove", "area1", "area2", "waystone", "deep"]
        for k in range(depth + 1):
            first.setdefault(names[k], night)
        for m, n in mats.items():
            state["mats"][m] = state["mats"].get(m, 0) + n
        pantry = dict(carried)
        for it in items:
            pantry[it] = pantry.get(it, 0) + 1
            state["seen"].add(it)
        for r in E["recipe_order"]:
            if r not in state["known"] and all(i in state["seen"] for i in E["recipes"][r]["needs"]):
                state["known"].append(r)
        earned = 0.0 if raw_only else market(state, pantry, rng)
        old = {k: min(n, carried.get(k, 0)) for k, n in pantry.items()}      # what was already a day old
        earned += sell_raw(old) * 0.75                                          # sold raw, a bit stale
        for k, n in old.items():
            pantry[k] -= carried.get(k, 0) if carried.get(k, 0) <= pantry[k] else pantry[k]
        carried = {k: n for k, n in pantry.items() if n > 0}
        if raw_only:
            earned += sell_raw(carried)
            carried = {}
        if G3["on"] and depth >= 2:
            state.setdefault("met", night + 1)        # Ivette arrives the morning after you reach the Fen or Thornwood
        if G3["on"] and "met" in state and night >= state["met"]:
            # her desk: roughly one errand every other night (2-4 items at their dish value x 1.3, picked from what you
            # brought, so it replaces a sale), and the studies; the false-light study is the 10th, about 2.5 nights each
            if night % 2 == 0:
                earned += 3 * (E["ingredients"]["glowcap"]["raw"] / E["raw_share"]) * 1.3 * 0.65 * 0.35
            state.setdefault("lens_night", state["met"] + 25)
        state["coins"] += earned
        income.append(earned)
        while True:                                   # save up for the best-value next tier (weighted price)
            nxt, best = None, None
            for l in PRIORITY:
                g = E["gear"][l]
                t = state["gear"][l]
                if t >= len(g["tiers"]):
                    continue
                if not all(state["mats"].get(m, 0) >= n for m, n in g["tiers"][t].get("mat", {}).items()):
                    continue
                w = g["tiers"][t]["price"] * WEIGHT[l]
                if best is None or w < best:
                    nxt, best = l, w
            if nxt is None or not try_buy(state, nxt):
                break
        # mastery once the gear's next step is far off: cheapest eligible level
        if not raw_only:
            for r in sorted(state["known"], key=lambda x: E["recipes"][x]["price"]):
                lv = state["mastery"].get(r, 0)
                if lv >= 5:
                    continue
                cost = E["recipes"][r]["price"] * E["mastery"]["coins_x_price"][lv]
                if state["served"].get(r, 0) >= E["mastery"]["served"][lv] and state["coins"] > cost * 2.5:
                    state["coins"] -= cost
                    state["mastery"][r] = lv + 1
        if kit_done(state):
            first.setdefault("kit", night)
        if all(state["mastery"].get(r, 0) >= 5 for r in E["recipe_order"]):
            first.setdefault("mastery", night)
            if "kit" in first:
                break
    return first, income


def main():
    raw = "--raw" in sys.argv
    G3["on"] = "--g3" in sys.argv
    runs = [run(raw, seed=s) for s in range(1, 21)]
    keys = ["area1", "waystone", "deep", "kit", "mastery"]
    labels = {"area1": "First reach Mirror Fen or Thornwood", "waystone": "First reach the Waystone camp",
              "deep": "First reach Moonroot Deep", "kit": "Whole G-2 kit bought", "mastery": "Every recipe mastered"}
    print("Mode:", "raw selling only" if raw else "stall most nights", "+ G-3 (conditions, cravings, errands, lens gate)" if G3["on"] else "", "(20 seeds; median, min-max)")
    for k in keys:
        vals = sorted(r[0].get(k, 999) for r in runs)
        print(f"  {labels[k]:<40} night {vals[len(vals)//2]:>4}   ({vals[0]}-{vals[-1]})")
    inc = runs[0][1]
    print("  Income nights 1/5/10/20/40:", [round(inc[i - 1]) for i in (1, 5, 10, 20, 40) if i <= len(inc)])


if __name__ == "__main__":
    main()
