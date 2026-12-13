import ipaddress
from xml.sax.saxutils import escape

# Scoped NETCONF subtree filter restricted to approved non-management interfaces.
# Excludes GigabitEthernet1 to enforce the management guardrail and avoid an IOS-XE 16.9
# ietf-interfaces serialization bug when IPv6 link-local addresses are configured on Gi1.
INTERFACES_FILTER = """
<filter xmlns="urn:ietf:params:xml:ns:netconf:base:1.0" type="subtree">
  <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
    <interface>
      <name>Loopback10</name>
    </interface>
    <interface>
      <name>Loopback99</name>
    </interface>
  </interfaces>
</filter>
"""

# Guardrail: Explicitly restrict L1 automation to approved non-management interfaces
ALLOWED_INTERFACES = ("Loopback10", "Loopback99")


def validate_ipv4(ip_str: str, router_host: str | None = None, lo_mask: str = "255.255.255.0") -> str:
    """Validate that the provided string is a valid IPv4 host address not overlapping management."""
    try:
        ip_obj = ipaddress.IPv4Address(ip_str.strip())
    except ipaddress.AddressValueError as exc:
        raise ValueError(f"Invalid IPv4 address '{ip_str}': {exc}") from exc

    if router_host:
        try:
            mgmt_ip = ipaddress.IPv4Address(router_host.strip())
            lo_net = ipaddress.IPv4Network(f"{ip_obj}/{lo_mask}", strict=False)
            if mgmt_ip in lo_net:
                raise ValueError(
                    f"Loopback99 IP '{ip_obj}/{lo_net.prefixlen}' overlaps the router management IP "
                    f"'{mgmt_ip}'. Choose a non-overlapping IPv4 address (e.g., 192.168.99.1)."
                )
        except ipaddress.AddressValueError:
            pass

    return str(ip_obj)


def build_config_payload(
    ticket_id: str,
    customer_desc: str,
    lo_ip: str,
    lo_mask: str = "255.255.255.0",
    router_host: str | None = None,
) -> str:
    """
    Build a YANG-compliant NETCONF <config> payload for the 3 L1 changes:
      1. Update Loopback10 description with ticket ID.
      2. Enable Loopback10 administrative state (no shutdown).
      3. Provision Loopback99 with a customer test IPv4 address.
    """
    valid_ip = validate_ipv4(lo_ip, router_host=router_host, lo_mask=lo_mask)
    clean_ticket = escape(ticket_id.strip())
    clean_desc = escape(customer_desc.strip())

    return f"""
    <config xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
      <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
        <!-- Change 1 & 2: Update description & enable Loopback10 -->
        <interface>
          <name>Loopback10</name>
          <description>[{clean_ticket}] {clean_desc}</description>
          <type xmlns:ianaift="urn:ietf:params:xml:ns:yang:iana-if-type">ianaift:softwareLoopback</type>
          <enabled>true</enabled>
        </interface>

        <!-- Change 3: Provision Loopback99 with IPv4 test address -->
        <interface>
          <name>Loopback99</name>
          <description>[{clean_ticket}] L1 Automated Test Loopback</description>
          <type xmlns:ianaift="urn:ietf:params:xml:ns:yang:iana-if-type">ianaift:softwareLoopback</type>
          <enabled>true</enabled>
          <ipv4 xmlns="urn:ietf:params:xml:ns:yang:ietf-ip">
            <address>
              <ip>{valid_ip}</ip>
              <netmask>{lo_mask}</netmask>
            </address>
          </ipv4>
        </interface>
      </interfaces>
    </config>
    """
