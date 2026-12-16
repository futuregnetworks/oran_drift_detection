import sys
import csv
import re

# Output CSV file name
csv_file = "throughput_data.csv"

# Open the CSV file in append mode and write headers if file is new
try:
    open(csv_file, "x").close()  # Create file if doesn't exist
    file_is_new = True
except FileExistsError:
    file_is_new = False

with open(csv_file, "a", newline="") as csvfile:
    fieldnames = ["CollectStartTime", "Dl_Throughput", "Ul_Throughput"]
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    
    # Write header only if the file is new
    if file_is_new:
        writer.writeheader()
    
    # For continuous reading from terminal
    buffer = ""
    col_start = None
    dl = None
    ul = None

    print("Paste or type data. Press Ctrl+C to stop.")

    try:
        while True:
            line = sys.stdin.readline()
            if not line:
                break  # EOF caught

            # Parse lines for desired data
            start_match = re.match(r"-ColletStartTime:\s+(.+)", line)
            dl_match = re.match(r"---Metric: DRB\.UEThpDl, Value: \[(.+)\]", line)
            ul_match = re.match(r"---Metric: DRB\.UEThpUl, Value: \[(.+)\]", line)

            if start_match:
                col_start = start_match.group(1).strip()
                dl = None
                ul = None
            elif dl_match:
                dl = dl_match.group(1).strip()
            elif ul_match:
                ul = ul_match.group(1).strip()
                # Once ul is present, we can write a row (assuming order is always col_start -> dl -> ul)
                if col_start and dl is not None and ul is not None:
                    writer.writerow({
                        "CollectStartTime": col_start,
                        "Dl_Throughput": dl,
                        "Ul_Throughput": ul
                    })
                    csvfile.flush()
    except KeyboardInterrupt:
        print("\nStopped reading input.")

