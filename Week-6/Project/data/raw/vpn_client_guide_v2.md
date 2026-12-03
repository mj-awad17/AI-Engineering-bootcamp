# AegisConnect ZTNA VPN Client Guide (v2.0)

## 1. Overview (Replaces Legacy Cisco AnyConnect)
As of January 2026, AegisTech uses **AegisConnect ZTNA v4** (built on WireGuard over UDP port `51820`, with automatic TLS fallback on TCP `443` for restrictive hotel/airport Wi-Fi). SMS OTP is no longer accepted for VPN login; authentication requires Okta FastPass or a hardware FIDO2 security key.

## 2. Regional Gateways
- **North America East**: `ztna-us-east.aegistech.com` (Virginia)
- **North America West**: `ztna-us-west.aegistech.com` (Oregon)
- **Europe**: `ztna-eu-central.aegistech.com` (Frankfurt)
- **Asia-Pacific**: `ztna-ap-south.aegistech.com` (Singapore)

## 3. Session Limits & Posture Checks
Maximum VPN session duration is **12 hours**, after which silent Okta re-authentication or interactive MFA is required. Device posture checks verify active CrowdStrike EDR, disk encryption, and OS patch lag <= 14 days. Error **ZTNA-302** indicates the device posture check failed due to missing OS patches or disabled EDR.
