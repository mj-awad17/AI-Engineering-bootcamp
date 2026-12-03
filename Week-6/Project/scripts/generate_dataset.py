"""Generate 30 original synthetic IT Support & Security Operations documents
across 5 categories and 5 file formats (PDF, DOCX, MD, TXT, CSV), plus data/metadata.json.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Dict, List

from docx import Document as DocxDocument
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
METADATA_PATH = PROJECT_ROOT / "data" / "metadata.json"


DOCUMENTS: List[Dict] = [
    # ======================== 1. ENDPOINT_SUPPORT (6 docs) ========================
    {
        "source": "laptop_provisioning_sop.pdf",
        "title": "Corporate Laptop Provisioning & Hardware Refresh SOP",
        "category": "Endpoint_Support",
        "version": "v2.1",
        "effective_date": "2026-01-15",
        "access_level": "employee",
        "status": "active",
        "format": "pdf",
        "body": (
            "1. Purpose and Eligibility\n"
            "AegisTech issues standard corporate laptops to all full-time employees and approved contractors. "
            "Standard hardware refresh cycles occur every 36 months (3 years) from the original deployment date. "
            "Engineering and Data Science staff qualify for the Performance Tier (32 GB RAM, 1 TB NVMe SSD, Apple M3 Pro or Dell Precision 5680). "
            "Business, Finance, and Operations staff receive the Standard Tier (16 GB RAM, 512 GB NVMe SSD, ThinkPad X1 Carbon Gen 12 or MacBook Air M3).\n\n"
            "2. Request Workflow and Lead Times\n"
            "New hire laptop requests must be submitted in the Aegis ServicePortal at least 5 business days before the start date. "
            "Standard hardware replacements take 3 business days for domestic shipping and 7 business days for international offices. "
            "Urgent loaner laptops for broken devices can be picked up at IT Walk-Up Desks (Building A Room 204 or Building C Lobby) within 2 hours of ticket approval.\n\n"
            "3. Pre-Deployment Security Baseline\n"
            "All laptops ship with Full Disk Encryption enabled (BitLocker AES-256 on Windows, FileVault 2 on macOS), CrowdStrike Falcon EDR agent pre-installed, and MDM enrollment via Microsoft Intune or Jamf Pro. "
            "Local administrator rights are disabled by default; temporary elevation requires the EPM Just-In-Time tool (max 4 hours)."
        ),
    },
    {
        "source": "macos_jamf_troubleshooting.md",
        "title": "macOS Endpoint & Jamf Pro MDM Troubleshooting Runbook",
        "category": "Endpoint_Support",
        "version": "v1.4",
        "effective_date": "2026-02-01",
        "access_level": "it_support",
        "status": "active",
        "format": "md",
        "body": (
            "# macOS Endpoint & Jamf Pro MDM Troubleshooting Runbook\n\n"
            "## 1. Jamf Policy Sync Failures\n"
            "If a macOS endpoint fails to check in with Jamf Pro (`jamf.aegistech.internal:8443`) for more than 48 hours, run:\n"
            "- `sudo jamf recon` to force inventory submission.\n"
            "- `sudo jamf policy` to trigger pending configuration profiles.\n"
            "- Verify APNs connectivity on TCP port `5223` and port `443`.\n\n"
            "## 2. FileVault Escrow Key Recovery\n"
            "When a user is locked out at the FileVault pre-boot screen, IT Support Tier 2 technicians must verify identity via live video plus employee badge ID before retrieving the Personal Recovery Key (PRK) from Jamf Pro > Computers > Inventory > Disk Encryption. "
            "After unlock, rotate the recovery key immediately with `sudo fdesetup changerecovery -personal`.\n\n"
            "## 3. Common Error Codes\n"
            "- **Error JMF-4012**: Expired MDM device certificate. Fix by running `sudo profiles renew -type enrollment`.\n"
            "- **Error JMF-5090**: CrowdStrike kernel extension blocked in macOS Sequoia. Guide user to System Settings > Privacy & Security > Allow AegisTech Security Profile."
        ),
    },
    {
        "source": "windows_bitlocker_recovery.docx",
        "title": "Windows 11 BitLocker Recovery & TPM Reset Procedure",
        "category": "Endpoint_Support",
        "version": "v1.2",
        "effective_date": "2025-11-20",
        "access_level": "it_support",
        "status": "active",
        "format": "docx",
        "body": (
            "Windows 11 BitLocker Recovery & TPM Reset Procedure\n\n"
            "1. Trigger Conditions\n"
            "BitLocker recovery prompts (blue screen asking for a 48-digit recovery key) typically occur after BIOS firmware updates, motherboard replacements, or Secure Boot configuration changes.\n\n"
            "2. Self-Service vs Helpdesk Recovery\n"
            "Employees can retrieve their 48-digit BitLocker recovery key from https://myaccount.aegistech.internal/devices after completing FIDO2 MFA. "
            "If the user cannot access another device, they must call the IT Helpdesk at ext. 4357 (HELP) and complete voice verification plus manager confirmation.\n\n"
            "3. Helpdesk Technician Steps\n"
            "Locate the Key ID (first 8 characters shown on the recovery screen) inside Microsoft Intune > Devices > Recovery Keys. "
            "Once unlocked, suspend BitLocker for 1 reboot before applying BIOS updates using: manage-bde -protectors -disable C: -RebootCount 1. "
            "Never disable BitLocker permanently; compliance checks run every 6 hours and quarantine non-encrypted devices from VPN access."
        ),
    },
    {
        "source": "approved_software_catalog.csv",
        "title": "Approved Corporate Software Catalog & Licensing Tiers",
        "category": "Endpoint_Support",
        "version": "v3.0",
        "effective_date": "2026-03-01",
        "access_level": "employee",
        "status": "active",
        "format": "csv",
        "rows": [
            ["software_name", "category", "approval_status", "license_model", "install_method", "notes"],
            ["Visual Studio Code", "Developer Tools", "Approved", "Free / Open Source", "Company Portal / Self Service", "Telemetry disabled by MDM profile"],
            ["JetBrains IntelliJ IDEA", "Developer Tools", "Approved - Manager Signoff", "Named User ($169/yr)", "ServicePortal Request", "Requires Engineering cost center"],
            ["Docker Desktop", "Containers", "Approved - Paid Seat", "Business Subscription", "ServicePortal Request", "WSL2 backend required on Windows"],
            ["Slack Enterprise", "Collaboration", "Approved - Standard", "Site License", "Pre-installed", "SSO enforced via Okta"],
            ["Zoom Workplace", "Video Conferencing", "Approved - Standard", "Site License", "Pre-installed", "External recording disabled by default"],
            ["1Password Business", "Password Manager", "Approved - Mandatory", "Site License", "Pre-installed", "Browser extension enforced; replaces KeePass"],
            ["CCleaner", "System Utility", "Prohibited", "Blocked by AppLocker", "N/A", "Banned due to telemetry and supply-chain risk"],
            ["TeamViewer", "Remote Access", "Prohibited", "Blocked by Firewall", "N/A", "Use approved BeyondTrust Remote Support only"],
        ],
    },
    {
        "source": "printer_scanner_guide.txt",
        "title": "Office SecurePrint & Multifunction Printer Setup Guide",
        "category": "Endpoint_Support",
        "version": "v1.1",
        "effective_date": "2025-09-10",
        "access_level": "employee",
        "status": "active",
        "format": "txt",
        "body": (
            "AEGISTECH OFFICE SECUREPRINT & MULTIFUNCTION PRINTER GUIDE (v1.1)\n\n"
            "1. Print Queue Configuration\n"
            "All corporate offices use Aegis-SecurePrint (Follow-Me Printing). Print jobs are held on the encrypted print server "
            "(print.aegistech.internal) for 24 hours and automatically purged if uncollected.\n"
            "Queue Name: \\\\print.aegistech.internal\\Aegis-FollowMe (Windows) or smb://print.aegistech.internal/Aegis-FollowMe (macOS).\n\n"
            "2. Releasing Print Jobs\n"
            "Tap your employee RFID badge on any Ricoh or Canon MFP badge reader to release pending jobs. "
            "Default print policy enforces duplex (double-sided) and grayscale printing to reduce waste; color printing requires selecting 'Color Override' at the printer touchscreen.\n\n"
            "3. Scan-to-Email Limits\n"
            "Scanned PDFs sent via Scan-to-Email are capped at 25 MB per message and can only be sent to @aegistech.com addresses. "
            "For larger scans, insert an encrypted corporate USB drive or scan directly to your OneDrive folder."
        ),
    },
    {
        "source": "helpdesk_sla_tiers.txt",
        "title": "IT Helpdesk Support Tiers, SLAs & Escalation Matrix",
        "category": "Endpoint_Support",
        "version": "v2.0",
        "effective_date": "2026-01-05",
        "access_level": "employee",
        "status": "active",
        "format": "txt",
        "body": (
            "IT HELPDESK SUPPORT TIERS & SLA MATRIX (v2.0)\n\n"
            "Support Hours: Tier 1 Helpdesk operates 24/7 via ServicePortal and phone (+1-800-555-0199 or internal ext. 4357). "
            "Walk-Up IT Bars operate Monday-Friday, 08:30 to 17:30 local time.\n\n"
            "Priority Levels & Response/Resolution SLAs:\n"
            "- P1 (Critical / Site-Wide Outage or Active Security Lockout): 15-minute first response, 4-hour target resolution.\n"
            "- P2 (High / Single User Work Stoppage): 1-hour first response, 8-business-hour target resolution.\n"
            "- P3 (Medium / Non-blocking Issue or Software Request): 4-business-hour first response, 2-business-day resolution.\n"
            "- P4 (Low / General Inquiry or Hardware Upgrade): 1-business-day first response, 5-business-day resolution.\n\n"
            "Escalation Path: Tier 1 Service Desk -> Tier 2 Endpoint Engineering (120 min auto-escalation for P1/P2) -> Tier 3 Infrastructure / SecOps On-Call."
        ),
    },

    # ======================== 2. NETWORK_VPN (6 docs) ========================
    {
        "source": "vpn_client_guide_v1.txt",
        "title": "Legacy Cisco AnyConnect VPN Setup Guide (DEPRECATED)",
        "category": "Network_VPN",
        "version": "v1.0",
        "effective_date": "2023-04-01",
        "access_level": "employee",
        "status": "superseded",
        "format": "txt",
        "body": (
            "LEGACY CISCO ANYCONNECT VPN SETUP GUIDE (v1.0 - SUPERSEDED)\n"
            "Notice: This document describes the legacy Cisco AnyConnect VPN gateway (vpn-legacy.aegistech.com) which used RADIUS SMS OTP tokens and split-tunnel routing on port 443. "
            "Cisco AnyConnect was decommissioned on December 31, 2025. Employees must use WireGuard-based ZTNA Client (AegisConnect ZTNA v4) documented in vpn_client_guide_v2.md."
        ),
    },
    {
        "source": "vpn_client_guide_v2.md",
        "title": "AegisConnect ZTNA VPN Client Setup & Troubleshooting Guide",
        "category": "Network_VPN",
        "version": "v2.0",
        "effective_date": "2026-01-10",
        "access_level": "employee",
        "status": "active",
        "format": "md",
        "body": (
            "# AegisConnect ZTNA VPN Client Guide (v2.0)\n\n"
            "## 1. Overview (Replaces Legacy Cisco AnyConnect)\n"
            "As of January 2026, AegisTech uses **AegisConnect ZTNA v4** (built on WireGuard over UDP port `51820`, with automatic TLS fallback on TCP `443` for restrictive hotel/airport Wi-Fi). "
            "SMS OTP is no longer accepted for VPN login; authentication requires Okta FastPass or a hardware FIDO2 security key.\n\n"
            "## 2. Regional Gateways\n"
            "- **North America East**: `ztna-us-east.aegistech.com` (Virginia)\n"
            "- **North America West**: `ztna-us-west.aegistech.com` (Oregon)\n"
            "- **Europe**: `ztna-eu-central.aegistech.com` (Frankfurt)\n"
            "- **Asia-Pacific**: `ztna-ap-south.aegistech.com` (Singapore)\n\n"
            "## 3. Session Limits & Posture Checks\n"
            "Maximum VPN session duration is **12 hours**, after which silent Okta re-authentication or interactive MFA is required. "
            "Device posture checks verify active CrowdStrike EDR, disk encryption, and OS patch lag <= 14 days. "
            "Error **ZTNA-302** indicates the device posture check failed due to missing OS patches or disabled EDR."
        ),
    },
    {
        "source": "corporate_wifi_eduroam_policy.pdf",
        "title": "Corporate Wi-Fi SSID Architecture & Guest Network Policy",
        "category": "Network_VPN",
        "version": "v2.3",
        "effective_date": "2025-12-01",
        "access_level": "employee",
        "status": "active",
        "format": "pdf",
        "body": (
            "1. Corporate Wireless Networks\n"
            "AegisTech offices broadcast three SSIDs:\n"
            "- Aegis-Corp: Uses WPA3-Enterprise (802.1X EAP-TLS) with machine certificates deployed automatically by Intune/Jamf. Employees should never type passwords to join Aegis-Corp.\n"
            "- Aegis-BYOD: Restricted VLAN (VLAN 40) for personal phones/tablets using Okta SSO captive portal. Only internet HTTP/HTTPS (ports 80/443) is permitted; internal corporate subnets are blocked.\n"
            "- Aegis-Guest: Isolated visitor Wi-Fi requiring daily sponsor approval from an @aegistech.com host. Guest vouchers expire automatically after 24 hours.\n\n"
            "2. Prohibited Wireless Activities\n"
            "Connecting personal routers, hotspot pineapples, or unauthorized wireless access points to corporate Ethernet jacks is strictly prohibited and triggers automatic NAC port shutdown within 30 seconds."
        ),
    },
    {
        "source": "vlan_firewall_ports.csv",
        "title": "Internal VLAN Segmentation & Approved Firewall Port Matrix",
        "category": "Network_VPN",
        "version": "v1.8",
        "effective_date": "2026-02-12",
        "access_level": "it_support",
        "status": "active",
        "format": "csv",
        "rows": [
            ["vlan_id", "vlan_name", "subnet_cidr", "allowed_inbound_ports", "purpose", "owner"],
            ["10", "Corp-Workstations", "10.10.0.0/16", "None (Client Only)", "Managed laptops and desktops on 802.1X", "NetOps"],
            ["20", "Corp-Servers-Prod", "10.20.0.0/16", "443, 8443", "Internal web apps and APIs behind WAF", "InfraOps"],
            ["30", "SecOps-Management", "10.30.0.0/20", "22 (Bastion Only), 443", "SIEM, PAM vault, jump hosts", "SecOps"],
            ["40", "BYOD-Quarantine", "172.20.0.0/16", "80, 443 (Internet Only)", "Personal devices isolated from internal subnets", "NetOps"],
            ["50", "VoIP-Conference", "10.50.0.0/20", "5061 (SIP-TLS), 10000-20000/UDP", "IP phones and Zoom Room appliances", "InfraOps"],
            ["99", "Guest-Internet", "192.168.99.0/24", "80, 443", "Visitor wireless isolated via DMZ NAT", "NetOps"],
        ],
    },
    {
        "source": "dns_dhcp_troubleshooting.docx",
        "title": "Internal DNS Split-Horizon & DHCP Lease Troubleshooting",
        "category": "Network_VPN",
        "version": "v1.3",
        "effective_date": "2025-10-18",
        "access_level": "it_support",
        "status": "active",
        "format": "docx",
        "body": (
            "Internal DNS Split-Horizon & DHCP Lease Troubleshooting\n\n"
            "1. Internal DNS Resolvers\n"
            "Managed endpoints resolve *.aegistech.internal via Infoblox DNS servers at 10.20.1.10 and 10.20.1.11. "
            "Public DNS resolvers (such as 8.8.8.8 or 1.1.1.1) are intercepted at the corporate firewall and redirected to Aegis Protective DNS (Cisco Umbrella) to block malicious domains.\n\n"
            "2. Resolving Split-DNS Conflicts on ZTNA\n"
            "If an employee reports that internal URLs like gitlab.aegistech.internal return NXDOMAIN while on VPN:\n"
            "- On Windows, run: ipconfig /flushdns and Restart-Service Dnscache.\n"
            "- On macOS, run: sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder.\n"
            "- Verify DNS-over-HTTPS (DoH) is disabled in Chrome/Edge, as browser DoH bypasses split-horizon VPN DNS.\n\n"
            "3. DHCP Lease Duration\n"
            "Corporate wired and Aegis-Corp wireless VLANs use an 8-hour DHCP lease; Guest and BYOD VLANs use a 2-hour lease."
        ),
    },
    {
        "source": "emergency_firewall_blocklist_sop.md",
        "title": "Emergency Firewall IP/Domain Blocklist & BGP Sinkhole SOP",
        "category": "Network_VPN",
        "version": "v1.5",
        "effective_date": "2026-02-25",
        "access_level": "security_admin",
        "status": "active",
        "format": "md",
        "body": (
            "# Emergency Firewall Blocklist & BGP Sinkhole SOP (RESTRICTED - SecOps Admin)\n\n"
            "## 1. Authority & Change Control\n"
            "During an active P1 security incident, an on-call **Security Admin** may apply emergency Palo Alto Panorama EDL (External Dynamic List) blocks without waiting for the weekly CAB window. "
            "A retro-change ticket (`CHG-EMERG`) must be filed within **4 hours** of rule deployment.\n\n"
            "## 2. Panorama EDL Endpoints\n"
            "- Malicious C2 IP Feed: `https://edl.secops.aegistech.internal/feeds/c2-ips.txt` (polling interval: 5 minutes)\n"
            "- Phishing Domain Sinkhole: `https://edl.secops.aegistech.internal/feeds/phish-domains.txt`\n\n"
            "## 3. Safeguards\n"
            "Never add RFC 1918 private ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) or Okta/Microsoft 365 core auth endpoints to the global EDL. "
            "All EDL commits require dual-approval in GitLab (`secops/edl-lists`) unless the CISO invokes Break-Glass override code `BG-NET-99`."
        ),
    },

    # ======================== 3. IDENTITY_IAM (6 docs) ========================
    {
        "source": "password_policy_2023_v1.pdf",
        "title": "Enterprise Password & Authentication Policy 2023 (SUPERSEDED)",
        "category": "Identity_IAM",
        "version": "v1.0",
        "effective_date": "2023-03-01",
        "access_level": "employee",
        "status": "superseded",
        "format": "pdf",
        "body": (
            "ENTERPRISE PASSWORD POLICY 2023 (v1.0 - SUPERSEDED)\n"
            "Under the 2023 policy, passwords required a minimum of 10 characters with mandatory rotation every 90 days and SMS one-time passcodes for MFA. "
            "This policy was retired on October 1, 2025. Refer to password_policy_2025_v2.pdf for current NIST 800-63B aligned rules."
        ),
    },
    {
        "source": "password_policy_2025_v2.pdf",
        "title": "Enterprise Passwordless & Authentication Standard 2025",
        "category": "Identity_IAM",
        "version": "v2.0",
        "effective_date": "2025-10-01",
        "access_level": "employee",
        "status": "active",
        "format": "pdf",
        "body": (
            "1. Passphrase Length and Expiration\n"
            "Aligned with NIST SP 800-63B, AegisTech requires a minimum passphrase length of 14 characters for standard accounts and 20 characters for privileged admin accounts. "
            "Mandatory periodic 90-day password expiration is eliminated; passwords are only rotated upon suspected compromise or breach notification via HaveIBeenPwned Enterprise monitoring.\n\n"
            "2. Multi-Factor Authentication (MFA) Requirements\n"
            "Phishing-resistant MFA is mandatory for all Okta SSO logins. Approved factors are: (a) YubiKey 5 Series FIDO2 hardware keys, and (b) Okta FastPass / biometric device bound passkeys. "
            "SMS OTP and voice-call MFA are strictly disabled for all employee and contractor accounts.\n\n"
            "3. Account Lockout Threshold\n"
            "Accounts lock automatically for 15 minutes after 5 consecutive failed authentication attempts. Users can self-unlock via Okta Verify push only if originating from a managed device, or contact IT Helpdesk."
        ),
    },
    {
        "source": "okta_mfa_enrollment_guide.md",
        "title": "Okta FastPass & YubiKey FIDO2 Enrollment Guide",
        "category": "Identity_IAM",
        "version": "v2.2",
        "effective_date": "2026-01-20",
        "access_level": "employee",
        "status": "active",
        "format": "md",
        "body": (
            "# Okta FastPass & YubiKey FIDO2 Enrollment Guide\n\n"
            "## 1. Hardware Token Issuance\n"
            "Every employee receives two YubiKey 5C NFC tokens during onboarding (one primary, one backup kept offline). "
            "To register a YubiKey, navigate to **Okta Dashboard > Settings > Security Methods > Security Key or Biometric Authenticator** and follow the WebAuthn prompt.\n\n"
            "## 2. Lost or Damaged Security Key\n"
            "If both your primary and backup YubiKeys are lost:\n"
            "1. Call IT Helpdesk (`ext. 4357`) — email requests are never accepted for MFA resets.\n"
            "2. Complete a live video identity verification showing your government photo ID to the Tier 1/Tier 2 technician.\n"
            "3. Helpdesk issues a temporary **8-hour Temporary Access Pass (TAP)** while replacement YubiKeys ship overnight.\n\n"
            "## 3. Traveling Internationally\n"
            "Okta geofencing blocks logins from embargoed countries and anomalous impossible-travel logins. Submit a Travel Notice in ServicePortal 48 hours before international travel."
        ),
    },
    {
        "source": "rbac_access_request_matrix.csv",
        "title": "Role-Based Access Control (RBAC) Entitlement & Approval Matrix",
        "category": "Identity_IAM",
        "version": "v1.9",
        "effective_date": "2026-02-05",
        "access_level": "employee",
        "status": "active",
        "format": "csv",
        "rows": [
            ["role_name", "target_system", "approval_required", "max_grant_duration", "mfa_level", "notes"],
            ["employee_standard", "M365, Slack, ServicePortal", "Auto-provisioned via Workday", "Duration of Employment", "Okta FastPass", "Baseline birthright access"],
            ["eng_github_write", "GitHub Enterprise", "Engineering Manager", "Annual Access Review", "FIDO2 Hardware Key", "Requires secure coding training"],
            ["it_helpdesk_t1", "Okta Helpdesk Admin (Read/Unlock)", "IT Manager", "Quarterly Review", "FIDO2 Hardware Key", "Cannot reset Security Admin MFA"],
            ["it_support_t2", "Intune, Jamf Pro, AD Tier 2", "Director of IT", "Quarterly Review", "FIDO2 + PAM JIT", "Admin actions logged to Splunk"],
            ["prod_db_read", "AWS RDS Production Read Replica", "Data Owner + Manager", "8 Hours (JIT)", "FIDO2 + Teleport", "Auto-revoked after 8 hours"],
            ["security_admin", "SIEM, Panorama, PAM Vault, Break-Glass", "CISO + VP Engineering", "Monthly Review", "Dual FIDO2 + Hardware Bastion", "Restricted to SecOps full-time staff"],
        ],
    },
    {
        "source": "ad_account_unlock_runbook.docx",
        "title": "Active Directory & Entra ID Account Unlock and Offboarding Runbook",
        "category": "Identity_IAM",
        "version": "v1.6",
        "effective_date": "2026-01-28",
        "access_level": "it_support",
        "status": "active",
        "format": "docx",
        "body": (
            "Active Directory & Entra ID Account Unlock and Offboarding Runbook\n\n"
            "1. Account Lockout Triage\n"
            "Before unlocking a locked Active Directory account, IT Support must check the Okta System Log and AD Event ID 4740 to identify the source IP. "
            "If failed attempts originate from an unknown external IP or >20 attempts occur within 60 seconds, do NOT unlock the account—escalate immediately to SecOps as a potential password-spray attack.\n\n"
            "2. Standard Voluntary Offboarding SLA\n"
            "Workday triggers automated deprovisioning at 17:00 local time on the employee's final day: Okta sessions revoked, Active Directory disabled, OAuth refresh tokens cleared, and BitLocker keys archived.\n\n"
            "3. Involuntary / Immediate Termination SLA\n"
            "HR submits an Urgent Offboarding ticket (Priority P1). IT Support Tier 2 and IAM Admins must revoke all active Okta sessions, ZTNA certificates, and SSH/AWS keys within 15 minutes of notification."
        ),
    },
    {
        "source": "pam_breakglass_vault_sop.txt",
        "title": "Privileged Access Management (PAM) & Break-Glass Credential Vault SOP",
        "category": "Identity_IAM",
        "version": "v2.0",
        "effective_date": "2026-02-18",
        "access_level": "security_admin",
        "status": "active",
        "format": "txt",
        "body": (
            "PRIVILEGED ACCESS MANAGEMENT (PAM) & BREAK-GLASS CREDENTIAL VAULT SOP (RESTRICTED - SECURITY ADMIN)\n\n"
            "1. CyberArk / HashiCorp Vault Checkout Rules\n"
            "Production root, AWS Organization management root, and Okta Super-Admin credentials are stored in the hardware-backed SecOps PAM Vault (vault.secops.aegistech.internal). "
            "Standard credential checkout requires a linked Jira Incident/Change ticket and expires automatically after 2 hours with automatic password rotation upon check-in.\n\n"
            "2. Break-Glass Emergency Procedure\n"
            "In the event Okta SSO is completely unreachable, two Security Admins must retrieve the sealed Break-Glass physical safe envelopes in HQ Vault Room B12 (dual-custody requirement). "
            "Any use of a break-glass account triggers a real-time PagerDuty page to the CISO and requires a written audit attestation within 24 hours."
        ),
    },

    # ======================== 4. INCIDENT_RESPONSE (6 docs) ========================
    {
        "source": "phishing_reporting_employee_guide.md",
        "title": "How to Spot and Report Phishing & Suspicious Messages",
        "category": "Incident_Response",
        "version": "v2.0",
        "effective_date": "2026-01-12",
        "access_level": "employee",
        "status": "active",
        "format": "md",
        "body": (
            "# How to Spot and Report Phishing & Suspicious Messages\n\n"
            "## 1. One-Click Reporting\n"
            "Do **not** forward suspicious emails as regular attachments. Instead, click the **Report Phish** button in Outlook/Gmail, which automatically submits the full MIME headers to the SecOps SOAR pipeline (`phish-triage@aegistech.com`). "
            "For suspicious Slack DMs or SMS (smishing), take a screenshot and submit it via **ServicePortal > Report Security Incident** or `#secops-help`.\n\n"
            "## 2. If You Clicked a Link or Entered Credentials\n"
            "1. **Immediately** disconnect from Wi-Fi / unplug Ethernet (do not power off the laptop).\n"
            "2. Call the 24/7 SecOps Hotline at **ext. 9111** (external: `+1-800-555-9111`) within 15 minutes.\n"
            "3. Never attempt to delete browser history or logs; SecOps needs forensic artifacts for triage.\n\n"
            "## 3. Red Flags\n"
            "Watch for urgent wire-transfer requests, unexpected Okta MFA push notifications (MFA fatigue), lookalike domains (e.g., `aegistech-support.com`), and password-protected ZIP attachments."
        ),
    },
    {
        "source": "lost_stolen_device_protocol.pdf",
        "title": "Lost or Stolen Corporate Device Reporting & Remote Wipe Policy",
        "category": "Incident_Response",
        "version": "v1.7",
        "effective_date": "2025-11-05",
        "access_level": "employee",
        "status": "active",
        "format": "pdf",
        "body": (
            "1. Immediate Reporting Requirement\n"
            "Employees must report a lost or stolen corporate laptop, phone, or YubiKey within 1 hour of discovering the loss by calling the 24/7 IT & SecOps Hotline (ext. 9111 or +1-800-555-9111).\n\n"
            "2. Automated Containment Actions\n"
            "Upon report verification, IT Support immediately: (a) revokes all Okta SSO tokens and ZTNA certificates, (b) places the device into MDM Lost Mode / Lock, and (c) queues a remote cryptographic wipe if the device was stolen or unrecoverable after 24 hours.\n\n"
            "3. Police Report & Replacement\n"
            "For confirmed theft, employees must obtain a local police report number within 48 hours for corporate insurance claims. A loaner laptop is dispatched within 1 business day."
        ),
    },
    {
        "source": "incident_severity_classification.csv",
        "title": "Security Incident Severity Classification & Notification Matrix",
        "category": "Incident_Response",
        "version": "v2.4",
        "effective_date": "2026-02-01",
        "access_level": "employee",
        "status": "active",
        "format": "csv",
        "rows": [
            ["severity", "definition", "triage_sla", "containment_sla", "exec_notification", "examples"],
            ["SEV-1 (Critical)", "Active ransomware, confirmed PII/customer data exfiltration, or root compromise", "10 minutes", "30 minutes", "CISO + CEO + Legal within 1 hour", "Ransomware encryption, prod DB breach"],
            ["SEV-2 (High)", "Confirmed malware on endpoint, compromised employee credentials, or targeted phishing success", "15 minutes", "2 hours", "CISO within 4 hours", "Phished Okta session, CrowdStrike high alert"],
            ["SEV-3 (Medium)", "Blocked malware attempt, policy violation, or suspicious outbound scan", "1 hour", "8 hours", "Weekly SOC summary", "PUP install blocked, unauthorized USB inserted"],
            ["SEV-4 (Low)", "False positive alert, generic spam campaign, or minor misconfiguration", "4 hours", "24 hours", "Monthly metrics report", "Automated port scan on perimeter"],
        ],
    },
    {
        "source": "ransomware_containment_playbook.md",
        "title": "Ransomware Detection & Host Isolation Playbook (RESTRICTED)",
        "category": "Incident_Response",
        "version": "v3.1",
        "effective_date": "2026-02-20",
        "access_level": "security_admin",
        "status": "active",
        "format": "md",
        "body": (
            "# Ransomware Detection & Host Isolation Playbook (RESTRICTED - SecOps Admin)\n\n"
            "## 1. Trigger Indicators\n"
            "Triggered by CrowdStrike Falcon `IOA-Ransom-Behavior` alerts, sudden SMB volume spikes on port `445`, mass Volume Shadow Copy deletion (`vssadmin delete shadows`), or canary file modifications on file servers.\n\n"
            "## 2. Immediate Containment Steps (First 15 Minutes)\n"
            "1. **Network Contain Host** via CrowdStrike Falcon Console (`Hosts > Network Contain`) — preserves EDR C2 telemetry while severing all other network traffic.\n"
            "2. **Disable User & Machine Accounts** in Okta and Active Directory (`Disable-ADAccount`).\n"
            "3. **Snapshot Memory & Disk** before rebooting; **NEVER** shut down or reimage an infected host before forensic capture is confirmed by the Incident Commander.\n"
            "4. **Block lateral SMB (`445`)** across affected VLAN segment in Panorama if >2 hosts exhibit encryption indicators.\n\n"
            "## 3. Immutable Backup Verification\n"
            "Clean restoration uses AWS Backup Vault Lock (WORM immutable snapshots retained 35 days) and Veeam Hardened Linux Repositories."
        ),
    },
    {
        "source": "siem_alert_triage_sop.docx",
        "title": "Splunk SIEM High-Priority Alert Triage & SOAR Playbooks",
        "category": "Incident_Response",
        "version": "v2.0",
        "effective_date": "2026-01-30",
        "access_level": "security_admin",
        "status": "active",
        "format": "docx",
        "body": (
            "Splunk SIEM High-Priority Alert Triage & SOAR Playbooks (RESTRICTED - Security Admin)\n\n"
            "1. SIEM Ingestion & Retention\n"
            "Splunk Enterprise Security ingests Okta logs, CrowdStrike Falcon telemetry, Palo Alto firewall flows, and AWS CloudTrail across all accounts. "
            "Hot searchable logs are retained for 90 days; cold compliance archives are retained in encrypted S3 Glacier for 7 years.\n\n"
            "2. Key Detection Rules\n"
            "- RULE-IAM-014 (Impossible Travel + New MFA Device): Auto-suspends Okta session via Phantom SOAR and pages Tier-2 SOC Analyst.\n"
            "- RULE-AWS-022 (CloudTrail Logging Disabled or Root Key Created): Triggers immediate SEV-1 PagerDuty alert to CloudSec and CISO.\n"
            "- RULE-END-009 (Mimikatz / LSASS Memory Dump): Auto-isolates endpoint in CrowdStrike if confidence >= 90%.\n\n"
            "3. Evidence Preservation\n"
            "All forensic artifacts must be hashed (SHA-256) and uploaded to the read-only Evidence Locker S3 bucket (`s3://aegis-secops-forensics-worm`)."
        ),
    },
    {
        "source": "soc_postmortem_2026_01.txt",
        "title": "SOC Incident Post-Mortem: INC-2026-014 OAuth Consent Phishing (RESTRICTED)",
        "category": "Incident_Response",
        "version": "v1.0",
        "effective_date": "2026-02-10",
        "access_level": "security_admin",
        "status": "active",
        "format": "txt",
        "body": (
            "CONFIDENTIAL SOC POST-MORTEM REPORT: INC-2026-014 (RESTRICTED - SECURITY ADMIN)\n"
            "Incident Date: 2026-01-22 | Severity: SEV-2 | Root Cause: Malicious Third-Party OAuth App Consent\n\n"
            "Summary:\n"
            "At 10:14 UTC on 2026-01-22, a finance contractor authorized an unverified Microsoft 365 OAuth app named 'InvoiceSync Helper' requesting Mail.Read permissions. "
            "Splunk rule RULE-IAM-019 detected abnormal Graph API mail export (420 messages in 3 minutes) at 10:21 UTC.\n\n"
            "Containment & Remediation:\n"
            "- 10:24 UTC: SecOps revoked the enterprise application service principal and invalidated all user refresh tokens (10-minute containment).\n"
            "- Corrective Action CAP-441: Restricted M365 user OAuth app consent globally; all third-party OAuth apps now require Security Admin review in Entra ID."
        ),
    },

    # ======================== 5. SECURITY_COMPLIANCE (6 docs) ========================
    {
        "source": "data_classification_handling_policy.pdf",
        "title": "Corporate Data Classification & Acceptable Handling Policy",
        "category": "Security_Compliance",
        "version": "v3.0",
        "effective_date": "2026-01-01",
        "access_level": "employee",
        "status": "active",
        "format": "pdf",
        "body": (
            "1. Four Data Classification Tiers\n"
            "- Public: Approved marketing materials, public job postings, and published documentation.\n"
            "- Internal: General company memos, internal IT guides, org charts, and Slack channels.\n"
            "- Confidential: Customer contracts, employee HR/payroll records, source code, and financial forecasts. Must be encrypted at rest and never stored on personal devices.\n"
            "- Restricted: Cryptographic private keys, PII/PCI/PHI bulk datasets, vulnerability scan reports, and active security incident logs. Requires explicit need-to-know RBAC and hardware MFA.\n\n"
            "2. Generative AI & External LLM Usage Rules\n"
            "Employees are strictly prohibited from pasting Confidential or Restricted data (including customer PII, production secrets, or proprietary source code) into unapproved public AI chatbots. "
            "Only the internal AegisAI Enterprise gateway (with zero-data-retention agreements) is approved for Confidential work."
        ),
    },
    {
        "source": "removable_media_usb_policy.txt",
        "title": "Removable Media, USB Storage & DLP Enforcement Policy",
        "category": "Security_Compliance",
        "version": "v1.5",
        "effective_date": "2025-12-15",
        "access_level": "employee",
        "status": "active",
        "format": "txt",
        "body": (
            "REMOVABLE MEDIA, USB STORAGE & DLP ENFORCEMENT POLICY (v1.5)\n\n"
            "1. Default USB Mass Storage Block\n"
            "USB flash drives, external hard drives, and SD cards are blocked in read/write mode across all corporate Windows and macOS endpoints via CrowdStrike Device Control.\n\n"
            "2. Approved Exceptions\n"
            "Employees with a documented business need (such as Field Hardware QA or Print Services) may request an encrypted Kingston IronKey D500S hardware-encrypted USB drive via ServicePortal, requiring Director approval and 90-day renewal. "
            "Standard USB keyboards, mice, webcams, headsets, and YubiKeys are automatically whitelisted.\n\n"
            "3. Data Loss Prevention (DLP)\n"
            "All outbound email attachments >10 MB or containing credit card numbers (PAN), SSNs, or API key patterns are automatically quarantined by Microsoft Purview DLP for manager/SecOps review."
        ),
    },
    {
        "source": "security_training_compliance.md",
        "title": "Annual Security Awareness Training & Phishing Simulation Policy",
        "category": "Security_Compliance",
        "version": "v2.1",
        "effective_date": "2026-01-15",
        "access_level": "employee",
        "status": "active",
        "format": "md",
        "body": (
            "# Annual Security Awareness Training & Phishing Simulation Policy\n\n"
            "## 1. Mandatory Training Cadence\n"
            "All full-time employees, interns, and contractors must complete the **SOC 2 / ISO 27001 Security Awareness Course** within **14 days** of their hire date and annually every Q1 (deadline: March 31).\n\n"
            "## 2. Non-Compliance Enforcement\n"
            "Employees who remain overdue by more than **15 days** past the deadline have their ZTNA VPN and GitHub access automatically suspended until the training module is completed (automated Okta group enforcement).\n\n"
            "## 3. Monthly Phishing Simulations\n"
            "SecOps conducts unannounced monthly phishing simulations. Clicking a simulated phishing link once assigns a 10-minute micro-training module; clicking 3 simulations within 6 months triggers a mandatory live coaching session with Security Awareness."
        ),
    },
    {
        "source": "patch_management_sla_matrix.csv",
        "title": "Vulnerability Remediation & Patch Management SLA Matrix",
        "category": "Security_Compliance",
        "version": "v2.2",
        "effective_date": "2026-02-01",
        "access_level": "it_support",
        "status": "active",
        "format": "csv",
        "rows": [
            ["cvss_severity", "cvss_score_range", "remediation_sla", "scan_frequency", "exception_approver", "notes"],
            ["Critical (KEV / Exploited)", "9.0 - 10.0 (CISA KEV)", "48 hours", "Continuous / Daily", "CISO Only (max 7 days)", "Emergency patching overrides freeze windows"],
            ["Critical (Standard)", "9.0 - 10.0", "7 days", "Daily", "CISO or VP SecOps", "Includes OS kernel and internet-facing services"],
            ["High", "7.0 - 8.9", "14 days", "Weekly", "Director of Security", "Endpoints quarantined from ZTNA if >14d overdue"],
            ["Medium", "4.0 - 6.9", "30 days", "Weekly", "IT Engineering Manager", "Bundled into monthly Patch Tuesday cycle"],
            ["Low", "0.1 - 3.9", "90 days", "Monthly", "System Owner", "Risk-accepted if no exploit path exists"],
        ],
    },
    {
        "source": "soc2_audit_evidence_checklist.docx",
        "title": "SOC 2 Type II & ISO 27001 IT Controls Evidence Collection Guide",
        "category": "Security_Compliance",
        "version": "v1.4",
        "effective_date": "2026-01-20",
        "access_level": "it_support",
        "status": "active",
        "format": "docx",
        "body": (
            "SOC 2 Type II & ISO 27001 IT Controls Evidence Collection Guide\n\n"
            "1. Audit Window and Controls Owner\n"
            "AegisTech's annual SOC 2 Type II observation period runs from April 1 to March 31. Key Trust Services Criteria controls owned by IT & SecOps include CC6.1 (Logical Access), CC6.6 (Network Boundaries), CC7.2 (Anomaly Monitoring), and CC8.1 (Change Management).\n\n"
            "2. Automated Evidence Exports (Vanta / Drata)\n"
            "- Quarterly User Access Reviews (UAR): Exported from Okta on the 5th business day of Jan, Apr, Jul, Oct; requires 100% manager sign-off within 10 business days.\n"
            "- Endpoint Encryption & EDR Coverage: Target >= 99.5% fleet compliance verified via Intune and Jamf Pro APIs.\n"
            "- Production Change Approvals: 100% of production PRs must have >= 1 peer review approval and passing CI checks."
        ),
    },
    {
        "source": "vendor_security_assessment_sop.csv",
        "title": "Third-Party SaaS Vendor Security Review & Risk Tiers",
        "category": "Security_Compliance",
        "version": "v1.3",
        "effective_date": "2025-12-20",
        "access_level": "security_admin",
        "status": "active",
        "format": "csv",
        "rows": [
            ["risk_tier", "data_access_scope", "required_artifacts", "review_sla", "reassessment_cycle", "approval_authority"],
            ["Tier 1 (Critical)", "Stores Confidential/Restricted data or integrates via SSO/API with prod", "SOC 2 Type II + ISO 27001 + Pen Test + DPA", "15 business days", "Annual", "CISO + Legal"],
            ["Tier 2 (Moderate)", "Internal data only; Okta SSO SAML required", "SOC 2 Type II or SIG Lite + DPA", "10 business days", "Every 18 months", "SecOps GRC Lead"],
            ["Tier 3 (Low)", "Public data only; no internal system integration", "Privacy Policy + Security Questionnaire", "3 business days", "Every 24 months", "IT Procurement"],
        ],
    },
]


def write_txt(path: Path, body: str) -> None:
    path.write_text(body.strip() + "\n", encoding="utf-8")


def write_md(path: Path, body: str) -> None:
    path.write_text(body.strip() + "\n", encoding="utf-8")


def write_csv(path: Path, rows: List[List[str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(rows)


def write_docx(path: Path, title: str, body: str) -> None:
    doc = DocxDocument()
    doc.add_heading(title, level=1)
    for block in body.strip().split("\n\n"):
        doc.add_paragraph(block.strip())
    doc.save(str(path))


def write_pdf(path: Path, title: str, body: str) -> None:
    styles = getSampleStyleSheet()
    story = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
    for block in body.strip().split("\n\n"):
        safe_html = (
            block.strip()
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br/>")
        )
        story.append(Paragraph(safe_html, styles["BodyText"]))
        story.append(Spacer(1, 8))
    pdf = SimpleDocTemplate(str(path), pagesize=LETTER)
    pdf.build(story)


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    metadata_records = []

    for doc in DOCUMENTS:
        out_path = RAW_DIR / doc["source"]
        fmt = doc["format"]
        if fmt == "txt":
            write_txt(out_path, doc["body"])
        elif fmt == "md":
            write_md(out_path, doc["body"])
        elif fmt == "csv":
            write_csv(out_path, doc["rows"])
        elif fmt == "docx":
            write_docx(out_path, doc["title"], doc["body"])
        elif fmt == "pdf":
            write_pdf(out_path, doc["title"], doc["body"])
        else:
            raise ValueError(f"Unsupported format: {fmt}")

        metadata_records.append(
            {
                "source": doc["source"],
                "title": doc["title"],
                "category": doc["category"],
                "version": doc["version"],
                "effective_date": doc["effective_date"],
                "access_level": doc["access_level"],
                "status": doc["status"],
                "file_format": fmt,
            }
        )

    METADATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    METADATA_PATH.write_text(
        json.dumps(metadata_records, indent=2), encoding="utf-8"
    )
    print(f"Generated {len(metadata_records)} documents in {RAW_DIR}")
    categories = sorted({d['category'] for d in metadata_records})
    formats = sorted({d['file_format'] for d in metadata_records})
    print(f"Categories ({len(categories)}): {categories}")
    print(f"Formats ({len(formats)}): {formats}")


if __name__ == "__main__":
    main()
