
import pandas as pd


def answer_question(question):

    q = question.lower().strip()

    orders = pd.read_csv(
        "data/cleaned/orders_with_economics.csv"
    )

    data = orders[orders["since_launch"] == True]

    night = data[data["hour_band"] == "Night"]
    day = data[data["hour_band"] == "Day"]

    economics = pd.read_csv(
        "outputs/unit_economics_by_city.csv"
    )

    experiment = pd.read_csv(
        "outputs/experiment_summary.csv"
    ).set_index("experiment_group")

    forecast = pd.read_csv(
        "outputs/four_week_forecast.csv"
    )

    if "break even" in q or "break-even" in q:

        required = forecast["break_even_orders"].iloc[0]
        additional = forecast["additional_orders_needed"].iloc[0]

        return (
            f"Zippto requires {required:,.0f} night orders "
            f"per week to break even. This is "
            f"{additional:,.0f} additional weekly orders."
        )

    elif "forecast" in q or "predict" in q or "next four" in q:

        volume = forecast["forecast_orders"].sum()
        gmv = forecast["forecast_gmv"].sum()
        margin = forecast["forecast_margin"].sum()

        return (
            f"The four-week forecast predicts {volume:,} "
            f"night orders, GMV of ₹{gmv:,.2f}, "
            f"and contribution margin of ₹{margin:,.2f}."
        )

    elif "worst" in q or "least profitable" in q:

        worst = economics[
            economics["hour_band"] == "Night"
        ].sort_values("margin_per_order").iloc[0]

        return (
            f"{worst['city']} is the least profitable "
            f"night delivery city, with contribution "
            f"margin of ₹{worst['margin_per_order']:.2f} "
            f"per order."
        )

    elif "repeat" in q or "retention" in q:

        counts = night.groupby("customer_id").size()
        rate = (counts >= 2).mean() * 100

        return f"The night repeat rate is {rate:.2f}%."

    elif "free delivery" in q or "experiment" in q:

        free = experiment.loc["free_delivery"]
        control = experiment.loc["control"]

        lift = 100 * (
            free["orders_per_user"]
            / control["orders_per_user"] - 1
        )

        impact = (
            free["margin_per_user"]
            - control["margin_per_user"]
        )

        return (
            f"Free delivery increased night order frequency "
            f"by {lift:.2f}%, but changed contribution margin "
            f"per assigned user by ₹{impact:.2f}. "
            f"Higher demand did not improve profitability."
        )

    elif "on time" in q or "on-time" in q:

        return (
            f"Night on-time delivery: "
            f"{night['on_time'].mean()*100:.2f}%. "
            f"Day on-time delivery: "
            f"{day['on_time'].mean()*100:.2f}%."
        )

    elif "refund" in q:

        nr = night["refund_amount"].sum() / night["gmv"].sum()
        dr = day["refund_amount"].sum() / day["gmv"].sum()

        return (
            f"Night refund rate: {nr*100:.2f}%. "
            f"Day refund rate: {dr*100:.2f}%."
        )

    elif "aov" in q or "average order value" in q:

        return (
            f"Night AOV: ₹{night['gmv'].mean():.2f}. "
            f"Day AOV: ₹{day['gmv'].mean():.2f}."
        )

    elif "margin" in q or "profit" in q or "loss" in q:

        return (
            f"Night contribution margin per order: "
            f"₹{night['contribution_margin'].mean():.2f}. "
            f"Day contribution margin per order: "
            f"₹{day['contribution_margin'].mean():.2f}."
        )

    elif "gmv" in q:

        return (
            f"Total net GMV since launch is "
            f"₹{data['net_gmv'].sum():,.2f}."
        )

    elif "share" in q or "percentage of orders" in q:

        share = len(night) / len(data) * 100

        return f"Night orders represent {share:.2f}% of orders."

    elif "orders" in q:

        return (
            f"Total cleaned delivered orders: {len(orders):,}. "
            f"Since launch: {len(data):,}. "
            f"Night orders since launch: {len(night):,}."
        )

    else:

        return (
            "I cannot answer that question yet. "
            "Try asking about orders, GMV, AOV, margins, "
            "refunds, repeat rate, free delivery, "
            "forecasting or break-even volume."
        )
