import os
import sys
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

PR = r"D:/Vs code/PV_Doctor/PR"
GHI = r"D:/Vs code/PV_Doctor/GHI"
merged = "merged_data.csv"
GRAPH = "analysis_graph.png"

def list_csv_files(directory):
    """Recursively list all CSV files in a directory."""
    found_files = []
    for root_path, dirs_list, files_list in os.walk(directory):
        for each_file in files_list:
            if each_file.endswith(".csv"):
                complete_path = os.path.join(root_path, each_file)
                found_files.append(complete_path)
    return found_files

def preprocess_pv_data(pr_directory, ghi_directory, output_filename):
    """Preprocess PR and GHI data into a single merged CSV."""
    pr_files = list_csv_files(pr_directory)
    ghi_files = list_csv_files(ghi_directory)

    all_pr_data = []
    for pr_file in pr_files:
        df = pd.read_csv(pr_file)
        df.columns = ["Date", "PR"]
        all_pr_data.append(df)
    if not all_pr_data:
        print("Warning: No PR files found to merge.")
        return None

    combined_pr = pd.concat(all_pr_data, ignore_index=True)

    all_ghi_data = []
    for ghi_file in ghi_files:
        df = pd.read_csv(ghi_file)
        df.columns = ["Date", "GHI"]
        all_ghi_data.append(df)
    if not all_ghi_data:
        print("Warning: No GHI files found to merge.")
        return None

    combined_ghi = pd.concat(all_ghi_data, ignore_index=True)

    final_merged = pd.merge(combined_ghi, combined_pr, on="Date", how="outer")
    final_merged["Date"] = pd.to_datetime(final_merged["Date"])
    final_merged.sort_values("Date", inplace=True)
    final_merged.to_csv(output_filename, index=False)
    print(f"Data merged successfully into {output_filename}")
    print(f"Total rows in merged file: {len(final_merged)}")
    return final_merged

def generate_pr_chart(dataframe, start_date=None, end_date=None):
    """Generate PR chart with moving average, budget line, and color-coded scatter."""
    if start_date and end_date:
        dataframe = dataframe[(dataframe["Date"] >= start_date) & (dataframe["Date"] <= end_date)]

    dataframe["PR_30Day_Moving_Avg"] = dataframe["PR"].rolling(30).mean()

    # Budget PR calculation (dynamic, not hardcoded)
    budget_values = []
    for each_date in dataframe["Date"]:
        year_gap = (each_date.year - 2019) - (0 if each_date.month < 7 else 1)
        budget_calc = 73.9 * ((1 - 0.008) ** year_gap)
        budget_values.append(budget_calc)
    dataframe["Budget_Value"] = budget_values

    def assign_ghi_color(ghi_val):
        if pd.isna(ghi_val): 
            return "grey"
        if ghi_val < 2: 
            return "navy"
        elif 2 <= ghi_val < 4: 
            return "lightblue"
        elif 4 <= ghi_val < 6: 
            return "orange"
        else: 
            return "brown"
    color_codes = dataframe["GHI"].apply(assign_ghi_color)

    plt.figure(figsize=(14, 8))
    plt.scatter(dataframe["Date"], dataframe["PR"], c=color_codes, alpha=0.7, s=20)
    plt.plot(dataframe["Date"], dataframe["PR_30Day_Moving_Avg"], color="red", linewidth=2.5, label="30-Day Average PR")
    plt.plot(dataframe["Date"], dataframe["Budget_Value"], color="darkgreen", linewidth=2.5, linestyle="--", label="Budget PR Line")

    plt.xlabel("Date", fontsize=12)
    plt.ylabel("Performance Ratio (%)", fontsize=12)
    plt.title("Performance Analysis", fontsize=14, fontweight="bold")
    plt.legend(fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    plt.xticks(rotation=45)

    seven_day_avg = dataframe["PR"].tail(7).mean()
    thirty_day_avg = dataframe["PR"].tail(30).mean()
    sixty_day_avg = dataframe["PR"].tail(60).mean()
    ninety_day_avg = dataframe["PR"].tail(90).mean()
    yearly_avg = dataframe["PR"].tail(365).mean()
    overall_avg = dataframe["PR"].mean()

    performance_stats = f"""Performance Summary:
7-Day Average: {seven_day_avg:.1f}%
30-Day Average: {thirty_day_avg:.1f}%
60-Day Average: {sixty_day_avg:.1f}%
90-Day Average: {ninety_day_avg:.1f}%
365-Day Average: {yearly_avg:.1f}%
Lifetime Average: {overall_avg:.1f}%"""

    plt.gcf().text(0.82, 0.18, performance_stats, fontsize=9, 
                   bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.8))

    plt.tight_layout()
    plt.savefig(GRAPH, dpi=300, bbox_inches="tight")
    plt.show()

def print_directory_tree(directory):
    """Print directory tree for debugging."""
    for root, dirs, files in os.walk(directory):
        level = root.replace(directory, '').count(os.sep)
        indent = ' ' * 2 * level
        print(f"{indent}{os.path.basename(root)}/")
        subindent = ' ' * 2 * (level + 1)
        for f in files:
            print(f"{subindent}{f}")

if __name__ == "__main__":
    # Optional: Accept start_date and end_date from command line
    start_date = None
    end_date = None
    if len(sys.argv) == 3:
        start_date = pd.to_datetime(sys.argv[1])
        end_date = pd.to_datetime(sys.argv[2])
        print(f"Using date range: {start_date.date()} to {end_date.date()}")

    print("Scanning PR and GHI folders for files...")
    print_directory_tree(PR)
    print_directory_tree(GHI)
    merged_dataframe = preprocess_pv_data(PR, GHI, merged)
    if merged_dataframe is not None:
        generate_pr_chart(merged_dataframe, start_date, end_date)
    else:
        print("Merging failed due to missing input files.")