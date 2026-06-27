"""
simulator_engine.py
Exadata Simulator — Command processor + knowledge database.
Every command returns: output text + full learn content (purpose, concepts, pitfalls, next steps).
"""

from datetime import datetime
import random

# ─────────────────────────────────────────────
# SIMULATOR STATE  (mutable defaults; caller
# should keep a copy in st.session_state)
# ─────────────────────────────────────────────
DEFAULT_STATE = {
    "cells": [
        {"name": "CELL01", "status": "online",  "cpu": 23, "iops": 48200, "flash_hit": 95, "temp": 36},
        {"name": "CELL02", "status": "online",  "cpu": 31, "iops": 51700, "flash_hit": 93, "temp": 38},
        {"name": "CELL03", "status": "online",  "cpu": 19, "iops": 42100, "flash_hit": 96, "temp": 34},
    ],
    "faults": {},          # active fault ids
    "alerts": [
        {"sev": "WARNING",  "ts": "09:14:32", "src": "CELL02", "comp": "Physical Disk", "msg": "PD_09 predictive failure flagged"},
        {"sev": "INFO",     "ts": "08:55:10", "src": "DB01",   "comp": "ASM",           "msg": "Rebalance completed for +DATA"},
        {"sev": "INFO",     "ts": "07:30:00", "src": "CELL01", "comp": "Flash Cache",   "msg": "Flash Cache warm-up complete"},
    ],
    "learned_commands": [],
    "lab_progress": {},
}

