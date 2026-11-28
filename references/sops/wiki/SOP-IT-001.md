# SOP-IT-001: Windows Server and File Server Migration

| Item | Detail |
| --- | --- |
| Document ID | SOP-IT-001 |
| Version | 1.1 |
| Effective Date | 28 November 2026 |
| Status | Controlled |
| Document Owner | Management |
| Process Owner | Operations |
| System of Record | ERPNext |
| Classification | Internal Use |
| Review Frequency | Annual |

## 1. PURPOSE

This SOP sets the standard way Serlink replaces a client's on-premises Windows file server and domain controller.

It makes sure every migration is surveyed, planned, backed up, tested and handed over the same way. The client keeps their domain, data, permissions and file paths, and no change is made without a rollback.

## 2. SCOPE

This procedure applies to client jobs that include any of the following:

- Pre-migration survey of an existing Windows server
- Firewall and VPN audit where the firewall depends on Active Directory
- Build of a new physical host running Hyper-V
- Active Directory, DNS and DHCP migration to a new domain controller
- File share migration with NTFS permissions
- Backup, off-site copy and disaster recovery setup
- Conversion of the legacy server to a backup role
- UPS install and graceful shutdown
- Acceptance testing, as-built documentation and recovery runbook

Hardware supply and manufacturer warranty or Care Packs are **not** covered. They come from the hardware vendor or an authorised partner.

## 3. RESPONSIBILITIES

| Role | Responsibility |
| --- | --- |
| Engagement Lead | Owns the client relationship, approvals, change windows and sign-off |
| Technician | Carries out the steps in this SOP and keeps the change log |
| Client Contact | Approves the plan, the cutover window and acceptance |
| Hardware Partner | Supplies hardware, validates the bill of materials, registers warranty |

## 4. DEFINITIONS

| Term | Meaning |
| --- | --- |
| OLDSRV | The existing server being replaced |
| DC01 | New domain controller virtual machine |
| FS01 | New file server virtual machine |
| Cutover | The window when users move from OLDSRV shares to FS01 |
| RPO | Recovery Point Objective. The most data that can be lost. |
| RTO | Recovery Time Objective. The time to get back to working. |

## 5. CORE WORKFLOW

**Survey → Plan → Build → Protect → Migrate AD → Migrate Files → Test → Hand Over → Convert Legacy**

## 6. GROUND RULES

- No change to production without a written plan, a rollback plan and a client-approved window.
- Take a backup before every risky step, and prove it restores.
- Log every command and change with the time and the outcome. The log becomes the as-built.
- Store credentials only in a password manager shared with the client. Never put them in documents, email or WhatsApp.
- If the survey turns up something unexpected, stop and re-plan. Do not improvise on a domain controller.
- Keep OLDSRV running and unchanged until formal acceptance.

## 7. PRE-MIGRATION SURVEY

Do this before you commit to a labour price. Run the commands from an elevated PowerShell on OLDSRV.

1. Inventory OLDSRV: the OS version (`Get-ComputerInfo`), installed roles (`Get-WindowsFeature | Where Installed`), disk health, free space, scheduled tasks and installed software.
2. Check AD health: run `dcdiag /v /c /e` and `repadmin /replsummary`, and review the Directory Service, DNS and DFS Replication logs. Fix every error before migrating.
3. Record the functional levels and FSMO holders: `Get-ADDomain`, `Get-ADForest` and `netdom query fsmo`.
4. Check how SYSVOL replicates with `dfsrmig /getglobalstate`. If it doesn't say "Eliminated", SYSVOL is still on FRS. Migrate it to DFSR before any Server 2019 or newer DC can join.
5. Choose the DC route:
    - OLDSRV is Server 2016 or newer: raise the functional level to 2016 if needed, then promote a Server 2025 DC.
    - OLDSRV is Server 2012 R2 or older: build DC01 on Server 2022 using downgrade rights. Migrate, demote OLDSRV, raise the functional level to 2016, then upgrade DC01 to 2025.
