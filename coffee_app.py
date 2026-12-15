#Manhattan Coffee Shop Inspections
#Karolos Fix, Ke Liu, David Kioumejian, Sophie Cini, Kiann Hiranandani, CS230 Section 4

#Look up the inspection violations recorded for a Manhattan coffee shop.
#Data: manhattan_coffee_shop_violations.csv
#AI coding partner: ChatGPT.

#Run command: "python3 -m streamlit run coffee_app.py"

#[DEPLOY] https://manhattan-coffee-shops-app-rpwkhpqhti69g8k3eabqvw.streamlit.app/

from pathlib import Path

import matplotlib.pyplot as plt
import pydeck as pdk
import pandas as pd
import streamlit as st

# # [STR_CLEAN] IDENTIFY & EXPLAIN
# This function cleans building numbers, street names, and shop names
# .str.strip() removes leaving and trailing spaces
# .str.split() followed by .str.join (" " )reduces repeated whitespace
# in street names to single spaces
#Trace: "WEST 145 STREET" becomes ["WEST", "145", "STREET"] then "WEST 145 STREET". Building "410" becomes "410"

st.image('coffee.jpg',width=400)

def load_inspections(filename):
    inspections = pd.read_csv(filename, dtype={"building": str})
    inspections = inspections.drop_duplicates().copy()

    buildings = inspections["building"].fillna("")
    buildings = buildings.str.strip()

    streets = inspections["street"].fillna("")
    streets = streets.str.split()
    streets = streets.str.join(" ")

    inspections["address"] = (buildings + " " + streets).str.strip()
    inspections["dba"] = inspections["dba"].str.strip()

    dates = pd.to_datetime(inspections["inspection_date"])
    inspections["inspection_date"] = dates.dt.date
    return inspections


def make_shop_options(inspections):
    shops = inspections.drop_duplicates("camis").copy()
    shops = shops.sort_values(["dba", "address", "camis"])
    shops["label"] = shops["dba"] + ", " + shops["address"]
    label_counts = shops["label"].value_counts()

    options = {}
    for _, shop in shops.iterrows():
        label = shop["label"]
        shop_id = shop["camis"]
        if label_counts[label] > 1:
            label = f"{label} (ID {shop_id})"
        options[label] = shop_id

    return options


def make_violation_chart(violations):
    counts = violations["critical_flag"].value_counts()
    categories = ["Critical", "Not Critical"]
    colors = ["#AD432F", "#23756C"]

    if "Not Applicable" in counts:
        categories.append("Not Applicable")
        colors.append("#697787")

    totals = []
    for category in categories:
        totals.append(counts.get(category, 0))

    fig, ax = plt.subplots(figsize=(7, 2.6))
    bars = ax.barh(categories, totals, color=colors, height=0.55)
    ax.invert_yaxis()
    ax.bar_label(bars, padding=5)
    ax.set_title("Violations by critical flag", loc="left", fontweight="bold", pad=12)
    ax.set_xlabel("Number of violations")
    ax.set_xlim(0, max(totals) + 1)
    ax.set_xticks(range(0, max(totals) + 1))
    fig.tight_layout()
    return fig


def show_shop_violations(inspections):
    st.subheader("What violations were recorded for this shop?")
    options = make_shop_options(inspections)
    choice = st.selectbox("Choose a coffee shop", list(options), index=None)
    if choice is None:
        return

    shop_id = options[choice]
    shop_rows = inspections[inspections["camis"] == shop_id]
    inspection_date = shop_rows["inspection_date"].iloc[0]
    st.write("Inspection date:", str(inspection_date))
    details = ["violation_code", "violation_description"]
    violations = shop_rows.dropna(subset=details, how="all")

    if violations.empty:
        action = shop_rows["action"].iloc[0]
        if pd.notna(action):
            st.info(action)
        else:
            st.info("No violation details are listed for this shop in the dataset.")
        return

    columns = ["violation_code", "violation_description", "critical_flag"]
    table = violations[columns].copy()
    table.columns = ["Code", "Violation", "Critical flag"]

    st.write("Violation records:", len(table))
    chart = make_violation_chart(violations)
    st.pyplot(chart)
    plt.close(chart)
    st.table(table.set_index("Code"))

