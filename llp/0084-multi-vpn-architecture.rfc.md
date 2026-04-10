# LLP 0084: Multi-VPN Architecture

**Type:** RFC
**Status:** Draft
**Systems:** Networking, VPN, Security, DNS
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-04-10
**Related:** LLP 0002, LLP 0017, LLP 0021, LLP 0040

## Summary

This RFC replaces the single-VPN constraint established in LLP 0040 §4.6 and LLP 0021 with support for **multiple simultaneous VPN connections**. The design allows users to run Tailscale alongside a corporate VPN (or any combination of VPN providers) without conflicts.

The approach is straightforward: each VPN gets its own `tun` interface, the OS routing table determines which traffic flows through which tunnel, and a policy-aware DNS resolver directs queries to the correct upstream based on domain. This is how Linux desktops already work. The single-VPN restriction on Android and iOS was a simplification choice, not a technical necessity — Exposé should not inherit it.

## Motivation

The single-VPN limitation is one of the most common complaints from power users on both Android and iOS. The pain is acute for anyone who needs:

- **Tailscale** for accessing home machines, development servers, or a private network — while also needing a **corporate VPN** (Cisco AnyConnect, GlobalProtect, OpenVPN, etc.) for work resources
- **Two corporate VPNs** — contractors and consultants who work across multiple organizations
- **A privacy VPN** (Mullvad, IVPN) alongside Tailscale or a work VPN

On desktop Linux and macOS, this just works. Each VPN creates a network interface, the routing table handles the rest, and users don't think about it. On mobile, the OS forces a choice: you can have *one* VPN, pick which one. This pushes users into awkward workarounds (toggling VPNs constantly, running one VPN inside another, or just giving up on one).

Exposé is a Linux-based OS. The kernel already supports multiple `tun` interfaces with independent routing. There is no technical reason to impose the single-VPN constraint. Removing it is a meaningful differentiation from both Android and iOS.

## Design

### Architecture overview

```
┌──────────────────────────────────────────────────────────┐
│                   App / System Traffic                    │
├──────────────────────────────────────────────────────────┤
│                 Expose Network Service                    │
│       (route policy, DNS policy, conflict resolution)     │
├─────────┬─────────┬──────────┬───────────────────────────┤
│  tun0   │  tun1   │  tun2    │   wlan0 / rmnet0 / ...   │
│  VPN A  │  VPN B  │  VPN C   │   physical interfaces     │
│(e.g.    │(e.g.    │(e.g.     │                           │
│Tailscale│corp VPN)│privacy)  │                           │
└─────────┴─────────┴──────────┴───────────────────────────┘
          │              │
     ┌────▼────┐    ┌────▼────┐
     │ Policy  │    │  DNS    │
     │ Routing │    │ Router  │
     │ (ip     │    │(per-    │
     │  rule)  │    │ domain) │
     └─────────┘    └─────────┘
```

Each VPN provider creates its own `tun` device via the existing Network Extension entitlement (LLP 0021). The Expose Network Service manages the interactions between them.

### Route management

Each VPN declares the routes it wants to handle when it connects. The Expose Network Service installs these into the kernel routing table using Linux policy routing (`ip rule` / `ip route`). Routes may also change during a session — Tailscale dynamically adds/removes routes as subnet routers come and go, and corporate VPNs can push route updates mid-session. The network service handles route additions and removals at any time, re-evaluating conflicts and updating nftables/kill-switch rules on each change.

**How routes are assigned:**

