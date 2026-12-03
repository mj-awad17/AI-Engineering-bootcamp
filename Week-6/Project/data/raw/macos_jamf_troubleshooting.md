# macOS Endpoint & Jamf Pro MDM Troubleshooting Runbook

## 1. Jamf Policy Sync Failures
If a macOS endpoint fails to check in with Jamf Pro (`jamf.aegistech.internal:8443`) for more than 48 hours, run:
- `sudo jamf recon` to force inventory submission.
- `sudo jamf policy` to trigger pending configuration profiles.
- Verify APNs connectivity on TCP port `5223` and port `443`.

## 2. FileVault Escrow Key Recovery
When a user is locked out at the FileVault pre-boot screen, IT Support Tier 2 technicians must verify identity via live video plus employee badge ID before retrieving the Personal Recovery Key (PRK) from Jamf Pro > Computers > Inventory > Disk Encryption. After unlock, rotate the recovery key immediately with `sudo fdesetup changerecovery -personal`.

## 3. Common Error Codes
- **Error JMF-4012**: Expired MDM device certificate. Fix by running `sudo profiles renew -type enrollment`.
- **Error JMF-5090**: CrowdStrike kernel extension blocked in macOS Sequoia. Guide user to System Settings > Privacy & Security > Allow AegisTech Security Profile.
