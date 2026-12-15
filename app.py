from pathlib import Path
import duckdb
import pandas as pd
import streamlit as st

DB_PATH = Path("data/eduskunta.duckdb")
PUBLISHED_DIR = Path("data/published")
PUBLISHED_TABLES = [
    "mart_education_by_party_season",
    "mart_minister_schools",
]

MAJOR_PARTIES = [
    "Kokoomus",
    "SDP",
    "Keskusta",
    "Perussuomalaiset",
    "Vasemmistoliitto",
    "Vihreät",
    "RKP",
    "Kristillisdemokraatit",
]

PARTY_COLORS = {
    "Kokoomus": "#0052A5",
    "SDP": "#E53935",
    "Keskusta": "#1B5E20",
    "Perussuomalaiset": "#F9A825",
    "Vasemmistoliitto": "#6A1B4D",
    "Vihreät": "#00BFA5",
    "RKP": "#FF6D00",
    "Kristillisdemokraatit": "#7E57C2",
}

st.set_page_config(
    page_title="Eduskunta — Koulutustaso",
    page_icon=":material/school:",
    layout="wide",
)


def has_data_source() -> bool:
    """Return True if either local DuckDB or published CSV marts exist."""
    if DB_PATH.exists():
        return True
    return all((PUBLISHED_DIR / f"{t}.csv").exists() for t in PUBLISHED_TABLES)


@st.cache_data(ttl=300)
def query_df(sql: str, params: list | None = None) -> pd.DataFrame:
    """Run a read-only SQL query against DuckDB marts.* (or published CSV fallback)."""
    if DB_PATH.exists():
        con = duckdb.connect(str(DB_PATH), read_only=True)
    else:
        con = duckdb.connect(":memory:")
        con.execute("CREATE SCHEMA marts")
        for table in PUBLISHED_TABLES:
            csv_path = PUBLISHED_DIR / f"{table}.csv"
            con.execute(
                f"CREATE VIEW marts.{table} AS SELECT * FROM read_csv_auto('{csv_path}')"
            )
    try:
        if params:
            return con.execute(sql, params).df()
        return con.execute(sql).df()
    finally:
        con.close()


if not has_data_source():
    st.error(
        f"Tietokantaa `{DB_PATH}` tai julkaistuja mart-tiedostoja ei löytynyt. "
        "Aja ensin koko putki:\n\n`python src/run_pipeline.py`",
        title="Tietokanta puuttuu",
    )
    st.stop()

st.link_button(
    "GitHub-projekti",
    "https://github.com/ttuukka/my-project",
    icon=":material/open_in_new:",
)

(tab_edu,) = st.tabs([":material/school: Koulutustaso"])

