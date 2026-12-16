import subprocess
import re
import csv
import datetime

csv_filename = 'throughput_data.csv'
fieldnames = ['CollectStartTime', 'Dl_Throughput', 'Ul_Throughput']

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

    col_start, dl, ul = None, None, None

    for line in iter(proc.stdout.readline, ''):
        print(line, end='')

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
                # Replace CollectStartTime with integer timestamp
                dt = datetime.datetime.strptime(col_start, "%Y-%m-%d %H:%M:%S")
                timestamp = int(dt.timestamp())
                writer.writerow({
                    'CollectStartTime': timestamp,
                    'Dl_Throughput': dl,
                    'Ul_Throughput': ul
                })
                csvfile.flush()

    proc.wait()

