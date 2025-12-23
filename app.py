from flask import Flask, render_template, request, jsonify
import math
from math import log, lgamma

MACHINES = {
    "アイムジャグラーEX": {
        1: {"big": 273.1, "reg": 439.8},
        2: {"big": 269.7, "reg": 399.6},
        3: {"big": 269.7, "reg": 331.0},
        4: {"big": 259.0, "reg": 315.1},
        5: {"big": 259.0, "reg": 255.0},
        6: {"big": 255.0, "reg": 255.0},
    },
    "ファンキージャグラー2": {
        1: {"big": 266.4, "reg": 439.8},
        2: {"big": 259.0, "reg": 407.1},
        3: {"big": 256.0, "reg": 366.1},
        4: {"big": 249.2, "reg": 322.8},
        5: {"big": 240.1, "reg": 299.3},
        6: {"big": 219.9, "reg": 262.1},
    },
    "マイジャグラーV": {
        1: {"big": 273.1, "reg": 409.6},
        2: {"big": 270.8, "reg": 385.5},
        3: {"big": 266.4, "reg": 336.1},
        4: {"big": 254.0, "reg": 290.0},
        5: {"big": 240.1, "reg": 268.6},
        6: {"big": 229.1, "reg": 229.1},
    },
    "ハッピージャグラーVIII": {
        1: {"big": 273.1, "reg": 397.2},
        2: {"big": 270.8, "reg": 362.1},
        3: {"big": 263.2, "reg": 332.7},
        4: {"big": 254.0, "reg": 300.6},
        5: {"big": 239.2, "reg": 273.1},
        6: {"big": 226.0, "reg": 256.4},
    },
    "ゴーゴージャグラー3": {
        1: {"big": 259.0, "reg": 354.2},
        2: {"big": 258.0, "reg": 332.7},
        3: {"big": 257.0, "reg": 306.2},
        4: {"big": 254.0, "reg": 268.6},
        5: {"big": 247.3, "reg": 247.3},
        6: {"big": 234.9, "reg": 234.9},
    },
    "ジャグラーガールズSS": {
        1: {"big": 273.1, "reg": 381.0},
        2: {"big": 270.8, "reg": 350.5},
        3: {"big": 260.1, "reg": 316.6},
        4: {"big": 250.1, "reg": 281.3},
        5: {"big": 243.6, "reg": 270.8},
        6: {"big": 226.0, "reg": 252.1},
    },
    "ミスタージャグラー": {
        1: {"big": 268.6, "reg": 374.5},
        2: {"big": 267.5, "reg": 354.2},
        3: {"big": 260.1, "reg": 331.0},
        4: {"big": 249.2, "reg": 291.3},
        5: {"big": 240.9, "reg": 257.0},
        6: {"big": 237.4, "reg": 237.4},
    },
}

def poisson_log_prob(k, lamb):
    return k * log(lamb) - lamb - lgamma(k + 1)

def likelihood_log(total_games, big_count, reg_count, setting):
    expected_big = total_games / setting["big"]
    expected_reg = total_games / setting["reg"]
    return poisson_log_prob(big_count, expected_big) + poisson_log_prob(reg_count, expected_reg)

def estimate_settings(machine_name, total_games, big_count, reg_count):
    settings = MACHINES[machine_name]
    log_likelihoods = {}

    for setting, data in settings.items():
        log_likelihoods[setting] = likelihood_log(total_games, big_count, reg_count, data)

    max_log = max(log_likelihoods.values())
    exp_values = {k: math.exp(v - max_log) for k, v in log_likelihoods.items()}

    # ✅ values() が重要
    total = sum(exp_values.values())
    percentages = {k: v / total * 100 for k, v in exp_values.items()}

    most_likely_setting = max(percentages, key=percentages.get)
    most_likely_percent = percentages[most_likely_setting]
    expected_setting = sum(k * (v / 100) for k, v in percentages.items())

    return percentages, most_likely_setting, most_likely_percent, expected_setting

app = Flask(__name__)

@app.route("/", methods=["GET"])
def index():
    # 初期表示は結果なしでOK
    return render_template(
        "index.html",
        machines=MACHINES.keys(),
    )

# ✅ Ajax用API（ここが追加）
@app.route("/api/calc", methods=["POST"])
def api_calc():
    data = request.get_json(force=True)

    machine = data.get("machine")
    total_games = data.get("total_games")
    big_count = data.get("big_count")
    reg_count = data.get("reg_count")

    # 入力が揃ってない時は結果なしで返す
    try:
        if machine not in MACHINES:
            return jsonify({"ok": False, "error": "unknown machine"}), 400

        total_games = int(total_games)
        big_count = int(big_count)
        reg_count = int(reg_count)

        if total_games <= 0:
            return jsonify({"ok": False, "error": "total_games must be > 0"}), 400
        if big_count < 0 or reg_count < 0:
            return jsonify({"ok": False, "error": "counts must be >= 0"}), 400

    except (TypeError, ValueError):
        return jsonify({"ok": True, "ready": False})

    result, most, most_pct, exp_setting = estimate_settings(
        machine, total_games, big_count, reg_count
    )

    # JSON化（キーを文字列に）
    result_str_keys = {str(k): float(v) for k, v in result.items()}

    return jsonify({
        "ok": True,
        "ready": True,
        "machine": machine,
        "total_games": total_games,
        "big_count": big_count,
        "reg_count": reg_count,
        "result": result_str_keys,
        "most_likely_setting": int(most),
        "most_likely_percent": float(most_pct),
        "expected_setting": float(exp_setting),
    })

if __name__ == "__main__":
    app.run()