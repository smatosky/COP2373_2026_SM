"""
SpencerMatosky_ProgrammingExercise_13.py

A console application that builds a SQLite database named population_SM
(the file population_SM.db) with a table called population that has the
fields city, year, and population. The program inserts 2025 population
data for 10 Florida cities, simulates 20 more years of population growth
and decline (a different random rate each year for each city) and
inserts that data too. The user then chooses one of the 10 cities, and
matplotlib draws a chart of that city's population over the years.

Usage:
    python SpencerMatosky_ProgrammingExercise_13.py           run the program
    python SpencerMatosky_ProgrammingExercise_13.py --test    run the tests
"""

import os
import random
import sqlite3
import sys
import tempfile

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

# Initials used to name the database: population_SM
INITIALS = "SM"
DB_NAME = f"population_{INITIALS}.db"

# The database file is kept in the same folder as this program
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), DB_NAME)

# The year of the real data and how many years to simulate after it
START_YEAR = 2025
YEARS_TO_SIMULATE = 20

# Lowest and highest yearly change in population (-3% to +5%)
MIN_RATE = -0.03
MAX_RATE = 0.05

# Approximate 2025 populations of 10 Florida cities: (city, population)
CITY_POPULATIONS_2025 = [
    ("Miami", 460000),
    ("Tampa", 410000),
    ("Orlando", 320000),
    ("St. Petersburg", 265000),
    ("Port St. Lucie", 245000),
    ("Cape Coral", 215000),
    ("Tallahassee", 200000),
    ("North Port", 96000),
    ("Sarasota", 58000),
    ("Nokomis", 3700),
]


def create_database(db_path):
    """
    Create the population database and the population table.

    The table has the fields city, year, and population. Any older
    population table is removed first, so running the program again
    starts with fresh data. The city and year together are the primary
    key, so the same city cannot be stored twice for the same year.

    Args:
        db_path (str): the path of the database file to create.

    Returns:
        None
    """
    connection = sqlite3.connect(db_path)
    try:
        connection.execute("DROP TABLE IF EXISTS population")
        connection.execute(
            "CREATE TABLE population ("
            "city TEXT NOT NULL, "
            "year INTEGER NOT NULL, "
            "population INTEGER NOT NULL, "
            "PRIMARY KEY (city, year))"
        )
        connection.commit()
    finally:
        connection.close()


def insert_initial_data(db_path):
    """
    Insert the 2025 population of each of the 10 cities.

    Args:
        db_path (str): the path of the database file.

    Returns:
        int: the number of rows inserted.
    """
    rows = [(city, START_YEAR, people)
            for city, people in CITY_POPULATIONS_2025]

    connection = sqlite3.connect(db_path)
    try:
        connection.executemany(
            "INSERT INTO population (city, year, population) "
            "VALUES (?, ?, ?)",
            rows,
        )
        connection.commit()
    finally:
        connection.close()

    return len(rows)


def simulate_growth(db_path, years=YEARS_TO_SIMULATE, seed=None):
    """
    Simulate population growth and decline and insert it into the table.

    Starting from each city's 2025 population, a random yearly rate
    between MIN_RATE (-3%) and MAX_RATE (+5%) is chosen for every year,
    so a city can grow in one year and shrink in the next. The new
    population is rounded to a whole number.

    Args:
        db_path (str): the path of the database file.
        years (int): the number of years to simulate (default 20).
        seed (int or None): a number that makes the random rates repeat
            the same way each time (default None, which is random).

    Returns:
        int: the number of rows inserted.
    """
    generator = random.Random(seed)
    new_rows = []

    connection = sqlite3.connect(db_path)
    try:
        starting_rows = connection.execute(
            "SELECT city, population FROM population WHERE year = ?",
            (START_YEAR,),
        ).fetchall()

        # Simulate each city one year at a time, starting from 2025
        for city, current_population in starting_rows:
            for year in range(START_YEAR + 1, START_YEAR + years + 1):
                rate = generator.uniform(MIN_RATE, MAX_RATE)
                current_population = round(current_population * (1 + rate))
                new_rows.append((city, year, current_population))

        connection.executemany(
            "INSERT INTO population (city, year, population) "
            "VALUES (?, ?, ?)",
            new_rows,
        )
        connection.commit()
    finally:
        connection.close()

    return len(new_rows)


