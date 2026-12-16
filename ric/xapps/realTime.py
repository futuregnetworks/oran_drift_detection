import subprocess
import sys
import re
import json
import datetime
import signal
import os
import time
import socket

# Install required packages
required_packages = ['redis', 'influxdb-client', 'pandas']
for package in required_packages:
    try:
        __import__(package.replace('-', '_'))
    except ImportError:
        print(f"Installing {package}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])

import redis
import pandas as pd
from influxdb_client import InfluxDBClient
from influxdb_client.client.write_api import SYNCHRONOUS

class ThroughputProcessor:
    def __init__(self):
        # Redis connection
        self.redis_client = None
        self.redis_key = "current_throughput_data"
        
        # InfluxDB connection
        self.influx_client = InfluxDBClient(
            url=os.getenv("INFLUXDB_URL", "http://10.230.4.52:30086"),
            token=os.getenv("INFLUXDB_TOKEN", ""),
            org="primary"
        )
        self.write_api = self.influx_client.write_api(write_options=SYNCHRONOUS)
        
        # Data tracking
        self.record_count = 0
        self.kpm_process = None  # FIXED: Consistent variable name
        
        self.setup_connections()
    
    def find_process_using_port(self, port):
        """Find what process is using a specific port"""
        try:
            result = subprocess.run(["netstat", "-tlnp"], capture_output=True, text=True)
            lines = result.stdout.split('\n')
            
            for line in lines:
                if f":{port} " in line:
                    print(f"🔍 Port {port} is being used: {line.strip()}")
                    return True
            return False
        except:
            return False
    
    def kill_existing_processes(self):
        """Kill any existing kpm_mon_xapp processes"""
        try:
            print("🧹 Checking for existing KPM processes...")
            
            # Use ps and grep to find processes, then kill them
            result = subprocess.run(["ps", "aux"], capture_output=True, text=True)
            lines = result.stdout.split('\n')
            
            killed_count = 0
            for line in lines:
                if 'kpm_mon_xapp.py' in line and 'grep' not in line:
                    # Extract PID (second column)
                    parts = line.split()
                    if len(parts) > 1:
                        try:
                            pid = int(parts[1])
                            print(f"🔍 Found existing KPM process with PID: {pid}")
                            os.kill(pid, signal.SIGTERM)
                            killed_count += 1
                            print(f"✅ Killed process {pid}")
                        except (ValueError, ProcessLookupError):
                            pass
            
            if killed_count > 0:
                time.sleep(3)  # Wait for processes to terminate
                print(f"✅ Killed {killed_count} existing processes")
            else:
                print("ℹ️ No existing KPM processes found")
            
        except Exception as e:
            print(f"⚠️ Process cleanup warning: {e}")
    
    def setup_connections(self):
        """Initialize Redis connection"""
        try:
            self.redis_client = redis.Redis(host='ric_dbaas', port=6379, decode_responses=True)
            self.redis_client.ping()
            print("✅ Connected to Redis server successfully!")
        except redis.ConnectionError as e:
            print(f"❌ Failed to connect to Redis: {e}")
            exit(1)
        
        try:
            print("✅ InfluxDB client initialized successfully!")
        except Exception as e:
            print(f"❌ Failed to initialize InfluxDB client: {e}")
            exit(1)
    
    def store_and_push_data(self, col_start, dl, ul):
        """Store data in Redis and immediately push to InfluxDB"""
        try:
            # Convert timestamp
            dt = datetime.datetime.strptime(col_start, "%Y-%m-%d %H:%M:%S")
            timestamp = int(dt.timestamp())
            
            # Create record - KEEP AS INTEGERS to match existing InfluxDB schema
            record = {
                'CollectStartTime': timestamp,
                'Dl_Throughput': int(float(dl)),  # Convert to int to match existing schema
                'Ul_Throughput': int(float(ul)),  # Convert to int to match existing schema
                'timestamp_str': col_start
            }
            
            # Store in Redis (overwrite previous data with single key)
            self.redis_client.set(self.redis_key, json.dumps(record))
            
            # Immediately push to InfluxDB
            self.push_to_influxdb(record)
            
            self.record_count += 1
            print(f"[{self.record_count}] ✅ Processed: DL={record['Dl_Throughput']}, UL={record['Ul_Throughput']}, Time={col_start}")
            
        except Exception as e:
            print(f"❌ Error processing data: {e}")
    
    def push_to_influxdb(self, record):
        """Push single record to InfluxDB"""
        try:
            # Create DataFrame from single record
            df = pd.DataFrame([record])
            df['Timestamp'] = pd.to_datetime(df['CollectStartTime'], unit='s')
            df = df.set_index('Timestamp')
            
            # Keep only throughput columns and ensure they are integers
            df = df[['Dl_Throughput', 'Ul_Throughput']]
            
            # IMPORTANT: Ensure data types are integers to match existing InfluxDB schema
            df['Dl_Throughput'] = df['Dl_Throughput'].astype('int64')
            df['Ul_Throughput'] = df['Ul_Throughput'].astype('int64')
            
            # Write to InfluxDB
            self.write_api.write(
                bucket="testdata_UL",
                record=df,
                data_frame_measurement_name="driftMetrics1",
                org="primary"
            )
            
            print(f"    📤 Pushed to InfluxDB: DL={record['Dl_Throughput']}, UL={record['Ul_Throughput']}")
            
        except Exception as e:
            print(f"    ❌ InfluxDB push failed: {e}")
    
    def get_current_data_from_redis(self):
        """Get current data from Redis (for debugging)"""
        try:
            data = self.redis_client.get(self.redis_key)
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            print(f"Error reading from Redis: {e}")
            return None
    
    def find_available_port(self, start_port=8080, max_tries=20):
        """Find an available port starting from start_port"""
        for port in range(start_port, start_port + max_tries):
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.bind(('', port))
                    print(f"✅ Found available port: {port}")
                    return port
            except OSError:
                continue
        return None
    
    def process_kpm_data(self):
        """Main data collection loop"""
        print("🚀 Starting real-time data collection and processing...")
        print("📊 Data will be processed every second and immediately sent to InfluxDB")
        
        # Clean up any existing processes first
        self.kill_existing_processes()
        
        # Check which ports are busy
        for port in [8080, 4562]:
            if self.find_process_using_port(port):
                print(f"⚠️ Port {port} is busy")
        
        # Find an available port
        available_port = self.find_available_port(8080, 50)
        if not available_port:
            print("❌ No available ports found")
            return
        
        # Check if the kpm_mon_xapp.py file exists
        if not os.path.exists("./kpm_mon_xapp.py"):
            print("❌ kpm_mon_xapp.py not found in current directory")
            print("📁 Current directory contents:")
            try:
                files = os.listdir('.')
                for f in files:
                    if '.py' in f:
                        print(f"    📄 {f}")
            except:
                pass
            return
        
        try:
            print(f"🔌 Starting KPM monitoring on available port {available_port}...")
            
            # Try with just the basic parameters first
            cmd = [
                "python", "./kpm_mon_xapp.py", 
                "--metrics=DRB.UEThpDl,DRB.UEThpUl", 
                "--kpm_report_style=5"
            ]
            
            print(f"📝 Command: {' '.join(cmd)}")
            
            self.kpm_process = subprocess.Popen(  # FIXED: Consistent variable name
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1,
                env=dict(os.environ, **{
                    'RMR_SEED_RT': '/opt/ric/config/uta-rtg.rt',
                    'HTTP_PORT': str(available_port)
                })
            )
            
            # Wait a bit to see if it starts successfully
            time.sleep(5)
            
            # Check if process is still running
            if self.kpm_process.poll() is None:  # FIXED: Consistent variable name
                print(f"✅ KPM monitoring started successfully!")
            else:
                print(f"❌ KPM process exited early")
                # Read any error output
                try:
                    output = self.kpm_process.stdout.read()  # FIXED: Consistent variable name
                    if output:
                        print(f"Error output: {output}")
                except:
                    pass
                return
            
        except Exception as e:
            print(f"❌ Error starting KPM process: {e}")
            return
        
        col_start, dl, ul = None, None, None
        line_count = 0
        
        try:
            print("📡 Listening for KPM data...")
            for line in iter(self.kpm_process.stdout.readline, ''):  # FIXED: Consistent variable name
                if not line:
                    break
                    
                line = line.strip()
                if not line:
                    continue
                
                line_count += 1
                print(f"RAW[{line_count}]: {line}")
                
                # Skip RMR library messages and traceback errors
                if any(skip_term in line for skip_term in [
                    "RMR [INFO]", "Traceback", "File ", "OSError:", 
                    "Address already in use", "ricxappframe", "socketserver", "ERROR"
                ]):
                    continue
                
                # Parse the data
                start_match = re.match(r"-ColletStartTime:\s+(.+)", line)
                dl_match = re.match(r"---Metric: DRB\.UEThpDl, Value: \[(.+)\]", line)
                ul_match = re.match(r"---Metric: DRB\.UEThpUl, Value: \[(.+)\]", line)
                
                if start_match:
                    col_start = start_match.group(1).strip()
                    dl, ul = None, None
                    print(f"    ⏰ New timestamp: {col_start}")
                    
                elif dl_match:
                    dl = dl_match.group(1).strip()
                    print(f"    📥 DL Throughput: {dl}")
                    
                elif ul_match:
                    ul = ul_match.group(1).strip()
                    print(f"    📤 UL Throughput: {ul}")
                    
                    # Complete record - process immediately
                    if col_start and dl is not None and ul is not None:
                        self.store_and_push_data(col_start, dl, ul)
                        
                        # Reset for next record
                        col_start, dl, ul = None, None, None
        
        except KeyboardInterrupt:
            print("\n🛑 Stopping data collection...")
        finally:
            if self.kpm_process:  # FIXED: Consistent variable name
                try:
                    # Kill the entire process group
                    os.killpg(os.getpgid(self.kpm_process.pid), signal.SIGTERM)  # FIXED: Consistent variable name
                except:
                    self.kpm_process.terminate()  # FIXED: Consistent variable name
                self.kpm_process.wait()  # FIXED: Consistent variable name
            self.cleanup()
    
    def cleanup(self):
        """Clean up connections"""
        try:
            if self.write_api:
                self.write_api.close()
            if self.influx_client:
                self.influx_client.close()
            print("🧹 Cleaned up connections")
        except:
            pass
    
    def status_monitor(self):
        """Optional: Monitor current status"""
        print(f"\n📊 CURRENT STATUS:")
        print(f"   Records processed: {self.record_count}")
        
        current_data = self.get_current_data_from_redis()
        if current_data:
            print(f"   Latest in Redis: DL={current_data['Dl_Throughput']}, UL={current_data['Ul_Throughput']}")
            print(f"   Timestamp: {current_data['timestamp_str']}")
        else:
            print("   No current data in Redis")

def main():
    processor = ThroughputProcessor()
    
    try:
        processor.process_kpm_data()
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Show final status
        processor.status_monitor()

if __name__ == "__main__":
    print("=" * 60)
    print("🔄 Real-time Throughput Data Processor")
    print("📡 Collects → Redis → InfluxDB (every second)")
    print("=" * 60)
    main()
