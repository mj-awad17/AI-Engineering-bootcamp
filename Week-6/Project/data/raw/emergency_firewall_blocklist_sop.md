# Emergency Firewall Blocklist & BGP Sinkhole SOP (RESTRICTED - SecOps Admin)

## 1. Authority & Change Control
During an active P1 security incident, an on-call **Security Admin** may apply emergency Palo Alto Panorama EDL (External Dynamic List) blocks without waiting for the weekly CAB window. A retro-change ticket (`CHG-EMERG`) must be filed within **4 hours** of rule deployment.

## 2. Panorama EDL Endpoints
- Malicious C2 IP Feed: `https://edl.secops.aegistech.internal/feeds/c2-ips.txt` (polling interval: 5 minutes)
- Phishing Domain Sinkhole: `https://edl.secops.aegistech.internal/feeds/phish-domains.txt`

## 3. Safeguards
Never add RFC 1918 private ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) or Okta/Microsoft 365 core auth endpoints to the global EDL. All EDL commits require dual-approval in GitLab (`secops/edl-lists`) unless the CISO invokes Break-Glass override code `BG-NET-99`.