6. Map DNS and DHCP. Record zones, forwarders, who runs DHCP, and every device with a static IP or static DNS (printers, plotters, scanners, firewall, switches).
7. Inventory the shares. Run `Get-SmbShare` and `Get-SmbShareAccess`, and save the NTFS ACLs with `icacls <path> /save acls.txt /t /c`. Record data size, file count and very long paths.
8. Record how users reach files: drive maps through GPO, logon scripts or set by hand. For CAD and BIM clients, record whether xrefs and Revit links use drive letters or UNC paths to the OLDSRV name.
9. Look for hidden dependencies: licence servers (such as FlexLM), databases, print queues, AD Certificate Services, scan-to-folder accounts and service accounts.
10. Back up all GPOs: `Backup-GPO -All -Path <folder>`.
11. Interview the client contact about busy periods, deadlines, remote users, acceptable downtime and who signs off.
12. Issue a survey report covering findings, risks, the chosen route, the cutover window, the rollback plan and any change to price. Get written approval before starting.

## 8. FIREWALL AND VPN AUDIT

1. Take an encrypted configuration backup of the firewall. Store the file and passphrase in the password manager.
2. Record the model, serial number, firmware version, available patches, and licence and subscription expiry. Flag hardware the vendor has marked end of life.
3. Document the remote-access setup: VPN type, policies, user groups, IP ranges, reachable networks and the DNS servers pushed to clients.
4. Check how VPN users authenticate. If against AD, record the DC IP, bind account and search base. They change during Section 10.
5. Record whether MFA is enabled. Recommend it if not, but don't enable it without client approval.
6. Confirm that no admin service, SMB (445), RDP (3389) or server management port is reachable from the internet.
7. Baseline test: from outside the office, connect the VPN and read and write a file on a share.
8. Issue a separate findings report with recommendations and prices.

## 9. SERVER BUILD

1. Check the delivered parts against the bill of materials. Record the serial number and all part numbers.
2. Connect the management port (iLO or equivalent) to a management network only. Change the default password and create a named admin account.
3. Update BIOS, management controller, RAID controller, drive and NIC firmware with the vendor's current service pack. Record the versions. Confirm TPM and Secure Boot are on.
4. Create the arrays: RAID 1 for the boot volume and RAID 10 for data. Confirm write-back cache with a healthy energy pack. Record the bay-to-array map.
5. Install Windows Server Standard on the boot volume. Activate it and patch it.
6. Add only the Hyper-V role. The two-VM Standard licence applies only when the host runs nothing but Hyper-V.
7. Create a teamed switch: `New-VMSwitch -Name LAN -NetAdapterName "NIC1","NIC2" -EnableEmbeddedTeaming $true -AllowManagementOS $true`
8. Create DC01 and FS01 as Generation 2 VMs with Secure Boot and a virtual TPM. Install, activate and patch both, and give each a static IP.
9. On DC01, turn off Hyper-V time sync: `Disable-VMIntegrationService -VMName DC01 -Name "Time Synchronization"`
10. Set automatic start (DC01 first, FS01 after 120 seconds) and set the automatic stop action to Shut Down.
11. Never checkpoint and roll back DC01.
12. Run for 48 hours and check the hardware and controller logs before going on site.

## 10. ACTIVE DIRECTORY, DNS AND DHCP MIGRATION

Run this about one week before the file cutover.

1. Fix every survey error. Migrate SYSVOL to DFSR if needed. Take a system state backup of OLDSRV.
2. Point DC01 at OLDSRV for DNS and join it to the domain. Then run `Install-WindowsFeature AD-Domain-Services -IncludeManagementTools` and `Install-ADDSDomainController -DomainName <domain> -InstallDns`.
3. Verify with `repadmin /replsummary` (0 failures) and `dcdiag /v`, and check that SYSVOL and NETLOGON are shared.
4. Move the FSMO roles: `Move-ADDirectoryServerOperationMasterRole -Identity DC01 -OperationMasterRole 0,1,2,3,4`
5. Set external NTP on DC01: `w32tm /config /manualpeerlist:"0.pool.ntp.org 1.pool.ntp.org" /syncfromflags:manual /reliable:yes /update`
6. If OLDSRV runs DHCP, run `Export-DhcpServer -Leases` on OLDSRV, then `Import-DhcpServer` and `Add-DhcpServerInDC` on DC01. Disable DHCP on OLDSRV immediately.
7. Repoint DNS everywhere: DHCP option 6, static devices, firewall DNS, VPN client DNS and the VPN authentication server.
8. Test logons and `gpresult /r` on two workstations, and VPN login from outside. Shut OLDSRV down for 1 hour and repeat the tests.
9. After acceptance, demote OLDSRV with `Uninstall-ADDSDomainController`, clean up DNS and Sites and Services, and raise the functional level if needed.

