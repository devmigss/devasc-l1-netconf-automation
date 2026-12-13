from pathlib import Path
import xml.dom.minidom
import xml.etree.ElementTree as ET

VERIFICATION_DIR = Path(__file__).resolve().parent


def pretty_xml(xml_string: str) -> str:
    """Convert raw NETCONF XML into clean, indented lines."""
    parsed = xml.dom.minidom.parseString(xml_string)
    lines = [line for line in parsed.toprettyxml(indent="  ").splitlines() if line.strip()]
    return "\n".join(lines)


def save_xml_snapshot(xml_string: str, filename: str) -> Path:
    """Save formatted XML running-config snapshot into the verification/ directory."""
    output_path = VERIFICATION_DIR / filename
    output_path.write_text(pretty_xml(xml_string) + "\n", encoding="utf-8")
    return output_path


def verify_changes(
    xml_data: str,
    ticket_id: str,
    expected_desc: str,
    expected_ip: str,
) -> bool:
    """Programmatically verify all 3 changes exist in the updated running-config."""
    namespaces = {
        "if": "urn:ietf:params:xml:ns:yang:ietf-interfaces",
        "ip": "urn:ietf:params:xml:ns:yang:ietf-ip",
    }
    root = ET.fromstring(xml_data)
    expected_full_desc = f"[{ticket_id.strip()}] {expected_desc.strip()}"

    checks = {
        "1. GigabitEthernet2 description updated": False,
        "2. GigabitEthernet2 admin state enabled": False,
        "3. Loopback99 IPv4 address provisioned": False,
    }

    for iface in root.findall(".//if:interface", namespaces):
        name = iface.findtext("if:name", default="", namespaces=namespaces)

        if name == "GigabitEthernet2":
            desc = iface.findtext("if:description", default="", namespaces=namespaces)
            enabled = iface.findtext("if:enabled", default="", namespaces=namespaces)
            checks["1. GigabitEthernet2 description updated"] = desc == expected_full_desc
            checks["2. GigabitEthernet2 admin state enabled"] = enabled.lower() == "true"

        elif name == "Loopback99":
            ip_addr = iface.findtext("ip:ipv4/ip:address/ip:ip", default="", namespaces=namespaces)
            checks["3. Loopback99 IPv4 address provisioned"] = ip_addr == expected_ip.strip()

    print("\n--- Automated Verification Results ---")
    for label, passed in checks.items():
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {label}")

    return all(checks.values())