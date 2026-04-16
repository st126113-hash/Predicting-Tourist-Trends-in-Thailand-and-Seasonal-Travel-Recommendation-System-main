from flask import Flask, render_template, request, jsonify  # Import Flask tools for routing, HTML rendering, and JSON responses
import pandas as pd  # Import pandas to read and process CSV files
from pathlib import Path  # Import Path to build file paths safely

app = Flask(__name__)  # Create the Flask application object

BASE_DIR = Path(__file__).resolve().parent  # Get the folder where app.py is located
OUTPUT_DIR = BASE_DIR / "deploy_outputs"  # Define the folder that stores exported CSV files

forecast_path = OUTPUT_DIR / "forecast_summary.csv"  # Build the path to forecast summary CSV
places_path = OUTPUT_DIR / "place_recommendations.csv"  # Build the path to place recommendations CSV

forecast_df = pd.read_csv(forecast_path)  # Load forecast summary data into a DataFrame
places_df = pd.read_csv(places_path)  # Load place recommendation data into a DataFrame

# ---------- Basic cleaning for forecast data ----------
forecast_df["year"] = forecast_df["year"].astype(int)  # Ensure year is stored as integer
forecast_df["month_num"] = forecast_df["month_num"].astype(int)  # Ensure month number is stored as integer
forecast_df["month_name"] = forecast_df["month_name"].astype(str)  # Ensure month name is stored as text

# ---------- Basic cleaning for place recommendation data ----------
places_df["recommended_period"] = places_df["recommended_period"].fillna("").astype(str)  # Ensure recommended period is text
places_df["recommendation_level"] = places_df["recommendation_level"].fillna("").astype(str)  # Ensure recommendation level is text
places_df["place_name"] = places_df["place_name"].fillna("").astype(str)  # Replace missing place names with empty text
places_df["province_name"] = places_df["province_name"].fillna("").astype(str)  # Replace missing province names with empty text
places_df["category"] = places_df["category"].fillna("").astype(str)  # Replace missing category values with empty text
places_df["description"] = places_df["description"].fillna("").astype(str)  # Replace missing descriptions with empty text
places_df["season_label"] = places_df["season_label"].fillna("").astype(str)  # Ensure season label is text
places_df["crowd_level"] = places_df["crowd_level"].fillna("").astype(str)  # Ensure crowd level is text
places_df["weather_condition"] = places_df["weather_condition"].fillna("").astype(str)  # Ensure weather condition is text

# ---------- Category mapping ----------
CATEGORY_MAP = {
    "2": "Hotel / Accommodation",   # Category code 2 is shown as hotel or accommodation
    "3": "Attraction / Landmark",   # Category code 3 is shown as attraction or landmark
    "6": "Shop / Market",           # Category code 6 is shown as shop or market
    "8": "Restaurant / Cafe",       # Category code 8 is shown as restaurant or cafe
    "13": "Other"                   # Category code 13 is shown as other
}

# ---------- Dropdown options for the homepage ----------
month_options = (
    forecast_df[["month_num", "month_name"]]  # Keep only the month number and month name columns
    .drop_duplicates()  # Remove duplicate month rows
    .sort_values("month_num")  # Sort months in calendar order
    .to_dict(orient="records")  # Convert rows to dictionaries for HTML rendering
)

year_options = sorted(forecast_df["year"].unique().tolist())  # Create a sorted list of available years


def clean_description_text(text: str, max_len: int = 120) -> str:
    text = str(text).strip()  # Remove extra spaces at the beginning and end
    text = text.replace("???s", "'s").replace("??", "")  # Fix simple broken encoding patterns
    text = " ".join(text.split())  # Collapse repeated spaces into a single space

    if not text:
        return "No description available."  # Return fallback text if description is empty

    if len(text) > max_len:
        text = text[:max_len].rsplit(" ", 1)[0] + "..."  # Shorten long descriptions without cutting in the middle of a word

    return text  # Return cleaned description text


@app.route("/")
def home():
    return render_template(
        "index.html",
        years=year_options,   # Pass year dropdown options to the template
        months=month_options  # Pass month dropdown options to the template
    )


@app.route("/api/recommend", methods=["POST"])
def recommend():
    data = request.get_json()  # Read JSON data sent from the frontend

    year = int(data["year"])  # Read selected year
    month_num = int(data["month_num"])  # Read selected month number

    selected = forecast_df[
        (forecast_df["year"] == year) &
        (forecast_df["month_num"] == month_num)
    ]  # Filter forecast data to the selected year and month

    if selected.empty:
        return jsonify({"error": "No forecast data found for the selected month."}), 404  # Return an error if the selected month is missing

    row = selected.iloc[0]  # Get the first matching forecast row
    recommended_period = f"{row['month_name']} {row['year']}"  # Build the period label used by the place recommendations

    matched_places = places_df[
        places_df["recommended_period"] == recommended_period
    ].copy()  # Filter all place recommendations for the selected period

    places_payload = []  # Prepare a list that will be returned to the frontend

    for idx, (_, place_row) in enumerate(matched_places.iterrows(), start=1):
        raw_category = str(place_row["category"]).strip()  # Read the raw category code
        readable_category = CATEGORY_MAP.get(raw_category, "Unknown Category")  # Convert raw category code to readable label

        places_payload.append({
            "rank": idx,  # Preserve the original ranking order from the recommendation table
            "place_name": place_row["place_name"],  # Place name for display
            "province_name": place_row["province_name"],  # Province name for display
            "category": readable_category,  # Human-readable category label
            "description": clean_description_text(place_row["description"]),  # Clean and shorten the description
            "season_label": place_row["season_label"],  # Include season label for future UI expansion
            "crowd_level": place_row["crowd_level"],  # Include crowd level for future UI expansion
            "weather_condition": place_row["weather_condition"]  # Include weather condition for future UI expansion
        })

    result = {
        "recommended_period": recommended_period,  # Example: Jun 2027
        "predicted_tourists": round(float(row["predicted_tourists"]), 2),  # Show predicted tourists rounded to 2 decimals
        "crowd_level": row["crowd_level"],  # Show forecast crowd level
        "weather_condition": row["weather_condition"],  # Show weather condition
        "holiday_count": int(row["holiday_count"]),  # Show number of holidays in the selected month
        "recommendation_level": row["recommendation_level"],  # Show recommendation level
        "season_label": row["season_label"],  # Show season label
        "tourism_period": row["tourism_period"],  # Show tourism period label
        "places": places_payload  # Return all matching places for frontend filtering
    }

    return jsonify(result)  # Send the final result back to the frontend


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)  # Run the app locally and expose port 5000