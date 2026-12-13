import sys
from dotenv import load_dotenv
from ncclient.operations.rpc import RPCError

from netconf_ops import (
    apply_interface_changes,
    connect_router,
    get_router_params,
    get_running_interfaces,
)
from verification.verify_config import pretty_xml, save_xml_snapshot, verify_changes
from webex_notify import send_webex_notification
from yang_payloads import build_config_payload


def main() -> None:
    # Load credentials from local .env file
    load_dotenv()
    router_params = get_router_params()

    print("=======================================================")
    print("   L1 Support Engineer NETCONF Self-Service Portal")
    print("=======================================================")
    engineer = input("Enter your name (L1 SE) [Alex Rivera]: ").strip() or "Alex Rivera"
    ticket_id = input("Enter Ticket ID [INC-4021]: ").strip() or "INC-4021"
    customer_desc = (
        input("Enter new Loopback10 description [Customer Alpha WAN]: ").strip()
        or "Customer Alpha WAN"
    )
    lo_ip = input("Enter Loopback99 IPv4 address [192.168.99.1]: ").strip() or "192.168.99.1"

    try:
        payload = build_config_payload(
            ticket_id,
            customer_desc,
            lo_ip,
            router_host=router_params["host"],
        )
    except ValueError as val_err:
        print(f"\n[INPUT ERROR] {val_err}")
        sys.exit(1)

    try:
        print(f"\nConnecting to {router_params['host']}:{router_params['port']} via NETCONF...")
        with connect_router(router_params) as conn:
            # Objective 1: Verify current running-config
            print("\n[STEP 1] Retrieving BEFORE running-config...")
            before_xml = get_running_interfaces(conn)
            before_file = save_xml_snapshot(before_xml, "before_running_config.xml")
            print(pretty_xml(before_xml))
            print(f"[SAVED] Snapshot written to {before_file}")

            # Objective 2: Make 3 changes to the configuration
            print("\n[STEP 2] Applying 3 configuration changes via NETCONF edit-config...")
            rpc_ok = apply_interface_changes(conn, payload)
            print(f"NETCONF RPC Reply: {'OK' if rpc_ok else 'FAILED'}")

            # Objective 3 & 4: Verify the changes & verify the new running-config
            print("\n[STEP 3 & 4] Retrieving AFTER running-config and verifying changes...")
            after_xml = get_running_interfaces(conn)
            after_file = save_xml_snapshot(after_xml, "after_running_config.xml")
            verified = verify_changes(after_xml, ticket_id, customer_desc, lo_ip)

            print("\n--- Updated Running-Config (ietf-interfaces) ---")
            print(pretty_xml(after_xml))
            print(f"[SAVED] Snapshot written to {after_file}")

        # Objective 5: Send notification message to Webex SE Teams group
        print("\n[STEP 5] Sending notification to Webex SE Teams group...")
        send_webex_notification(
            ticket_id=ticket_id,
            engineer=engineer,
            router_host=router_params["host"],
            desc=customer_desc,
            lo_ip=lo_ip,
            verified=verified,
        )

    except RPCError as rpc_err:
        detail = getattr(rpc_err, "message", None) or str(rpc_err)
        print(f"\n[NETCONF RPC ERROR] Device rejected request: {detail}")
        sys.exit(1)
    except Exception as exc:
        print(f"\n[CONNECTION/RUNTIME ERROR] {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()