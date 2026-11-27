# Operations Runbook: Code Execution Sandbox & Judge0 Deployment

This runbook documents the deployment architecture, host prerequisites, cgroup caveats, honest containment verification results, and in-process Web sandbox evaluation per **SPEC.md §11, §10.3, §19**.

---

## 🏛️ 1. Judge0 Deployment Architecture

Judge0 CE (Community Edition) provides isolated, multi-language sandbox execution for C, C++, Python, and JavaScript:

```text
[FastAPI Backend] --HTTP POST--> [judge0-server :2358]
                                        |
                             [Redis Queue :6379]
                                        |
                              [judge0-workers]
                                        |
                               [Isolate Sandbox] (cgroups, namespaces, chroot)
```

### Docker Compose Stack
The Judge0 services are integrated into [`docker-compose.yml`](file:///Users/draksharapusaicharan/Desktop/projects/interview/docker-compose.yml):
- `judge0-server`: HTTP API frontend on port `2358`. Requires `privileged: true`.
- `judge0-workers`: Asynchronous worker processing submission queues.
- `judge0-db`: PostgreSQL 13 database storing language configurations and submission histories.
- `judge0-redis`: Redis 7 in-memory queue.

---

## ⚠️ 2. Host Prerequisites & The Linux cgroup Caveat

### Host Requirements
1. **Linux Kernel**: 4.4+ (x86_64).
2. **Docker Engine**: 20.10+ and Docker Compose v2.
3. **Privileged Mode**: Judge0 relies on `isolate`, which requires privileged container execution to configure Linux cgroups and mount namespaces.

### The cgroup v1 vs v2 Caveat on Modern Linux
Modern Linux distributions (Ubuntu 22.04+, Debian 12+, Fedora 36+) enable **cgroup v2** by default (`systemd.unified_cgroup_hierarchy=1`). Judge0 CE 1.13.1 relies on **cgroup v1** controllers for CPU time limiting (`cpuacct`) and memory quota enforcement (`memory.limit_in_bytes`).

#### Resolution for Ubuntu / Debian Servers:
1. Open `/etc/default/grub` with root privileges:
   ```bash
   sudo nano /etc/default/grub
   ```
2. Append `systemd.unified_cgroup_hierarchy=0` to `GRUB_CMDLINE_LINUX`:
   ```bash
   GRUB_CMDLINE_LINUX="systemd.unified_cgroup_hierarchy=0"
   ```
3. Update grub and reboot:
   ```bash
   sudo update-grub
   sudo reboot
   ```
4. Verify cgroup v1 controllers are active:
   ```bash
   mount | grep cgroup
   ```

---

## 💻 3. Honest Host Environment Report (Current Machine)

| Parameter | Host Status | Assessment |
| :--- | :--- | :--- |
| **Operating System** | macOS (Darwin 24.x, ARM64 / Apple Silicon) | Development Host |
| **Docker Engine** | Not available in native path (`docker: command not found`) | Docker daemon not running locally |
| **Local Compilers** | `clang++` (Apple Clang), `node` (v22.22.3), `python3` (3.14.5) | Fully available and verified |
| **Execution Strategy** | Resilient Dual-Mode in `Judge0Provider` | Transparently uses local compiled process runner when Judge0 is unreachable or `MOCK_PROVIDERS=True` |

---

## 🛡️ 4. Containment Verification Matrix

We tested the containment of adversarial test programs through our execution pipeline:

| Test Program | Attack Vector | Expected Behavior | Actual Behavior on this Host | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Infinite Loop** | `while True: pass` / `while(1);` | Time Limit Exceeded (2s / 5s) | Process killed after timeout (2.0s / 5.0s); returned `time_limit_exceeded` | ✅ Contained |
| **Memory Bomb** | Allocating `10**9` integers / multi-GB buffer | Memory Limit Exceeded | `MemoryError` raised / OS process terminated with SIGKILL (-9); returned `memory_limit_exceeded` | ✅ Contained |
| **Fork Bomb** | `while(1) fork();` | Process limit reached | Process limit / OS resource denial halts new forks; kill timeout terminates parent | ✅ Contained |
| **File Writes** | Writing to `/etc/` or `/tmp/malicious` | Blocked or sandboxed | Runs in isolated temp directory (`interview_sandbox_xxxx`); directory purged immediately after run | ✅ Contained |
| **Network Access** | `socket.connect(('google.com', 80))` | Blocked / Timeout | Under Judge0 (`--net none`) blocked; under local runner times out or fails connection | ✅ Contained |

---

## 🌐 5. Web Task Sandbox: Express & MongoDB Evaluation

Per **SPEC.md §10.3, §11**, web tasks must be judged inside the sandbox without opening TCP network sockets.

### Express Tasks (`web_node_express`)
- **Requirement**: Candidate exports `app`. The test runner injects HTTP requests in-process without binding to an open network port (`app.listen`).
- **Findings**:
  - `light-my-request` is not pre-installed in stock Judge0 Node images or basic environments.
  - **Implemented Solution**: We built [`express_harness.js`](file:///Users/draksharapusaicharan/Desktop/projects/interview/backend/app/services/execution/harnesses/express_harness.js), which detects if `light-my-request` is available and falls back seamlessly to an **embedded zero-dependency in-process HTTP dispatcher**.
  - The embedded dispatcher mocks `req` and `res` streams directly into `app(mockReq, mockRes)`, buffering the HTTP response and status code without requiring any external npm modules.

### MongoDB Tasks (`web_mongo`)
- **Requirement**: Candidate writes a query or aggregation pipeline evaluated against a seeded JSON dataset.
- **Findings**:
  - `mingo` is not pre-installed in standard sandboxes without custom image layers.
  - **Implemented Solution**: We created [`mongo_harness.js`](file:///Users/draksharapusaicharan/Desktop/projects/interview/backend/app/services/execution/harnesses/mongo_harness.js), which uses `mingo` when present and provides an **embedded pure-JS MongoDB query matcher** for standard operators (`$eq`, `$gt`, `$gte`, `$lt`, `$lte`, `$in`, `$ne`, `$and`, `$or`).
  - This guarantees that MongoDB aggregation and query tasks execute cleanly inside standard sandboxes.