def get_cities(db_path):
    """
    Get the names of the cities in the population table.

    Args:
        db_path (str): the path of the database file.

    Returns:
        list of str: the city names in alphabetical order.
    """
    connection = sqlite3.connect(db_path)
    try:
        rows = connection.execute(
            "SELECT DISTINCT city FROM population ORDER BY city"
        ).fetchall()
    finally:
        connection.close()

    return [row[0] for row in rows]


def get_city_data(db_path, city):
    """
    Get the years and populations stored for one city.

    Args:
        db_path (str): the path of the database file.
        city (str): the name of the city.

    Returns:
        tuple: (years, populations), two lists in year order (both are
            empty if the city is not in the table).
    """
    connection = sqlite3.connect(db_path)
    try:
        rows = connection.execute(
            "SELECT year, population FROM population "
            "WHERE city = ? ORDER BY year",
            (city,),
        ).fetchall()
    finally:
        connection.close()

    return [row[0] for row in rows], [row[1] for row in rows]


def parse_choice(text, count):
    """
    Convert the user's menu entry into a list position.

    Args:
        text (str): the text the user entered.
        count (int): the number of options in the menu.

    Returns:
        int: the position in the list (0 is the first option).

    Raises:
        ValueError: if the text is not a whole number from 1 to count.
    """
    text = text.strip()

    if not text.isdecimal():
        raise ValueError(f"'{text}' is not a number.")

    number = int(text)
    if number < 1 or number > count:
        raise ValueError(f"Please choose a number from 1 to {count}.")

    return number - 1


def choose_city(cities):
    """
    Show the cities as numbered options and ask the user to pick one.

    Keeps asking until the user makes a valid choice.

    Args:
        cities (list of str): the city names to choose from.

    Returns:
        str: the name of the city the user chose.
    """
    print("\nChoose a Florida city to view:")

    # Loop through the cities, numbering the options starting at 1
    for number, city in enumerate(cities, start=1):
        print(f"  {number}. {city}")

    # Loop until the user enters a valid choice
    while True:
        text = input(f"Enter a number (1-{len(cities)}): ")
        try:
            return cities[parse_choice(text, len(cities))]
        except ValueError as error:
            print(f"Invalid choice: {error}")


def plot_city(city, years, populations, show=True):
    """
    Draw a chart of one city's population growth and decline.

    Each yearly segment of the line is green when the population grew
    and red when it declined. The first and last populations are
    labeled, and the title shows the net change.

    Args:
        city (str): the name of the city.
        years (list of int): the years on the x-axis.
        populations (list of int): the populations on the y-axis.
        show (bool): True to open the chart window (default True).

    Returns:
        matplotlib.figure.Figure: the finished chart.
    """
    figure, axes = plt.subplots(figsize=(10, 6))

    # Draw one line segment per year: green for growth, red for decline
    for index in range(len(years) - 1):
        grew = populations[index + 1] >= populations[index]
        color = "tab:green" if grew else "tab:red"
        axes.plot(years[index:index + 2], populations[index:index + 2],
                  color=color, linewidth=2.5)

    axes.scatter(years, populations, color="black", s=18, zorder=3)

    # Label the first and last points, on the side away from the line
    first_offset = -16 if populations[1] >= populations[0] else 10
    last_offset = 10 if populations[-1] >= populations[-2] else -16
    axes.annotate(f"{populations[0]:,}", (years[0], populations[0]),
                  textcoords="offset points", xytext=(0, first_offset),
                  ha="center")
    axes.annotate(f"{populations[-1]:,}", (years[-1], populations[-1]),
                  textcoords="offset points", xytext=(0, last_offset),
                  ha="center")

    net_change = (populations[-1] - populations[0]) / populations[0] * 100
    axes.set_title(
        f"Simulated Population of {city}, FL ({years[0]}-{years[-1]})\n"
        f"Net change: {net_change:+.1f}%"
    )
    axes.set_xlabel("Year")
    axes.set_ylabel("Population")
    axes.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    axes.set_xticks(years[::2])
    axes.margins(y=0.12)
    axes.grid(True, alpha=0.3)
    axes.legend(handles=[
        Line2D([0], [0], color="tab:green", linewidth=2.5, label="Growth"),
        Line2D([0], [0], color="tab:red", linewidth=2.5, label="Decline"),
    ], loc="best")
    figure.tight_layout()

    if show:
        plt.show()

    return figure


