from io import BytesIO

import pandas as pd
import plotly.express as px
import streamlit as st

from pennypincher.formatting import format_eur_compact, variance_status
from pennypincher.loaders import load_data
from pennypincher.po_status import get_po_status
from pennypincher.theme import MEASURE_COLORS, VARIANCE_SIGNAL_COLORS
from pennypincher.variance import calculate_variance
from pennypincher.ask import answer


st.set_page_config(page_title="PennyPincher", page_icon="💶", layout="wide")
st.title("PennyPincher")
st.caption("Compare forecast with actual spend and check purchase orders.")
st.markdown(
    """
    <style>
    .st-key-filter_panel {
        position: sticky;
        top: 3.5rem;
        z-index: 1000;
        background-color: var(--st-background-color, Canvas);
        color: var(--st-text-color, CanvasText);
        padding: 0.75rem 1rem 0.25rem;
        border: 1px solid var(--st-border-color, GrayText);
        border-radius: 0.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _calculate_percent(variance: pd.Series, forecast: pd.Series) -> pd.Series:
    return (variance / forecast * 100).where(forecast != 0)


with st.expander("Replace sample files (optional)", expanded=False):
    st.caption(
        "Leave these empty to use the bundled samples. Upload all four files to replace them."
    )
    upload_columns = st.columns(4)
    with upload_columns[0]:
        uploaded_forecast = st.file_uploader(
            "Forecast workbook", type=["xlsx"], key="forecast_upload"
        )
    with upload_columns[1]:
        uploaded_actuals = st.file_uploader(
            "Actuals workbook", type=["xlsx"], key="actuals_upload"
        )
    with upload_columns[2]:
        uploaded_gl_accounts = st.file_uploader(
            "GL account mapping", type=["csv"], key="gl_accounts_upload"
        )
    with upload_columns[3]:
        uploaded_po = st.file_uploader(
            "PO report workbook", type=["xlsx"], key="po_upload"
        )

uploads = [uploaded_forecast, uploaded_actuals, uploaded_gl_accounts, uploaded_po]
uploaded_count = sum(upload is not None for upload in uploads)
if uploaded_count not in (0, len(uploads)):
    st.error(
        "To use replacement data, upload all four files. "
        "Or clear the uploads to use the samples."
    )
    st.stop()

if uploaded_count:
    sources = [BytesIO(upload.getvalue()) for upload in uploads]
else:
    sources = [None, None, None, None]

try:
    data = load_data(
        forecast_file=sources[0],
        actuals_file=sources[1],
        gl_accounts_file=sources[2],
        po_file=sources[3],
    )
    variance_detail = calculate_variance(data.forecast, data.actuals)
except Exception as error:
    st.error(f"Could not load or compare these files: {error}")
    st.stop()

platform_options = sorted(variance_detail["Platform_L2"].dropna().unique().tolist())
cluster_options = sorted(variance_detail["Cost_Cluster"].dropna().unique().tolist())
month_options = sorted(variance_detail["Month"].dropna().unique().tolist())

with st.container(key="filter_panel", border=True):
    st.markdown("#### Filters")
    filter_columns = st.columns([1, 1.7])
    with filter_columns[0]:
        selected_platforms = st.pills(
            "Platform",
            options=platform_options,
            selection_mode="multi",
            default=platform_options,
            width="stretch",
            wrap=True,
            key="platform_filter",
            help="Click a platform to include or remove it.",
        )
    with filter_columns[1]:
        selected_clusters = st.pills(
            "Cost cluster",
            options=cluster_options,
            selection_mode="multi",
            default=cluster_options,
            width="stretch",
            wrap=True,
            key="cost_cluster_filter",
            help="Click a cost cluster to include or remove it.",
        )
    st.caption(
        f"Showing {len(selected_platforms)} of {len(platform_options)} platforms and "
        f"{len(selected_clusters)} of {len(cluster_options)} cost clusters."
    )

    control_columns = st.columns([1.4, 1, 1.2])
    with control_columns[0]:
        if len(month_options) > 1:
            selected_month_range = st.select_slider(
                "Month range",
                options=month_options,
                value=(month_options[0], month_options[-1]),
            )
        elif month_options:
            selected_month_range = (month_options[0], month_options[0])
            st.caption(f"Month: {month_options[0]}")
        else:
            selected_month_range = ("", "")
    with control_columns[1]:
        variance_threshold = st.slider(
            "Highlight variance above (%)",
            min_value=0,
            max_value=100,
            value=10,
            step=1,
        )
    with control_columns[2]:
        variance_view = st.segmented_control(
            "Variance view",
            ["YTD summary", "Monthly detail"],
            default="YTD summary",
            width="stretch",
            key="variance_view",
        )

    base_filtered = variance_detail.loc[
        variance_detail["Platform_L2"].isin(selected_platforms)
        & variance_detail["Cost_Cluster"].isin(selected_clusters)
        & variance_detail["Month"].between(*selected_month_range)
    ].copy()
    filtered_months = sorted(base_filtered["Month"].dropna().unique().tolist())
    detail_month = "All months"
    if variance_view == "Monthly detail" and filtered_months:
        with control_columns[2]:
            detail_month = st.selectbox(
                "Month detail", ["All months", *filtered_months]
            )

filtered = base_filtered
if detail_month != "All months":
    filtered = filtered.loc[filtered["Month"].eq(detail_month)].copy()

forecast_total = float(filtered["Forecast_EUR"].sum())
actual_total = float(filtered["Actual_EUR"].sum())
variance_total = actual_total - forecast_total
variance_percent = (
    variance_total / forecast_total * 100 if forecast_total != 0 else None
)

metric_columns = st.columns(4)
metric_columns[0].metric("Total forecast", format_eur_compact(forecast_total))
metric_columns[1].metric("Total actuals", format_eur_compact(actual_total))
metric_columns[2].metric(
    "Variance (%)", f"{variance_percent:+.1f}%" if variance_percent is not None else "—"
)
metric_columns[3].metric("Variance (€)", format_eur_compact(variance_total))
st.caption(
    "Variance is actuals minus forecast. Percentage uses total filtered forecast; "
    "reclasses and accruals are excluded from actuals."
)

variance_tab, po_tab, ask_tab = st.tabs(["Variance", "PO status", "Ask PennyPincher"])

with variance_tab:
    if variance_view == "YTD summary":
        period_label = "selected period"
        if selected_month_range[0] == month_options[0]:
            if selected_month_range[1] == month_options[-1]:
                period_label = "full year"
            else:
                period_label = f"year to date through {selected_month_range[1]}"

        st.subheader(f"Quick insights · {period_label}")
        if filtered.empty:
            st.info("No variance rows match these filters.")
            summary_by_cluster = pd.DataFrame(
                columns=["Cost_Cluster", "Forecast_EUR", "Actual_EUR", "Variance_EUR", "Variance_Pct"]
            )
        else:
            summary_by_cluster = (
                filtered.groupby("Cost_Cluster", as_index=False)[
                    ["Forecast_EUR", "Actual_EUR"]
                ]
                .sum()
            )
            summary_by_cluster["Variance_EUR"] = (
                summary_by_cluster["Actual_EUR"] - summary_by_cluster["Forecast_EUR"]
            )
            summary_by_cluster["Variance_Pct"] = _calculate_percent(
                summary_by_cluster["Variance_EUR"], summary_by_cluster["Forecast_EUR"]
            )

        overspends = summary_by_cluster.loc[summary_by_cluster["Variance_EUR"] > 0]
        underspends = summary_by_cluster.loc[summary_by_cluster["Variance_EUR"] < 0]
        outside_threshold = summary_by_cluster.loc[
            summary_by_cluster["Variance_Pct"].abs() > variance_threshold
        ]

        insight_columns = st.columns(3)
        with insight_columns[0].container(border=True):
            st.caption("Largest over forecast")
            if overspends.empty:
                st.markdown("No category is over forecast")
            else:
                largest = overspends.sort_values("Variance_EUR").iloc[-1]
                st.markdown(f"**{largest['Cost_Cluster']}**")
                st.markdown(f"{format_eur_compact(largest['Variance_EUR'])} above forecast")
                if pd.notna(largest["Variance_Pct"]):
                    st.caption(f"{largest['Variance_Pct']:+.1f}%")

        with insight_columns[1].container(border=True):
            st.caption("Largest under forecast")
            if underspends.empty:
                st.markdown("No category is under forecast")
            else:
                largest = underspends.sort_values("Variance_EUR").iloc[0]
                st.markdown(f"**{largest['Cost_Cluster']}**")
                st.markdown(f"{format_eur_compact(largest['Variance_EUR'])} below forecast")
                if pd.notna(largest["Variance_Pct"]):
                    st.caption(f"{largest['Variance_Pct']:+.1f}%")

        with insight_columns[2].container(border=True):
            st.caption(f"Beyond the {variance_threshold}% threshold")
            st.markdown(f"**{len(outside_threshold)} categories**")
            st.caption("Based on each category's total for this period.")

        if not summary_by_cluster.empty:
            summary_by_cluster["Signal"] = summary_by_cluster["Variance_Pct"].map(
                lambda percent: variance_status(percent, variance_threshold)
            )
            summary_by_cluster["Amount_Label"] = summary_by_cluster[
                "Variance_EUR"
            ].map(format_eur_compact)
            chart_summary = summary_by_cluster.sort_values("Variance_EUR")
            figure = px.bar(
                chart_summary,
                x="Variance_EUR",
                y="Cost_Cluster",
                orientation="h",
                color="Signal",
                color_discrete_map=VARIANCE_SIGNAL_COLORS,
                text="Amount_Label",
                custom_data=["Forecast_EUR", "Actual_EUR", "Variance_Pct"],
                labels={"Variance_EUR": "Variance (€)", "Cost_Cluster": "Cost cluster"},
                title="Actuals minus forecast by cost cluster",
            )
            figure.update_traces(
                textposition="outside",
                hovertemplate=(
                    "%{y}<br>Variance: €%{x:,.0f}"
                    "<br>Forecast: €%{customdata[0]:,.0f}"
                    "<br>Actuals: €%{customdata[1]:,.0f}"
                    "<br>Variance: %{customdata[2]:+.1f}%<extra></extra>"
                ),
            )
            figure.update_xaxes(tickprefix="€", tickformat=",.0f", zeroline=True)
            figure.update_layout(showlegend=False, xaxis_title="Variance (€)")
            st.plotly_chart(figure, width="stretch")

    else:
        if detail_month == "All months":
            st.subheader("Monthly detail · all months in selected range")
            chart_data = (
                filtered.groupby(["Month", "Cost_Cluster"], as_index=False)[
                    ["Forecast_EUR", "Actual_EUR"]
                ]
                .sum()
                .melt(
                    id_vars=["Month", "Cost_Cluster"],
                    value_vars=["Forecast_EUR", "Actual_EUR"],
                    var_name="Measure",
                    value_name="Amount_EUR",
                )
            )
            chart_data["Measure"] = chart_data["Measure"].map(
                {"Forecast_EUR": "Forecast", "Actual_EUR": "Actuals"}
            )
            figure = px.line(
                chart_data,
                x="Month",
                y="Amount_EUR",
                color="Cost_Cluster",
                line_dash="Measure",
                markers=True,
                category_orders={"Month": month_options},
                labels={
                    "Month": "Month",
                    "Amount_EUR": "Amount (€)",
                    "Cost_Cluster": "Cost cluster",
                    "Measure": "Series",
                },
                title="Forecast and actuals by month",
            )
            figure.update_yaxes(tickprefix="€", tickformat=",.0f")
            st.plotly_chart(figure, width="stretch")
        else:
            st.subheader(f"Monthly detail · {detail_month}")
            month_by_cluster = (
                filtered.groupby("Cost_Cluster", as_index=False)[
                    ["Forecast_EUR", "Actual_EUR"]
                ]
                .sum()
                .melt(
                    id_vars="Cost_Cluster",
                    value_vars=["Forecast_EUR", "Actual_EUR"],
                    var_name="Measure",
                    value_name="Amount_EUR",
                )
            )
            month_by_cluster["Measure"] = month_by_cluster["Measure"].map(
                {"Forecast_EUR": "Forecast", "Actual_EUR": "Actuals"}
            )
            figure = px.bar(
                month_by_cluster,
                x="Cost_Cluster",
                y="Amount_EUR",
                color="Measure",
                barmode="group",
                color_discrete_map=MEASURE_COLORS,
                labels={
                    "Cost_Cluster": "Cost cluster",
                    "Amount_EUR": "Amount (€)",
                    "Measure": "Series",
                },
                title="Forecast and actuals by cost cluster",
            )
            figure.update_yaxes(tickprefix="€", tickformat=",.0f")
            st.plotly_chart(figure, width="stretch")

    if not filtered.empty:
        detailed_table = (
            filtered.groupby(
                ["Platform_L2", "Cost_Cluster", "Month"], as_index=False
            )[["Forecast_EUR", "Actual_EUR"]]
            .sum()
        )
        detailed_table["Variance_EUR"] = (
            detailed_table["Actual_EUR"] - detailed_table["Forecast_EUR"]
        )
        detailed_table["Variance_Pct"] = _calculate_percent(
            detailed_table["Variance_EUR"], detailed_table["Forecast_EUR"]
        )
        detailed_table["Signal"] = detailed_table["Variance_Pct"].map(
            lambda percent: variance_status(percent, variance_threshold)
        )
        with st.expander("Open detailed variance table and CSV download"):
            display_table = detailed_table.rename(
                columns={
                    "Platform_L2": "Platform",
                    "Cost_Cluster": "Cost cluster",
                    "Month": "Month",
                    "Forecast_EUR": "Forecast (€)",
                    "Actual_EUR": "Actuals (€)",
                    "Variance_EUR": "Variance (€)",
                    "Variance_Pct": "Variance %",
                    "Signal": "Status",
                }
            )
            styled_table = display_table.style.format(
                    {
                        "Forecast (€)": "€{:,.0f}",
                        "Actuals (€)": "€{:,.0f}",
                        "Variance (€)": "€{:,.0f}",
                        "Variance %": "{:+.1f}%",
                    },
                    na_rep="—",
                )
            st.dataframe(styled_table, width="stretch", hide_index=True)
            st.caption("The table rounds amounts to whole euros. The CSV keeps the source precision.")
            st.download_button(
                "Download detailed variance (CSV)",
                data=detailed_table.to_csv(index=False).encode("utf-8"),
                file_name="pennypincher_variance.csv",
                mime="text/csv",
            )

with po_tab:
    st.subheader("Purchase order status at month end")
    snapshot_options = sorted(data.po_snapshots["Snapshot_Date"].dropna().astype(str).unique())
    if not snapshot_options:
        st.info("There are no PO snapshots to show.")
    else:
        selected_snapshot = st.selectbox(
            "Month-end snapshot",
            options=snapshot_options,
            index=len(snapshot_options) - 1,
        )
        po_status = get_po_status(data.po_snapshots, selected_snapshot)
        po_status = po_status.loc[po_status["Platform"].isin(selected_platforms)].copy()
        st.caption(
            "Sorted by percent used. Negative remaining balances are marked as over PO amount; "
            "percent used can exceed 100%."
        )

        if po_status.empty:
            st.info("No purchase orders match the selected platform filter.")
        else:
            po_status["Spend_Status"] = po_status["Over_PO_Amount"].map(
                {True: "⚠ Over PO amount", False: "Within PO amount"}
            )
            po_display = po_status[
                [
                    "PO_Number",
                    "PO_Description",
                    "Vendor",
                    "PO_Owner",
                    "PO_Amount_EUR",
                    "Invoiced_To_Date_EUR",
                    "Remaining_EUR",
                    "Percent_Remaining",
                    "Percent_Used",
                    "Last_Invoice_Date",
                    "PO_Status",
                    "Spend_Status",
                ]
            ].rename(
                columns={
                    "PO_Number": "PO number",
                    "PO_Description": "Description",
                    "Vendor": "Vendor",
                    "PO_Owner": "PO owner",
                    "PO_Amount_EUR": "PO amount (€)",
                    "Invoiced_To_Date_EUR": "Invoiced so far (€)",
                    "Remaining_EUR": "Remaining (€)",
                    "Percent_Remaining": "Remaining %",
                    "Percent_Used": "Used %",
                    "Last_Invoice_Date": "Last invoice date",
                    "PO_Status": "PO status",
                    "Spend_Status": "Spend status",
                }
            )
            styled_po = po_display.style.format(
                    {
                        "PO amount (€)": "€{:,.0f}",
                        "Invoiced so far (€)": "€{:,.0f}",
                        "Remaining (€)": "€{:,.0f}",
                        "Remaining %": "{:+.1f}%",
                        "Used %": "{:.1f}%",
                    },
                    na_rep="—",
                )
            st.dataframe(styled_po, width="stretch", hide_index=True)


with ask_tab:
    st.subheader("Ask PennyPincher")
    st.caption(
        "Search the indexed contracts, close policy, invoice lines and POs. "
        "Dashboard filters and replacement files don’t change these sources."
    )
    st.write("Try an example")
    examples = [
        ("Tidemark €68,400", "Is Tidemark allowed to bill €68,400 for June?"),
        ("Northgate August invoice", "Should we pay Northgate's €6,240 invoice from August?"),
        ("Rumpel’s hourly rate", "What is Rumpel Stiltskin's hourly rate?"),
    ]
    example_clicked = False
    for column, (label, example) in zip(st.columns(3), examples):
        if column.button(label, width="stretch"):
            st.session_state.ask_question = example
            example_clicked = True

    with st.form("ask_form"):
        question = st.text_input("Your question", key="ask_question").strip()
        submitted = st.form_submit_button("Ask", type="primary")

    if submitted or example_clicked:
        st.session_state.pop("ask_result", None)
        if not question:
            st.warning("Enter a question or choose an example.")
        else:
            with st.spinner("Searching documents and preparing your answer…"):
                try:
                    st.session_state.ask_result = answer(question)
                except Exception:
                    st.error("Couldn’t retrieve an answer. Please try again.")

    result = st.session_state.get("ask_result")
    if result:
        st.subheader("Answer")
        st.caption(f"Answered in {result['elapsed_seconds']:.2f} seconds")
        st.write(result["answer"])
        if not result["citation_ok"]:
            st.warning(result["warning"])
        if result["source_details"]:
            st.subheader("Sources")
            for detail in result["source_details"]:
                with st.expander(detail["label"]):
                    st.text(detail["text"])