GRADE_LIMITS = {'A': 13, 'B': 27, 'C': None}  # None = no upper limit
MAP_COLUMNS = ['camis', 'dba', 'address', 'score', 'latitude',
               "longitude", "inspection_date"]
#[AI_REWRITE]
Manual_Coords = {
    50048642: (40.755555, -73.978050),  # Gregory's Coffee, 12 E 46th St
    41438319: (40.789444, -73.961944),  # Central Park Tennis Snack Bar
    40909205: (40.752655, -73.977295),  # Starbucks, Grand Central Terminal
    50145652: (40.823719, -73.9416),  # The Oma Shop, 2754 Frederick Douglass Blvd
    50181207: (40.80667, -73.95396),  # Ganache Coffee, 2217 Frederick Douglass Blvd
    50119336: (40.825434, -73.940452),  # Common Good Harlem, 2801 Frederick Douglass Blvd
    50093418: (40.8194375, -73.9438125),  # NBHD Brulee, 2620 Frederick Douglass Blvd
}

def fix_missing_coordinates(inspections):
    fixed = inspections.copy()
    for camis, (lat, lon) in Manual_Coords.items():
        rows = inspections["camis"] == camis
        fixed.loc[rows, ["latitude", "longitude"]] = [lat, lon]
    return fixed

def maketable(rows, columns, new_names):
    table = rows[columns].copy()
    table.columns = new_names
    return table

def score_color(score):
    if score <= GRADE_LIMITS['A']:
        return [35, 117, 108, 190]
    if score <= GRADE_LIMITS['B']:
        return [230, 160, 40, 200]
    return [173, 67, 47, 210]

def make_map(shops):
    map_data = shops[['dba', 'address', 'score', 'latitude', 'longitude']].copy()
    map_data['score'] = map_data['score'].astype(int)
    map_data['color'] = map_data['score'].apply(score_color)

    layer = pdk.Layer('ScatterplotLayer', data=map_data,
                      get_position='[longitude, latitude]',
                      get_fill_color='color', get_radius=40,
                      radius_min_pixels=4, pickable=True)
    view = pdk.ViewState(latitude=40.78, longitude=-73.97, zoom=11)
    tooltip = {'html': '<b>{dba}</b><br/>{address}<br/>Score: {score}'}
    return pdk.Deck(layers=[layer], initial_view_state=view, tooltip=tooltip)

def show_score_map(inspections):
    st.subheader('Which coffee shops have a score below the chosen grade limit?')

def show_score_map(inspections):
    st.subheader('Show shops with this grade or better')
    missing = [col for col in MAP_COLUMNS if col not in inspections.columns] # [INPUT_CHECK]
    if missing:
        st.error('Cannot build the map, missing columns: ' + ','.join(missing)) # [LIST_COMP]
        return

    grade = st.select_slider('Slide to choose a grade', options=list(GRADE_LIMITS),
                             value='A')

    inspections = fix_missing_coordinates(inspections)
    scored = inspections.dropna(subset=['score', 'latitude', 'longitude'])
    scored = scored[(scored["latitude"] != 0) & (scored["longitude"] != 0)]
    latest = (scored.sort_values('inspection_date')
                    .groupby('camis', as_index=False)
                    .last())

    limit = GRADE_LIMITS[grade]
    if limit is None:
        limit = latest['score'].max()
    shops = latest[latest['score'] <= limit].copy()

    st.write(f'Shops with a latest score of {int(limit)} or lower: {len(shops)}')

    if shops.empty:
        st.info('No shops match this grade limit.')
        return

    st.pydeck_chart(make_map(shops))

    table = maketable(shops,
                       ['dba', 'address', 'score', 'inspection_date'],
                       ['Shop', 'Address', 'Score', 'Last inspection'])
    st.dataframe(table.sort_values('Score').set_index('Shop'))

# # [DICT_DRIVEN] IDENTIFY & EXPLAIN
# This dictionary connects grade codes to explinaitons.
# show_grade_results() displays GRADE_LABELS[grade]
#Example: selected "A" retirives the explanation under "A"
GRADE_LABELS = {
    "A": "A means 0 to 13 violation points (best grade)",
    "B": "B means 14 to 27 violation points",
    "C": "C means 28 or more violation points",
    "N": "N means the shop has not been graded yet",
    "Z": "Z means the grade is pending",
    "P": "P means the grade is pending after the shop reopened",
}
GRADE_COLUMNS = ["camis", "dba", "address", "zipcode", "score",
                 "grade", "inspection_date"]


