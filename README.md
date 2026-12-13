# L1 Support Engineer NETCONF Automation

An automated network configuration and verification application built with Python, NETCONF, and YANG. Designed around DevOps principles, this tool empowers Level 1 Support Engineers (L1 SEs) to safely execute routine router configuration requests without direct CLI management access—eliminating daily escalations to Level 2 network engineers while maintaining strict security guardrails and real-time audit notifications in Webex Teams.

---

## Overview & Business Problem

In traditional network operations, L1 Support Engineers lack direct management privileges on production routers and must escalate repetitive tasks—such as updating interface descriptions or enabling customer ports—to L2 engineers. This manual handoff creates ticket backlogs and slows down customer response times.

This application solves that bottleneck by providing a controlled self-service workflow:

- **Shorter Turnaround Cycles:** Automates repetitive L1 tasks from minutes/hours down to seconds.
- **Standardized & Dependable Releases:** Uses vendor-neutral YANG data models and programmatic post-change verification rather than error-prone CLI screen scraping.
- **Full Operational Visibility:** Automatically archives `before` and `after` XML configuration snapshots and posts a formatted audit summary to the L1/L2 Webex Teams space.

---

## Operational Workflow

Every execution of `main.py` follows a five-stage automated pipeline:

1. **Pre-Change Snapshot (`get-config`):** Connects to the Cisco IOS XE device over SSH (Port `830`), retrieves the current `running-config` filtered to `ietf-interfaces`, and saves it to `verification/before_running_config.xml`.
2. **Configuration Push (`edit-config`):** Validates user inputs (such as IPv4 formatting) and applies three standardized changes to the `running` datastore using a YANG-compliant XML payload.
3. **Programmatic Verification:** Queries the device again and parses the returned XML tree to confirm all three intended changes are active.
4. **Post-Change Snapshot:** Saves the updated interface configuration to `verification/after_running_config.xml` for compliance and audit records.
5. **Webex Teams Notification:** Sends a Markdown-formatted status report containing the ticket ID, engineer name, target router, applied changes, and verification status (`VERIFIED & ACTIVE` or `VERIFICATION FAILED`) to the SE Webex space.

---

## Repository Structure

```text
devasc-l1-netconf-automation/
├── .env.example                      # Template for environment variables (safe to commit)
├── .gitignore                        # Excludes .env secrets, virtual environments, and cache files
├── README.md                         # Project documentation and setup guide
├── requirements.txt                  # Pinned Python dependencies (ncclient, paramiko>=4,<5, requests, python-dotenv)
├── yang_payloads.py                  # NETCONF XML filters, IPv4 validation, and YANG payloads
├── netconf_ops.py                    # SSH/NETCONF session management, get-config, and edit-config
├── webex_notify.py                   # Webex Teams REST API integration for Markdown alerts
├── main.py                           # CLI entry point orchestrating the end-to-end workflow
└── verification/
    ├── __init__.py                   # Marks verification/ as an importable Python package
    ├── verify_config.py              # XML pretty-printer, snapshot saver, and change validator
    ├── before_running_config.xml     # Auto-generated pre-change configuration snapshot
    └── after_running_config.xml      # Auto-generated post-change configuration snapshot
```

---

## YANG Data Models & Automated Changes

Instead of proprietary CLI commands, this application relies on standard **IETF YANG** models for multi-vendor portability and strict schema validation:

| YANG Model        | RFC      | Role in Application                                                                     |
| ----------------- | -------- | --------------------------------------------------------------------------------------- |
| `ietf-interfaces` | RFC 7223 | Configures interface names, descriptions, types, and administrative states (`enabled`). |
| `ietf-ip`         | RFC 7277 | Augments `ietf-interfaces` to assign IPv4 addresses and subnet masks.                   |
| `iana-if-type`    | RFC 7224 | Provides standard interface type identities (`ianaift:softwareLoopback`).               |

### Automated Configuration Changes

1. **Update Interface Description (`Loopback10`):** Tags the customer circuit with the support ticket ID (e.g., `[INC-4021] Customer Alpha WAN`).
2. **Enable Administrative State (`Loopback10`):** Sets `<enabled>true</enabled>` (`no shutdown`) to bring up newly provisioned links.
3. **Provision Test Loopback (`Loopback99`):** Creates or updates `Loopback99` with a validated IPv4 address (`255.255.255.0` mask) for L1 connectivity testing.

---

## Security Guardrails

- **Management Interface Protection:** `GigabitEthernet1` is excluded from all configuration filters and payloads so L1 engineers cannot accidentally modify or shut down management access (and to avoid an IOS XE 16.9 `ietf-interfaces` serialization bug on IPv6 link-local addresses).
- **Scoped Interface Allowlist:** Payloads and NETCONF `get-config` filters are restricted exclusively to `Loopback10` and `Loopback99`.
- **Input Validation:** IPv4 addresses are validated via Python's `ipaddress` module and checked against the router management subnet before opening a NETCONF session.
- **Zero Hardcoded Secrets:** Router credentials and Webex API tokens are loaded from a local `.env` file ignored by Git.

