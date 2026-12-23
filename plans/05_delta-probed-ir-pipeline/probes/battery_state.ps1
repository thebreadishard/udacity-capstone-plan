# Prints '<Win32_Battery BatteryStatus> <EstimatedChargeRemaining> <power line>' of the first battery, 'none' on a machine without
# one. A value that cannot be read is '?': on 22 Dec 2026 BatteryStatus came back empty, the percentage was read as the status and the
# watch stayed silent beside a discharging battery (TASKS 464). The power line is a second source, root\wmi BatteryStatus.PowerOnline:
# 1 = on mains, 0 = on battery.
# Read by probes/watch.sh (check_power) and probes/state.sh; BatteryStatus 1 = discharging, 2 = on AC.
# A query that fails is not a machine without a battery: it prints '? ? ?', which the watch reports as unreadable.
try { $battery = Get-CimInstance Win32_Battery -ErrorAction Stop | Select-Object -First 1 } catch { '? ? ?'; exit 0 }
if (-not $battery) { 'none'; exit 0 }
$line = Get-CimInstance -Namespace root\wmi -ClassName BatteryStatus -ErrorAction SilentlyContinue | Select-Object -First 1
$status = if ($null -ne $battery.BatteryStatus) { $battery.BatteryStatus } else { '?' }
$percent = if ($null -ne $battery.EstimatedChargeRemaining) { $battery.EstimatedChargeRemaining } else { '?' }
$online = if ($null -eq $line -or $null -eq $line.PowerOnline) { '?' } elseif ($line.PowerOnline) { 1 } else { 0 }
'{0} {1} {2}' -f $status, $percent, $online
