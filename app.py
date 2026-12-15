from pathlib import Path
import duckdb
import streamlit as st

DB_PATH = Path("data/eduskunta.duckdb")

st.set_page_config(
    page_title="Eduskunta — Kansanedustajien sidonnaisuudet & vaikuttaminen",
    page_icon="🏛️",
    layout="wide",
)


@st.cache_data(ttl=300)
def query_df(sql: str, params: list | None = None):
    """Run a read-only SQL query against DuckDB marts.* and return a DataFrame."""
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        if params:
            return con.execute(sql, params).df()
        return con.execute(sql).df()
    finally:
        con.close()


def main() -> None:
    st.title("🏛️ Eduskunta — Kansanedustajien sidonnaisuudet & vaikuttaminen")
    st.caption(
        "Lähde: Eduskunnan avoin data (MemberOfParliament) · "
        "ELT-putki: Python → DuckDB (`raw`) → dbt (`staging` → `marts`) · "
        "Tämä sovellus lukee ainoastaan `marts.*`-tauluista."
    )

    if not DB_PATH.exists():
        st.error(
            f"Tietokantaa `{DB_PATH}` ei löytynyt. Aja ensin koko putki:\n\n"
            "`python src/run_pipeline.py`"
        )
        return

    # Top KPIs
    kpi = query_df(
        """
        SELECT
            COUNT(*) AS total_mps,
            SUM(CASE WHEN is_active THEN 1 ELSE 0 END) AS active_mps,
            (SELECT COUNT(*) FROM marts.fct_disclosures) AS total_disclosures,
            (SELECT COUNT(*) FROM marts.fct_committees WHERE is_current AND is_committee) AS active_committee_seats
        FROM marts.dim_mps
        """
    ).iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Nykyiset kansanedustajat", f"{int(kpi['active_mps']):,}")
    c2.metric("Kaikki kansanedustajat (1907–)", f"{int(kpi['total_mps']):,}")
    c3.metric("Todelliset sidonnaisuudet", f"{int(kpi['total_disclosures']):,}")
    c4.metric("Nykyiset valiokuntapaikat", f"{int(kpi['active_committee_seats']):,}")

    tab_overview, tab_mp, tab_committees, tab_ministers = st.tabs(
        [
            "📊 Yleiskatsaus",
            "🔎 Kansanedustajahaku",
            "🏛️ Valiokunnat & sidonnaisuudet",
            "🎖️ Ministerihistoria",
        ]
    )

    # --- TAB 1: OVERVIEW ---
    with tab_overview:
        col_left, col_right = st.columns(2)

        with col_left:
            st.subheader("Sidonnaisuudet eduskuntaryhmittäin (nykyiset)")
            party_df = query_df("SELECT * FROM marts.mart_party_disclosures")
            st.bar_chart(
                party_df.set_index("party")["avg_disclosures_per_mp"],
                horizontal=True,
            )
            st.dataframe(
                party_df.rename(
                    columns={
                        "party": "Eduskuntaryhmä",
                        "active_mps": "Edustajat",
                        "total_disclosures": "Sidonnaisuudet yht.",
                        "avg_disclosures_per_mp": "Ka. / edustaja",
                        "mps_with_disclosures": "Ilmoittaneet",
                    }
                ),
                width="stretch",
                hide_index=True,
            )

        with col_right:
            st.subheader("Sidonnaisuudet kategorioittain")
            cat_df = query_df(
                """
                SELECT
                    category_group,
                    COUNT(*) AS item_count
                FROM marts.fct_disclosures
                GROUP BY category_group
                ORDER BY item_count DESC
                """
            )
            st.bar_chart(
                cat_df.set_index("category_group")["item_count"],
                horizontal=True,
            )

            st.subheader("Vaalipiirit (ka. sidonnaisuuksia / nykyinen edustaja)")
            const_df = query_df(
                """
                SELECT
                    constituency AS Vaalipiiri,
                    COUNT(*) AS Edustajat,
                    SUM(disclosure_count) AS Sidonnaisuudet,
                    ROUND(AVG(disclosure_count), 2) AS "Ka. / edustaja"
                FROM marts.dim_mps
                WHERE is_active
                GROUP BY constituency
                ORDER BY "Ka. / edustaja" DESC
                """
            )
            st.dataframe(const_df, width="stretch", hide_index=True)

    # --- TAB 2: MP EXPLORER ---
    with tab_mp:
        st.subheader("Hae ja tarkastele kansanedustajia")

        f1, f2, f3, f4 = st.columns([2, 2, 2, 1])
        search = f1.text_input("Hae nimellä tai ammatilla", placeholder="esim. Orpo, Kiuru, Zyskowicz")

        parties = query_df(
            "SELECT DISTINCT party FROM marts.dim_mps ORDER BY party"
        )["party"].tolist()
        selected_party = f2.selectbox("Eduskuntaryhmä", ["Kaikki"] + parties)

        constituencies = query_df(
            "SELECT DISTINCT constituency FROM marts.dim_mps ORDER BY constituency"
        )["constituency"].tolist()
        selected_const = f3.selectbox("Vaalipiiri", ["Kaikki"] + constituencies)

        active_only = f4.checkbox("Vain nykyiset", value=True)

        where_clauses = ["1=1"]
        params: list = []
        if active_only:
            where_clauses.append("is_active = TRUE")
        if selected_party != "Kaikki":
            where_clauses.append("party = ?")
            params.append(selected_party)
        if selected_const != "Kaikki":
            where_clauses.append("constituency = ?")
            params.append(selected_const)
        if search.strip():
            where_clauses.append(
                "(LOWER(full_name) LIKE ? OR LOWER(COALESCE(profession, '')) LIKE ?)"
            )
            like = f"%{search.strip().lower()}%"
            params.extend([like, like])

        mp_df = query_df(
            f"""
            SELECT
                person_id,
                full_name,
                party,
                constituency,
                birth_year,
                profession,
                disclosure_count,
                current_committee_count,
                minister_role_count
            FROM marts.dim_mps
            WHERE {' AND '.join(where_clauses)}
            ORDER BY disclosure_count DESC, full_name ASC
            """,
            params,
        )

        st.write(f"Löytyi **{len(mp_df)}** kansanedustajaa.")
        st.dataframe(
            mp_df.rename(
                columns={
                    "person_id": "ID",
                    "full_name": "Nimi",
                    "party": "Eduskuntaryhmä",
                    "constituency": "Vaalipiiri",
                    "birth_year": "Syntymävuosi",
                    "profession": "Ammatti",
                    "disclosure_count": "Sidonnaisuudet",
                    "current_committee_count": "Valiokunnat (nyk.)",
                    "minister_role_count": "Ministerinimitykset",
                }
            ),
            width="stretch",
            hide_index=True,
        )

        if not mp_df.empty:
            mp_options = {
                f"{row['full_name']} ({row['party']})": int(row["person_id"])
                for _, row in mp_df.iterrows()
            }
            chosen_label = st.selectbox(
                "Valitse kansanedustaja tarkempaan tarkasteluun",
                list(mp_options.keys()),
            )
            chosen_id = mp_options[chosen_label]

            d_col, c_col = st.columns(2)
            with d_col:
                st.markdown("**Sidonnaisuudet (`marts.fct_disclosures`)**")
                mp_disc = query_df(
                    """
                    SELECT
                        category_group AS Kategoria,
                        disclosure_detail AS Kuvaus
                    FROM marts.fct_disclosures
                    WHERE person_id = ?
                    ORDER BY category_group
                    """,
                    [chosen_id],
                )
                if mp_disc.empty:
                    st.info("Ei ilmoitettuja sidonnaisuuksia.")
                else:
                    st.dataframe(mp_disc, width="stretch", hide_index=True)

            with c_col:
                st.markdown("**Valiokuntajäsenyydet (`marts.fct_committees`)**")
                mp_comm = query_df(
                    """
                    SELECT
                        committee_name AS Toimielin,
                        role AS Rooli,
                        start_year AS Alkuvuosi,
                        end_year AS Loppuvuosi,
                        is_current AS Nykyinen
                    FROM marts.fct_committees
                    WHERE person_id = ?
                    ORDER BY is_current DESC, start_year DESC NULLS LAST
                    """,
                    [chosen_id],
                )
                if mp_comm.empty:
                    st.info("Ei valiokuntajäsenyyksiä.")
                else:
                    st.dataframe(mp_comm, width="stretch", hide_index=True)

    # --- TAB 3: COMMITTEES & DISCLOSURES ---
    with tab_committees:
        st.subheader("Valta & sidonnaisuudet: nykyiset valiokunnat")
        committees = query_df(
            """
            SELECT DISTINCT committee_name
            FROM marts.fct_committees
            WHERE is_current AND is_committee
            ORDER BY committee_name
            """
        )["committee_name"].tolist()

        default_idx = (
            committees.index("Valtiovarainvaliokunta")
            if "Valtiovarainvaliokunta" in committees
            else 0
        )

        cc1, cc2 = st.columns(2)
        selected_committee = cc1.selectbox(
            "Valitse valiokunta", committees, index=default_idx
        )

        categories = query_df(
            "SELECT DISTINCT category_group FROM marts.fct_disclosures ORDER BY category_group"
        )["category_group"].tolist()
        selected_cat = cc2.selectbox("Suodata sidonnaisuuskategoria", ["Kaikki"] + categories)

        cat_sql = "AND d.category_group = ?" if selected_cat != "Kaikki" else ""
        cat_params = [selected_committee] + ([selected_cat] if selected_cat != "Kaikki" else [])

        cross_df = query_df(
            f"""
            SELECT
                c.full_name AS Nimi,
                c.party AS Eduskuntaryhmä,
                c.role AS Valiokuntarooli,
                d.category_group AS Kategoria,
                d.disclosure_detail AS Sidonnaisuus
            FROM marts.fct_committees AS c
            INNER JOIN marts.fct_disclosures AS d
                ON c.person_id = d.person_id
            WHERE c.is_current
              AND c.committee_name = ?
              {cat_sql}
            ORDER BY c.full_name, d.category_group
            """,
            cat_params,
        )

        st.write(
            f"Valiokunnassa **{selected_committee}** löytyi **{len(cross_df)}** sidonnaisuusmerkintää."
        )
        st.dataframe(cross_df, width="stretch", hide_index=True)

    # --- TAB 4: MINISTERS ---
    with tab_ministers:
        st.subheader("Ministerihistoria (1907–nykyhetki)")
        top_min_df = query_df(
            """
            SELECT
                full_name AS Nimi,
                party AS Eduskuntaryhmä,
                constituency AS Vaalipiiri,
                minister_role_count AS Ministerinimitykset
            FROM marts.dim_mps
            WHERE minister_role_count > 0
            ORDER BY minister_role_count DESC, full_name ASC
            LIMIT 20
            """
        )
        st.markdown("**Top 20 kansanedustajaa ministerinimitysten määrän mukaan**")
        st.dataframe(top_min_df, width="stretch", hide_index=True)

        cabinet_search = st.text_input(
            "Suodata hallituksen tai ministerisalkun mukaan",
            placeholder="esim. Orpo, Marin, Lipponen, valtiovarainministeri",
        )
        min_params: list = []
        min_where = ""
        if cabinet_search.strip():
            min_where = "WHERE LOWER(COALESCE(cabinet, '')) LIKE ? OR LOWER(role) LIKE ?"
            like = f"%{cabinet_search.strip().lower()}%"
            min_params = [like, like]

        min_detail_df = query_df(
            f"""
            SELECT
                full_name AS Nimi,
                party AS Eduskuntaryhmä,
                role AS Tehtävä,
                cabinet AS Hallitus,
                start_year AS Alkuvuosi,
                end_year AS Loppuvuosi
            FROM marts.fct_ministers
            {min_where}
            ORDER BY start_year DESC NULLS LAST, full_name ASC
            LIMIT 200
            """,
            min_params,
        )
        st.dataframe(min_detail_df, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