1. **Tailscale-style mesh VPNs** typically claim only their own address space (e.g., `100.64.0.0/10` for Tailscale's CGNAT range and `fd7a:115c:a1e0::/48` for Tailscale IPv6, plus any advertised subnets). These are narrow, specific routes.

2. **Corporate VPNs** typically claim the company's private subnets (e.g., `10.0.0.0/8`, `172.16.0.0/12`, and possibly IPv6 ULA ranges). Some also push a default route to tunnel all traffic.

3. **Privacy VPNs** always push a default route (`0.0.0.0/0` + `::/0`) to tunnel everything.

**Routing priority when routes don't overlap (common case):**

When each VPN claims different subnets, there is no conflict. The kernel's longest-prefix-match routing handles it automatically:

- Traffic to `100.64.x.y` → goes through Tailscale's `tun0`
- Traffic to `10.x.y.z` → goes through corporate VPN's `tun1`
- Everything else → goes through the physical interface (Wi-Fi/cellular)

This is the Tailscale + corporate VPN case and it just works with standard Linux routing.

**Routing priority when routes overlap:**

When multiple VPNs push overlapping or default routes, the Expose Network Service must resolve the conflict. The resolution uses a **priority hierarchy**:

1. **Most-specific route wins.** A `/24` route always beats a `/0` default route, regardless of VPN priority. This is standard longest-prefix-match behavior.

2. **For equal-specificity conflicts, user-assigned VPN priority applies.** The user orders VPNs in Settings → Network → VPN Priority. The higher-priority VPN's route takes precedence. VPN apps cannot influence their own priority — this is exclusively a user-controlled setting.

3. **Per-app VPN assignment overrides everything.** If a specific app is assigned to a specific VPN, all that app's traffic goes through that VPN regardless of route priority (implemented via `SO_MARK` / fwmark and `ip rule fwmark`).

**Implementation (dual-stack):** The network service uses Linux policy routing for both IPv4 and IPv6:

```
# Tailscale routes (table 100)
ip route add 100.64.0.0/10 dev tun0 table 100
ip -6 route add fd7a:115c:a1e0::/48 dev tun0 table 100
ip rule add to 100.64.0.0/10 lookup 100 priority 100
ip -6 rule add to fd7a:115c:a1e0::/48 lookup 100 priority 100

# Corporate VPN routes (table 101)
ip route add 10.0.0.0/8 dev tun1 table 101
ip -6 route add fd00:corp::/32 dev tun1 table 101
ip rule add to 10.0.0.0/8 lookup 101 priority 200
ip -6 rule add to fd00:corp::/32 lookup 101 priority 200

# Per-app routing via fwmark
ip rule add fwmark 0x1001 lookup 101 priority 50
ip -6 rule add fwmark 0x1001 lookup 101 priority 50
# (app's sockets marked with 0x1001 by the network service)

# Default route: physical interface (lowest priority)
ip route add default via 192.168.1.1 dev wlan0 table main
ip -6 route add default via fe80::1 dev wlan0 table main
```

**Tunnel address conflicts:** Two VPNs may assign addresses from overlapping subnets to their `tun` interfaces (e.g., both assign a `10.x.x.x` address). This is distinct from route conflicts — it is an interface address collision. Most VPN protocols assign tunnel addresses server-side and the client cannot request a different one, so this is effectively an error case. The network service detects the collision at connection time, installs only the higher-priority VPN's tunnel address, and notifies the user that the two VPNs have incompatible address assignments. The lower-priority VPN will not function correctly until the conflict is resolved (typically by the VPN administrator changing the tunnel address pool on the server side).

**MTU management:** Each VPN tunnel adds encapsulation overhead that reduces the effective MTU (60-80 bytes for WireGuard, more for IPsec/IKEv2 with ESP). The network service sets the MTU on each `tun` device to account for this overhead, based on the underlying physical interface's MTU minus the tunnel's encapsulation cost. VPN providers may also declare their preferred MTU in the tunnel configuration. Path MTU Discovery (PMTUD) handles any remaining fragmentation issues.

### DNS routing

DNS is the hardest part of multi-VPN. Each VPN may want to handle DNS for specific domains:

- Tailscale provides MagicDNS for `*.ts.net` and user-defined search domains
- Corporate VPN provides DNS for `*.corp.example.com` and internal domains
- The system default (encrypted DoT/DoH per LLP 0040 §4.5) handles everything else

**Split-horizon DNS resolver:**

The Expose Network Service extends systemd-resolved's per-link DNS configuration to handle this. Each VPN connection registers:

1. **Its DNS server(s)** — the upstream resolvers for that VPN
2. **Its DNS search domains** — the domains that should be resolved through this VPN's DNS (e.g., `corp.example.com`, `ts.net`)
3. **Whether it is a default route for DNS** — whether unmatched queries should also go to this VPN's DNS (typically only true for privacy VPNs)

systemd-resolved already supports this model natively via per-link DNS configuration. When multiple links have DNS configured:

- Queries matching a link's search domain go to that link's DNS server
- Queries not matching any search domain go to the link marked as the default DNS route
- If multiple links claim default DNS, the one on the highest-priority interface wins

**Example configuration:**

```
# Tailscale link (tun0)
DNS servers: 100.100.100.100, fd7a:115c:a1e0::53
Search domains: ~ts.net ~tailnet-name.ts.net
Default route: no

# Corporate VPN link (tun1)
DNS servers: 10.0.0.53
Search domains: ~corp.example.com ~internal.example.com
Default route: no

# Wi-Fi link (wlan0)
DNS servers: 1.1.1.1 (via DoT)
Search domains: (none)
Default route: yes
```

With this configuration:
- `myhost.ts.net` → resolved via Tailscale's MagicDNS (`100.100.100.100`)
- `jira.corp.example.com` → resolved via corporate DNS (`10.0.0.53`)
- `google.com` → resolved via system encrypted DNS (`1.1.1.1` over DoT)

**DNS leak prevention:** When a VPN registers search domains, queries for those domains are *only* sent to that VPN's DNS server, never leaked to the system default. This is important for corporate privacy (internal hostnames should not be sent to Cloudflare/Google DNS) and is enforced by resolved's routing logic.

### Network Extension API changes

The Network Extension entitlement (LLP 0021) currently assumes a single active VPN. The following changes are needed:

**New fields in the tunnel configuration:**

```typescript
interface TunnelConfiguration {
  // Existing fields
  tunnelAddress: string[];        // IP addresses for the tun interface (v4 + v6)
  routes: Route[];                // Routes to install (v4 + v6)
  excludedRoutes?: Route[];       // Routes to exclude (split tunnel)
  dnsServers: string[];           // DNS servers for this tunnel

  // New fields for multi-VPN
  serverEndpoints?: string[];     // VPN server IPs (used for kill switch whitelist)
  dnsSearchDomains?: string[];    // Domains this VPN's DNS handles
  isDnsDefaultRoute?: boolean;    // Should unmatched DNS go here too? (default: false)
}
```

Note: there is no `routePriority` field. VPN apps do not control their own priority — a malicious or misconfigured VPN could use this to silently override a trusted VPN. Priority is exclusively user-controlled via Settings → Network → VPN Priority.

**Behavioral changes:**

- Connecting a new VPN no longer disconnects the existing one
- Each VPN provider receives connect/disconnect lifecycle events independently
- The network service notifies VPN providers when their routes are shadowed by a higher-priority VPN (informational, not blocking). The notification indicates that specific prefixes are shadowed but does **not** reveal which VPN is shadowing them or what other VPNs are active — VPN providers cannot enumerate other active VPNs or their routes. This is a privacy property: a corporate VPN should not be able to discover that the user is also running Mullvad or Tailscale.

### Conflict detection and user notification

The Expose Network Service detects route and DNS conflicts and surfaces them to the user:

**Route conflicts:** When two VPNs claim overlapping routes, the system shows a notification: "Corporate VPN and Mullvad both want to handle traffic to 10.0.0.0/8. Corporate VPN has priority. Change in Settings → Network → VPN Priority."

**DNS conflicts:** When two VPNs register overlapping search domains, the notification is similar. The higher-priority VPN's DNS wins for those domains.

**Full-tunnel conflicts:** When two VPNs both push default routes (`0.0.0.0/0` and/or `::/0`), the system warns the user that only the higher-priority VPN will carry default traffic, and offers to configure the lower-priority one as split-tunnel only.

**Settings UI:**

- **VPN priority list** — drag-to-reorder list of active VPNs. Higher in the list = higher priority for conflict resolution.
- **Per-VPN route inspector** — shows what routes each VPN is handling, highlighting any that are shadowed.
- **Per-app VPN assignment** — assign individual apps to specific VPNs.
- **DNS routing view** — shows which domains are resolved by which VPN's DNS.

### Interaction with network scoring (LLP 0040 §4.1)

VPN interfaces participate in the network scoring system but are scored differently from physical interfaces:

- VPN interfaces are **not scored alongside physical interfaces** for general connectivity. The signal/reachability scoring from LLP 0040 §4.1 applies only to physical interfaces (Wi-Fi, cellular, Ethernet). A VPN that pushes a default route (`0.0.0.0/0`) does participate in default-route selection, but its rank is determined by user-assigned VPN priority, not by signal quality scoring.
- Each VPN interface is scored independently for health. A VPN that becomes unreachable (tunnel keepalive fails) has its routes withdrawn, and traffic falls back to the next-best path (another VPN claiming those routes, or the physical interface).
- VPN health is assessed by the network service via tunnel keepalive status, not by the same internet-reachability probe used for physical interfaces.

### Interaction with per-app capabilities (LLP 0040 §4.4)

VPN routing operates **below** the capability layer. An app's capability grants (`network_client`, `network_raw`, `local_network`) are enforced regardless of which VPN carries the traffic:

- An app with only `network_client` still uses the managed transport stack even when its traffic is routed through a VPN. The VPN is a transport-layer detail invisible to the app.
- An app with `network_raw` gets brokered socket handles as usual; those sockets are marked for routing through the assigned VPN via fwmark, but the capability grant itself is unchanged.
- `local_network` scope is evaluated against the physical LAN, not against remote subnets reachable through a VPN. Traffic to `192.168.1.x` on a Tailscale subnet router is *remote*, not local, per the on-link classification in LLP 0040 §4.4.

### VPN behavior during network transitions (MPTCP interaction)

LLP 0040 §4.2 defines MPTCP and QUIC-based seamless transitions when the underlying physical network changes (e.g., Wi-Fi drops, cellular takes over). Multi-VPN adds complexity because each VPN tunnel is itself a connection over the physical network.

**When the physical interface changes (Wi-Fi → cellular):**

1. The Expose Network Service detects the physical path change.
2. Each active VPN is notified via a `pathChanged` lifecycle event on its Network Extension.
3. VPNs reconnect their tunnels over the new physical interface. The reconnection order follows the user's VPN priority list — highest-priority VPN reconnects first to minimize disruption for the most important traffic.
4. During reconnection, traffic destined for a disconnected VPN's routes is **held briefly** (up to 3 seconds, capped at 2 MB per VPN to avoid memory exhaustion on high-bandwidth tunnels) rather than leaked to the physical interface. If the VPN reconnects within that window, queued packets are sent through the new tunnel. If the buffer fills, new packets are dropped (TCP will retransmit). If the hold window expires, traffic falls back to the physical interface (or is blocked, if the VPN has a kill switch enabled).

**MPTCP for VPN tunnel transport:** VPN tunnel connections themselves (the outer WireGuard/IPsec/OpenVPN session) benefit from MPTCP if the VPN protocol runs over TCP (OpenVPN in TCP mode, some corporate VPNs). WireGuard uses UDP, so it handles path changes via its own roaming mechanism (the peer endpoint is updated when a valid packet arrives from a new source address). The network service assists WireGuard-based VPNs by re-resolving the endpoint hostname and sending a handshake initiation after a physical path change.

**QUIC connections through VPNs:** QUIC's connection migration (via connection IDs) works transparently through VPN tunnels as long as the tunnel itself stays up. If the tunnel reconnects and the VPN assigns a new inner IP address, QUIC connections inside the tunnel will break — this is unavoidable and is the same behavior as on any platform.

### Data metering for VPN traffic

VPN traffic ultimately exits through a physical interface, so it is already counted against the physical interface's data budget (LLP 0040 §4.3). Multi-VPN adds per-VPN metering as an additional breakdown:

**Per-VPN data tracking:** The network service uses nftables accounting rules on each `tun` interface to track bytes in/out per VPN. This feeds:

- The data usage dashboard in Settings, which shows a per-VPN breakdown alongside per-app and per-interface views
- Per-VPN data warnings (user-configurable thresholds)

**VPN interface metering classification:** VPN interfaces inherit the metering classification of the physical interface they tunnel over. If the device is on cellular (metered) and two VPNs are active, both VPN interfaces are classified as metered. Apps querying `NetworkInfo.isMetered` get the underlying physical interface's classification, not the VPN's.

**Double-counting avoidance:** Data is counted once at the physical interface for billing/budget purposes. The per-VPN breakdown is an informational view, not a separate budget. The sum of per-VPN data plus direct (non-VPN) data equals the physical interface total.

### Power management

Multiple VPN tunnels have a real battery cost. Each active tunnel sends periodic keepalive packets that prevent the cellular radio from entering idle mode:

- **WireGuard:** Sends a keepalive every 25 seconds (configurable per peer, but 25s is the Tailscale default)
- **IPsec/IKEv2:** Dead Peer Detection (DPD) probes every 10-30 seconds (server-configured)
- **OpenVPN:** Ping/ping-restart every 10-60 seconds (server-configured)

Two VPNs with 25-second keepalives effectively keep the radio awake permanently. Three or more compound the problem.

**Mitigation strategy:**

1. **Screen-off keepalive coalescing.** When the screen is off and no app traffic is flowing through a VPN, the network service batches keepalive packets from all VPNs into a single wake window. Instead of each VPN independently waking the radio, the system aligns their keepalives to fire within a 2-second window, then the radio can return to idle until the next batch. This requires the network service to own keepalive timing rather than delegating it to each VPN process — VPN providers supply their keepalive interval, and the system schedules them.

2. **Idle tunnel suspension.** If a VPN has had no app-initiated traffic for a configurable period (default: 10 minutes, tunable per VPN) and the screen is off, the network service may suspend the tunnel's keepalives entirely and tear down the tunnel state. The VPN is re-established on demand when traffic matches its routes — packets are held briefly while the tunnel reconnects. WireGuard reconnection is fast (~100ms handshake), but corporate VPNs with certificate auth can take 2-5 seconds, so the first connection to a suspended VPN's resource may feel sluggish. To mitigate this, the system also preemptively reconnects suspended VPNs when the screen turns on, rather than waiting for traffic. This is opt-in per VPN — always-on VPNs with kill switches are never suspended. Tailscale-style VPNs are good candidates since most users only access Tailscale nodes intermittently.

3. **Low Power Mode behavior.** In Low Power Mode (LLP 0017), only the highest-priority VPN maintains its tunnel. Lower-priority VPNs are suspended and reconnect on demand. The user is notified: "Low Power Mode: only [VPN name] is active. Other VPNs will reconnect when needed."

4. **Battery impact visibility.** Settings → Battery shows per-VPN battery usage, attributed via the keepalive and tunnel overhead. Users can see that running three VPNs costs meaningful battery and make informed choices.

### Kill switch behavior with multiple VPNs

The always-on VPN kill switch (LLP 0040 §4.6) extends to multi-VPN using per-VPN nftables chains:

**nftables structure:**

```
table inet vpn_killswitch {
  # VPN server endpoints — always allowed so VPNs can reconnect
  set vpn_server_endpoints_v4 { type ipv4_addr; }
  set vpn_server_endpoints_v6 { type ipv6_addr; }

  # Per-VPN chains, dynamically created/destroyed
  chain vpn_tailscale {
    # When Tailscale is connected: accept traffic to its routes
    ip daddr 100.64.0.0/10 accept
    ip6 daddr fd7a:115c:a1e0::/48 accept
  }
  chain vpn_corpvpn {
    # When corp VPN is connected: accept traffic to its routes
    ip daddr 10.0.0.0/8 accept
  }

  chain output {
    type filter hook output priority 0; policy accept;

    # Always allow local/link-local traffic
    ip daddr 127.0.0.0/8 accept
    ip daddr 169.254.0.0/16 accept
    ip6 daddr ::1 accept
    ip6 daddr fe80::/10 accept

    # Always allow VPN tunnel establishment
    ip daddr @vpn_server_endpoints_v4 accept
    ip6 daddr @vpn_server_endpoints_v6 accept

    # Per-VPN kill switch rules (inserted when VPN is DOWN):
    #   ip daddr 100.64.0.0/10 drop   (if Tailscale has kill switch)
    #   ip daddr 10.0.0.0/8 drop      (if corp VPN has kill switch)

    # Global kill switch (when enabled):
    #   default policy changes to drop, with accept rules for
    #   each connected VPN's routes added dynamically
  }
}
```

- **Per-VPN kill switch:** Each VPN can independently be configured as always-on with a kill switch. When that VPN drops, the network service installs nftables drop rules for that VPN's claimed routes in a dedicated per-VPN chain. Other VPNs and direct traffic are unaffected. When the VPN reconnects, the drop rules are removed.
- **Global kill switch:** A system-wide setting that blocks all non-local traffic unless *at least one* VPN is connected. Implemented as a default-drop policy in the output chain with accept rules for each connected VPN's routes and for local/link-local traffic. **Critical exception:** VPN tunnel establishment traffic (packets to VPN server endpoints on the physical interface) must always be allowed, even when the global kill switch is active and all VPNs are down — otherwise the VPNs cannot reconnect. The network service maintains a whitelist of VPN server addresses derived from each VPN's tunnel configuration and exempts them from the global drop policy.
- **Per-VPN + global interaction:** If a VPN with a per-VPN kill switch drops, only its routes are blocked. If the global kill switch is also enabled and no remaining VPN covers those routes, those destinations are unreachable until the VPN reconnects.

### Status bar indication

With potentially multiple VPNs active, the status bar adapts:

- **One VPN active:** Single VPN icon (existing behavior)
- **Multiple VPNs active:** Single VPN icon with a small badge count (e.g., a tiny "2"). Tapping the icon in the quick settings panel expands to show each active VPN with its status.
- **VPN partially active** (one connected, one reconnecting): VPN icon with a warning indicator

The notification shade shows a persistent tile per active VPN with the VPN name and connection duration.

### Interaction with per-app network policy

Per-app VPN assignment (LLP 0040 §4.6) becomes more useful with multiple VPNs:

- The user can assign specific apps to specific VPNs: "Slack always uses corporate VPN," "Personal browsing always uses Mullvad"
- Apps not assigned to any VPN follow the normal routing table — this is the expected common case. Per-app assignment is a power-user feature; most users will never configure it.
- The Expose Network Service implements per-app routing via socket marks (`SO_MARK`) set by the network service when brokering socket creation, combined with `ip rule fwmark` entries

### Tailscale-specific considerations

Tailscale is likely the most common multi-VPN use case, and its architecture maps cleanly onto this design:

- **Tailscale's route claims are narrow** — just the CGNAT range (`100.64.0.0/10` + `fd7a:115c:a1e0::/48`) plus any user-advertised subnet routes. This rarely conflicts with corporate VPNs.
- **MagicDNS integration** — Tailscale registers `*.ts.net` (and the user's tailnet domain) as DNS search domains. Internal Tailscale name resolution goes through MagicDNS; everything else is unaffected.
- **Tailscale as subnet router** — Tailscale can advertise routes to remote subnets (e.g., a home network's `192.168.1.0/24`). These are installed as normal routes and coexist with corporate VPN routes as long as the subnets don't overlap.
- **WireGuard roaming** — Tailscale's underlying WireGuard tunnel handles physical path changes natively via endpoint roaming (see "VPN behavior during network transitions" above). This makes Tailscale one of the most resilient VPNs during Wi-Fi ↔ cellular transitions.
- **Tailscale's userspace networking mode** — Tailscale also supports a userspace networking stack that doesn't need a `tun` device. On Exposé this is unnecessary since the OS natively supports multiple `tun` interfaces, but it remains available as a fallback.

## Alternatives considered

### Userspace networking for secondary VPNs

Tailscale supports a userspace networking stack (`tsnet` / `netstack`) that operates without a `tun` device, processing packets entirely in user space. Under this approach, one VPN would hold the "real" `tun` slot and secondary VPNs would run in userspace.

**Rejected because:** This is a workaround for an OS limitation, not a proper solution. Userspace networking has higher CPU overhead (packets cross the user/kernel boundary an extra time), higher latency, and doesn't integrate with the kernel routing table. It also only works for VPNs that have implemented a userspace stack — most corporate VPN clients have not. Since Exposé controls the OS and the kernel already supports multiple `tun` interfaces, there is no reason to impose the limitation that makes this workaround necessary.

### VPN chaining (nested tunnels)

Route one VPN's traffic inside another VPN's tunnel. For example, Tailscale traffic would be encapsulated inside the corporate VPN tunnel.

**Rejected because:** Chaining adds latency (double encapsulation overhead), complicates MTU calculation (each layer of encapsulation reduces the effective MTU), creates debugging nightmares (which tunnel failed?), and has unclear trust semantics (the outer VPN can see the inner VPN's encrypted packets, which may violate the inner VPN's threat model). It also doesn't solve the general case — it requires choosing which VPN is "inner" and which is "outer," and some combinations don't make sense.

### Single VPN with OS-level split routing

Keep the single-VPN constraint but have the OS inject additional routes into the VPN's routing table on behalf of other services. For example, Tailscale would register its routes with the OS, and the OS would add them to the corporate VPN's `tun` device.

**Rejected because:** This breaks the VPN provider's tunnel — traffic to Tailscale addresses would be sent into the corporate VPN tunnel, which doesn't know how to route it. It would require the corporate VPN to cooperate by forwarding unknown traffic back out, which corporate VPNs explicitly don't do (that's a security boundary violation from their perspective).

## Superseded constraints

This RFC supersedes the following single-VPN constraints:

- **LLP 0040 §4.6** line "Only one VPN active at a time (same as iOS/Android)" — replaced by multi-VPN support
- **LLP 0021** line "one active VPN at a time" — replaced by multi-VPN support

The Network Extension entitlement remains a privileged entitlement. The change is that multiple apps can hold it simultaneously, not that it becomes easier to obtain.

LLP 0040 §4.6 and LLP 0021 have been updated with forward references to this RFC.

## Security considerations

**VPN provider isolation:** Each VPN provider runs in its own sandboxed process. A compromised VPN provider can only see traffic routed through its own `tun` device, not traffic flowing through other VPNs or the physical interface. This is enforced by standard Linux tun device ownership — each `tun` device is owned by the process that created it.

**Route injection attacks:** A malicious VPN could try to claim `0.0.0.0/0` to capture all traffic. The same risk exists in the single-VPN model. The mitigations are:
- The user explicitly approves each VPN's network extension entitlement
- Route conflicts trigger visible notifications
- VPN apps cannot set their own priority — the user controls priority order exclusively through Settings
- A malicious low-priority VPN cannot silently override a trusted high-priority one

**DNS poisoning across VPNs:** A VPN that registers broad search domains could intercept DNS queries meant for another VPN. Mitigation: the system warns when search domains overlap, and the user controls priority. For corporate VPNs that register specific internal domains, this is unlikely to conflict in practice.

**Inter-VPN traffic isolation:** Traffic from one VPN is not routable through another VPN. Each VPN's tunnel traffic exits directly to the physical interface. This prevents routing loops and avoids trust-boundary violations — for example, corporate IT would not want their VPN traffic exiting through a user's personal Tailscale tunnel, and vice versa.

**VPN provider privacy:** VPN providers cannot enumerate other active VPNs, query their routes, or discover their identities. A VPN that has routes shadowed by a higher-priority VPN receives a notification that specific prefixes are shadowed, but not which VPN is shadowing them. This prevents corporate VPNs from fingerprinting what other VPN services the user runs.

## Open questions

1. **Maximum simultaneous VPNs.** Is there a practical limit? Linux supports many `tun` interfaces, but each adds routing complexity, keepalive battery cost, and a small memory/CPU overhead. A soft limit of 4-5 simultaneous VPNs seems reasonable, with the option to raise it in developer settings. The battery cost of keepalives (see Power Management) is likely the binding constraint before any kernel or routing limit.

2. **Always-on VPN semantics.** If the user has two always-on VPNs and one drops, should the system block only that VPN's routes, or should it also block the other VPN's traffic out of caution? Proposed: block only the dropped VPN's routes, since the other VPN is independently functional.

3. **MDM / enterprise management.** Enterprise MDM should be able to mandate a corporate VPN as always-on and highest-priority, while still allowing the user to add personal VPNs (Tailscale, privacy VPN) at lower priority. The MDM policy should specify which aspects are locked (priority, always-on, kill switch) and which the user can control.

4. **Keepalive coalescing feasibility.** The screen-off keepalive coalescing strategy (see Power Management) requires the network service to own keepalive timing. This works cleanly for WireGuard (where keepalives are a simple empty packet the kernel can send). For IPsec DPD and OpenVPN pings, the VPN process owns the keepalive logic. Coalescing may require a new Network Extension API where VPN providers delegate keepalive scheduling to the system. Evaluate whether this is practical for third-party VPN implementations.

## Phases

### Phase 1: Multiple tun interfaces with static routing
- Allow multiple Network Extension providers to create `tun` devices simultaneously
- Install routes from each VPN in separate routing tables (IPv4 + IPv6)
- Basic conflict detection (warn on overlap, higher-priority wins)
- Per-link DNS routing via systemd-resolved
- Status bar multi-VPN indicator
- Per-VPN data metering in the usage dashboard
- Tunnel address conflict detection

### Phase 2: Per-app VPN assignment and power management
- UI for assigning apps to specific VPNs
- Socket mark-based routing enforcement
- Per-VPN kill switch with nftables chains
- Route inspector in Settings
- Screen-off keepalive coalescing
- Idle tunnel suspension (opt-in)

### Phase 3: Advanced features
- Intelligent conflict resolution suggestions
- MDM policy support for VPN priority and always-on enforcement
- VPN health monitoring and automatic failover
- Global kill switch option
- Low Power Mode VPN suspension policy
- Per-VPN battery attribution in Settings → Battery
