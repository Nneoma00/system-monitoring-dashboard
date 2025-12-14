"""This is the file where the main coding happens."""

import psutil
from fastapi import FastAPI, Response
from fastapi.responses import PlainTextResponse
import uvicorn
import os
from prometheus_client import Gauge, make_asgi_app, generate_latest, CONTENT_TYPE_LATEST, CollectorRegistry
import platform
import time




app = FastAPI()
# metrics_app = make_asgi_app
# @app.mount("/metrics", metrics_app)

#Define Prometheus metrics

registry= CollectorRegistry(auto_describe=False)
CPU_USAGE = Gauge("cpu_usage_percent", "CPU Usage percentage", registry=registry)
MEM_USED_BYTES = Gauge("memory_used_bytes", "Used system memory in bytes", registry=registry)
MEM_TOTAL_BYTES = Gauge("memory_total_bytes", "Total system memory in bytes", registry=registry)

PROCESS_COUNT = Gauge("process_count", "Number of running processes", registry=registry)
UPTIME_SECONDS = Gauge("uptime_seconds", "System uptime in seconds", registry=registry)
# Only create load average gauge on Linux/macOS
if platform.system() != "Windows":
    LOAD_AVG_1M = Gauge("load_average_1m", "1 minute load average", registry=registry)



# NEW: Disk I/O metrics
DISK_READ_BYTES = Gauge("disk_read_bytes_total", "Total bytes read from disk", registry=registry)
DISK_WRITE_BYTES = Gauge("disk_write_bytes_total", "Total bytes written to disk", registry=registry)
DISK_READ_TIME = Gauge("disk_read_time_seconds", "Time spent reading from disk", registry=registry)
DISK_WRITE_TIME = Gauge("disk_write_time_seconds", "Time spent writing to disk", registry=registry)

# NEW: Network I/O metrics
NET_BYTES_SENT = Gauge("network_bytes_sent_total", "Total bytes sent over network", registry=registry)
NET_BYTES_RECV = Gauge("network_bytes_received_total", "Total bytes received over network", registry=registry)
NET_PACKETS_SENT = Gauge("network_packets_sent_total", "Total packets sent", registry=registry)
NET_PACKETS_RECV = Gauge("network_packets_received_total", "Total packets received", registry=registry)


@app.get("/")
def root():
    return {"message": "Monitoring API is up and running..."}


@app.get("/metrics", summary="System Metrics: Prometheus Standard", response_class=PlainTextResponse)
def system_metrics():

    # CPU
    cpu_percent = psutil.cpu_percent(1)
    CPU_USAGE.set(cpu_percent)

    # MEMORY
    mem = psutil.virtual_memory()
    MEM_USED_BYTES.set(mem.used)
    MEM_TOTAL_BYTES.set(mem.total)

    
    # Process count
    process_count = len(psutil.pids())
    PROCESS_COUNT.set(process_count)

    # Uptime
    uptime = int(time.time() - psutil.boot_time())
    UPTIME_SECONDS.set(uptime)

    # Load average (Linux/macOS only)
    if platform.system() != "Windows":
        LOAD_AVG_1M.set(psutil.getloadavg()[0])
        # load1, _, _ = psutil.getloadavg()
        # LOAD_AVG_1M.set(load1)

    disk_io = psutil.disk_io_counters()
    if disk_io:
        DISK_READ_BYTES.set(disk_io.read_bytes)
        DISK_WRITE_BYTES.set(disk_io.write_bytes)
        DISK_READ_TIME.set(disk_io.read_time / 1000)  # Convert ms to seconds
        DISK_WRITE_TIME.set(disk_io.write_time / 1000)

    # NEW: Network I/O
    net_io = psutil.net_io_counters()
    if net_io:
        NET_BYTES_SENT.set(net_io.bytes_sent)
        NET_BYTES_RECV.set(net_io.bytes_recv)
        NET_PACKETS_SENT.set(net_io.packets_sent)
        NET_PACKETS_RECV.set(net_io.packets_recv)

    return Response(
        generate_latest(registry),
        media_type=CONTENT_TYPE_LATEST
    )





@app.get("/health", summary="System Health & Status")
def health_from_metrics():
    #cores = os.cpu_count()
    #print(f"Logical cores: {cores}") #mine is 4
    ram_usage = psutil.virtual_memory().percent
    cpu_usage = psutil.cpu_percent(1)
    disk_usage = psutil.disk_usage('/').percent
    ram_status = "healthy"

    if ram_usage > 90:
        ram_status = "overloaded"
    elif ram_usage > 70:
        ram_status = "caution"

    cpu_status = "healthy"
    if cpu_usage > 90:
        cpu_status = "overloaded"
    elif cpu_usage > 70:
        cpu_status = "caution"



    healthData = {
        "memory_in_use_percent": ram_usage,
        "cpu_use_percent": cpu_usage,
        "disk_usage_percent": disk_usage,
        "ram_status": ram_status,
        "cpu_status": cpu_status
    }
    #     f"""Memory in use = {ram_usage}%, CPU Utilization/second = {cpu_usage}%,"""]
    # return {"stats": healthData}
    return {"stats": healthData}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)