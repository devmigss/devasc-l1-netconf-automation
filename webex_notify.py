import os
import requests

WEBEX_API_URL = "https://webexapis.com/v1/messages"


def send_webex_notification(
    ticket_id: str,
    engineer: str,
    router_host: str,
    desc: str,
    lo_ip: str,
    verified: bool,
) -> bool:
    """Send an automated Markdown status alert to the Webex SE Teams room."""
    token = os.getenv("WEBEX_TOKEN", "").strip()
    room_id = os.getenv("WEBEX_ROOM_ID", "").strip()

    if not token or not room_id or "your_webex" in token:
        print("\n[WARNING] WEBEX_TOKEN or WEBEX_ROOM_ID not set in .env. Skipping Webex alert.")
        return False

    status_badge = "VERIFIED & ACTIVE" if verified else "VERIFICATION FAILED - L2 REVIEW NEEDED"
    markdown_body = (
        f"### Network Automation Update ({status_badge})\n"
        f"- **Ticket ID:** `{ticket_id}`\n"
        f"- **Triggered By (L1 SE):** {engineer}\n"
        f"- **Target Device:** `{router_host}`\n"
        f"- **NETCONF Changes Applied:**\n"
        f"  1. `GigabitEthernet2` description set to `[{ticket_id}] {desc}`\n"
        f"  2. `GigabitEthernet2` administrative state set to `enabled (true)`\n"
        f"  3. `Loopback99` provisioned with IPv4 `{lo_ip}/24`\n"
    )

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    payload = {
        "roomId": room_id,
        "markdown": markdown_body,
    }

    try:
        response = requests.post(WEBEX_API_URL, headers=headers, json=payload, timeout=10)
        if response.status_code in (200, 201):
            msg_id = response.json().get("id", "unknown")
            print(f"\n[SUCCESS] Webex notification delivered (Message ID: {msg_id})")
            return True

        print(f"\n[ERROR] Webex API returned HTTP {response.status_code}: {response.text}")
        return False
    except requests.RequestException as exc:
        print(f"\n[ERROR] Failed to reach Webex API: {exc}")
        return False