## 11. FILE MIGRATION AND CUTOVER

1. Recreate the shares on FS01 with the same names and share permissions. Enable access-based enumeration if OLDSRV used it.
2. Seed the data a few days before cutover, running from FS01:

```
robocopy \\OLDSRV\D$\Shares E:\Shares /MIR /COPYALL /DCOPY:DAT /B /MT:16 /R:1 /W:1 /XD "System Volume Information" "$RECYCLE.BIN" /LOG+:C:\mig\seed.log /NP /TEE
```

3. Review the log, fix failures, and run nightly delta passes. `/MIR` deletes extra files on the destination, so check the direction every time.
4. Before cutover, tell users to sync and relinquish Revit central models and to close all files.
5. At cutover, make the OLDSRV shares read-only, run the final delta, compare file counts and sizes, and spot-check permissions on 5 folders.
6. Switch users over by updating GPO drive maps or DFS targets. Test on one PC after `gpupdate /force` and a reboot.
7. Repoint scan-to-folder paths, licence servers and any app that saves to OLDSRV.
8. Open a Revit central model from the new path and use Save As to create a new central. Open 3 drawings with xrefs and check the links.
9. If UNC paths must keep the old name, then after OLDSRV is demoted and renamed or removed, run `netdom computername FS01.<domain> /add:OLDSRV.<domain>` and test `\\OLDSRV\<share>`.
10. Enable shadow copies on the FS01 data volume (Section 12).

## 12. BACKUP AND DISASTER RECOVERY

Follow 3-2-1: production, a local backup, and an encrypted, immutable off-site copy. Backups must work before cutover.

| Layer | Tool | Schedule | Retention |
| --- | --- | --- | --- |
| Shadow copies on FS01 | Windows VSS | 07:00, 11:00, 15:00 weekdays | About 3 weeks |
| Local VM backup | Veeam Backup and Replication | FS01 every 4 hours in business hours; DC01 nightly | 30 daily + 12 monthly |
| Off-site copy | Object storage with object lock | Nightly | 30 days immutable + monthly |

1. Until the legacy server is converted (Section 13), back up both VMs nightly from the host to a dedicated USB drive: `wbadmin start backup -backupTarget:F: -hyperv:"DC01,FS01" -quiet`
2. Enable shadow copies on the FS01 data volume. Set the storage limit to 10 to 15%.
3. Install Veeam on the backup server. Add the Hyper-V host with a dedicated service account. Create a ReFS repository.
4. Create the FS01 and DC01 jobs with application-aware processing and encryption. Store the encryption password in the password manager.
5. Create an object-lock bucket. Add it with 30-day immutability. Create a backup copy job to it. Plan the seeding time. As a guide, 5 TB over a 50 Mbps upload takes 9 to 10 days.
6. Set email alerts for warnings and failures to the client admin and Serlink, plus a daily summary.
7. Record capacity: plan about 2 × the source data locally and 1.5 to 2 × off-site.

## 13. LEGACY SERVER ASSESSMENT AND CONVERSION

1. During the survey, record OLDSRV's hardware, drive health and power-on hours, and its vendor support status. Decide whether it is viable only as a secondary backup, or not viable. If not viable, quote a NAS or backup appliance.
2. After acceptance, confirm OLDSRV holds no production roles and has been demoted. Keep a final copy of its data until the client signs off.
3. Fit new drives. Reinstall a supported OS. Leave it off the domain and use a unique local admin account.
4. Allow only the backup ports from the host and the admin IP. No SMB shares. Put the management port on the management network.
5. Install Veeam and finish Section 12. Remove the interim USB schedule.

