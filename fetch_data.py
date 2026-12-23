"""Combine French charging point data with municipal population data."""

from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"

CITIES = {
    "42218": "Saint-Étienne",
    "69123": "Lyon",
    "38185": "Grenoble",
    "63113": "Clermont-Ferrand",
    "21231": "Dijon",
    "35238": "Rennes",
    "44109": "Nantes",
    "33063": "Bordeaux",
}

# Lyon has nine municipal arrondissements.
LYON_MAPPING = {
    str(code): "69123"
    for code in range(69381, 69390)
}

PMR_MAPPING = {
    "Accessible mais non réservé PMR": "Accessible",
    "Réservé PMR": "Reserved PMR",
    "Non accessible": "Not accessible",
    "Accessibilité inconnue": "Unknown",
}

PAYMENT_MAPPING = {
    "true": "Supported",
    "false": "Not supported",
}


def load_charging_points():
    """Load and clean the selected charging point records."""

    columns = [
        "code_insee_commune",
        "id_station_itinerance",
        "id_pdc_itinerance",
        "nom_station",
        "adresse_station",
        "puissance_nominale",
        "accessibilite_pmr",
        "paiement_cb",
        "consolidated_longitude",
        "consolidated_latitude",
    ]

    df = pd.read_csv(
        RAW_DIR / "irve.csv",
        sep=None,
        engine="python",
        usecols=columns,
        dtype=str,
        encoding="utf-8-sig",
    )

    # Use the same geographic level for all cities.
    df["commune_code"] = df["code_insee_commune"].replace(
        LYON_MAPPING
    )

    df = df[df["commune_code"].isin(CITIES)].copy()

    df["city"] = df["commune_code"].map(CITIES)

    df = df.rename(columns={
        "id_station_itinerance": "station_id",
        "id_pdc_itinerance": "point_id",
        "nom_station": "station_name",
        "adresse_station": "address",
        "puissance_nominale": "power_kw",
        "consolidated_longitude": "longitude",
        "consolidated_latitude": "latitude",
    })

    df = df.dropna(subset=["point_id"])
    df = df.drop_duplicates(subset=["point_id"])

    for column in ["power_kw", "longitude", "latitude"]:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    df.loc[df["power_kw"] <= 0, "power_kw"] = float("nan")

    df["pmr_status"] = (
        df["accessibilite_pmr"]
        .str.strip()
        .map(PMR_MAPPING)
        .fillna("Unknown")
    )

    df["card_payment"] = (
        df["paiement_cb"]
        .str.strip()
        .str.lower()
        .map(PAYMENT_MAPPING)
        .fillna("Unknown")
    )

    return df


def load_population():
    """Load municipal population and combine Lyon districts."""

    df = pd.read_csv(
        RAW_DIR / "population.csv",
        sep=None,
        engine="python",
        usecols=["COM", "PMUN"],
        dtype=str,
        encoding="utf-8-sig",
    )

    df["commune_code"] = df["COM"].replace(LYON_MAPPING)

    df = df[df["commune_code"].isin(CITIES)].copy()

    # Avoid counting Lyon twice if a city total is available.
    if "69123" in df["COM"].values:
        df = df[~df["COM"].isin(LYON_MAPPING)].copy()

    df["population"] = pd.to_numeric(
        df["PMUN"], errors="raise"
    )

    return (
        df.groupby("commune_code", as_index=False)
        ["population"].sum()
    )


