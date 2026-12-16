import subprocess
import re
import csv
import datetime

csv_filename = 'dl_throughput_data_NZ.csv'
fieldnames = ['Timestamp', 'Dl_Throughput']

# Setup CSV with header
try:
    open(csv_filename, "x").close()
    file_is_new = True
except FileExistsError:
    file_is_new = False

with open(csv_filename, 'a', newline='') as csvfile:
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    if file_is_new:
        writer.writeheader()

    proc = subprocess.Popen(
        [
            "docker-compose", "exec", "python_xapp_runner",
            "./kpm_mon_xapp.py", "--metrics=DRB.UEThpDl,DRB.UEThpUl", "--kpm_report_style=5"
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        bufsize=1
    )

    col_start = None
    dl = None

    for line in iter(proc.stdout.readline, ''):
        print(line, end='')

        start_match = re.match(r"-ColletStartTime:\s+(.+)", line)
        dl_match = re.match(r"---Metric: DRB\.UEThpDl, Value: \[(.+)\]", line)

        if start_match:
            col_start = start_match.group(1).strip()
            dl = None  # Reset for the new report
        elif dl_match and col_start:
            dl = dl_match.group(1).strip()
        # Only store if throughput is non-zero
            if float(dl) == 0.0:
                print("Zero DL throughput encountered, stopping data logging.")
                stop_writing = True
                continue
            # Parse the timestamp from col_start
            dt = datetime.datetime.strptime(col_start, "%Y-%m-%d %H:%M:%S")
            timestamp = int(dt.timestamp())
            writer.writerow({
                'Timestamp': timestamp,
                'Dl_Throughput': dl
            })
            csvfile.flush()
            col_start = None  # Mark used, avoid repeats

    proc.wait()