# ─────────────────────────────────────────────
# LEARN CONTENT DATABASE
# key = canonical command string (upper-case)
# ─────────────────────────────────────────────
LEARN_DB = {
    "LIST CELL": {
        "title": "LIST CELL — The First Health Check",
        "purpose": (
            "The very first command every Exadata DBA runs at the start of a shift or when "
            "alerted to a problem. It lists all storage cells and their top-level status."
        ),
        "concepts": [
            "**status: online** — all three cell services (CELLSRV, MS, RS) are running normally.",
            "**status: offline** — the cell is completely unreachable. Urgent action required.",
            "**status: degraded** — cell is up but one or more services have issues.",
        ],
        "pitfalls": (
            "Never assume a cell is healthy just because the database is running. "
            "A cell can be degraded while ASM continues with reduced redundancy."
        ),
        "real_world": (
            "3 AM page: 'Jobs are slow.' You SSH to db01 and the FIRST thing you type is "
            "`LIST CELL`. If all cells show **online** you move to SQL diagnosis. "
            "If a cell shows **offline** — that's your problem."
        ),
        "try_next": ["LIST CELL DETAIL", "LIST ALERTHISTORY", "LIST PHYSICALDISK"],
        "tags": ["health-check", "beginner", "monitoring"],
    },
    "LIST CELL DETAIL": {
        "title": "LIST CELL DETAIL — Deep Cell Inspection",
        "purpose": (
            "Returns full attribute detail for every cell: software version, IP, services, "
            "CPU count, temperature, uptime, fan status, and more. Use this when "
            "`LIST CELL` shows degraded/offline, or during routine health audits."
        ),
        "concepts": [
            "**cellsrvStatus** — the Cell Server. Handles all I/O and Smart Scan offloading. Must be **running**.",
            "**msStatus** — Management Server. Handles CLI access. Must be **running**.",
            "**rsStatus** — Restart Server. Monitors and auto-restarts other services. Must be **running**.",
            "**releaseVersion** — Ensure all cells are on the same patch level.",
            "**temperatureReadingCelsius** — Sustained readings >45°C can indicate cooling issues.",
        ],
        "pitfalls": (
            "If `cellsrvStatus` is stopped but the database appears okay, "
            "you are running without that cell's storage — ASM has dropped those disks. "
            "Performance will be severely degraded."
        ),
        "real_world": (
            "During a quarterly health review you run `LIST CELL DETAIL` and notice "
            "CELL02 is on an older patch than CELL01 and CELL03. This is a patching gap "
            "that needs to be closed before the next maintenance window."
        ),
        "try_next": ["LIST PHYSICALDISK", "LIST FLASHCACHE DETAIL", "LIST ALERTHISTORY"],
        "tags": ["health-check", "intermediate", "monitoring"],
    },
    "LIST PHYSICALDISK": {
        "title": "LIST PHYSICALDISK — Disk Hardware Status",
        "purpose": (
            "Shows every physical disk (HDD and NVMe flash) in the cell. "
            "Use it to identify failed, predictive-failure, or poor-performing disks."
        ),
        "concepts": [
            "**status: normal** — disk is healthy.",
            "**status: predictivefailure** — SMART data indicates impending failure. Replace soon.",
            "**status: failed** — disk has failed. ASM should have already dropped the corresponding grid disk.",
            "**diskType: HardDisk** — spinning HDD; used for bulk data storage.",
            "**diskType: FlashDisk** — NVMe; used for Flash Cache and optionally as primary storage (EF model).",
        ],
        "pitfalls": (
            "A `predictivefailure` disk does NOT automatically fail over — it just warns you. "
            "You must proactively replace it before it actually fails to avoid data risk."
        ),
        "real_world": (
            "You see `status: predictivefailure` on PD_09 of CELL02. You log a ticket with "
            "Oracle Support, provide the disk serial number from `LIST PHYSICALDISK DETAIL`, "
            "and schedule a hot-swap replacement during business hours."
        ),
        "try_next": ["LIST CELLDISK", "LIST GRIDDISK", "LIST ALERTHISTORY"],
        "tags": ["storage", "beginner", "hardware"],
    },
    "LIST CELLDISK": {
        "title": "LIST CELLDISK — Logical Disk Partitions",
        "purpose": (
            "Each physical disk is partitioned into one or more CellDisks. "
            "CellDisks are the building blocks above physical disks, "
            "from which GridDisks (visible to ASM) are carved."
        ),
        "concepts": [
            "**normal** — CellDisk is healthy.",
            "**failed** — The underlying physical disk failed; this CellDisk is lost.",
            "The naming convention is: `CD_<slot>_<cellname>` e.g. `CD_00_CELL01`.",
        ],
        "pitfalls": (
            "Do not confuse CellDisk with GridDisk. CellDisks are an Exadata-internal concept "
            "that ASM does NOT see directly. ASM sees only GridDisks carved from CellDisks."
        ),
        "real_world": (
            "After a physical disk failure you run `LIST CELLDISK` to confirm the corresponding "
            "CellDisk has transitioned to `failed`, then `LIST GRIDDISK` to verify ASM "
            "has dropped the GridDisk and begun rebalancing."
        ),
        "try_next": ["LIST GRIDDISK", "LIST PHYSICALDISK", "LIST ALERTHISTORY"],
        "tags": ["storage", "intermediate", "disk-management"],
    },
    "LIST GRIDDISK": {
        "title": "LIST GRIDDISK — ASM-Visible Disks",
        "purpose": (
            "GridDisks are the storage units that ASM sees and manages. "
            "Each CellDisk hosts one or more GridDisks, one per ASM diskgroup. "
            "This is the bridge between the Exadata storage layer and Oracle ASM."
        ),
        "concepts": [
            "**active** — GridDisk is online and serving ASM.",
            "**offline** — ASM has dropped this disk (usually due to CellDisk/physical failure).",
            "**inactive** — GridDisk exists but is not assigned to any diskgroup yet.",
            "Naming convention: `<DG>_CD_<slot>_<cell>` e.g. `DATA_CD_00_CELL01`.",
        ],
        "pitfalls": (
            "A GridDisk going offline triggers ASM rebalance. Rebalance consumes I/O. "
            "If `ASM_POWER_LIMIT` is set too high, it can impact production performance. "
            "Monitor with: `SELECT * FROM GV$ASM_OPERATION;`"
        ),
        "real_world": (
            "You run `LIST GRIDDISK` and see `DATA_CD_02_CELL01` is offline. "
            "This maps back to a failed physical disk. You check ASM: "
            "`SELECT STATE, REBAL_POWER FROM GV$ASM_DISKGROUP;` to monitor rebalance progress."
        ),
        "try_next": ["LIST CELLDISK", "LIST PHYSICALDISK"],
        "tags": ["storage", "asm", "intermediate"],
    },
    "LIST FLASHCACHE": {
        "title": "LIST FLASHCACHE — Flash Cache Overview",
        "purpose": (
            "Shows the Flash Cache on the cell: total size, hit ratio, status, and mode. "
            "The Flash Cache is one of Exadata's biggest performance advantages — "
            "keeping hot data in NVMe flash avoids slow HDD reads."
        ),
        "concepts": [
            "**hitRatio** — % of read requests served from flash (not disk). Target: >85%.",
            "**WriteThrough** — writes go to disk immediately; flash only caches reads.",
            "**WriteBack** — writes land in flash first, then are destaged to disk. Faster but higher risk.",
            "**status: normal** — healthy. **status: degraded** — reduced capacity or failed flash disk.",
        ],
        "pitfalls": (
            "A hit ratio dropping from 94% to 12% means your working set no longer fits in flash — "
            "either a large table scan is polluting the cache, or a flash disk has failed. "
            "Check `LIST PHYSICALDISK` for failed flash disks."
        ),
        "real_world": (
            "An end-of-month batch job runs a full table scan across 8 TB of historical data. "
            "This pollutes the Flash Cache, evicting hot OLTP data. Flash hit ratio drops "
            "from 94% to 40%. Smart DBAs add the `NO_RESULT_CACHE` hint and consider "
            "setting `cellmemory_size` or IORM to protect OLTP workloads."
        ),
        "try_next": ["LIST FLASHCACHE DETAIL", "LIST IORMPLAN", "LIST ALERTHISTORY"],
        "tags": ["performance", "flash-cache", "intermediate"],
    },
    "LIST FLASHCACHE DETAIL": {
        "title": "LIST FLASHCACHE DETAIL — Flash Cache Deep Dive",
        "purpose": "Full attributes of the Flash Cache including size, hit ratio, constituent flash disks, and write cache configuration.",
        "concepts": [
            "**sizeGB** — Total usable flash capacity after RAID and overhead.",
            "**hitRatio** — Per-cell flash hit ratio; compare across cells to spot anomalies.",
            "**cellDisk** — Which NVMe flash disks make up this Flash Cache.",
            "**writeCacheSize** — Only non-zero in WriteBack mode.",
        ],
        "pitfalls": "If hitRatio varies wildly between cells (e.g., CELL01=95%, CELL02=12%), check for a failed flash disk on the low cell.",
        "real_world": "During performance review you notice CELL03 flash hit ratio is consistently lower than other cells. LIST FLASHCACHE DETAIL reveals one NVMe disk missing from the cellDisk list — a silent flash disk failure.",
        "try_next": ["LIST PHYSICALDISK", "LIST IORMPLAN"],
        "tags": ["performance", "flash-cache", "advanced"],
    },
    "LIST ALERTHISTORY": {
        "title": "LIST ALERTHISTORY — Your System's Diary",
        "purpose": (
            "Shows historical alerts generated by the cell: disk failures, temperature spikes, "
            "service restarts, I/O latency warnings, and more. "
            "Always check this when diagnosing any unexplained performance issue."
        ),
        "concepts": [
            "**severity: critical** — requires immediate action.",
            "**severity: warning** — needs attention; investigate before it becomes critical.",
            "**severity: info** — informational; good for tracking events like rebalance completions.",
            "**alertShortName** — machine-readable name for automation/alerting integration.",
        ],
        "pitfalls": (
            "Alert history is stored on the cell itself. If a cell goes offline and stays offline, "
            "you cannot retrieve its alerts via CellCLI until it's back online. "
            "Always configure OEM or another external monitoring tool for persistent alerting."
        ),
        "real_world": (
            "A DBA notices occasional slow queries every Tuesday morning. "
            "She checks `LIST ALERTHISTORY` on each cell and sees a recurring "
            "`IOLatency` warning around 02:00 AM — matching the backup window. "
            "The IORM plan wasn't throttling the backup workload correctly."
        ),
        "try_next": ["LIST IORMPLAN", "LIST PHYSICALDISK", "LIST CELL DETAIL"],
        "tags": ["monitoring", "troubleshooting", "beginner"],
    },
    "LIST IORMPLAN": {
        "title": "LIST IORMPLAN — I/O Resource Management",
        "purpose": (
            "Shows the active IORM plan: which databases get what share of storage I/O, "
            "and what the optimization objective is. IORM is unique to Exadata — "
            "it enforces I/O priorities AT THE STORAGE CELL LEVEL, not just at the DB."
        ),
        "concepts": [
            "**objective: auto** — Exadata auto-calibrates between latency and throughput.",
            "**objective: low_latency** — OLTP priority; minimizes I/O response time.",
            "**objective: high_throughput** — Batch priority; maximizes data movement.",
            "**objective: balanced** — Compromise between OLTP and batch.",
            "**share** — relative I/O weight between databases (like CPU shares in Linux cgroups).",
        ],
        "pitfalls": (
            "An IORM plan with `objective: high_throughput` during business hours "
            "will cause poor OLTP response times. Typically you want different plans "
            "for DAYTIME (low_latency) vs NIGHT (high_throughput for batch)."
        ),
        "real_world": (
            "A new reporting database was added to the Exadata. OLTP response times worsened. "
            "DBA checks `LIST IORMPLAN` and sees the reporting DB has equal I/O share as PROD. "
            "Solution: update the IORM plan to give PROD DB 70% share, "
            "REPORT DB 20%, BATCH 10%."
        ),
        "try_next": ["LIST FLASHCACHE DETAIL", "LIST ALERTHISTORY"],
        "tags": ["performance", "iorm", "advanced"],
    },
    # ── SQL commands ──────────────────────────────────────────────────────
    "SELECT * FROM V$CELL": {
        "title": "V$CELL — Cell Status from SQL",
        "purpose": (
            "The SQL equivalent of `LIST CELL` in CellCLI. Available inside any Oracle "
            "database running on Exadata. Useful for automation, monitoring scripts, "
            "and OEM metric extensions."
        ),
        "concepts": [
            "**STATUS** — online/offline/degraded — same meanings as CellCLI.",
            "**CELLSRV** / **MS** / **RS** — individual service states visible from SQL.",
            "**IP_ADDR** — cell IP on the private InfiniBand network.",
        ],
        "pitfalls": "If you see 0 rows in V$CELL, the database is NOT running on Exadata — or the cell discovery file (/etc/oracle/cell/network-config/cellip.ora) is misconfigured.",
        "real_world": "An OEM metric extension queries V$CELL every 5 minutes. If any cell shows non-online status, OEM raises a critical alert and pages the on-call DBA.",
        "try_next": ["SELECT * FROM V$CELL_CONFIG", "SELECT * FROM V$SYSSTAT WHERE name LIKE 'cell%'", "SELECT * FROM GV$ASM_DISK"],
        "tags": ["sql", "monitoring", "beginner"],
    },
    "SELECT * FROM V$CELL_CONFIG": {
        "title": "V$CELL_CONFIG — Cell Configuration XML",
        "purpose": "Returns raw XML configuration blobs for each cell. Used by Oracle internals and advanced monitoring to read cell attributes programmatically.",
        "concepts": [
            "Contains the same data as `LIST CELL DETAIL` but in XML format.",
            "Useful for scripting: extract version, IP, status in a single SQL query.",
        ],
        "pitfalls": "The XML is verbose and not human-friendly. Use XQuery or XMLTable() to extract specific fields in scripts.",
        "real_world": "A DBA writes a SQL query using XMLTable() to extract cell release versions for all cells and emails a daily version-compliance report.",
        "try_next": ["SELECT * FROM V$CELL", "SELECT * FROM V$SYSSTAT WHERE name LIKE 'cell%'"],
        "tags": ["sql", "advanced", "automation"],
    },
    "SELECT * FROM V$SYSSTAT WHERE NAME LIKE 'CELL%'": {
        "title": "V$SYSSTAT Cell Stats — Smart Scan Verification",
        "purpose": (
            "The MOST IMPORTANT query for verifying Smart Scan is working. "
            "Compare 'bytes eligible for offload' vs 'bytes returned by smart scan' "
            "to calculate actual offload savings."
        ),
        "concepts": [
            "**cell physical IO bytes eligible for predicate offload** — bytes that COULD be Smart Scanned.",
            "**cell physical IO bytes sent directly to DB node** — bytes NOT offloaded (Smart Scan bypassed).",
            "**cell physical IO bytes returned by smart scan** — bytes Smart Scan returned AFTER filtering.",
            "**Offload savings** = (eligible − returned) / eligible × 100%",
            "**cell flash cache read hits** — reads served from flash (not disk).",
        ],
        "pitfalls": (
            "If 'eligible' is near zero while doing large table scans, Smart Scan is NOT firing. "
            "Common causes: table in KEEP cache pool, hint `NO_RESULT_CACHE`, "
            "direct-path read disabled, or table stored on non-Exadata disk."
        ),
        "real_world": (
            "A DBA suspects Smart Scan isn't working for a specific query. "
            "She snapshots V$SYSSTAT before and after the query, then computes: "
            "eligible=4.2TB, returned=412GB → 90% savings. Smart Scan IS working. "
            "The query is slow because of a different bottleneck."
        ),
        "try_next": ["SELECT * FROM V$CELL", "SELECT * FROM GV$ASM_DISK"],
        "tags": ["sql", "smart-scan", "performance", "advanced"],
    },
    "SELECT * FROM GV$ASM_DISK": {
        "title": "GV$ASM_DISK — ASM Disk View from SQL",
        "purpose": "Shows all ASM disks with their diskgroup, size, free space, state, and cell path. The primary way to check ASM disk health from SQL.",
        "concepts": [
            "**STATE: NORMAL** — disk is online and synced.",
            "**STATE: MISSING** — disk expected but not found by ASM.",
            "**STATE: DROPPING** — ASM is rebalancing away from this disk.",
            "**PATH** — shows the cell IP and GridDisk name, e.g. `o/192.168.10.10/DATA_CD_00_CELL01`",
        ],
        "pitfalls": "Use GV$ (global view) not V$ when checking a RAC environment — V$ only shows disks visible to the local instance.",
        "real_world": "After a physical disk failure alert, a DBA queries GV$ASM_DISK to confirm which GridDisk went missing and then cross-references with CellCLI's LIST GRIDDISK to map it back to the physical disk slot.",
        "try_next": ["SELECT * FROM GV$ASM_DISKGROUP", "SELECT * FROM GV$ASM_OPERATION"],
        "tags": ["sql", "asm", "intermediate"],
    },
    "SELECT * FROM GV$ASM_OPERATION": {
        "title": "GV$ASM_OPERATION — Live Rebalance Monitor",
        "purpose": "Shows any active ASM rebalance operations. After a disk failure or add/drop, ASM rebalances data. This view tells you progress and estimated time remaining.",
        "concepts": [
            "**OPERATION: REBAL** — rebalance in progress.",
            "**PASS: REBALANCE / COMPACT** — which rebalance phase.",
            "**EST_MINUTES** — estimated minutes to completion.",
            "**POWER** — current rebalance power (1–1024). Higher = faster but more I/O impact.",
        ],
        "pitfalls": "A rebalance with power=11 can consume so much I/O that production queries are severely impacted. Lower it with: ALTER DISKGROUP DATA REBALANCE POWER 1;",
        "real_world": "After disk replacement, ASM starts rebalancing at power=4. EST_MINUTES shows 420 minutes (7 hours). DBA decides to let it run overnight at default power rather than accelerating it during business hours.",
        "try_next": ["SELECT * FROM GV$ASM_DISK", "SELECT * FROM GV$ASM_DISKGROUP"],
        "tags": ["sql", "asm", "intermediate"],
    },
    # ── ASMCMD commands ───────────────────────────────────────────────────
    "LSDG": {
        "title": "ASMCMD lsdg — Diskgroup Summary",
        "purpose": "Lists all ASM diskgroups with state, type, total/free space, and rebalance status. The quickest way to check ASM storage health from the command line.",
        "concepts": [
            "**STATE: MOUNTED** — healthy, accessible.",
            "**STATE: DISMOUNTED** — diskgroup is not available — emergency!",
            "**TYPE: NORMAL** — double mirroring (standard for Exadata).",
            "**TYPE: HIGH** — triple mirroring (for voting disk or critical data).",
            "**Rebal: Y** — rebalance currently in progress on this diskgroup.",
            "**Usable_file_MB** — free space usable AFTER accounting for mirror overhead.",
        ],
        "pitfalls": "Do not use `Total_MB - Free_MB` for capacity planning — use `Usable_file_MB` which accounts for mirroring. You only have half (NORMAL) or one-third (HIGH) of raw space.",
        "real_world": "DBA checks lsdg and sees +DATA diskgroup is at 92% usage. He raises a ticket for storage expansion. Without action, when +DATA hits 100%, all databases on that diskgroup will go read-only.",
        "try_next": ["ls +DATA", "lsdsk", "du"],
        "tags": ["asmcmd", "asm", "beginner"],
    },
    "LS": {
        "title": "ASMCMD ls — List ASM Directory Contents",
        "purpose": "Navigates the ASM virtual filesystem. ASM presents a directory tree similar to a regular filesystem. Use ls to browse diskgroup contents.",
        "concepts": [
            "Top-level: `ls` shows diskgroup names (+DATA, +RECO, +DBFS_DG).",
            "`ls +DATA` shows database directories within the DATA diskgroup.",
            "`ls +DATA/ORCL/DATAFILE` shows actual datafiles.",
            "ASM filenames encode the diskgroup, database, filetype, and instance.",
        ],
        "pitfalls": "ASM filenames are internally managed. Never try to rename or delete ASM files directly using OS commands — always use RMAN, SRVCTL, or ASMCMD.",
        "real_world": "A DBA needs to find the exact path of a datafile to use in an RMAN COPY command. She uses `asmcmd ls -l +DATA/ORCL/DATAFILE` to get the full ASM alias path.",
        "try_next": ["lsdg", "du", "lsdsk"],
        "tags": ["asmcmd", "asm", "beginner"],
    },
    "DU": {
        "title": "ASMCMD du — Disk Usage",
        "purpose": "Shows actual used space in MB for ASM directories/files. Use `du +DATA` to see how much data is in each diskgroup, broken down by database or filetype.",
        "concepts": [
            "**Used_MB** — actual data stored.",
            "**Mirror_used_MB** — total physical space including mirror copies.",
            "For NORMAL redundancy: Mirror_used_MB ≈ 2× Used_MB.",
        ],
        "pitfalls": "du at the top level shows all diskgroups. If a diskgroup is nearly full but du shows low used data, check for large TEMP tablespaces, excessive archive logs in +RECO, or abandoned RMAN backups.",
        "real_world": "Storage alert fires for +RECO at 89% full. DBA runs `du +RECO` to find the ARCHIVELOG directory consuming 85% of space. Archive logs from 45 days ago were never deleted — the RMAN retention policy wasn't working.",
        "try_next": ["lsdg", "ls +RECO"],
        "tags": ["asmcmd", "asm", "storage", "intermediate"],
    },
    "LSDSK": {
        "title": "ASMCMD lsdsk — List ASM Disk Paths",
        "purpose": "Shows the I/O path for each ASM disk — specifically the cell IP and GridDisk name. Useful for mapping ASM disks back to specific cells and physical slots.",
        "concepts": [
            "Path format: `o/<cell_ip>/<griddisk_name>`",
            "The cell IP in the path identifies which storage cell this disk resides on.",
            "Used when diagnosing which cell a failed ASM disk belongs to.",
        ],
        "pitfalls": "If a disk shows state MISSING in GV$ASM_DISK but lsdsk still shows its path, ASM knows where it was but cannot reach it — check if the cell is online first.",
        "real_world": "ASM drops a disk. DBA runs `lsdsk` to get the path `o/192.168.11.10/DATA_CD_02_CELL02`, then SSHes to CELL02 and runs `LIST GRIDDISK ATTRIBUTES name=DATA_CD_02_CELL02` to get full details.",
        "try_next": ["lsdg", "du"],
        "tags": ["asmcmd", "asm", "intermediate"],
    },
    # ── SRVCTL / CRSCTL commands ──────────────────────────────────────────
    "CRSCTL STAT RES -T": {
        "title": "crsctl stat res -t — Full Cluster Resource Status",
        "purpose": (
            "The definitive cluster health dashboard from the command line. "
            "Shows every CRS-managed resource (databases, ASM, VIPs, listeners, services) "
            "with their target state vs actual state on each node."
        ),
        "concepts": [
            "**Target: ONLINE, State: ONLINE** — resource is where it should be. ✅",
            "**Target: ONLINE, State: OFFLINE** — resource should be running but isn't. 🚨",
            "**Target: OFFLINE, State: OFFLINE** — intentionally stopped. ✅",
            "**STABLE** in State details — CRS is not trying to move the resource.",
            "Run from the Grid Infrastructure home (`$GRID_HOME/bin/crsctl`).",
        ],
        "pitfalls": (
            "If a resource shows Target=ONLINE, State=OFFLINE — do NOT manually start it. "
            "First understand WHY CRS couldn't start it. Check `crsctl status resource <name> -f` "
            "for failure reason and alert log for errors. Manual starts can mask underlying issues."
        ),
        "real_world": (
            "DBA runs `crsctl stat res -t` and sees `ora.ORCL.db` instance on db02 "
            "shows Target=ONLINE, State=OFFLINE. She checks the database alert log on db02 "
            "and finds it crashed due to an ORA-00600 error. CRS tried to restart it 3 times "
            "and gave up (reached restart count limit)."
        ),
        "try_next": ["crsctl check crs", "srvctl status database -d ORCL", "olsnodes"],
        "tags": ["clusterware", "rac", "beginner", "monitoring"],
    },
    "SRVCTL STATUS DATABASE -D ORCL": {
        "title": "srvctl status database — Instance Status",
        "purpose": "Quick check of which database instances are running on which cluster nodes. The first command to run when a user reports they cannot connect to the database.",
        "concepts": [
            "Shows each instance (ORCL1, ORCL2...) and the node it runs on.",
            "If an instance is not shown — it's down.",
            "Use `-v` flag for verbose output including listener status.",
        ],
        "pitfalls": "srvctl must be run from the correct Oracle home. For RAC databases: use `$ORACLE_HOME/bin/srvctl`. Running the wrong version gives misleading output.",
        "real_world": "User calls: 'I can't connect to the database!' DBA runs srvctl status database — sees ORCL2 is down. She checks the alert log on db02 and starts the instance after identifying the root cause.",
        "try_next": ["crsctl stat res -t", "srvctl status asm", "srvctl config database -d ORCL"],
        "tags": ["clusterware", "rac", "beginner"],
    },
    "CRSCTL CHECK CRS": {
        "title": "crsctl check crs — Core Daemon Health",
        "purpose": "Quickly checks if the 3 core CRS daemons (CRS, CSS, EVM) are running. Faster than `stat res -t` when you just want to know if clusterware itself is alive.",
        "concepts": [
            "**CRS** (Cluster Ready Services) — manages resources and failover.",
            "**CSS** (Cluster Synchronization Services) — manages node membership; if this dies, the node reboot.",
            "**EVM** (Event Manager) — handles cluster events and notifications.",
        ],
        "pitfalls": "If CSS is not running on a node, that node will be rebooted by the cluster (STONITH). This is by design — a split-brain is worse than a reboot.",
        "real_world": "After a network hiccup, a DBA quickly runs `crsctl check crs` on both nodes to confirm CRS daemons are still running before investigating further.",
        "try_next": ["crsctl stat res -t", "olsnodes -n"],
        "tags": ["clusterware", "beginner"],
    },
    "OLSNODES": {
        "title": "olsnodes — List Cluster Nodes",
        "purpose": "Lists all nodes that are currently members of the cluster, with optional node numbers and roles. If a node is missing from this list, it has been evicted from the cluster.",
        "concepts": [
            "`olsnodes` — simple node name list.",
            "`olsnodes -n` — node names with node numbers.",
            "`olsnodes -i` — node names with VIP addresses.",
            "`olsnodes -s` — node names with status (active/inactive).",
        ],
        "pitfalls": "An evicted node shows as inactive in `olsnodes -s`. The node may still appear to be running locally, but from the cluster perspective it's excluded. Check CSS logs for eviction reason.",
        "real_world": "DBA responds to a page: 'Half the users can't connect.' She runs `olsnodes -s` and sees db02 shows INACTIVE — it was evicted from the cluster due to a network timeout. Users on db01 are fine; db02 users are affected.",
        "try_next": ["crsctl check crs", "crsctl stat res -t"],
        "tags": ["clusterware", "rac", "beginner"],
    },
}

