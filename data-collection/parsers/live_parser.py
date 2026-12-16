import subprocess
import re
import csv

csv_filename = 'throughput_data.csv'
fieldnames = ['CollectStartTime', 'Dl_Throughput', 'Ul_Throughput']

# Set up the CSV file and write headers if needed
try:
    open(csv_filename, "x").close()
    file_is_new = True
except FileExistsError:
    file_is_new = False

with open(csv_filename, 'a', newline='') as csvfile:
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    if file_is_new:
        writer.writeheader()

    # Start the xApp as subprocess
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

    col_start, dl, ul = None, None, None

    for line in iter(proc.stdout.readline, ''):
        print(line, end='')  # Print to screen in real time

        start_match = re.match(r"-ColletStartTime:\s+(.+)", line)
        dl_match = re.match(r"---Metric: DRB\.UEThpDl, Value: \[(.+)\]", line)
        ul_match = re.match(r"---Metric: DRB\.UEThpUl, Value: \[(.+)\]", line)

        if start_match:
            col_start = start_match.group(1).strip()
            dl, ul = None, None
        elif dl_match:
            dl = dl_match.group(1).strip()
        elif ul_match:
            ul = ul_match.group(1).strip()
            if col_start and dl is not None and ul is not None:
                writer.writerow({
                    'CollectStartTime': col_start,
                    'Dl_Throughput': dl,
                    'Ul_Throughput': ul
                })
                csvfile.flush()

    proc.wait()

