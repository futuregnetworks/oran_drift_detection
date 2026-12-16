import subprocess
import re
import json
import datetime

json_filename = 'ul_throughput_data_realtime_11to14MB_2400.json'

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
ul = None
stop_writing = False

with open(json_filename, 'a') as jsonfile:
    for line in iter(proc.stdout.readline, ''):
        print(line, end='')

        if stop_writing:
            continue

        start_match = re.match(r"-ColletStartTime:\s+(.+)", line)
        ul_match = re.match(r"---Metric: DRB\.UEThpUl, Value: \[(.+)\]", line)

        if start_match:
            col_start = start_match.group(1).strip()
            ul = None  # Reset for new report
        elif ul_match and col_start:
            ul = ul_match.group(1).strip()
            # Only store if throughput is non-zero
            if float(ul) == 0.0:
                print("Zero UL throughput encountered, stopping data logging.")
                stop_writing = True
                continue
            # Parse the timestamp from col_start
            dt = datetime.datetime.strptime(col_start, "%Y-%m-%d %H:%M:%S")
            timestamp = int(dt.timestamp())
            entry = {
                'Timestamp': timestamp,
                'Ul_Throughput': float(ul)
            }
            jsonfile.write(json.dumps(entry) + "\n")
            jsonfile.flush()
            col_start = None  # Avoid repeats

proc.wait()