---

## Prerequisites

1. **Python 3.9+** installed on your workstation or WSL environment.
2. **Cisco IOS XE Device** (local CSR1000v VM at `192.168.56.101` or Cisco DevNet Sandbox) reachable over SSH port `830` with NETCONF enabled:
   ```text
   configure terminal
   netconf-yang
   end
   ```
   Verify NETCONF reachability from your workstation or WSL terminal:
   ```bash
   nc -zv 192.168.56.101 830
   ```
3. **Webex Teams Credentials:**
   - A Webex Personal Access Token or Bot Token from [developer.webex.com](https://developer.webex.com).
   - The `roomId` of the target L1/L2 SE Webex space.

---

## Installation & Setup

1. **Clone the repository:**

   ```bash
   git clone [https://github.com/](https://github.com/)<your-username>/devasc-l1-netconf-automation.git
   cd devasc-l1-netconf-automation
   ```

2. **Create and activate a virtual environment:**

   ```bash
   python3 -m venv venv
   source venv/bin/activate        # On Windows PowerShell: venv\Scripts\Activate.ps1
   ```

3. **Install required Python packages:**

   ```bash
   pip install -r requirements.txt
   ```

   > **Compatibility Note:** `paramiko` is pinned to `>=4,<5` in `requirements.txt` because Paramiko 5.0 dropped legacy `ssh-rsa` (SHA-1) host key support required by older Cisco IOS XE CSR1000v images.

4. **Configure environment variables:**

   ```bash
   cp .env.example .env
   ```

   Open `.env` and populate your actual values:

   ```dotenv
   ROUTER_HOST=192.168.56.101
   ROUTER_PORT=830
   ROUTER_USER=cisco
   ROUTER_PASS=your_router_password
   WEBEX_TOKEN=your_webex_access_or_bot_token
   WEBEX_ROOM_ID=your_webex_room_id
   ```

---

## Usage & Verification

### Optional: Reset Router to a Clean Pre-Demo State

To demonstrate a full before-and-after state transition (description update, `enabled` flipping from `false` to `true`, and fresh `Loopback99` creation), run this reset block on the CSR1000v console before running `main.py`:

```text
configure terminal
interface Loopback10
 description OLD=UNCONFIGURED
 shutdown
exit
no interface Loopback99
end
```

### Run the Portal

```bash
python3 main.py
```

Enter the prompt details when requested (or press **Enter** to use the built-in defaults):

```text
=======================================================
   L1 Support Engineer NETCONF Self-Service Portal
=======================================================
Enter your name (L1 SE) [Alex Rivera]:
Enter Ticket ID [INC-4021]:
Enter new Loopback10 description [Customer Alpha WAN]:
Enter Loopback99 IPv4 address [192.168.99.1]:
```

### Expected Verification Output

```text
NETCONF RPC Reply: OK

[STEP 3 & 4] Retrieving AFTER running-config and verifying changes...

--- Automated Verification Results ---
  [PASS] 1. Loopback10 description updated
  [PASS] 2. Loopback10 admin state enabled
  [PASS] 3. Loopback99 IPv4 address provisioned

[SUCCESS] Webex notification delivered
```

After execution, compare the saved XML snapshots to inspect the exact configuration diff:

```bash
diff -u verification/before_running_config.xml verification/after_running_config.xml
```

---

## Troubleshooting

| Issue                                            | Cause                                                                             | Resolution                                                                                                   |
| ------------------------------------------------ | --------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `Connection refused` on port `830`               | NETCONF is not enabled on the router or blocked by a firewall.                    | Run `netconf-yang` in global configuration mode and verify `show platform software yang-management process`. |
| `Incompatible ssh peer (no acceptable host key)` | Paramiko 5.x removed legacy `ssh-rsa` (SHA-1) host key support used by IOS XE.    | Ensure `paramiko>=4,<5` is installed in your virtual environment (`pip install "paramiko>=4,<5"`).           |
| `NETCONF RPC ERROR: application protocol error`  | IOS XE 16.x fails to serialize unfiltered `get-config` or IPv6 interface entries. | Keep the `ietf-interfaces` subtree filter scoped to `Loopback10` and `Loopback99` in `netconf_ops.py`.       |
| `NETCONF RPC ERROR: unknown-element`             | Missing or mismatched YANG namespace in the XML payload.                          | Verify `ietf-interfaces` and `ietf-ip` namespaces match the router's advertised `<hello>` capabilities.      |
| `Webex API returned HTTP 401`                    | Personal Webex developer token expired (12-hour lifespan).                        | Generate a fresh token at `developer.webex.com` or use a persistent Webex Bot token in `.env`.               |
