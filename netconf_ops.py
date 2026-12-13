import os
from ncclient import manager
from yang_payloads import INTERFACES_FILTER


def get_router_params() -> dict:
    """Load Cisco IOS XE router connection settings from environment variables."""
    return {
        "host": os.getenv("ROUTER_HOST", "192.168.56.101"),
        "port": int(os.getenv("ROUTER_PORT", "830")),
        "username": os.getenv("ROUTER_USER", "cisco"),
        "password": os.getenv("ROUTER_PASS", "cisco123!"),
        "hostkey_verify": False,
        "device_params": {"name": "iosxe"},
    }


def connect_router(router_params: dict):
    """Open a NETCONF over SSH session to the target router."""
    return manager.connect(**router_params)


def get_running_interfaces(conn) -> str:
    """Retrieve the current running-config filtered to ietf-interfaces."""
    reply = conn.get_config(source="running", filter=INTERFACES_FILTER)
    return reply.xml


def apply_interface_changes(conn, config_payload: str) -> bool:
    """Push the YANG configuration payload to the running datastore."""
    reply = conn.edit_config(target="running", config=config_payload)
    return bool(reply.ok)