# ZNC Channel Perform

`chanperform` is a ZNC module that periodically checks whether you are present
in specified channels. If you are missing from any of them, the module will
automatically run the configured commands (e.g., re-auth, request invite,
identify, etc.) to help restore access.

## Features
- Monitor presence in selected channels at an interval (defaultL 10 seconds)
- Trigger any IRC commands when presence is missing  
- Built-in cooldown to prevent spam (default: 30 seconds)  
- Works with common flows such as:
  - NickServ / AuthServ identification  
  - ChanServ invite requests  
  - Bot authorization  
  - Custom recovery commands  

## Example Use Cases
- Automatically re-authing to a bot when kicked  
- Requesting a ChanServ invite if access is lost  
- Re-identifying with NickServ after reconnects  
- Running arbitrary IRC commands to regain channel access

## Requirements
- ZNC compiled with the `modpython` module enabled

## Installation
1. Place the files into your ZNC `modules/` directory    
2. Enable the module via webadmin

## Configuration
Add your channels and commands in the ZNC web admin

You can configure:
- Channel list  
- Commands to execute when missing  

## Notes
- Commands are only triggered when you're **not present** in the channel.  
- Commands will not run more than once per cooldown period.

---