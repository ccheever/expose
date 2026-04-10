# LLP 0040: Networking Stack

**Type:** RFC
**Status:** Draft
**Systems:** Networking, Connectivity, Security, Runtime, SDK
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0002, LLP 0009, LLP 0016, LLP 0017, LLP 0019, LLP 0021, LLP 0022

## Summary

This RFC defines the networking stack for Expose: the layers between the Linux kernel's network subsystem and what apps see when they make a network request. The design covers Wi-Fi and cellular connectivity management, DNS resolution, per-app network access control, seamless network transitions, traffic metering, captive portal handling, and the app-facing networking API.

The core principle: **the OS manages the network, apps declare what they need.** Apps should not need to know whether they're on Wi-Fi or cellular, handle network transitions manually, or implement their own DNS-over-HTTPS unless they explicitly request advanced socket access. The OS provides a reliable, secure, private-by-default network layer and apps talk through it by default.

## Motivation

A mobile OS networking stack differs from a desktop Linux networking stack in several critical ways:

1. **Multiple transports are always available.** A phone typically has Wi-Fi, cellular, and Bluetooth active simultaneously. The OS must choose which to use, when to switch, and how to handle transitions without dropping connections.

2. **Metered connections are the norm.** Cellular data has caps and costs money. The OS must track usage, enforce budgets, and let both users and apps distinguish between metered and unmetered connections.

3. **Apps move between foreground and background.** Background apps should not silently consume network bandwidth. The OS must enforce network access restrictions aligned with the app lifecycle (LLP 0017).

4. **Privacy is a network-layer concern.** MAC address randomization, encrypted DNS, and preventing apps from fingerprinting the local network are OS responsibilities.

5. **Captive portals are everywhere.** Hotel, airport, and cafe Wi-Fi requires login pages. The OS must detect these and present them without apps breaking.

6. **Network transitions must be invisible.** Walking from Wi-Fi range into cellular-only should not cause visible disruption. iOS handles this well (via MPTCP and aggressive reconnection); Android is noticeably worse.

Desktop Linux has excellent networking fundamentals (netfilter, iproute2, NetworkManager, systemd-networkd) but none of the mobile-specific orchestration above. Android built this orchestration inside the Java framework and ConnectivityManager. Expose needs equivalent capability built natively.

## Design

### Layer model

```
┌─────────────────────────────────────────────────────┐
│                    App SDK Layer                     │
│  (fetch/WebSocket/HTTP client, network status API)  │
├─────────────────────────────────────────────────────┤
│              Expose Network Service                  │
│  (network selection, metering, per-app policy,       │
│   captive portal, MPTCP policy, traffic accounting)  │
├──────────────────────┬──────────────────────────────┤
│   Wi-Fi Manager      │   Cellular Bearer Backend    │
│   (iwd)              │ (ModemManager / compat /     │
│                      │  future native backend)      │
├──────────────────────┴──────────────────────────────┤
│          systemd-networkd + resolved                 │
│  (link config, DHCP, IPv6 RA, DNS resolution)        │
├─────────────────────────────────────────────────────┤
│              Linux Kernel Networking                 │
│  (netfilter/nftables, tc, MPTCP, netns, BPF)        │
└─────────────────────────────────────────────────────┘
```

### 1. Base layer: systemd-networkd + resolved

Expose already uses systemd (LLP 0016). The networking base layer uses two systemd components:

**systemd-networkd** manages link-level configuration: DHCP client, IPv6 router advertisements, static addressing, link-local addressing, and basic routing. It watches for network interfaces appearing/disappearing and applies `.network` configuration files. This handles the boring-but-essential plumbing that every Linux system needs.

**systemd-resolved** provides DNS resolution with built-in support for DNS-over-TLS (DoT). It acts as a local stub resolver (127.0.0.53), caches responses, and supports per-link DNS configuration (different DNS servers for Wi-Fi vs cellular vs VPN). It also handles DNSSEC validation plus mDNS/LLMNR name resolution.

DNS-SD service advertisement and browsing for system features such as Expose Continuity are owned by the relevant system service (for example, the Continuity daemon) or a small shared discovery helper it uses. In other words: resolved owns name resolution and caching; Continuity owns Continuity's service records, peer discovery policy, and session establishment.

**Why not NetworkManager?** NetworkManager is designed for desktop Linux with interactive connection management (pop-up dialogs, keyring integration, VPN plugins). It's heavier than systemd-networkd and duplicates functionality we'll build in the Expose Network Service anyway. systemd-networkd is lighter, integrates cleanly with the rest of systemd, and gives us the low-level link management without the desktop assumptions.

**DNS-over-HTTPS (DoH) gap.** systemd-resolved supports DoT but not DoH natively. If DoH is needed (some networks block DoT on port 853), a lightweight DoH proxy can sit in front of resolved. Alternatively, contribute DoH support upstream to resolved. This is a Phase 2 concern.

### 2. Wi-Fi manager

Wi-Fi management uses **iwd** (iNet Wireless Daemon) rather than the older wpa_supplicant.