def run_tests():
    """
    Test the database, simulation, menu, and chart functions.

    Uses temporary database files that are deleted afterward. The
    function prints PASS or FAIL for every check and a final summary.

    Returns:
        bool: True if every check passed, otherwise False.
    """
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "test_population.db")
        other_path = os.path.join(folder, "other_population.db")
        third_path = os.path.join(folder, "third_population.db")

        # Build a database with the 2025 data only
        create_database(path)
        connection = sqlite3.connect(path)
        columns = [row[1] for row in
                   connection.execute("PRAGMA table_info(population)")]
        connection.close()
        inserted = insert_initial_data(path)
        cities = get_cities(path)
        start_years, start_pops = get_city_data(path, "Tampa")

        # A duplicate insert should be refused by the primary key
        try:
            insert_initial_data(path)
            duplicate_refused = False
        except sqlite3.IntegrityError:
            duplicate_refused = True

        # Simulate 20 years and read the results back
        simulated = simulate_growth(path, seed=42)
        connection = sqlite3.connect(path)
        total_rows = connection.execute(
            "SELECT COUNT(*) FROM population").fetchone()[0]
        counts = [row[0] for row in connection.execute(
            "SELECT COUNT(*) FROM population GROUP BY city")]
        non_positive = connection.execute(
            "SELECT COUNT(*) FROM population WHERE population <= 0"
        ).fetchone()[0]
        connection.close()

        years, pops = get_city_data(path, "Tampa")
        unknown_years, unknown_pops = get_city_data(path, "Atlantis")

        # Look at every yearly change for every city
        in_range = True
        saw_growth = False
        saw_decline = False
        for city in cities:
            _, values = get_city_data(path, city)
            for before, after in zip(values, values[1:]):
                if not (before * (1 + MIN_RATE) - 1 <= after
                        <= before * (1 + MAX_RATE) + 1):
                    in_range = False
                saw_growth = saw_growth or after > before
                saw_decline = saw_decline or after < before

        # Same seed should repeat; a different seed should not
        for other, seed in ((other_path, 42), (third_path, 7)):
            create_database(other)
            insert_initial_data(other)
            simulate_growth(other, seed=seed)
        same_seed = get_city_data(other_path, "Tampa")[1] == pops
        different_seed = get_city_data(third_path, "Tampa")[1] != pops

        # Creating the database again should remove the old data
        create_database(path)
        connection = sqlite3.connect(path)
        rows_after_reset = connection.execute(
            "SELECT COUNT(*) FROM population").fetchone()[0]
        connection.close()

    # Check the chart without opening a window
    figure = plot_city("Tampa", years, pops, show=False)
    axes = figure.axes[0]
    chart_title = axes.get_title()
    segment_count = len(axes.lines)
    x_label = axes.get_xlabel()
    plt.close(figure)

    def raises(text, count):
        """Return True if parse_choice rejects the text."""
        try:
            parse_choice(text, count)
        except ValueError:
            return True
        return False

    checks = [
        ("table has the fields city, year, population", columns,
         ["city", "year", "population"]),
        ("10 cities are inserted for 2025", inserted, 10),
        ("get_cities returns 10 cities", len(cities), 10),
        ("get_cities is in alphabetical order", cities, sorted(cities)),
        ("2025 data has only the year 2025", start_years, [2025]),
        ("2025 population of Tampa is stored", start_pops, [410000]),
        ("inserting the same city and year twice is refused",
         duplicate_refused, True),
        ("simulation inserts 20 years x 10 cities", simulated, 200),
        ("table has 210 rows after the simulation", total_rows, 210),
        ("every city has 21 rows (2025-2045)", sorted(set(counts)), [21]),
        ("years run from 2025 to 2045", years, list(range(2025, 2046))),
        ("no population is zero or negative", non_positive, 0),
        ("every yearly change is between -3% and +5%", in_range, True),
        ("the simulation includes growth", saw_growth, True),
        ("the simulation includes decline", saw_decline, True),
        ("the same seed gives the same data", same_seed, True),
        ("a different seed gives different data", different_seed, True),
        ("a city that is not in the table has no data",
         (unknown_years, unknown_pops), ([], [])),
        ("creating the database again clears the table", rows_after_reset,
         0),
        ("parse_choice('1') is the first option", parse_choice("1", 10), 0),
        ("parse_choice('10') is the last option", parse_choice("10", 10),
         9),
        ("parse_choice(' 3 ') ignores spaces", parse_choice(" 3 ", 10), 2),
        ("parse_choice('0') raises ValueError", raises("0", 10), True),
        ("parse_choice('11') raises ValueError", raises("11", 10), True),
        ("parse_choice('abc') raises ValueError", raises("abc", 10), True),
        ("parse_choice('') raises ValueError", raises("", 10), True),
        ("parse_choice('2.5') raises ValueError", raises("2.5", 10), True),
        ("parse_choice('-1') raises ValueError", raises("-1", 10), True),
        ("chart has one line segment per year", segment_count, 20),
        ("chart title names the city", "Tampa" in chart_title, True),
        ("chart x-axis is labeled Year", x_label, "Year"),
    ]

    # Accumulators: count the checks that passed and failed
    passed = 0
    failed = 0

    # Loop through every check and compare the result to expected
    for description, actual, expected in checks:
        if actual == expected:
            passed += 1
            print(f"PASS  {description}")
        else:
            failed += 1
            print(f"FAIL  {description}")
            print(f"      expected: {expected!r}")
            print(f"      actual:   {actual!r}")

    print(f"\n{passed} passed, {failed} failed, {len(checks)} total.")
    return failed == 0


def main():
    """
    Build the database, simulate the data, and chart the chosen cities.

    Returns:
        None
    """
    print("Florida City Population Simulator\n")

    create_database(DB_PATH)
    inserted = insert_initial_data(DB_PATH)
    print(f"Created database {DB_NAME} with a population table.")
    print(f"Inserted {inserted} cities for {START_YEAR}.")

    simulated = simulate_growth(DB_PATH)
    print(f"Simulated {YEARS_TO_SIMULATE} years and inserted "
          f"{simulated} more rows.")

    cities = get_cities(DB_PATH)
    again = "y"

    # Loop until the user chooses to stop viewing cities
    while again == "y":
        city = choose_city(cities)
        years, populations = get_city_data(DB_PATH, city)

        print(f"\n{city}: {populations[0]:,} in {years[0]} -> "
              f"{populations[-1]:,} in {years[-1]}")
        print("Close the chart window to continue.")
        plot_city(city, years, populations)

        again = input("\nView another city? (y/n): ").strip().lower()

    print("Goodbye!")


# Run the tests with "--test", otherwise run the program
if __name__ == "__main__":
    if "--test" in sys.argv:
        run_tests()
    else:
        main()