# ─────────────────────────────────────────────
# COMMAND SIMULATION — output text
# ─────────────────────────────────────────────

def get_command_output(tab: str, cmd: str, sim_state: dict) -> tuple[str, dict | None]:
    """
    Returns (output_text, learn_content_dict_or_None).
    output_text is plain text (no markdown) for display in a code block.
    """
    c = cmd.strip().upper()
    cells = sim_state.get("cells", DEFAULT_STATE["cells"])
    faults = sim_state.get("faults", {})

    # ── HELP ────────────────────────────────────────────────────────────
    if c in ("HELP", "?", "HELP CELLCLI"):
        return _help_text(tab), None

    # ── CLEAR ───────────────────────────────────────────────────────────
    if c in ("CLEAR", "CLS"):
        return "__CLEAR__", None

    # ── CellCLI ─────────────────────────────────────────────────────────
    if tab == "CellCLI":
        return _cellcli(c, cells, faults)

    # ── SQL ─────────────────────────────────────────────────────────────
    if tab == "SQL":
        return _sql(c, cells, faults)

    # ── ASMCMD ──────────────────────────────────────────────────────────
    if tab == "ASMCMD":
        return _asmcmd(c, faults)

    # ── SRVCTL / CRSCTL ─────────────────────────────────────────────────
    if tab == "SRVCTL":
        return _srvctl(c, cells)

    # ── DCLI ────────────────────────────────────────────────────────────
    if tab == "DCLI":
        return _dcli(cmd, cells)

    return f"ERROR: Unknown mode '{tab}'", None


