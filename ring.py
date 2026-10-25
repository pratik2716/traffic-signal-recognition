"""
Audio Notification Utility.
Rings with a pleasant notification sound upon work completion.
"""

import sys
import subprocess

def ring():
    ps_cmd = (
        "[System.Console]::Beep(659, 150); "
        "[System.Console]::Beep(880, 250); "
        "if (Test-Path 'C:\\Windows\\Media\\tada.wav') { "
        "  (New-Object Media.SoundPlayer 'C:\\Windows\\Media\\tada.wav').PlaySync() "
        "} elseif (Test-Path 'C:\\Windows\\Media\\chimes.wav') { "
        "  (New-Object Media.SoundPlayer 'C:\\Windows\\Media\\chimes.wav').PlaySync() "
        "}"
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], check=True)
    except Exception as e:
        print(f"Error playing sound: {e}", file=sys.stderr)

if __name__ == "__main__":
    ring()