with tab_edu:
    st.subheader("Suurimpien puolueiden koulutustaso vaalikausittain")

    ctrl1, ctrl2, ctrl3 = st.columns([2, 2, 1], vertical_alignment="bottom")
    metric_choice = ctrl1.segmented_control(
        "Mittari",
        options=["Maisteri tai ylempi %", "Korkeakoulututkinto %"],
        default="Maisteri tai ylempi %",
        key="edu_metric",
    )
    start_year = ctrl2.slider(
        "Alkuvuosi (vaalikausi)",
        min_value=1907,
        max_value=2015,
        value=1951,
        step=1,
        key="edu_start_year",
    )
    min_cohort = ctrl3.number_input(
        "Min. edustajia / kausi",
        min_value=1,
        max_value=20,
        value=5,
        step=1,
        key="edu_min_cohort",
    )

    placeholders = ", ".join(["?"] * len(MAJOR_PARTIES))
    metric_col = (
        "masters_or_higher_share"
        if metric_choice != "Korkeakoulututkinto %"
        else "higher_ed_share"
    )
    edu_trend_df = query_df(
        f"""
        SELECT
            season_start_year,
            season_label,
            party,
            mp_count,
            {metric_col} AS share
        FROM marts.mart_education_by_party_season
        WHERE party IN ({placeholders})
          AND season_start_year >= ?
          AND mp_count >= ?
        ORDER BY season_start_year, party
        """,
        MAJOR_PARTIES + [int(start_year), int(min_cohort)],
    )

    if edu_trend_df.empty:
        st.warning("Valituilla suodattimilla ei löytynyt vaalikausia.")
    else:
        season_order = (
            edu_trend_df[["season_start_year", "season_label"]]
            .drop_duplicates()
            .sort_values("season_start_year")["season_label"]
            .tolist()
        )
        ordered_parties = [
            p for p in MAJOR_PARTIES if p in edu_trend_df["party"].unique()
        ]
        metric_label = metric_choice or "Maisteri tai ylempi %"

        st.caption(
            f"Katkoviiva = kahdeksan suurimman puolueen painotettu keskiarvo · "
            f"Aikaväli: {season_order[0]} – {season_order[-1]} · "
            f"Vähintään {int(min_cohort)} edustajaa per vaalikausi."
        )

        avg_by_season = (
            edu_trend_df.assign(
                weighted=edu_trend_df["share"] * edu_trend_df["mp_count"]
            )
            .groupby("season_label", as_index=False)
            .agg(weighted=("weighted", "sum"), total_mps=("mp_count", "sum"))
        )
        avg_by_season["eduskunta_avg"] = (
            avg_by_season["weighted"] / avg_by_season["total_mps"]
        )
        avg_map = avg_by_season.set_index("season_label")["eduskunta_avg"]

        for row_start in range(0, len(ordered_parties), 2):
            row_parties = ordered_parties[row_start : row_start + 2]
            cols = st.columns(2)
            for col, party in zip(cols, row_parties):
                p_df = edu_trend_df[edu_trend_df["party"] == party].set_index(
                    "season_label"
                )
                latest_val = p_df["share"].iloc[-1] if not p_df.empty else None
                latest_season = p_df.index[-1] if not p_df.empty else ""

                panel_df = pd.DataFrame({"season_label": season_order})
                panel_df[party] = panel_df["season_label"].map(p_df["share"])
                panel_df["Eduskunta ka."] = panel_df["season_label"].map(avg_map)

                with col:
                    with st.container(border=True):
                        header_pct = (
                            f" — **{latest_val * 100:.0f} %** ({latest_season})"
                            if latest_val is not None
                            else ""
                        )
                        st.markdown(f"**{party}**{header_pct}")
                        st.echarts_chart(
                            {
                                "grid": {
                                    "top": 10,
                                    "left": 42,
                                    "right": 14,
                                    "bottom": 38,
                                },
                                "tooltip": {
                                    "trigger": "axis",
                                    "valueFormatter": "percent",
                                },
                                "dataset": {"source": panel_df},
                                "xAxis": {
                                    "type": "category",
                                    "axisLabel": {
                                        "rotate": 35,
                                        "interval": max(0, len(season_order) // 8),
                                    },
                                },
                                "yAxis": {
                                    "type": "value",
                                    "min": 0,
                                    "max": 1,
                                    "splitNumber": 4,
                                    "axisLabel": {"formatter": "percent"},
                                },
                                "series": [
                                    {
                                        "type": "line",
                                        "name": "Eduskunta ka.",
                                        "showSymbol": False,
                                        "lineStyle": {
                                            "type": "dashed",
                                            "width": 1.5,
                                            "color": "#888888",
                                        },
                                        "itemStyle": {"color": "#888888"},
                                        "encode": {
                                            "x": "season_label",
                                            "y": "Eduskunta ka.",
                                        },
                                    },
                                    {
                                        "type": "line",
                                        "name": party,
                                        "showSymbol": True,
                                        "symbolSize": 5,
                                        "connectNulls": False,
                                        "lineStyle": {"width": 2.5},
                                        "areaStyle": {"opacity": 0.16},
                                        "itemStyle": {"color": PARTY_COLORS[party]},
                                        "encode": {
                                            "x": "season_label",
                                            "y": party,
                                        },
                                    },
                                ],
                            },
                            height=260,
                            key=f"edu_sm_{party}",
                            alt=(
                                f"{party}: {metric_label} vaalikausittain "
                                f"{season_order[0]}–{season_order[-1]} "
                                "verrattuna eduskunnan keskiarvoon"
                            ),
                        )

    st.divider()
    st.subheader("Ministerien yleisimmät oppilaitokset (Top 10)")
    schools_df = query_df(
        """
        SELECT
            school,
            minister_count,
            total_mp_count,
            ROUND(minister_share_pct / 100.0, 4) AS minister_share
        FROM marts.mart_minister_schools
        ORDER BY minister_count DESC
        LIMIT 10
        """
    )
    schools_plot = (
        schools_df.iloc[::-1]
        .reset_index(drop=True)
        .rename(
            columns={
                "minister_count": "Ministerit (kpl)",
                "total_mp_count": "Edustajat yht.",
                "minister_share": "Ministeriosuus %",
            }
        )
    )
    st.echarts_chart(
        {
            "legend": {"top": 0},
            "grid": {"top": 60, "left": 210, "right": 56, "bottom": 42},
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "dataset": {"source": schools_plot},
            "xAxis": [
                {
                    "type": "value",
                    "name": "Ministerit (kpl)",
                    "nameLocation": "middle",
                    "nameGap": 24,
                    "position": "bottom",
                },
                {
                    "type": "value",
                    "name": "Ministeriksi nousseiden osuus (%)",
                    "nameLocation": "middle",
                    "nameGap": 26,
                    "position": "top",
                    "min": 0,
                    "max": 1,
                    "axisLabel": {"formatter": "percent"},
                    "splitLine": {"show": False},
                },
            ],
            "yAxis": {"type": "category"},
            "series": [
                {
                    "type": "bar",
                    "name": "Ministerit (kpl)",
                    "xAxisIndex": 0,
                    "barGap": "15%",
                    "itemStyle": {"color": "#0052A5"},
                    "encode": {
                        "x": "Ministerit (kpl)",
                        "y": "school",
                        "tooltip": [
                            "Ministerit (kpl)",
                            "Edustajat yht.",
                        ],
                    },
                    "label": {"show": True, "position": "right"},
                },
                {
                    "type": "bar",
                    "name": "Ministeriosuus %",
                    "xAxisIndex": 1,
                    "itemStyle": {"color": "#E53935"},
                    "tooltip": {"valueFormatter": "percent"},
                    "encode": {
                        "x": "Ministeriosuus %",
                        "y": "school",
                        "tooltip": ["Ministeriosuus %"],
                    },
                    "label": {
                        "show": True,
                        "position": "right",
                        "formatter": "percent",
                    },
                },
            ],
        },
        height=110 + 46 * len(schools_plot),
        key="minister_schools_chart",
        alt=(
            "Ministerien yleisimmät oppilaitokset (Top 10): kaksi palkkia per oppilaitos — "
            "ministerien määrä (Helsingin yliopisto 58) ja ministeriosuus (Åbo Akademi 67 %, Hanken 63 %)"
        ),
    )
    st.caption(
        "Sininen palkki = ministerien lukumäärä (ala-akseli) · "
        "Punainen palkki = kuinka suuri osa oppilaitoksen kansanedustajista nousi ministeriksi (ylä-akseli)."
    )
