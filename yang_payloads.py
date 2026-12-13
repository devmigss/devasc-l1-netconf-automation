import ipaddress

# Scoped NETCONF filter to retrieve only interface configurations
INTERFACES_FILTER = """
<filter xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces"/>
</filter>
"""

# Guardrail: Explicitly restrict L1 automation to approved non-management interfaces
ALLOWED_INTERFACES = ("GigabitEthernet2", "Loopback99")


def validate_ipv4(ip_str: str) -> str:
    """Validate that the provided string is a valid IPv4 host address."""
    try:
        ip_obj = ipaddress.IPv4Address(ip_str.strip())
        return str(ip_obj)
    except ipaddress.AddressValueError as exc:
        raise ValueError(f"Invalid IPv4 address '{ip_str}': {exc}") from exc


def build_config_payload(
    ticket_id: str,
    customer_desc: str,
    lo_ip: str,
    lo_mask: str = "255.255.255.0",
) -> str:
    """
    Build a YANG-compliant NETCONF <config> payload for the 3 L1 changes:
      1. Update GigabitEthernet2 description with ticket ID.
      2. Enable GigabitEthernet2 administrative state (no shutdown).
      3. Provision Loopback99 with a customer test IPv4 address.
    """
    valid_ip = validate_ipv4(lo_ip)
    clean_ticket = ticket_id.strip()
    clean_desc = customer_desc.strip()

    return f"""
    <config xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
      <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
        <!-- Change 1 & 2: Update description & enable GigabitEthernet2 -->
        <interface>
          <name>GigabitEthernet2</name>
          <description>[{clean_ticket}] {clean_desc}</description>
          <type xmlns:ianaift="urn:ietf:params:xml:ns:yang:iana-if-type">ianaift:ethernetCsmacd</type>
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