def latest_grades(inspections):

    graded = inspections.dropna(subset=["grade", "score"]).copy()
    graded["grade"] = graded["grade"].str.strip()
    graded = graded.sort_values("inspection_date", ascending=False)
    latest = graded.drop_duplicates("camis")


    # # [LIST_COMP] REVISE/REWRITE
# Replaced the original loop with a list comprehension
# Example: 10001.0 becomes "10001"; nonpositive or missing
# numeric ZIP values become "unknown"
    latest["zip"] = [
        str(int(code)) if code > 0 else "unknown"
        for code in latest["zipcode"]
    ]
    return latest


def make_score_chart(shops, grade):
    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.hist(shops["score"], bins=10, color="#23756C", edgecolor="white")
    ax.set_title(f"Violation points of grade {grade} coffee shops",
                 loc="left", fontweight="bold", pad=12)
    ax.set_xlabel("Violation points (lower is better)")
    ax.set_ylabel("Number of coffee shops")
    fig.tight_layout()
    return fig


def show_grade_results(inspections):
    st.subheader("Which coffee shops received a certain grade?")
    st.write("Inspectors give points for every problem they find, so fewer points "
             "is better. This part uses the most recent graded inspection of each shop.")


    try:
        latest = latest_grades(inspections[GRADE_COLUMNS])
    except KeyError:
        st.error("Cannot show grades because a column is missing from the data.")
        return
    if len(latest) == 0:
        st.info("No graded inspections were found in the dataset.")
        return

    grades_in_data = list(latest["grade"].unique())
    grade_options = [g for g in GRADE_LABELS if g in grades_in_data]
        # #[INPUT_CHECK] AUGMENT
    # Records may exist without any recongized grade codes.
    # Example: only grade "X" produces an empty options list
    #$ display a message and stop before creating the dropdown
    if not grade_options:
        st.info("No recognized grade codes were found in the data.")
        return

    grade = st.selectbox("Choose a grade", grade_options)
    st.write(GRADE_LABELS[grade])

    zip_options = sorted(latest["zip"].unique())
    chosen_zips = st.multiselect("Only show these ZIP codes "
                                 "(leave empty to see all of Manhattan)", zip_options)

    area = latest
    if len(chosen_zips) > 0:
        in_chosen = []
        for z in latest["zip"]:
            in_chosen.append(z in chosen_zips)
        area = latest[in_chosen]
    shops = area[area["grade"] == grade]
    if len(shops) == 0:
        st.info(f"No coffee shops with grade {grade} in the ZIP codes you chose. "
                "Try another grade or add more ZIP codes.")
        return

    percent = round(len(shops) / len(area) * 100, 1)
    st.write(f"{len(shops)} of {len(area)} coffee shops in this area have "
             f"grade {grade} ({percent}%).")

    chart = make_score_chart(shops, grade)
    st.pyplot(chart)
    plt.close(chart)

    table = shops.sort_values(["score", "dba"])
    table = table[["dba", "address", "zip", "score", "inspection_date"]].copy()
    table["score"] = table["score"].astype(int)
    table.columns = ["Shop", "Address", "ZIP", "Violation points", "Graded on"]
    st.dataframe(table.set_index("Shop"))

    st.write("Note: a grade only shows how one inspection went. N and Z shops "
             "are not always worse, their grade just is not final yet.")


# ================================ main ================================

def main():
    image = Path(__file__).parent / "images" / "coffee.jpg"
    if image.exists():
        st.image(str(image), width=400)
    st.title("Manhattan Coffee Shop Inspections")
    filename = Path(__file__).with_name("manhattan_coffee_shop_violations.csv")
    try:
        inspections = load_inspections(filename)
    except FileNotFoundError:
        st.error("Place manhattan_coffee_shop_violations.csv in the same folder as coffee_app.py.")
        return

    show_shop_violations(inspections)
    st.divider()
    show_score_map(inspections)
    st.divider()
    show_grade_results(inspections)


if __name__ == "__main__":
    main()