# ─────────────────────────────────────────────────────────────────────────────
# Private helpers
# ─────────────────────────────────────────────────────────────────────────────

def _cell_status_str(c):
    return c["status"]

def _cellcli(cmd, cells, faults):
    c0, c1, c2 = cells[0], cells[1], cells[2]
    disk_fail  = "disk_failure"  in faults
    cell_down  = "cell_offline"  in faults
    flash_fail = "flash_cache"   in faults

    if cmd == "LIST CELL":
        rows = []
        for c in cells:
            rows.append(f"         name:                   {c['name']}\n"
                        f"         status:                 {_cell_status_str(c)}\n")
        return "\n".join(rows), LEARN_DB.get("LIST CELL")

    if cmd in ("LIST CELL DETAIL", "LIST CELL ATTRIBUTES ALL"):
        parts = []
        for i, c in enumerate(cells):
            parts.append(
                f"         name:                   {c['name']}\n"
                f"         accessLevelPerm:        remoteLoginEnabled\n"
                f"         cellsrvStatus:          {'stopped' if c['status']=='offline' else 'running'}\n"
                f"         cpuCount:               16\n"
                f"         cpuUtil:                {c['cpu']}\n"
                f"         fanCount:               8 normal\n"
                f"         flashCacheMode:         WriteThrough\n"
                f"         id:                     20b01ec8-7f4{i}-11ed-a57c-002248b4e7d{i}\n"
                f"         interconnectCount:      2\n"
                f"         ipaddress1:             192.168.{10+i}.10/24\n"
                f"         makeModel:              Oracle Corporation ORACLE SERVER X9-2L\n"
                f"         memoryGB:               256\n"
                f"         msStatus:               {'stopped' if c['status']=='offline' else 'running'}\n"
                f"         releaseVersion:         21.2.0.0.0\n"
                f"         rsStatus:               running\n"
                f"         status:                 {_cell_status_str(c)}\n"
                f"         temperatureReadingCelsius: {c['temp']}\n"
                f"         upTime:                 {142+i*3} days, 7:{22+i*3}:{i*11} hours\n"
            )
        return "\n".join(parts), LEARN_DB.get("LIST CELL DETAIL")

    if "PHYSICALDISK" in cmd:
        lines = [
            f"         name:          PD_00_CELL01\n         diskType:      HardDisk\n         sizeGB:        9313.44\n         status:        normal",
            f"         name:          PD_01_CELL01\n         diskType:      HardDisk\n         sizeGB:        9313.44\n         status:        {'failed' if disk_fail else 'normal'}",
            f"         name:          PD_02_CELL01\n         diskType:      FlashDisk\n         sizeGB:        3276.8\n         status:        normal",
            f"         name:          PD_03_CELL01\n         diskType:      FlashDisk\n         sizeGB:        3276.8\n         status:        normal",
            f"         name:          PD_09_CELL02\n         diskType:      HardDisk\n         sizeGB:        9313.44\n         status:        predictivefailure",
        ]
        return "\n\n".join(lines), LEARN_DB.get("LIST PHYSICALDISK")

    if "CELLDISK" in cmd:
        rows = []
        for cell in ["CELL01","CELL02","CELL03"]:
            for slot in range(4):
                status = "failed" if (disk_fail and cell=="CELL01" and slot==1) else "normal"
                rows.append(f"         CD_0{slot}_{cell}    {status}")
        return "\n".join(rows), LEARN_DB.get("LIST CELLDISK")

    if "GRIDDISK" in cmd:
        rows = []
        for cell in ["CELL01","CELL02","CELL03"]:
            for dg in ["DATA","RECO"]:
                for slot in range(2):
                    status = "offline" if (disk_fail and cell=="CELL01" and dg=="DATA" and slot==1) else "active"
                    rows.append(f"         {dg}_CD_0{slot}_{cell}      {status}")
        return "\n".join(rows), LEARN_DB.get("LIST GRIDDISK")

    if "FLASHCACHE" in cmd:
        hit = "12" if flash_fail else "95"
        size = "0.0" if flash_fail else "3276.8"
        status = "degraded" if flash_fail else "normal"
        out = (
            f"         name:       CELL01_FC_01\n"
            f"         cellDisk:   FD_00_CELL01,FD_01_CELL01\n"
            f"         hitRatio:   {hit}\n"
            f"         sizeGB:     {size}\n"
            f"         status:     {status}\n"
            f"         writeThrough: true\n\n"
            f"         name:       CELL02_FC_01\n"
            f"         cellDisk:   FD_00_CELL02,FD_01_CELL02\n"
            f"         hitRatio:   {'11' if flash_fail else '93'}\n"
            f"         sizeGB:     {size}\n"
            f"         status:     {status}\n"
            f"         writeThrough: true\n\n"
            f"         name:       CELL03_FC_01\n"
            f"         cellDisk:   FD_00_CELL03,FD_01_CELL03\n"
            f"         hitRatio:   {'13' if flash_fail else '96'}\n"
            f"         sizeGB:     {size}\n"
            f"         status:     {status}\n"
            f"         writeThrough: true"
        )
        key = "LIST FLASHCACHE DETAIL" if "DETAIL" in cmd else "LIST FLASHCACHE"
        return out, LEARN_DB.get(key)

    if "ALERTHISTORY" in cmd:
        lines = [
            "         alertShortName:   IOLatency\n"
            "         alertType:        Stateful\n"
            "         severity:         info\n"
            "         alertTime:        2024-01-15T08:55:10-07:00\n"
            "         alertMessage:     I/O latency elevated on CELL01: avg 24ms (threshold 10ms)\n"
        ]
        if "disk_failure" in faults:
            lines.append(
                "         alertShortName:   PhysicalDiskFailure\n"
                "         alertType:        Stateful\n"
                "         severity:         critical\n"
                f"         alertTime:        {datetime.now().strftime('%Y-%m-%dT%H:%M:%S')}-07:00\n"
                "         alertMessage:     Physical disk PD_01 failed. ASM rebalance started.\n"
            )
        if "cell_offline" in faults:
            lines.append(
                "         alertShortName:   CellOffline\n"
                "         alertType:        Stateful\n"
                "         severity:         critical\n"
                f"         alertTime:        {datetime.now().strftime('%Y-%m-%dT%H:%M:%S')}-07:00\n"
                "         alertMessage:     CELL02 went offline. CELLSRV stopped.\n"
            )
        return "\n".join(lines), LEARN_DB.get("LIST ALERTHISTORY")

    if "IORMPLAN" in cmd:
        return (
            "         name:            DAYTIME\n"
            "         objective:       auto\n"
            "         status:          active\n"
            "         dbPlan:\n"
            "           allocation:    PRODDB=50,DEVDB=20,BATCHDB=30\n"
            "           share:         PRODDB=5,DEVDB=2,BATCHDB=3\n"
        ), LEARN_DB.get("LIST IORMPLAN")

    if "DESCRIBE" in cmd:
        return (
            "   name\n   status\n   cpuCount\n   cpuUtil\n   cellsrvStatus\n"
            "   msStatus\n   rsStatus\n   memoryGB\n   releaseVersion\n"
            "   temperatureReadingCelsius\n   ipaddress1\n   upTime"
        ), None

    if "SHUTDOWN" in cmd:
        return (
            "ERROR: This command would shut down ALL cell services.\n"
            "Requires confirmation on each cell in production.\n"
            "Command blocked by simulator safety guard."
        ), None

    return (
        f"CellCLI: {cmd.split()[0].lower() if cmd else '?'}: command not found\n"
        "Type HELP for available commands."
    ), None