**Why iwd:**
- Smaller codebase, fewer dependencies (no OpenSSL — uses the kernel's crypto API)
- Built-in network configuration storage (no separate config file format)
- Built-in background scanning and roaming
- Native D-Bus API (clean integration with systemd-networkd)
- Active development by Intel, used by Chrome OS

**iwd responsibilities:**
- Scanning for networks, connecting, roaming between APs
- WPA2/WPA3 authentication
- Storing known networks and credentials (encrypted at rest)
- Background scanning for preferred networks
- Signal strength monitoring and roaming decisions
- Wi-Fi Direct / P2P (used for device-to-device features)

**Wi-Fi 6E / Wi-Fi 7:** iwd supports 6 GHz band operation (Wi-Fi 6E). The target hardware's Qualcomm WCN chipsets support 6 GHz. The Expose Network Service must handle 6 GHz regulatory configuration (AFC — Automated Frequency Coordination — is required in some regions for standard-power 6 GHz operation). Wi-Fi 7 (802.11be) support depends on iwd and kernel driver maturity; track but don't block on it.

**The Expose Network Service** sits above iwd and handles:
- Presenting available networks to the user
- Remembering network preferences and priorities
- Hotspot / tethering mode (using iwd's AP mode + systemd-networkd for DHCP/NAT)
- MAC address randomization policy (see Privacy section)
- Captive portal detection after association

### 3. Cellular data manager

Cellular networking shares infrastructure with telephony (LLP 0019), but the backend is **hardware-dependent**. The Expose Network Service should depend on a narrow cellular-bearer interface exposed by the telephony/cellular service, not on ModemManager directly in every configuration.

On Qualcomm-based target hardware, the initial backend is ModemManager. The data path is:

```
App -> kernel TCP/IP -> rmnet interface -> modem DSP
```

The `rmnet` kernel driver provides the network interface for cellular data. ModemManager handles the control plane — activating/deactivating data bearers (PDP contexts / PDN connections), selecting APN settings, and managing the radio connection state.

On Samsung/Tensor-class hardware where upstream ModemManager support is not yet available, the cellular-bearer interface may initially be implemented by a future native Shannon backend, per LLP 0019. The rest of the networking stack should not care which backend provides:

- bearer bring-up / tear-down
- APN selection
- active data SIM selection
- signal / registration quality
- metering counters and roaming state

**APN configuration:** Expose ships an APN database (derived from Android's `apns-conf.xml`, which is Apache-licensed). The correct APN is selected automatically based on the SIM's MCC/MNC (carrier identity). Users can override in Settings.

**Dual SIM:** Expose supports dual SIM (physical + eSIM, or dual physical). The Expose Network Service manages which SIM is active for data, and can switch based on signal quality or user preference.

**eSIM provisioning:** Support the GSMA Remote SIM Provisioning (RSP) standard for downloading eSIM profiles. This requires an LPA (Local Profile Assistant) implementation. Evaluate whether an existing open-source LPA exists or whether this needs to be built.

### 4. Expose Network Service

The Expose Network Service is a Rust system daemon that owns all mobile-specific networking policy. It communicates with apps over Binder (LLP 0013), with systemd-networkd/iwd over D-Bus, and with the telephony/cellular service over D-Bus or Binder as appropriate for the active backend.

#### 4.1 Network selection and scoring

At any moment, the device may have multiple network paths available: Wi-Fi, cellular, VPN, Ethernet (USB-C), tethered Bluetooth. The network service scores each available network and selects the best one for each type of traffic.

**Scoring factors:**
- Transport type (Wi-Fi preferred over cellular when quality is similar)
- Signal strength and link quality
- Internet reachability (validated — not just connected)
- Metered vs unmetered
- Captive portal state
- VPN applicability
- Historical reliability of this network

**Key behavior:** The system does **not** switch the default route the instant a new network appears. It validates the new network first (can it actually reach the internet?), then switches. The old route remains active during validation. If validation fails or times out (hard limit: 10 seconds), the new network is marked as unreachable and the old route stays. This prevents the common Android problem of connecting to a Wi-Fi network that has no internet and losing connectivity — and avoids the related bug where validation hangs indefinitely.

#### 4.2 Seamless network transitions (MPTCP, QUIC, and reconnection)

When a user walks out of Wi-Fi range, active connections should not break. Expose uses **Multipath TCP (MPTCP)** to enable seamless transitions.

MPTCP is in mainline Linux (since 5.6). It allows a TCP connection to use multiple network paths simultaneously or fail over between them without the application knowing. Apple uses MPTCP on iOS for Siri and Maps and has since iOS 7.

**Expose policy:**
- MPTCP is enabled system-wide for outgoing connections by default (via `net.mptcp.enabled` sysctl)
- The network service manages MPTCP path priorities: Wi-Fi primary, cellular backup
- When Wi-Fi signal degrades below a threshold, the cellular subflow is activated proactively (before Wi-Fi drops completely)
- Apps can opt out of MPTCP if they have compatibility concerns

**Power management:** Proactive cellular subflow activation has real battery cost — keeping the cellular radio in connected mode consumes significant power. The policy must be conservative:
- The cellular subflow is only activated when Wi-Fi signal drops below a degradation threshold, not maintained continuously as a hot standby
- Once Wi-Fi recovers (stable signal for ~10 seconds), the cellular subflow is torn down promptly
- In Low Power Mode, proactive MPTCP subflow activation is disabled entirely — the system falls back to reactive reconnection after Wi-Fi drops
- The MPTCP path manager respects the power budget system from LLP 0017

**Important limit:** Transparent path migration is only guaranteed for transports that are designed for it:

- **MPTCP connections**, when the remote peer supports MPTCP
- **QUIC/HTTP/3 connections**, which have built-in connection migration via connection IDs that survive IP address changes. Unlike MPTCP, QUIC migration works without special server opt-in — most CDNs and major web services already support it. For practical seamless transitions, QUIC connection migration covers a larger share of real-world traffic than MPTCP today.
- **System-managed higher-level transports** that can reconnect safely because the OS owns the client implementation and request semantics

For ordinary app-owned TCP/TLS sockets to non-MPTCP/non-QUIC servers, interface changes are still observable. The OS can provide fast failure detection, route-change notifications, and reconnection helpers, but it cannot promise that an arbitrary raw socket survives a path change without cooperation from the remote endpoint or an Expose-operated proxy.

#### 4.3 Metering and data budgets

Every network interface has a metered/unmetered classification:

- **Wi-Fi:** unmetered by default, user can mark specific networks as metered
- **Cellular:** metered by default, user can mark as unmetered (unlimited plans)
- **Ethernet:** unmetered by default
- **Tethered/hotspot received:** metered by default

**Roaming:** The cellular bearer backend reports roaming state. The Expose Network Service uses this to enforce roaming-specific policy:
- **Roaming data is disabled by default** on metered plans. When the user first attempts to use cellular data while roaming, the system presents a prompt explaining potential costs and offering to enable roaming data for this trip or permanently. (Whether this prompt is blocking or a non-blocking notification with a quick-action toggle is an open UX question — see open questions.)
- A system-level roaming data toggle in Settings (off by default)
- The data usage dashboard separates home vs roaming usage
- Apps can query roaming state via the SDK to further adapt behavior (e.g., defer sync)

**Data usage tracking:** The network service uses Linux traffic control (`tc`) and nftables accounting to track per-app, per-interface data usage. This feeds:
- A data usage dashboard in Settings (per-app, per-period, per-SIM, home vs roaming)
- Per-app cellular data toggles (user can disable cellular access for specific apps)
- System-wide data warnings and limits (configurable thresholds)
- A Low Data Mode that apps can query

**Execution model and attribution:** The default `network_client` path is **in-process**. The system HTTP/WebSocket stack is primarily an SDK/library layer backed by broker-issued socket authority and policy checks, not a mandatory user-space proxy that owns every app connection. That means ordinary app networking sockets still live in the app process and naturally inherit its UID/cgroup for accounting and firewall policy.

When work is explicitly delegated to a system service — for example BackgroundTransfer or a future approved background-refresh job — the delegated service must create sockets inside an **app-attributed network context** minted by the networking service. That context carries the originating app identity into kernel accounting and policy via dedicated cgroup/classid, socket marks, BPF tags, or an equivalent mechanism. Per-app data usage, cellular restrictions, metering policy, and audit history are therefore charged to the originating app even when the bytes are moved by a system-owned worker.

**SDK exposure:** Apps can query `NetworkInfo.isMetered` to adjust behavior (e.g., defer large downloads, reduce image quality). The system provides this as a capability-free query — apps don't need a permission to know whether the connection is metered.

#### 4.4 Per-app network access control

Network access control integrates with the capability broker (LLP 0021).

**Declaration model:** Outbound internet access uses a **declared-but-auto-granted** model.

- Apps declare `network_client` in the signed capability manifest (LLP 0009)
- The platform auto-grants it during install/update review rather than showing a first-use runtime prompt
- Apps that do not declare `network_client` cannot open outbound internet connections
- Users can still revoke or restrict network access later in Settings

This differs from camera/microphone (runtime prompt) because outbound networking is so fundamental that an ordinary first-use prompt would be meaningless. It still belongs in the signed app contract so installs and updates remain inspectable.

**Capability families and boundaries:**
- `network_client` — outbound internet access through system-managed client transports such as the system HTTP/WebSocket stack and related high-level APIs
- `network_raw` — brokered low-level TCP/UDP socket access for apps that implement custom protocols, browsers, SSH clients, developer tools, or intentionally bypass the system HTTP stack
- `local_network` — access to the user's surrounding LAN: mDNS/DNS-SD, broadcast/multicast discovery, SSID/BSSID, and direct connections to devices reachable on directly attached local interfaces

Sandboxed apps do **not** receive unrestricted ambient `socket()` authority by default. The app's seccomp-bpf profile (part of Expose's sandbox, see LLP 0002) restricts direct `socket()` creation. The system HTTP client and broker-mediated socket APIs are the only paths to network I/O.

**Mechanism:** The network service creates socket file descriptors on the app's behalf after validating policy (capability grants, ATS rules, metering preferences, destination scope). It passes these fds to the app process via Binder fd-passing. The app's seccomp profile blocks `socket()` but allows `read`/`write`/`sendmsg`/`recvmsg` on received fds. The fd is bound to the app's UID once it arrives in the app process, so kernel-level cgroup/nftables accounting and enforcement work normally. The in-process HTTP client library wraps this — from the app developer's perspective, `Http.fetch()` just works; the fd-passing is invisible.

Normal apps use the networking service's managed transports under `network_client`. Apps that need custom socket-level behavior request `network_raw`, and the broker/network service issues scoped socket handles or file descriptors tied to the app identity. This is what makes transport policy such as ATS mechanically enforceable for the default app model — it is a kernel-level constraint, not an advisory convention.

`network_raw` is modeled as an **ordinary runtime capability family**, not a privileged entitlement. The app declares it in the manifest, but it is **not** auto-granted like `network_client`. The first time the app requests low-level socket handles, the broker presents a dedicated approval UI explaining that the app wants to bypass parts of the managed transport stack (for example ATS enforcement, managed retry behavior, and some metering-aware policy). This keeps the capability available to legitimate app classes such as browsers, SSH clients, and developer tools without treating it like always-on VPN or another system role.

Crucially, `network_raw` does **not** define destination scope by itself. It is a transport-control escalation layered on top of the destination scopes granted by `network_client` and/or `local_network`.

**Policy matrix:**
- `network_client` without `local_network` allows access to public internet destinations and other remote endpoints, including remote networks reached through a VPN, but not LAN discovery or directly attached device access
- `local_network` without `network_client` allows LAN-only apps to discover and talk to devices on directly attached local interfaces through managed local-network client APIs, but not arbitrary custom socket protocols
- `network_client` + `network_raw` allows brokered low-level sockets to remote endpoints on the internet; this is the combination used by browsers, SSH clients, and custom protocol clients
- `local_network` + `network_raw` allows brokered low-level sockets to directly attached LAN devices and discovery protocols
- `network_raw` by itself grants no destination authority; requests using it fail unless paired with `network_client`, `local_network`, or both
- An app can declare any combination it genuinely needs, but the broker grants them independently

Classification is based first on **on-link reachability and discovery scope**, not just on whether an address string "looks private." Specifically:
- any destination that the kernel routes as directly attached on Wi-Fi, Ethernet, USB, or Bluetooth PAN counts as `local_network`, including RFC1918 IPv4, IPv6 ULA/link-local, and globally routable IPv6 neighbors reachable on-link
- hostnames that resolve to directly attached on-link destinations are also `local_network`, even if the literal hostname is public
- mDNS/DNS-SD, ARP/ND-discovered peers, and broadcast/multicast discovery are always `local_network`
- numerically private or public address ranges reached through a VPN tunnel or another routed remote network are treated as **remote**, not local, because the privacy concern here is fingerprinting the user's surrounding network rather than all address space that happens to use a given numbering scheme

**User controls:**
- Per-app toggle to disable all network access (in Settings, per-app permissions page)
- Per-app toggle to disable cellular data (keep Wi-Fi only)
- Review/revocation for granted `local_network` and `network_raw` access
- Low Data Mode flag that apps can query

**Enforcement:** nftables rules keyed on the app's cgroup enforce allow/deny policy over actual traffic. Socket-creation authority is enforced separately by the networking service and broker. Each sandboxed app runs in its own cgroup, and the network service installs nftables rules that match on cgroup to allow or deny traffic. Delegated service-owned flows must run inside the app-attributed network context described above so they hit equivalent policy and accounting paths. This is the same general mechanism Android uses for traffic policy, but Expose adds brokered socket authority plus explicit delegated-flow attribution so the service boundary remains meaningful.

**Background network restrictions:** LLP 0017's lifecycle model still applies: suspended apps do not keep running arbitrary network code. App-owned sockets and request state are only live while the app is executing. Background networking continues only through **system-owned work classes** that were both:

- declared in the app manifest (`background_refresh`, `background_transfer`, `voip`, or another approved background mode)
- granted through the broker's background-mode flow per LLP 0021

In other words: background networking is not "the app keeps its sockets open in the background." It is "the app hands work to a system service that is allowed to continue on its behalf." This applies equally to `network_client` and `network_raw`: raw socket access does not imply permission to keep arbitrary user code or arbitrary socket sessions alive after suspension.

**Local network access:** Accessing devices on the local network (mDNS discovery, connecting to IoT devices, casting) requires a capability grant — `local_network`. This follows iOS 14's approach: the first time an app tries to access the local network, the user is prompted. This prevents apps from fingerprinting the user's home network.

This gate applies to app-originated local-network activity. System-owned services such as Continuity, Settings, captive portal handling, or OS-level discovery features are not blocked by third-party app grants.

**Incoming connections (server sockets):** Apps that need to listen for incoming connections — development servers, P2P game hosting, local file sharing — require `network_raw` plus the appropriate destination scope (`local_network` for LAN-only listeners, `network_client` for internet-facing listeners). Binding a listening socket is a distinct capability profile from making outbound requests; the broker's approval UI for `network_raw` should note when the app is requesting listen/accept authority. In practice, most legitimate incoming-connection use cases are LAN-scoped (dev servers, casting, P2P discovery).

#### 4.5 Captive portal detection

When connecting to a new Wi-Fi network, the network service probes for captive portals before marking the network as "internet reachable."

**Detection method:** HTTP GET to a well-known URL (hosted by Expo, like Android's `connectivitycheck.gstatic.com` or Apple's `captive.apple.com`). If the response is not the expected content, or if there's a redirect, the network is marked as having a captive portal.

**User experience:** When a captive portal is detected, the system shows a notification. Tapping it opens a system WebView (not the user's browser) that loads the portal login page. The captive portal WebView is sandboxed — it cannot access the user's cookies, browsing history, or saved passwords. After the user authenticates, the system re-probes and marks the network as reachable.

**Re-detection:** Some captive portals expire (e.g., hotel Wi-Fi with 24-hour sessions). The network service re-probes reachability on the active Wi-Fi connection, but only while the device is actively in use (screen on). Re-probes do not fire during suspend — waking the CPU and radio to check a portal nobody is looking at wastes battery. The interval is infrequent (every 15-30 minutes of active use). The system also re-probes immediately when the app layer detects degraded connectivity on a network that previously had a captive portal.

**Privacy:** The captive portal detection URL should be configurable in Settings for users who don't want to ping an Expo server. Support standard alternatives (e.g., `http://detectportal.firefox.com`).

#### 4.6 VPN integration

Expose supports system-level VPN through a **Network Extension** capability (a privileged entitlement per LLP 0021).

**Built-in VPN protocols:**
- WireGuard (kernel module, fast, modern)
- IPSec/IKEv2 (for corporate VPN compatibility)

**Third-party VPN apps** use the Network Extension entitlement to create a `tun` device and route traffic through it. The Network Extension API provides:
- A clean interface for establishing a tunnel
- System-level routing configuration
- Split tunneling support (route some traffic through VPN, some direct)
- Per-app VPN (route only specific apps through the VPN)
- Always-on VPN option (all traffic blocked until VPN is established)

**Multiple simultaneous VPNs supported.** Unlike iOS and Android, Exposé allows multiple VPN connections to be active at the same time, each with its own `tun` interface and independent routing. See **LLP 0084** for the full multi-VPN architecture, including route conflict resolution, split-horizon DNS, per-VPN kill switches, and power management.

**VPN kill switch:** When always-on VPN is configured and the VPN drops, all non-local traffic is blocked until the VPN reconnects. No leaks.

#### 4.7 Airplane mode

Airplane mode disables all radios simultaneously: Wi-Fi (via iwd), cellular (via the cellular bearer backend), Bluetooth (via BlueZ), and NFC. The Expose Network Service owns this state and coordinates the shutdown/restore sequence.

**Behavior:**
- Enabling airplane mode immediately disables all radios
- After enabling, users can selectively re-enable individual radios (Wi-Fi, Bluetooth). This is common — many users fly with Wi-Fi and Bluetooth headphones active.
- The system remembers which radios the user re-enabled during the previous airplane mode session and offers to restore that configuration (e.g., "Turn on Wi-Fi and Bluetooth like last time?")
- Disabling airplane mode restores all radios to their pre-airplane-mode state

**Implementation:** Airplane mode is a network service state, not a per-radio property. The service sends disable/enable commands to iwd, ModemManager/cellular backend, and BlueZ over D-Bus. The NFC subsystem (if present) is disabled via its own control interface.

### 5. DNS

DNS resolution is more important on mobile than on desktop because:
- Users frequently connect to untrusted networks (cafe Wi-Fi, hotel Wi-Fi)
- DNS interception and logging is common on carrier networks
- DNS resolution failures are a common cause of "connected but can't load anything"

**Default configuration:**
- **Encrypted DNS by default.** systemd-resolved is configured to use DNS-over-TLS to a privacy-respecting resolver (e.g., Cloudflare 1.1.1.1 or Quad9 9.9.9.9) as the system default. The user can change this in Settings.
- **Per-network DNS.** Corporate networks or VPNs can override the system DNS via DHCP option or VPN configuration. The system uses the network-provided DNS for that link and the encrypted default for everything else.
- **DNS caching.** systemd-resolved provides local caching, reducing latency and radio wakes for repeated queries.
- **Fallback.** If encrypted DNS is unreachable (some networks block port 853), fall back to the network-provided DNS with a warning indicator. Do not silently fail to resolve.

**App-level DNS:** Apps can use the system resolver (default) or bring their own DNS resolution. Apps that implement their own DNS (e.g., browsers with DoH) need `network_raw` plus the appropriate destination scope: `network_client` for remote resolvers on the internet, `local_network` for directly attached local resolvers or discovery traffic. The system does not intercept or redirect DNS traffic, but the `local_network` policy still applies: DNS-SD/mDNS, `.local`, and lookups that target directly attached local-network resources require `local_network`.

### 6. Certificate trust, TLS, and proxies

**System trust store:** Expose ships a curated set of root CA certificates (derived from Mozilla's NSS root program, same source as Firefox and most Linux distributions). The trust store is updated via OS updates.

**User-installed CA certificates:** Users can install custom CA certificates in Settings (needed for corporate environments, development proxies like Charles/mitmproxy). User-installed CAs are scoped:
- By default, user-installed CAs are trusted by all apps
- Apps can opt out of user-installed CAs in their capability manifest (declaring they only trust the system store) for defense against corporate MITM inspection
- If Android binary compatibility is pursued in the future, the compat layer would maintain its own trust store per Android's rules (apps targeting API 24+ do not trust user-installed CAs by default)

**Certificate pinning:** Apps declare certificate pins in their capability manifest. The system HTTP client enforces them. Apps using `network_raw` manage their own TLS and pinning. Certificate Transparency (CT) log checking should be supported as an additional signal.

**Interaction with Chromium:** Expose ships full Chromium (LLP 0016), which has its own TLS stack, QUIC implementation, certificate verification, and DoH support. Chromium runs as a system app with both `network_client` and `network_raw`: `network_client` gives it remote destination authority, while `network_raw` lets it manage its own sockets and transport security stack. The system's ATS does not apply to Chromium's traffic — Chromium enforces its own (stricter) transport security policies. Chromium uses the system trust store for root CAs but handles verification, CT, and OCSP internally. This is the same model as Chromium on every other OS.

**Proxy support:** The Expose Network Service supports system-wide HTTP proxy configuration for corporate and institutional networks. Settings provides manual proxy configuration (host/port), PAC (Proxy Auto-Config) URL, and WPAD (Web Proxy Auto-Discovery) via DHCP. The system HTTP client respects the configured proxy; apps using `network_raw` can query the system proxy configuration but are not forced through it. VPN and proxy configurations are mutually independent — both can be active simultaneously.

### 7. Privacy

#### 7.1 MAC address randomization

**Default: per-network random MAC addresses.** Each time the device connects to a Wi-Fi network, it uses a MAC address that is unique to that network but consistent across reconnections to the same network. This prevents cross-network tracking while maintaining stable DHCP leases and network access control (some networks use MAC-based auth).

**Implementation:** iwd supports MAC randomization natively. The Expose Network Service configures the policy:
- New/unknown networks: random MAC
- Known networks: stable per-network MAC (derived from network SSID + device key)
- User can override per-network (use real MAC for networks that require it)

#### 7.2 Network fingerprinting prevention

- **DHCP hostname:** The device does not broadcast its hostname in DHCP requests by default. This prevents passive identification on shared networks.
- **Probe requests:** Wi-Fi probe requests (scanning for known networks) are minimized and use random MACs. iwd handles this.
- **mDNS exposure:** mDNS (Bonjour) responses are not broadcast on untrusted networks by default. The `local_network` capability gates whether an app can discover or advertise services.

#### 7.3 DNS rebinding protection

DNS rebinding attacks can bypass the `local_network` gate: an attacker-controlled public hostname initially resolves to a public IP, then re-resolves to a local IP (e.g., 192.168.1.1), tricking the app into accessing LAN resources without the `local_network` capability.

The protection must be **per-app, not global**, to avoid breaking split-horizon DNS (a common corporate pattern where public hostnames legitimately resolve to internal destinations on the corporate network). The approach uses the same classifier as the `local_network` gate:

- For apps **without** `local_network`: if name resolution would steer the app to a destination the kernel classifies as directly attached/on-link on Wi-Fi, Ethernet, USB, or Bluetooth PAN, the lookup result is treated as local-network access and the connection is denied. This applies whether the resolved address is RFC 1918 IPv4, IPv6 ULA/link-local, a globally routable IPv6 neighbor reachable on-link, or a public hostname that resolves to any of those on-link destinations.
- For apps **with** `local_network`: no rebinding filtering. The app is already authorized for LAN access, so DNS pointing to on-link destinations is expected.
- Split-horizon DNS via VPN or corporate network-provided resolvers is unaffected in both cases, because those destinations are routed as remote networks rather than directly attached local peers. The rebinding defense keys off on-link classification, not a hard-coded private-range list.

### 8. Tethering and hotspot

Expose supports sharing its internet connection via:

**Wi-Fi hotspot:** iwd's AP mode creates an access point. systemd-networkd provides DHCP and NAT (via nftables masquerade). The hotspot uses WPA3 by default (WPA2 fallback for older clients).

**USB tethering:** When connected via USB-C, the device can present an RNDIS/NCM network interface to the connected computer.

**Bluetooth tethering:** Bluetooth PAN (Personal Area Network) for sharing internet to paired devices.

**Hotspot data tracking:** Data used by connected devices counts against the cellular data budget and is visible in the data usage dashboard.

### 9. App-facing SDK

The networking API exposed to apps (via the Expo SDK and the native Expose SDK) should be simple and high-level.

#### 9.1 Network status

```typescript
import { Network } from 'expose-sdk';

// Current connectivity
const status = await Network.getStatus();
// { connected: true, type: 'wifi', isMetered: false, 
//   isLowDataMode: false, isRoaming: false,
//   cellularGeneration: null, // '4g' | '5g' | '5g-mmwave' | null
//   ssid: null /* requires local_network cap */ }

// Listen for changes
Network.addStatusListener((status) => {
  // Called on every connectivity change
});

// Check reachability of a specific host
const reachable = await Network.isReachable('api.example.com');

// Connection quality estimate (no permission required)
const quality = await Network.getQualityEstimate();
// 'poor' | 'moderate' | 'good' | 'excellent'
// Useful for adaptive streaming, image quality, prefetch decisions
```

The quality estimate is derived primarily from signal strength (always available from the radio) supplemented by passive observation of recent throughput and latency on existing app traffic. The estimate does not trigger active network probes — when no traffic is flowing, it falls back to signal strength alone. It is intentionally coarse (four levels) to be useful for adaptive behavior without exposing precise radio metrics that could be used for fingerprinting.

**Note:** The SSID of the connected Wi-Fi network is **not** available by default. It requires the `local_network` capability because SSID can be used for location fingerprinting (Wi-Fi-based location). This matches iOS 13+ behavior.

#### 9.2 HTTP client

Expose provides a system HTTP client that apps should use for most networking:

The default `Http` path is an **in-process client library** with OS-managed policy hooks and brokered socket authority. It is not an always-on local proxy that owns every app connection. Ordinary foreground requests therefore remain attributable to the app's own process for firewalling, metering, and data-usage accounting. Only explicitly delegated jobs such as `BackgroundTransfer` move execution to a system worker.

```typescript
import { Http } from 'expose-sdk';

const response = await Http.fetch('https://api.example.com/data', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ key: 'value' }),
  // System-managed features:
  allowMetered: true,       // default true; false = Wi-Fi only
  priority: 'default',      // 'low' | 'default' | 'high'
});
```

The system HTTP client provides:
- **HTTP/2 and HTTP/3 (QUIC)** — the client supports both, preferring HTTP/3 when the server advertises it. QUIC's built-in connection migration (via connection IDs that survive IP address changes) makes it the most practical path for seamless network transitions today, since it works with any QUIC-capable server without special opt-in. The QUIC implementation should use an established library (e.g., quiche, Quinn) rather than building from scratch.
- **Connection pooling and multiplexing** shared across the app
- **Certificate pinning support** via a declarative config in the app manifest
- **MPTCP-aware connections** for TCP-based transports, with seamless handover when the remote side supports it. For HTTP/3 traffic, QUIC connection migration handles this natively.
- **Tight integration with system-managed background transfers** for large uploads/downloads, rather than letting ordinary app-owned requests keep running after suspension
- **Metering awareness** — the system can defer low-priority requests until an unmetered connection is available

**App Transport Security (ATS):** ATS is enforced on the system HTTP/WebSocket stack, which is the default transport path for apps with `network_client`. Plaintext HTTP is blocked there unless the app declares specific domains as exceptions in its signed capability manifest. This matches iOS's App Transport Security. ATS exceptions are part of the app's install/update contract and visible to users in the app's permission page.

**WebSocket lifecycle:** The system provides managed WebSocket connections through the same transport layer. Long-lived WebSocket connections are torn down when the app suspends (consistent with LLP 0017). Apps that need to receive real-time updates while suspended should use the push notification system (WebPush), not a persistent WebSocket. When the app resumes, the system attempts to reconnect managed WebSockets automatically. Reconnection may fail (server-side session expired, server moved, protocol state lost), so apps must handle a reconnection-failure callback — the system provides best-effort reconnection, not a guarantee of session continuity.

**Scope of guarantees:** Apps that use the system HTTP/WebSocket stack get the best available migration, metering, and policy behavior. Apps granted `network_raw` can implement custom protocols or their own HTTP stack, but then ATS and other HTTP-specific platform guarantees no longer apply to that traffic. Most apps should not need `network_raw`.

#### 9.3 Background transfers

For large file downloads/uploads that should survive app suspension:

```typescript
import { BackgroundTransfer } from 'expose-sdk';
import { Files } from 'expose-sdk';

const destination = await Files.presentSavePanel({
  suggestedName: 'large-file.zip',
});

const task = await BackgroundTransfer.download({
  url: 'https://cdn.example.com/large-file.zip',
  destinationHandle: destination,
  allowMetered: false,  // wait for Wi-Fi
  allowRoaming: false,  // default false — never use roaming data
  showNotification: true,
});

task.onProgress((progress) => { /* ... */ });
task.onComplete((result) => { /* ... */ });
```

Background transfers are managed by the system, not the app. The app registers the transfer, and the system executes it — even if the app is suspended or killed. Progress and completion are delivered when the app next launches or wakes.

Although the transfer runs out of process, its traffic is still attributed to the originating app for data usage, cellular policy, metering decisions, and audit logs via the app-attributed network context described in section 4.3/4.4. The background transfer service is executing *on behalf of* the app, not as an unaccounted system bypass.

Destination semantics must follow the file-capability model from LLP 0021:

- writes into the app's private sandbox can use a sandbox-relative destination
- writes to user-visible or shared locations require a broker-issued save/export handle

The background transfer service holds the necessary handle or sandbox authority, not the suspended app process.

### 10. Developer diagnostics

Developers need tools to debug networking issues on-device and during development:

**Network Link Conditioner:** A developer-mode tool that simulates adverse network conditions — high latency, packet loss, bandwidth throttling, network transitions. Implemented via Linux `tc` (traffic control) and `netem` (network emulator). Configurable from Settings (when developer mode is enabled) or via a developer CLI tool.

**Network activity log:** In developer mode, the network service can log per-app connection events (connect, disconnect, bytes transferred, errors) to a structured log. This feeds developer tooling without being exposed to production apps.

**Integration with Expo dev tools:** The Expo development server and Metro bundler already have network inspection features. On Expose, these should integrate with the system network service for richer diagnostics (e.g., showing whether a request went over Wi-Fi or cellular, whether QUIC connection migration occurred).

### 11. IPv6

Expose is **IPv6-first** in its internal design. IPv6 is mandatory; IPv4 is supported but treated as a compatibility layer.

- systemd-networkd handles IPv6 SLAAC, DHCPv6, and privacy extensions (RFC 4941 — temporary addresses for outgoing connections)
- IPv6 privacy extensions are enabled by default (prevents tracking via stable IPv6 address)
- The SDK's network APIs work identically over IPv4 and IPv6 — apps should never need to care

## Alternatives considered

### NetworkManager instead of systemd-networkd

NetworkManager is more feature-rich and has better interactive connection management. Rejected because:
- It duplicates policy logic we're building in the Expose Network Service
- It's designed for desktop use cases (connection editor dialogs, keyring integration, VPN plugin system)
- Heavier dependency footprint
- We're already using systemd for everything else

### wpa_supplicant instead of iwd

wpa_supplicant is the established Wi-Fi daemon, used by Android and most Linux systems. Rejected because:
- Larger codebase with more attack surface
- External dependency on OpenSSL (iwd uses the kernel's crypto API)
- Less clean D-Bus API
- iwd is the direction Chrome OS and modern embedded Linux are moving

### Custom DNS resolver

Building our own DNS resolver would give full control over DoH, DoT, caching, and filtering. Rejected because:
- systemd-resolved already handles DoT, caching, per-link DNS, and DNSSEC
- DNS resolution is a solved problem; the mobile-specific work is in the policy layer above
- Can extend resolved via its D-Bus API or contribute upstream

### Requiring network permission for all apps

Some proposals suggest treating network access like camera/microphone — default deny with a runtime prompt. Rejected because:
- Nearly every app needs network access. The prompt would be meaningless — users would approve 100% of the time
- Per-app network control is available in Settings for users who want it
- The `local_network` capability handles the actual privacy concern (local network fingerprinting)

## Implementation plan

### Phase 1: Basic connectivity (aligned with OS Phase 1)

- Configure systemd-networkd for link management and DHCP
- Set up iwd for Wi-Fi (scan, connect, WPA2/WPA3)
- Configure systemd-resolved with encrypted DNS default
- Align networking manifest vocabulary with LLP 0009 / 0021 (`network_client`, `network_raw`, `local_network`, ATS exceptions, background modes)
- Basic Wi-Fi UI in Settings (list networks, connect, forget)
- Verify Wi-Fi works on the Nothing Phone (4a) Pro

### Phase 2: Cellular data and metering

- Integrate the cellular-bearer backend behind a telephony service boundary
- Qualcomm path: ModemManager data bearer activation + rmnet interface management
- Tensor/Samsung path: Android-compat bridge initially, or future native Shannon backend
- Network scoring and default route selection (Wi-Fi vs cellular)
- Data usage tracking via nftables accounting
- Per-app cellular data toggle
- Metered/unmetered classification

### Phase 3: Mobile experience

- Captive portal detection (initial + periodic re-detection) and system WebView login
- Internet reachability validation before route switching
- MAC address randomization (per-network)
- MPTCP enablement and path management
- Network status SDK API (including roaming state, cellular generation, quality estimate)
- Low Data Mode
- Airplane mode (coordinated radio disable/enable with state memory)
- Roaming detection, user prompt, and roaming data toggle

### Phase 4a: Transport and security

- System HTTP client with HTTP/2, HTTP/3 (QUIC), and connection pooling
- App Transport Security enforcement and manifest disclosure on the system HTTP/WebSocket stack
- Certificate trust store management and user CA certificate installation
- HTTP proxy support (manual, PAC, WPAD)
- DNS rebinding protection (per-app, capability-aware)
- Brokered low-level socket API for apps granted `network_raw`
- Background transfer system (system-owned jobs, not app-owned background sockets)

### Phase 4b: Network services

- VPN support (WireGuard, IKEv2)
- Network Extension entitlement for third-party VPN
- Per-app VPN routing
- Tethering (Wi-Fi hotspot, USB, Bluetooth)
- Network Link Conditioner for developer mode
- Network activity log for developer mode

### Phase 5: Polish

- eSIM provisioning (LPA implementation)
- Dual SIM data switching
- Network quality monitoring and adaptive behavior
- Wi-Fi Direct / P2P
- Data usage dashboard in Settings (home vs roaming breakdown)

## Open questions

1. **Encrypted DNS default provider.** Cloudflare (1.1.1.1), Quad9 (9.9.9.9), or run our own? Running our own (Expo-operated) gives us control but adds infrastructure. Using a third party is simpler but creates a dependency. Could default to Cloudflare and let users change it.

2. **iwd maturity on mobile.** iwd is proven on Chrome OS and desktop Linux but hasn't been tested extensively on the target hardware's Wi-Fi chipsets (Qualcomm WCN series). Need to validate in Phase 0. wpa_supplicant is the safe fallback if iwd doesn't work.

3. **MPTCP server support.** MPTCP only helps when the server supports it too. In practice, most servers don't yet. Should we run MPTCP proxies (like Apple does with their relay infrastructure) that Expose devices connect through? This would make seamless migration available to more managed transports immediately, but requires server infrastructure.

4. **eSIM LPA.** Is there an open-source GSMA-compliant LPA, or does this need to be built from scratch? This is a significant effort if it's greenfield.

5. **Wi-Fi calling (VoWiFi).** Should the networking stack support Wi-Fi calling? This requires IMS (IP Multimedia Subsystem) support, which is complex and carrier-dependent. May need to defer until a native IMS solution is available.

6. **Network slicing (5G).** 5G network slicing allows different traffic classes to use different virtual networks. This is still early in carrier deployment. Worth designing for but not implementing in Phase 1.

7. **QUIC library choice.** Should the system HTTP client use quiche (Cloudflare/Google, C/Rust), Quinn (pure Rust), or something else for QUIC/HTTP/3? This choice interacts with Chromium — Chromium ships its own QUIC implementation (in C++), so the system client and Chromium will have separate QUIC stacks regardless.

8. **System trust store and user CA certificates.** Should user-installed CAs be trusted by all apps by default (current plan), or should apps opt in to trusting user CAs (Android's approach for API 24+)? The former is simpler for corporate environments; the latter is safer for users.

9. **Incoming connection policy granularity.** Should the broker distinguish between "listen on LAN" and "listen on public interfaces," or is `network_raw` + destination scope sufficient? Listening for incoming connections from the internet is a meaningfully different risk profile than listening on localhost or LAN.

10. **Roaming data UX.** Should the roaming data prompt be a blocking dialog (must dismiss before any cellular data flows) or a non-blocking notification with a quick-action toggle? Blocking is safer against bill shock but more disruptive if the user is actively navigating.

11. **Airplane mode radio memory.** Should airplane mode remember which radios the user re-enabled last time and auto-restore them, or just offer to? Auto-restore is the iOS behavior and more convenient, but some users may want a clean "all off" default each time.