## 14. UPS AND GRACEFUL SHUTDOWN

1. Measure the real load of the server, legacy server, switch, firewall and modem.
2. Choose an online UPS rated about 1.5 × the load, with 20 to 30 minutes of runtime. Confirm the local voltage (usually 115 V, 60 Hz in Trinidad and Tobago). Include a network management card.
3. Put the redundant PSUs on separate outlets. Put the network gear on the UPS. Set the battery alerts.
4. Install the shutdown agent on the host and the backup server. Shut down after 5 to 10 minutes on battery. Set the BIOS to power on when mains returns.
5. Test by pulling mains in a maintenance window. Time the shutdown, confirm the alerts, restore power, and confirm DC01 starts before FS01.

## 15. ACCEPTANCE TESTING

Run these with the client contact present. Record evidence for each and get a signature.

| Test | How to prove it |
| --- | --- |
| Arrays healthy, rebuild documented | Pull and reinsert one data drive before production data lands. Record the rebuild. |
| Users keep logon and permissions | Log on as 3 users from different groups. Test allowed and blocked folders. |
| CAD and project shares work | Open, edit and save files with xrefs. Reboot and confirm drives reconnect. |
| VPN works from outside | Connect externally. Read and write on a permitted share. |
| Works without OLDSRV | Disconnect OLDSRV. Repeat the logon, DNS and VPN tests. |
| UPS shutdown | Results of the Section 14 test. |
| Backup and recovery | Force a failed job and confirm the alert. Restore a file. Restore FS01 and DC01 into an isolated switch and boot them. |
| Warranty | Care Pack registered against the serial number. On-site response confirmed. |

Never run a DC restore test on the production network.

## 16. DOCUMENTATION AND RUNBOOK

1. Build the as-built from the change log. Include hardware and firmware, the RAID and drive map, IPs and roles, AD details, shares, firewall summary, backup design and capacity, and UPS results.
2. List the accounts that exist and where they are stored. Hand credentials over separately through the password manager.
3. Write the runbook procedures: restore a file, restore a VM, recover a DC from backup (never from an old checkpoint), recover deleted AD objects (enable the AD Recycle Bin during the build), recover from total server loss, and replace a failed drive.
4. State the RPO and RTO for each scenario, based on actual test results.

## 17. ROLLBACK

| Stage | How to roll back |
| --- | --- |
| DC01 promoted | Demote DC01. OLDSRV still holds every role. |
| FSMO, DNS, DHCP moved | Move FSMO back. Re-enable DHCP on OLDSRV. Repoint DNS. |
| File cutover | Re-enable the OLDSRV shares and drive maps. Copy back any files saved during the window. |
| VPN authentication change | Point the authentication server back to OLDSRV. Restore the firewall backup if needed. |

Agree a go/no-go time for each stage with the client. After any rollback, report in writing what happened and the new plan.

## 18. RECORDS IN ERPNEXT

- Create an ERPNext Project for each job, with one Task per section of this SOP that is in scope.
- Attach the survey report, firewall findings, signed acceptance sheet, as-built and runbook to the Project.
- Never attach credentials or recovery keys.
- Close the Project only after acceptance is signed and the legacy server conversion is complete.

## 19. DOCUMENT CONTROL

The master copy is `references/sops/SOP-IT-001-server-migration.md` in git. To change this SOP, edit that file, add a Revision History row, bump the version, commit, and publish with `scripts/wiki_sop.py`. Approval is given by merging the Wiki Change Request. Changes made directly in the Wiki must be copied back into git before the next release.

**Revision History**

| Version | Date | Description | Author | Approval |
| --- | --- | --- | --- | --- |
| 1.0 | 25-Nov-2026 | Initial controlled release | Management | Kaleb Carrington, 28-Nov-2026 |
| 1.1 | 28-Nov-2026 | Moved to the IT Services group. Standard Document Control wording. No procedure changes. | Management | Pending |

### Approval

| Approved By | Position | Date |
| --- | --- | --- |
|  |  |  |

**END OF SOP-IT-001**