def _sql(cmd, cells, faults):
    c = cmd.replace(";", "").strip()

    if "V$CELL" in c and "CONFIG" not in c and "STATE" not in c:
        rows = "\n".join([
            f"  {cell['name']:<20} 192.168.{10+i}.10      "
            f"{'offline' if cell['status']=='offline' else 'online'}     running       running       running"
            for i, cell in enumerate(cells)
        ])
        out = (
            "CELL_NAME            IP_ADDR          STATUS    CELLSRV       MS            RS\n"
            "-------------------- ---------------- --------- ------------- ------------- -------------\n"
            + rows + "\n\n3 rows selected."
        )
        return out, LEARN_DB.get("SELECT * FROM V$CELL")

    if "V$CELL_CONFIG" in c:
        rows = "\n".join([
            f"  {cell['name']:<20} <cli><cell><cellsrvStatus>running</cellsrvStatus>"
            f"<releaseVersion>21.2.0.0.0</releaseVersion></cell></cli>"
            for cell in cells
        ])
        return (
            "CELL_NAME            CELLCONFIG\n"
            "-------------------- " + "-"*60 + "\n"
            + rows + "\n\n3 rows selected."
        ), LEARN_DB.get("SELECT * FROM V$CELL_CONFIG")

    if "SYSSTAT" in c and "CELL" in c:
        fc_hits = "8445229" if "flash_cache" not in faults else "420"
        return (
            "NAME                                                   VALUE\n"
            "----------------------------------------------------- ----------------\n"
            "cell physical IO bytes eligible for predicate offload  4507869839360\n"
            "cell physical IO bytes sent directly to DB node        556396339200\n"
            "cell physical IO bytes returned by smart scan          412316426240\n"
            f"cell flash cache read hits                             {fc_hits}\n"
            "cell blocks helped by cache                            8445229\n"
            "\n6 rows selected."
        ), LEARN_DB.get("SELECT * FROM V$SYSSTAT WHERE NAME LIKE 'CELL%'")

    if "ASM_DISK" in c and "GROUP" not in c and "OPERATION" not in c:
        return (
            "INST GROUP_NUMBER NAME                    FAILGROUP  STATE  TOTAL_MB   FREE_MB\n"
            "---- ------------ ----------------------- ---------- ------ ---------- ----------\n"
            "   1            1 DATA_CD_00_CELL01       CELL01     NORMAL  5592416    2348032\n"
            "   1            1 DATA_CD_01_CELL01       CELL01     NORMAL  5592416    2412288\n"
            "   1            1 DATA_CD_00_CELL02       CELL02     NORMAL  5592416    2301888\n"
            "   1            1 DATA_CD_00_CELL03       CELL03     NORMAL  5592416    2389120\n"
            "   1            2 RECO_CD_00_CELL01       CELL01     NORMAL  5592416    4103168\n"
            "   1            2 RECO_CD_00_CELL02       CELL02     NORMAL  5592416    4325376\n"
            "\n6 rows selected."
        ), LEARN_DB.get("SELECT * FROM GV$ASM_DISK")

    if "ASM_DISKGROUP" in c:
        return (
            "GROUP_NUMBER NAME       STATE    TYPE   TOTAL_MB    FREE_MB  USABLE_FILE_MB  OFFLINE_DISKS\n"
            "------------ ---------- -------- ------ ----------  -------- --------------- -------------\n"
            "           1 DATA       MOUNTED  NORMAL  200000000  60000000       28000000              0\n"
            "           2 RECO       MOUNTED  NORMAL   67000000  47000000       22000000              0\n"
            "           3 DBFS_DG    MOUNTED  NORMAL   33500000  25000000       11500000              0\n"
            "\n3 rows selected."
        ), None

    if "ASM_OPERATION" in c:
        if "disk_failure" in faults:
            return (
                "INST GROUP_NUMBER OPERATION PASS      POWER  ACTUAL   SOFAR   EST_WORK  EST_RATE  EST_MINUTES\n"
                "---- ------------ --------- --------- ------ -------- ------- --------- --------- -----------\n"
                "   1            1 REBAL     REBALANCE      4        4  102400   4096000    102400         360\n"
                "\n1 row selected."
            ), None
        return "no rows selected.\n\n(No active rebalance operations.)", None

    if "SESSION" in c or "SESSTAT" in c:
        return (
            "SID  SERIAL# USERNAME   STATUS   SQL_ID        EVENT\n"
            "---- ------- ---------- -------- ------------- ---------------------------\n"
            " 122     4501 APPUSER    ACTIVE   g8s2c7fk3pnt1 db file sequential read\n"
            " 234     8810 BATCHUSER  ACTIVE   a3p9zk2m7xqw4 cell smart table scan\n"
            " 341     1201 SYS        ACTIVE             N/A SQL*Net message from client\n"
            "\n3 rows selected."
        ), None

    if c.startswith("SELECT") or c.startswith("WITH"):
        return "0 rows selected.\n\n(Hint: Try V$CELL, V$SYSSTAT, GV$ASM_DISK, GV$ASM_OPERATION)", None

    return (
        f"SP2-0734: unknown command beginning \"{cmd.split()[0] if cmd else '?'}...\" - rest of line ignored.\n"
        "Try: SELECT * FROM V$CELL"
    ), None


def _asmcmd(cmd, faults):
    if cmd in ("LS", "LS -L", "LS -LT"):
        return "+DATA/\n+RECO/\n+DBFS_DG/", LEARN_DB.get("LS")

    if cmd.startswith("LS +"):
        dg = cmd.split("+")[1].split("/")[0] if "+" in cmd else "DATA"
        return f"{dg}/ORCL/\n{dg}/PROD/\nARCHIVELOG/", None

    if cmd in ("LSDG", "LSDG --DISCOVERY", "LSDG -L"):
        return (
            "State    Type    Rebal  Total_MB    Free_MB   Usable_file_MB  Name\n"
            "-------- ------- ------ ----------  --------- --------------- -----\n"
            "MOUNTED  NORMAL  N      200000000   60000000        28000000  DATA/\n"
            "MOUNTED  NORMAL  N       67000000   47000000        22000000  RECO/\n"
            "MOUNTED  NORMAL  N       33500000   25000000        11500000  DBFS_DG/"
        ), LEARN_DB.get("LSDG")

    if cmd in ("DU", "DU +DATA", "DU +RECO"):
        return (
            "Used_MB       Mirror_used_MB  Name\n"
            "------------- --------------- ----\n"
            "   136218624      272437248   +DATA/\n"
            "    17825792       35651584   +RECO/\n"
            "     8257536       16515072   +DBFS_DG/"
        ), LEARN_DB.get("DU")

    if cmd in ("LSDSK", "LSDSK -L"):
        return (
            "Path\n"
            "---------------------------------------------------------\n"
            "o/192.168.10.10/DATA_CD_00_CELL01\n"
            "o/192.168.10.10/DATA_CD_01_CELL01\n"
            "o/192.168.11.10/DATA_CD_00_CELL02\n"
            "o/192.168.11.10/DATA_CD_01_CELL02\n"
            "o/192.168.12.10/DATA_CD_00_CELL03\n"
            "o/192.168.12.10/DATA_CD_01_CELL03"
        ), LEARN_DB.get("LSDSK")

    if cmd == "LSCT":
        return (
            "DB_Name  Instance  Pct_Used  Disk_Group  Node\n"
            "-------  --------  --------  ----------  ----\n"
            "ORCL     ORCL1     72.1      DATA        db01\n"
            "ORCL     ORCL2     72.1      DATA        db02"
        ), None

    if cmd in ("HELP", "?"):
        return _help_text("ASMCMD"), None

    return f"ASMCMD-08003: Unknown command \"{cmd.split()[0] if cmd else '?'}\"\nTry: ls, lsdg, du, lsdsk, lsct", None