def calculate_statistics(points, population):
    """Calculate charging infrastructure indicators by city."""

    rows = []

    for code, city in CITIES.items():
        group = points[points["commune_code"] == code]

        total = len(group)

        pmr = group["pmr_status"].value_counts()
        payment = group["card_payment"].value_counts()

        accessible = int(pmr.get("Accessible", 0))
        reserved = int(pmr.get("Reserved PMR", 0))
        not_accessible = int(pmr.get("Not accessible", 0))
        pmr_unknown = int(pmr.get("Unknown", 0))

        card_supported = int(payment.get("Supported", 0))
        card_not_supported = int(
            payment.get("Not supported", 0)
        )
        card_unknown = int(payment.get("Unknown", 0))

        valid_power = int(group["power_kw"].notna().sum())
        fast = int((group["power_kw"] >= 50).sum())

        rows.append({
            "commune_code": code,
            "city": city,
            "charging_points": total,
            "charging_stations": group["station_id"].nunique(),
            "pmr_accessible": accessible,
            "pmr_reserved": reserved,
            "pmr_not_accessible": not_accessible,
            "pmr_unknown": pmr_unknown,
            "card_supported": card_supported,
            "card_not_supported": card_not_supported,
            "card_unknown": card_unknown,
            "fast_charging_points": fast,
            "valid_power_records": valid_power,
            "average_power_kw": group["power_kw"].mean(),
        })

    stats = pd.DataFrame(rows)

    # Join both datasets using the commune code.
    stats = stats.merge(
        population,
        on="commune_code",
        how="left",
        validate="one_to_one",
    )

    if stats["population"].isna().any():
        raise ValueError("Missing population for a selected city")

    if (stats["population"] <= 0).any():
        raise ValueError("Invalid population value")

    stats["points_per_10000"] = (
        stats["charging_points"]
        / stats["population"] * 10000
    )

    # Percentages of all charging points.
    for column in [
        "pmr_accessible",
        "pmr_reserved",
        "pmr_not_accessible",
        "pmr_unknown",
        "card_supported",
        "card_not_supported",
        "card_unknown",
    ]:
        stats[column + "_pct"] = (
            stats[column]
            / stats["charging_points"].replace(0, float("nan"))
            * 100
        )

    # Rates among records with known information.
    stats["pmr_accessible_known_pct"] = (
        (stats["pmr_accessible"] + stats["pmr_reserved"])
        / (stats["charging_points"] - stats["pmr_unknown"])
        .replace(0, float("nan"))
        * 100
    )

    stats["card_supported_known_pct"] = (
        stats["card_supported"]
        / (stats["charging_points"] - stats["card_unknown"])
        .replace(0, float("nan"))
        * 100
    )

    stats["fast_charging_pct"] = (
        stats["fast_charging_points"]
        / stats["valid_power_records"].replace(0, float("nan"))
        * 100
    )

    return stats.sort_values(
        "points_per_10000", ascending=False
    ).round(2)


def main():
    DATA_DIR.mkdir(exist_ok=True)

    print("Loading IRVE charging point data...")
    points = load_charging_points()

    print("Loading INSEE population data...")
    population = load_population()

    print("Combining datasets and calculating indicators...")
    stats = calculate_statistics(points, population)

    # Check the integration results.
    assert len(stats) == len(CITIES)
    assert stats["population"].notna().all()
    assert points["point_id"].is_unique

    assert stats["charging_points"].sum() == len(points)

    assert (
        stats[
            [
                "pmr_accessible",
                "pmr_reserved",
                "pmr_not_accessible",
                "pmr_unknown",
            ]
        ].sum(axis=1) == stats["charging_points"]
    ).all()

    assert (
        stats[
            [
                "card_supported",
                "card_not_supported",
                "card_unknown",
            ]
        ].sum(axis=1) == stats["charging_points"]
    ).all()

    stats.to_csv(
        DATA_DIR / "city_statistics.csv",
        index=False,
    )

    # Keep valid coordinates for the interactive map.
    map_points = points[
        points["longitude"].between(-180, 180)
        & points["latitude"].between(-90, 90)
    ].copy()

    map_columns = [
        "commune_code",
        "city",
        "point_id",
        "station_id",
        "station_name",
        "address",
        "longitude",
        "latitude",
        "power_kw",
        "pmr_status",
        "card_payment",
    ]

    map_points[map_columns].to_csv(
        DATA_DIR / "charging_points.csv",
        index=False,
    )

    print("\n===== INTEGRATED CITY STATISTICS =====")

    display_columns = [
        "city",
        "population",
        "charging_stations",
        "charging_points",
        "points_per_10000",
    ]

    print(stats[display_columns].to_string(index=False))

    print("\n===== ACCESSIBILITY AND EQUIPMENT (%) =====")

    print(stats[[
        "city",
        "pmr_accessible_pct",
        "pmr_reserved_pct",
        "pmr_not_accessible_pct",
        "pmr_unknown_pct",
        "card_supported_pct",
        "fast_charging_pct",
    ]].to_string(index=False))

    print("\n===== DATA INTEGRATION SUMMARY =====")
    print("Cities:", len(stats))
    print("Total population:", stats["population"].sum())
    print("Charging points:", len(points))
    print("Charging stations:", points["station_id"].nunique())
    print("Duplicate point IDs:", points["point_id"].duplicated().sum())
    print("Points with valid coordinates:", len(map_points))
    print("Points excluded from map:", len(points) - len(map_points))
    print("Unknown PMR records:", stats["pmr_unknown"].sum())
    print("Unknown payment records:", stats["card_unknown"].sum())

    print("\nGenerated files:")
    print(" - data/city_statistics.csv")
    print(" - data/charging_points.csv")

    print("\nData integration: SUCCESS")


if __name__ == "__main__":
    main()