def _srvctl(cmd, cells):
    cell2_ok = cells[1]["status"] != "offline"

    if "STAT RES" in cmd or "STATUS RES" in cmd:
        inst2_state = "ONLINE" if cell2_ok else "OFFLINE"
        return (
            "--------------------------------------------------------------------------------\n"
            "Name           Target  State     Server   State details\n"
            "--------------------------------------------------------------------------------\n"
            "Local Resources\n"
            "--------------------------------------------------------------------------------\n"
            "ora.DATA.dg\n"
            "               ONLINE  ONLINE    db01     STABLE\n"
           f"               ONLINE  {'ONLINE' if cell2_ok else 'OFFLINE'}    db02     STABLE\n"
            "ora.RECO.dg\n"
            "               ONLINE  ONLINE    db01     STABLE\n"
            "               ONLINE  ONLINE    db02     STABLE\n"
            "ora.asm\n"
            "               ONLINE  ONLINE    db01     Started,STABLE\n"
           f"               ONLINE  {'ONLINE' if cell2_ok else 'OFFLINE'}    db02     {'Started,STABLE' if cell2_ok else 'INTERMEDIATE'}\n"
            "--------------------------------------------------------------------------------\n"
            "Cluster Resources\n"
            "--------------------------------------------------------------------------------\n"
            "ora.ORCL.db\n"
           f"    1          ONLINE  ONLINE    db01     Open,STABLE\n"
           f"    2          ONLINE  {inst2_state}    db02     {'Open,STABLE' if cell2_ok else 'Instance Shutdown'}\n"
            "ora.scan1.vip\n"
            "    1          ONLINE  ONLINE    db01     STABLE\n"
            "ora.db01.vip\n"
            "    1          ONLINE  ONLINE    db01     STABLE\n"
            "ora.db02.vip\n"
           f"    1          ONLINE  {'ONLINE' if cell2_ok else 'OFFLINE'}    db02     STABLE\n"
            "--------------------------------------------------------------------------------"
        ), LEARN_DB.get("CRSCTL STAT RES -T")

    if "STATUS DATABASE" in cmd:
        inst2 = "running on node db02" if cell2_ok else "NOT running"
        return (f"Instance ORCL1 is running on node db01\n"
                f"Instance ORCL2 is {inst2}"), LEARN_DB.get("SRVCTL STATUS DATABASE -D ORCL")

    if "STATUS ASM" in cmd:
        return f"ASM is running on db01{', db02' if cell2_ok else ''}", None

    if "CHECK CRS" in cmd or "CHECK CLUSTER" in cmd:
        return (
            "CRS-4537: Cluster Ready Services is online\n"
            "CRS-4529: Cluster Synchronization Services is online\n"
            "CRS-4533: Event Manager is online"
        ), LEARN_DB.get("CRSCTL CHECK CRS")

    if "OLSNODES" in cmd:
        return f"db01\n{'db02' if cell2_ok else '(db02 inactive)'}", LEARN_DB.get("OLSNODES")

    if "STATUS LISTENER" in cmd:
        return "Listener LISTENER is enabled\nListener LISTENER is running on node(s): db01,db02", None

    if "CONFIG DATABASE" in cmd:
        return (
            "Database unique name: ORCL\n"
            "Oracle home: /u01/app/oracle/product/19.0.0/dbhome_1\n"
            "Spfile: +DATA/ORCL/spfileORCL.ora\n"
            "Type: RAC\n"
            "Disk Groups: DATA,RECO\n"
            "Instances: ORCL1,ORCL2\n"
            "Nodes: db01,db02"
        ), LEARN_DB.get("SRVCTL STATUS DATABASE -D ORCL")

    if "HOSTNAME" in cmd:
        return "db01", None

    return (
        f"bash: {cmd.split()[0].lower() if cmd else '?'}: command not found\n"
        "Try: crsctl stat res -t, srvctl status database -d ORCL, olsnodes"
    ), None


def _dcli(cmd, cells):
    raw = cmd.strip()
    lo = raw.lower()
    if "hostname" in lo:
        return "cell01: CELL01\ncell02: CELL02\ncell03: CELL03", None
    if "cellcli" in lo and "list cell" in lo:
        return "\n".join([
            f"cell0{i+1}: {c['name']}   {c['status']}"
            for i, c in enumerate(cells)
        ]), None
    if "cellsrv" in lo:
        return "\n".join([
            f"cell0{i+1}: cellsrv   {'stopped' if c['status']=='offline' else 'running'}"
            for i, c in enumerate(cells)
        ]), None
    if not raw or raw in ("help","?"):
        return _help_text("DCLI"), None
    token = raw.split()[-1]
    return "\n".join([f"cell0{i+1}: {token} executed" for i in range(3)]), None


def _help_text(tab: str) -> str:
    helps = {
        "CellCLI": (
            "=== CellCLI Quick Reference ===\n\n"
            "  LIST CELL                     Health check - first command to run\n"
            "  LIST CELL DETAIL              Full cell attributes\n"
            "  LIST PHYSICALDISK             Physical disk status (HDD + NVMe)\n"
            "  LIST CELLDISK                 Logical disk layer above physical\n"
            "  LIST GRIDDISK                 ASM-visible storage units\n"
            "  LIST FLASHCACHE               Flash cache overview\n"
            "  LIST FLASHCACHE DETAIL        Hit ratio, size, status per cell\n"
            "  LIST ALERTHISTORY             System alerts and events\n"
            "  LIST IORMPLAN                 I/O Resource Manager plan\n"
            "  DESCRIBE CELL                 Show available attributes\n"
            "  CLEAR                         Clear terminal\n"
            "  HELP                          Show this help\n"
        ),
        "SQL": (
            "=== Exadata SQL Views ===\n\n"
            "  SELECT * FROM V$CELL                        Cell status\n"
            "  SELECT * FROM V$CELL_CONFIG                 Cell XML config\n"
            "  SELECT * FROM V$SYSSTAT WHERE name LIKE 'cell%'   Smart Scan stats\n"
            "  SELECT * FROM GV$ASM_DISK                   ASM disk details\n"
            "  SELECT * FROM GV$ASM_DISKGROUP              Diskgroup summary\n"
            "  SELECT * FROM GV$ASM_OPERATION              Active rebalance\n"
            "  SELECT sid,username,event FROM V$SESSION WHERE status='ACTIVE'\n"
        ),
        "ASMCMD": (
            "=== ASMCMD Commands ===\n\n"
            "  ls                   List diskgroups / directories\n"
            "  ls +DATA             Browse DATA diskgroup\n"
            "  lsdg                 Diskgroup status and space\n"
            "  du                   Disk usage summary\n"
            "  lsdsk                List ASM disks with cell paths\n"
            "  lsct                 Connected databases\n"
            "  CLEAR                Clear terminal\n"
        ),
        "SRVCTL": (
            "=== SRVCTL / CRSCTL Commands ===\n\n"
            "  crsctl stat res -t                    All CRS resources\n"
            "  crsctl check crs                      Core daemon health\n"
            "  srvctl status database -d ORCL        Instance status\n"
            "  srvctl status asm                     ASM status\n"
            "  srvctl status listener                Listener status\n"
            "  srvctl config database -d ORCL        DB configuration\n"
            "  olsnodes                              Cluster node list\n"
            "  olsnodes -s                           Node status\n"
        ),
        "DCLI": (
            "=== DCLI Examples ===\n\n"
            "  dcli -g cell_group hostname\n"
            "  dcli -g cell_group cellcli -e 'list cell'\n"
            "  dcli -g cell_group service cellsrv status\n"
            "  dcli -g dbs_group hostname\n"
        ),
    }
    return helps.get(tab, "No help available.")


# ─────────────────────────────────────────────────────────────────────────────
# GUIDED LABS CONTENT
# ─────────────────────────────────────────────────────────────────────────────

GUIDED_LABS = [
    {
        "id": "lab_health",
        "title": "Lab 1 — First Day: Exadata Health Check",
        "icon": "🏥",
        "difficulty": "Beginner",
        "duration": "15 min",
        "summary": "You just joined a team managing an Exadata cluster. It's your first morning shift. Perform a complete health check from scratch.",
        "objective": "Complete a structured Exadata health check covering cells, disks, flash cache, ASM, and cluster resources.",
        "steps": [
            {
                "step": 1,
                "title": "Check Cell Status",
                "scenario": "Start where every Exadata health check begins — verifying the storage cells are online.",
                "instruction": "Go to the **CellCLI** terminal and run the command to list all cells.",
                "hint": "`LIST CELL`",
                "command": "LIST CELL",
                "tab": "CellCLI",
                "what_you_learn": "You'll see all 3 cells with their status. All should show 'online'. This is your go/no-go gate — if any cell is offline, nothing else matters until it's investigated.",
                "checkpoint": "All 3 cells show 'online'? ✅ Move on. Any 'offline'? 🚨 Stop and investigate that cell first.",
            },
            {
                "step": 2,
                "title": "Deep Dive — Cell Detail",
                "scenario": "Cell list looks okay. Now check the details — software versions, temperatures, and individual service status.",
                "instruction": "Run the detailed cell listing command.",
                "hint": "`LIST CELL DETAIL`",
                "command": "LIST CELL DETAIL",
                "tab": "CellCLI",
                "what_you_learn": "You should see cellsrvStatus, msStatus, rsStatus all = 'running'. Also verify all cells are on the same releaseVersion — a version mismatch means a missed patch.",
                "checkpoint": "All services running? releaseVersion consistent across cells? Temperature below 45°C?",
            },
            {
                "step": 3,
                "title": "Check Physical Disks",
                "scenario": "Services are healthy. Now check the hardware — are all disks spinning?",
                "instruction": "List physical disk status.",
                "hint": "`LIST PHYSICALDISK`",
                "command": "LIST PHYSICALDISK",
                "tab": "CellCLI",
                "what_you_learn": "Every disk should show 'normal'. Watch for 'predictivefailure' — that's a disk warning you it's about to die. Replace it before it fails!",
                "checkpoint": "All disks = normal? predictivefailure on any disk → raise a ticket now.",
            },
            {
                "step": 4,
                "title": "Check Flash Cache",
                "scenario": "Disk hardware looks fine. Now check the Flash Cache — this is what makes Exadata fast.",
                "instruction": "Check flash cache with detail.",
                "hint": "`LIST FLASHCACHE DETAIL`",
                "command": "LIST FLASHCACHE DETAIL",
                "tab": "CellCLI",
                "what_you_learn": "Hit ratio should be >85%. A hit ratio below 50% means most reads are going to spinning disk — big performance impact. Also check status = 'normal'.",
                "checkpoint": "Status = normal? Hit ratio > 85%?",
            },
            {
                "step": 5,
                "title": "Check Alert History",
                "scenario": "Hardware is healthy. Did anything interesting happen overnight?",
                "instruction": "Review alert history for any critical or warning events.",
                "hint": "`LIST ALERTHISTORY`",
                "command": "LIST ALERTHISTORY",
                "tab": "CellCLI",
                "what_you_learn": "Scan for severity: critical or warning. Info events are fine to note but don't require action. Critical alerts need immediate investigation.",
                "checkpoint": "Any critical alerts from overnight? Any recurring warnings?",
            },
            {
                "step": 6,
                "title": "Check ASM Diskgroups",
                "scenario": "Cell layer is healthy. Now check ASM — the storage layer the database actually uses.",
                "instruction": "Open ASMCMD terminal and check diskgroup status and usage.",
                "hint": "`lsdg`",
                "command": "lsdg",
                "tab": "ASMCMD",
                "what_you_learn": "All diskgroups should show MOUNTED. Check Usable_file_MB carefully — this is your actual free space (half of raw due to mirroring). Alert if <15% free.",
                "checkpoint": "All diskgroups MOUNTED? Free space >15%? No Rebal=Y (no active rebalance)?",
            },
            {
                "step": 7,
                "title": "Check Cluster Resources",
                "scenario": "Storage is healthy. Last check: is the database cluster itself healthy?",
                "instruction": "Check all CRS resources.",
                "hint": "`crsctl stat res -t`",
                "command": "crsctl stat res -t",
                "tab": "SRVCTL",
                "what_you_learn": "Every resource should show Target=ONLINE, State=ONLINE (or Target=OFFLINE for intentionally stopped resources). Any Target=ONLINE + State=OFFLINE = immediate problem.",
                "checkpoint": "All intended-online resources showing ONLINE? No resources in INTERMEDIATE state?",
            },
        ],
    },
    {
        "id": "lab_smartscan",
        "title": "Lab 2 — Smart Scan: Is It Working?",
        "icon": "🔍",
        "difficulty": "Intermediate",
        "duration": "20 min",
        "summary": "A developer reports that a full table scan of a 500GB table is slow. You need to verify whether Smart Scan is firing and if not, find out why.",
        "objective": "Diagnose a Smart Scan issue using SQL views and identify why offloading may not be working.",
        "steps": [
            {
                "step": 1,
                "title": "Understand the Problem",
                "scenario": "Dev team says: 'SELECT * FROM SALES_FACT is slow — takes 45 minutes. Should be fast on Exadata!' Your job: verify if Smart Scan is working.",
                "instruction": "First, check if the cells are healthy. Smart Scan cannot work if cells are degraded.",
                "hint": "`SELECT * FROM V$CELL`",
                "command": "SELECT * FROM V$CELL",
                "tab": "SQL",
                "what_you_learn": "Smart Scan is done by CELLSRV on the storage cells. If cells are offline, no Smart Scan — all reads go directly from disk to DB node the old-fashioned way.",
                "checkpoint": "All cells online? cellsrv = running? Good, proceed to check if Smart Scan is actually firing.",
            },
            {
                "step": 2,
                "title": "Check Smart Scan Statistics",
                "scenario": "Cells are up. Now see if Smart Scan offloading is actually happening by querying the system statistics.",
                "instruction": "Query V$SYSSTAT for cell-related statistics.",
                "hint": "`SELECT * FROM V$SYSSTAT WHERE name LIKE 'cell%'`",
                "command": "SELECT * FROM V$SYSSTAT WHERE name LIKE 'cell%'",
                "tab": "SQL",
                "what_you_learn": (
                    "The KEY stats to compare:\n"
                    "• 'eligible for predicate offload' = bytes that COULD be Smart Scanned\n"
                    "• 'bytes returned by smart scan' = bytes after cell-side filtering\n"
                    "• If returned << eligible → Smart Scan IS working, saving network traffic\n"
                    "• If eligible ≈ 0 → Smart Scan is NOT firing at all"
                ),
                "checkpoint": "Is 'eligible' >> 'returned'? If yes: Smart Scan working, savings are good. If eligible ≈ 0: Smart Scan not firing — investigate further.",
            },
            {
                "step": 3,
                "title": "Verify Flash Cache Hit Ratio",
                "scenario": "Smart Scan IS firing (we can see eligible bytes). But the query is still slow. Could the 500GB table be too large for Flash Cache?",
                "instruction": "Check flash cache status and hit ratio.",
                "hint": "`LIST FLASHCACHE DETAIL` in CellCLI",
                "command": "LIST FLASHCACHE DETAIL",
                "tab": "CellCLI",
                "what_you_learn": "A 500GB full table scan will evict hot data from a 9.6TB Flash Cache (11.2TB ÷ 3 cells per query). If the cache was warm with OLTP data, this scan just destroyed that cache. Hit ratio may drop sharply after the scan completes.",
                "checkpoint": "Was hit ratio high before the scan? Did it drop during/after? This is 'cache pollution' — a known Exadata challenge for mixed OLTP+DW workloads.",
            },
            {
                "step": 4,
                "title": "Check IORM Plan",
                "scenario": "The query is consuming enormous I/O. Are there other databases or workloads competing for the same storage bandwidth?",
                "instruction": "Check the IORM resource plan.",
                "hint": "`LIST IORMPLAN`",
                "command": "LIST IORMPLAN",
                "tab": "CellCLI",
                "what_you_learn": "If IORM objective is 'auto' or 'low_latency', batch/analytical queries might be throttled to protect OLTP. That could explain slowness. If no IORM plan is active, all workloads share I/O equally — the batch can starve OLTP.",
                "checkpoint": "Is an IORM plan active? Does it match the current workload needs? Consider 'high_throughput' objective for batch windows.",
            },
            {
                "step": 5,
                "title": "Check Active Sessions",
                "scenario": "Let's look at the actual database session running the slow query to understand what wait event it's stuck on.",
                "instruction": "Query active sessions to see wait events.",
                "hint": "`SELECT sid,username,event FROM V$SESSION WHERE status='ACTIVE'`",
                "command": "SELECT sid,username,event FROM V$SESSION WHERE status='ACTIVE'",
                "tab": "SQL",
                "what_you_learn": "Look at the EVENT column:\n• 'cell smart table scan' → Smart Scan IS happening (good!)\n• 'db file sequential read' → indexed read, NOT Smart Scan\n• 'db file scattered read' → multiblock read, bypassing Smart Scan\n• 'cell single block physical read' → OLTP-style read",
                "checkpoint": "Seeing 'cell smart table scan'? Smart Scan is active. High wait time means it's I/O bound — consider adding cells or using IORM to allocate more bandwidth.",
            },
        ],
    },
    {
        "id": "lab_diskfailure",
        "title": "Lab 3 — Disk Failure at 3 AM",
        "icon": "🚨",
        "difficulty": "Intermediate",
        "duration": "25 min",
        "summary": "You're on call. 3:14 AM. Your phone buzzes: 'CRITICAL: PhysicalDiskFailure on CELL01'. Follow the incident response playbook.",
        "objective": "Respond to a physical disk failure: triage → assess ASM impact → monitor rebalance → plan replacement.",
        "steps": [
            {
                "step": 1,
                "title": "Triage — Is the Database Still Running?",
                "scenario": "📱 3:14 AM. Alert fires. First question: are users affected RIGHT NOW?",
                "instruction": "Check if database instances are still running.",
                "hint": "`srvctl status database -d ORCL`",
                "command": "srvctl status database -d ORCL",
                "tab": "SRVCTL",
                "what_you_learn": "Exadata is built for resilience. A single disk failure in a NORMAL redundancy configuration should NOT bring down the database. ASM has already dropped the failed disk and data continues from mirror copies. If DB is running: good. Take a breath. This is manageable.",
                "checkpoint": "DB running on both nodes? Great — you have time to proceed methodically. DB down? Escalate to critical bridge call immediately.",
            },
            {
                "step": 2,
                "title": "Identify the Failed Disk",
                "scenario": "DB is running. Now find exactly which disk failed.",
                "instruction": "In CellCLI, check physical disk status to find the failed disk.",
                "hint": "`LIST PHYSICALDISK`",
                "command": "LIST PHYSICALDISK",
                "tab": "CellCLI",
                "what_you_learn": "Find the disk with status = 'failed'. Note the disk NAME and slot (e.g., PD_01_CELL01 slot 1). You'll need the slot number to physically identify the disk for replacement. The amber LED on that slot should be lit.",
                "checkpoint": "Found the failed disk? Note its name, slot, and cell. This goes in your incident ticket.",
            },
            {
                "step": 3,
                "title": "Check CellDisk Impact",
                "scenario": "Physical disk PD_01 is failed. What celldisk does it map to?",
                "instruction": "Check celldisk status to see the ripple effect.",
                "hint": "`LIST CELLDISK`",
                "command": "LIST CELLDISK",
                "tab": "CellCLI",
                "what_you_learn": "The celldisk on the failed physical disk will show 'failed'. Multiple griddisks may be carved from one celldisk. Find which celldisk failed so you know which griddisk was dropped from ASM.",
                "checkpoint": "Can you identify which celldisk corresponds to the failed physical disk?",
            },
            {
                "step": 4,
                "title": "Check GridDisk / ASM Status",
                "scenario": "CellDisk failed. Did ASM automatically drop the corresponding GridDisk?",
                "instruction": "Check griddisk status.",
                "hint": "`LIST GRIDDISK`",
                "command": "LIST GRIDDISK",
                "tab": "CellCLI",
                "what_you_learn": "The griddisk on the failed celldisk should show 'offline'. This is CORRECT behavior — ASM detected the failure and dropped the disk automatically. ASM is now rebalancing data from the failed disk's mirror copies to remaining disks.",
                "checkpoint": "GridDisk showing offline? This is expected and means ASM is doing its job.",
            },
            {
                "step": 5,
                "title": "Monitor ASM Rebalance",
                "scenario": "ASM has started rebalancing. How long will it take and is it impacting production?",
                "instruction": "Check active ASM rebalance operations.",
                "hint": "`SELECT * FROM GV$ASM_OPERATION`",
                "command": "SELECT * FROM GV$ASM_OPERATION",
                "tab": "SQL",
                "what_you_learn": "You'll see the rebalance in progress with EST_MINUTES showing estimated completion. POWER shows current rebalance speed. If EST_MINUTES is very long OR if users are reporting slowness, consider the trade-off: increase POWER to finish faster vs. impact production I/O.",
                "checkpoint": "Note EST_MINUTES. If rebalance power > 4 during business hours, consider: ALTER DISKGROUP DATA REBALANCE POWER 2;",
            },
            {
                "step": 6,
                "title": "Check Alert History for Full Timeline",
                "scenario": "Build a complete incident timeline for your post-incident report.",
                "instruction": "Check alert history to see exactly when events occurred.",
                "hint": "`LIST ALERTHISTORY`",
                "command": "LIST ALERTHISTORY",
                "tab": "CellCLI",
                "what_you_learn": "Alert history gives you the exact timeline: when the disk started failing (predictivefailure might appear hours before), when it actually failed, when ASM dropped the griddisk, when rebalance started. This is gold for RCA (Root Cause Analysis).",
                "checkpoint": "Was there a 'predictivefailure' warning earlier that was missed? That's a process improvement finding.",
            },
        ],
    },
    {
        "id": "lab_iorm",
        "title": "Lab 4 — Taming Mixed Workloads with IORM",
        "icon": "⚖️",
        "difficulty": "Advanced",
        "duration": "20 min",
        "summary": "A new ETL job is running overnight and killing OLTP performance. Use IORM to separate workloads and protect production.",
        "objective": "Understand IORM, diagnose workload contention, and configure I/O resource plans to isolate workloads.",
        "steps": [
            {
                "step": 1,
                "title": "Identify the Contention",
                "scenario": "Users are complaining about slow response times during the 11 PM–2 AM window. An ETL job was added last week. Coincidence?",
                "instruction": "Check what's currently happening in active sessions.",
                "hint": "`SELECT sid,username,event FROM V$SESSION WHERE status='ACTIVE'`",
                "command": "SELECT sid,username,event FROM V$SESSION WHERE status='ACTIVE'",
                "tab": "SQL",
                "what_you_learn": "You'll see both OLTP sessions (db file sequential read) and ETL sessions (cell smart table scan) competing. The ETL is doing large full scans consuming massive I/O bandwidth, leaving little for OLTP reads.",
                "checkpoint": "Can you identify OLTP sessions vs batch/ETL sessions by username and wait event?",
            },
            {
                "step": 2,
                "title": "Check Current IORM Plan",
                "scenario": "Is there an IORM plan in place? What does it say?",
                "instruction": "Check the existing IORM plan.",
                "hint": "`LIST IORMPLAN`",
                "command": "LIST IORMPLAN",
                "tab": "CellCLI",
                "what_you_learn": "You'll see the current IORM plan. Key things to check:\n• objective: auto/low_latency/high_throughput/balanced\n• dbPlan shares for each database\n• If no plan is active, all databases share I/O equally (free-for-all)",
                "checkpoint": "Is the ETL database getting too high a share? Is the objective set appropriately for this time of day?",
            },
            {
                "step": 3,
                "title": "Check Flash Cache Impact",
                "scenario": "The ETL large scans may also be polluting the Flash Cache.",
                "instruction": "Check flash cache hit ratio.",
                "hint": "`LIST FLASHCACHE DETAIL`",
                "command": "LIST FLASHCACHE DETAIL",
                "tab": "CellCLI",
                "what_you_learn": "If hit ratio dropped from 94% to 40% around the time the ETL started, the ETL full scans are evicting hot OLTP data from flash. Solutions: (1) IORM with low_latency objective, (2) Add NO_RESULT_CACHE hint to ETL, (3) Use separate Exadata model for DW.",
                "checkpoint": "Has hit ratio changed since ETL started? Document the before/after.",
            },
            {
                "step": 4,
                "title": "Verify ASM is Healthy",
                "scenario": "Before making IORM changes, confirm ASM storage is not under pressure.",
                "instruction": "Check ASM diskgroup status and free space.",
                "hint": "`lsdg`",
                "command": "lsdg",
                "tab": "ASMCMD",
                "what_you_learn": "ETL jobs can generate massive amounts of archive logs and temp space. Check +RECO and +DATA free space. If +RECO is nearly full, OLTP transactions will stall waiting for archive logs to be written — another source of slowness.",
                "checkpoint": "+DATA and +RECO both have >20% free? Good. If not, the storage capacity issue is more urgent than IORM.",
            },
            {
                "step": 5,
                "title": "Review Cluster Resource Status",
                "scenario": "Final check before making recommendations: is the cluster itself stable?",
                "instruction": "Check all cluster resources.",
                "hint": "`crsctl stat res -t`",
                "command": "crsctl stat res -t",
                "tab": "SRVCTL",
                "what_you_learn": "All resources should be stable. If any resource shows INTERMEDIATE during a heavy workload, CRS may be struggling to maintain heartbeats. This is a sign of extreme resource pressure.\n\n**IORM Configuration Recommendation:**\n```\nALTER IORMPLAN\n  dbPlan=((name=PRODDB, share=8, level=1),\n          (name=ETLDB,  share=2, level=2),\n          other_plan)\n  objective=auto;\n```\nThis gives PROD 4x the I/O share of ETL.",
                "checkpoint": "All resources stable? You now have enough information to write an IORM plan recommendation.",
            },
        ],
    },
]


# ─────────────────────────────────────────────────────────────────────────────
# FAULT DEFINITIONS
# ─────────────────────────────────────────────────────────────────────────────

FAULT_DEFS = [
    {
        "id": "disk_failure",
        "name": "Physical Disk Failure",
        "icon": "💾",
        "severity": "CRITICAL",
        "desc": "Simulates PD_01 failing on CELL01. ASM rebalance kicks in. Griddisk goes offline.",
        "symptoms": ["Slower query response", "Alert: PhysicalDiskFailure", "LIST PHYSICALDISK shows 'failed'"],
        "diagnosis": ["LIST PHYSICALDISK", "LIST CELLDISK", "LIST GRIDDISK", "SELECT * FROM GV$ASM_OPERATION"],
        "remediation": "Contact Oracle Support for disk replacement. Monitor rebalance with GV$ASM_OPERATION.",
    },
    {
        "id": "cell_offline",
        "name": "Storage Cell Offline",
        "icon": "🖥️",
        "severity": "CRITICAL",
        "desc": "Takes CELL02 entirely offline (CELLSRV stopped). Database continues on reduced capacity.",
        "symptoms": ["DB performance degraded", "Alert: CellOffline", "Reduced IOPS across cluster"],
        "diagnosis": ["LIST CELL", "LIST CELL DETAIL", "crsctl stat res -t", "srvctl status database -d ORCL"],
        "remediation": "Investigate CELLSRV logs on CELL02. Restart services: service cellsrv start. Escalate to Oracle if hardware fault.",
    },
    {
        "id": "flash_cache",
        "name": "Flash Cache Degraded",
        "icon": "⚡",
        "severity": "WARNING",
        "desc": "Flash cache hit ratio collapses from 94% to ~12%. All reads now going to slow HDD.",
        "symptoms": ["Sudden query slowness", "I/O latency spike", "Flash cache hit ratio < 20%"],
        "diagnosis": ["LIST FLASHCACHE DETAIL", "LIST PHYSICALDISK", "SELECT * FROM V$SYSSTAT WHERE name LIKE 'cell%'"],
        "remediation": "Check for failed NVMe disks (LIST PHYSICALDISK). Flush and rebuild: ALTER FLASHCACHE ALL FLUSH. Replace failed flash disk.",
    },
    {
        "id": "high_cpu",
        "name": "High CPU on DB Nodes",
        "icon": "🔥",
        "severity": "WARNING",
        "desc": "Both database node CPUs spike to 95%+. Caused by a runaway query or lock storm.",
        "symptoms": ["All queries slow", "Alert: HighCPU", "Users reporting timeouts"],
        "diagnosis": ["SELECT sid,username,event FROM V$SESSION WHERE status='ACTIVE'", "crsctl stat res -t"],
        "remediation": "Identify runaway session: ALTER SYSTEM KILL SESSION 'sid,serial#'. If query issue: trace with SQL Monitoring.",
    },
    {
        "id": "asm_rebalance",
        "name": "ASM Rebalance Storm",
        "icon": "🌀",
        "severity": "WARNING",
        "desc": "ASM rebalance running at high power, consuming excessive I/O and slowing production.",
        "symptoms": ["I/O latency elevated", "Slow queries", "Alert: ASM rebalance in progress"],
        "diagnosis": ["SELECT * FROM GV$ASM_OPERATION", "lsdg", "LIST ALERTHISTORY"],
        "remediation": "Reduce rebalance power: ALTER DISKGROUP DATA REBALANCE POWER 1; — then schedule full rebalance for maintenance window.",
    },
    {
        "id": "net_partition",
        "name": "InfiniBand Degraded",
        "icon": "🔌",
        "severity": "CRITICAL",
        "desc": "InfiniBand link to CELL03 degraded. Smart Scan efficiency drops from 87% to 41%.",
        "symptoms": ["Smart Scan efficiency dropped", "CELL03 I/O reduced", "Throughput degraded"],
        "diagnosis": ["LIST CELL DETAIL", "SELECT * FROM V$SYSSTAT WHERE name LIKE 'cell%'", "LIST ALERTHISTORY"],
        "remediation": "Check InfiniBand switch and cable on CELL03. Run: ibstat on cell. Escalate to hardware team.",
    },
]
